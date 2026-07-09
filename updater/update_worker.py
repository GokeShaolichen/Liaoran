"""
通用后台更新工作进程
主程序退出后，本进程接管并完成更新
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from updater import Updater, UpdateError
from version_checker import VersionInfo


def parse_args():
    parser = argparse.ArgumentParser(description='Liaoran Silent Updater')
    parser.add_argument('--app-dir', required=True, help='程序根目录')
    parser.add_argument('--version-json', required=True, help='版本信息的 JSON 文件路径')
    parser.add_argument('--launch-args', default='[]', help='启动主程序时传递的参数(JSON列表)')
    parser.add_argument('--wait', type=int, default=2, help='等待主进程退出的秒数')
    parser.add_argument('--app-name', default='Liaoran', help='应用名称')
    parser.add_argument('--exe-names', default='', help='主程序可执行文件名，逗号分隔')
    parser.add_argument('--source-entry', default='gui.py', help='源码模式启动入口')
    return parser.parse_args()


def load_version_info(json_path: str) -> VersionInfo:
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return VersionInfo(data)


def find_main_executable(app_dir: Path, exe_names: list) -> Path:
    for name in exe_names:
        exe = app_dir / name
        if exe.exists():
            return exe
    source_entry = app_dir / (exe_names[-1] if exe_names else 'gui.py')
    if source_entry.exists() and source_entry.suffix == '.py':
        return Path(sys.executable)
    raise FileNotFoundError(f'无法在 {app_dir} 找到主程序入口')


def build_launch_cmd(executable: Path, app_dir: Path, extra_args: list, source_entry: str) -> list:
    if executable.name in ('python.exe', 'python', 'python3'):
        return [str(executable), str(app_dir / source_entry)] + extra_args
    return [str(executable)] + extra_args


def run_update(app_dir: Path, version_info: VersionInfo, app_name: str) -> bool:
    log_file = Path(tempfile.gettempdir()) / f'{app_name}_Updater' / 'update.log'
    log_file.parent.mkdir(parents=True, exist_ok=True)

    def log(msg: str):
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(f'[{time.strftime("%Y-%m-%d %H:%M:%S")}] {msg}\n')

    def progress(stage: str, percent: int):
        log(f'[{percent}%] {stage}')

    log('=' * 50)
    log(f'开始更新: {version_info.version}')

    try:
        updater = Updater(
            app_dir=str(app_dir),
            version_info=version_info,
            app_name=app_name,
            progress_callback=progress,
        )
        success = updater.update()
        log(f'更新结果: {"成功" if success else "失败"}')
        return success
    except Exception as e:
        log(f'更新异常: {type(e).__name__}: {e}')
        return False


def main():
    args = parse_args()
    app_dir = Path(args.app_dir).resolve()
    version_json = Path(args.version_json).resolve()
    extra_args = json.loads(args.launch_args)
    app_name = args.app_name

    time.sleep(args.wait)

    try:
        version_info = load_version_info(str(version_json))
    except Exception as e:
        print(f'[Updater] 无法加载版本信息: {e}', file=sys.stderr)
        sys.exit(1)

    success = run_update(app_dir, version_info, app_name)

    try:
        version_json.unlink()
    except Exception:
        pass

    try:
        exe_names = [n.strip() for n in args.exe_names.split(',') if n.strip()]
        if not exe_names:
            if sys.platform == 'win32':
                exe_names = [f'{app_name}.exe', 'main.exe', 'gui.exe', app_name, 'main']
            else:
                exe_names = [app_name, 'main', 'gui', 'run.sh']

        executable = find_main_executable(app_dir, exe_names)
        cmd = build_launch_cmd(executable, app_dir, extra_args, args.source_entry)

        if sys.platform == 'win32':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            subprocess.Popen(
                cmd, cwd=str(app_dir), startupinfo=startupinfo,
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        else:
            subprocess.Popen(
                cmd, cwd=str(app_dir),
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                start_new_session=True,
            )

        print(f'[Updater] 已启动: {cmd[0]}')
    except Exception as e:
        print(f'[Updater] 启动主程序失败: {e}', file=sys.stderr)

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
