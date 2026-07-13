"""
GUI 集成模块
启动时异步检查版本，发现新版本时弹窗提示
关闭程序时自动静默更新
"""
import json
import os
import subprocess
import sys
from pathlib import Path

from PyQt6.QtCore import QThread, pyqtSignal
from PyQt6.QtWidgets import QMessageBox, QApplication

sys.path.insert(0, str(Path(__file__).parent))
from version_checker import VersionChecker, VersionInfo

_pending_update: VersionInfo | None = None
_update_checked = False


def get_app_dir() -> Path:
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent.resolve()
    else:
        return Path(__file__).parent.parent.resolve()


def _find_update_worker(app_dir: Path, app_name: str = 'Liaoran') -> tuple:
    is_frozen = getattr(sys, 'frozen', False)
    if is_frozen:
        if sys.platform == 'win32':
            worker_exe = app_dir / 'updater' / f'{app_name}Updater.exe'
        else:
            worker_exe = app_dir / 'updater' / f'{app_name}Updater'
        if worker_exe.exists():
            return str(worker_exe), []
        for name in ('update_worker.exe', 'update_worker'):
            fallback = app_dir / 'updater' / name
            if fallback.exists():
                return str(fallback), []
        return None, []
    else:
        worker_script = app_dir / 'updater' / 'update_worker.py'
        if not worker_script.exists():
            return None, []
        return sys.executable, [str(worker_script)]


def check_update_on_startup(
    parent_widget,
    current_version: str,
    version_urls: list,
    app_name: str = 'Liaoran',
    display_name: str = '',
):
    global _update_checked
    if _update_checked:
        return
    _update_checked = True

    name = display_name or app_name
    checker = VersionChecker(current_version=current_version, version_urls=version_urls)

    def on_result(has_update, version_info, error_msg):
        if error_msg:
            return
        if has_update and version_info:
            global _pending_update
            _pending_update = version_info
            _show_update_notification(parent_widget, version_info, current_version, name)

    checker.check_finished.connect(on_result)
    checker.start()
    return checker


def _show_update_notification(parent, version_info: VersionInfo, current_version: str, app_name: str):
    global _pending_update
    # 根据版本状态决定弹窗类型
    if version_info.is_force_update(current_version):
        # 强制更新
        msg = QMessageBox(parent)
        msg.setWindowTitle('必须更新')
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setText(f'{app_name} v{version_info.version} 已发布')
        msg.setInformativeText(
            f'当前版本: {current_version}\n'
            f'新版本: {version_info.version}\n\n'
            f'更新内容:\n{version_info.release_notes}\n\n'
            f'⚠️ 您的当前版本已停用，关闭程序后将自动更新。'
        )
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()
    elif version_info.status == VersionInfo.STATUS_DEPRECATED:
        # 下架版本
        msg = QMessageBox(parent)
        msg.setWindowTitle('版本已下架')
        msg.setIcon(QMessageBox.Icon.Warning)
        msg.setText(f'{app_name} v{version_info.version} 已发布')
        msg.setInformativeText(
            f'当前版本: {current_version}\n'
            f'新版本: {version_info.version}\n\n'
            f'更新内容:\n{version_info.release_notes}\n\n'
            f'⚠️ 您的当前版本不再受支持，建议尽快更新。关闭程序后将自动更新。'
        )
        msg.setStandardButtons(QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Ignore)
        msg.setDefaultButton(QMessageBox.StandardButton.Ok)
        msg.exec()
    elif version_info.is_beta():
        # 测试版
        msg = QMessageBox(parent)
        msg.setWindowTitle('发现测试版')
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setText(f'{app_name} v{version_info.version} 测试版已发布')
        msg.setInformativeText(
            f'当前版本: {current_version}\n'
            f'测试版本: {version_info.version}\n\n'
            f'更新内容:\n{version_info.release_notes}\n\n'
            f'测试版可能存在不稳定因素，是否试用？关闭程序后将自动更新。'
        )
        msg.setStandardButtons(
            QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Ignore
        )
        msg.setDefaultButton(QMessageBox.StandardButton.Ignore)
        result = msg.exec()
        if result == QMessageBox.StandardButton.Ignore:
            _pending_update = None
    else:
        # 正常正式版更新
        msg = QMessageBox(parent)
        msg.setWindowTitle('发现新版本')
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setText(f'{app_name} v{version_info.version} 已发布')
        msg.setInformativeText(
            f'当前版本: {current_version}\n'
            f'新版本: {version_info.version}\n\n'
            f'更新内容:\n{version_info.release_notes}\n\n'
            f'关闭程序后将自动静默更新。'
        )
        msg.setStandardButtons(
            QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Ignore
        )
        msg.setDefaultButton(QMessageBox.StandardButton.Ok)
        result = msg.exec()
        if result == QMessageBox.StandardButton.Ignore:
            _pending_update = None


def maybe_trigger_update_on_exit(app_name: str = 'Liaoran', exe_names: list = None, source_entry: str = 'gui.py'):
    global _pending_update
    if _pending_update is None:
        return

    app_dir = get_app_dir()
    version_info = _pending_update

    temp_dir = Path(os.environ.get('TEMP', '/tmp')) / f'{app_name}_Updater'
    temp_dir.mkdir(parents=True, exist_ok=True)
    version_json_path = temp_dir / 'pending_update.json'

    with open(version_json_path, 'w', encoding='utf-8') as f:
        json.dump(version_info.to_dict(), f, ensure_ascii=False)

    executable, prefix_args = _find_update_worker(app_dir, app_name)
    if executable is None:
        return

    cmd = [executable] + prefix_args + [
        '--app-dir', str(app_dir),
        '--version-json', str(version_json_path),
        '--launch-args', '[]',
        '--wait', '2',
        '--app-name', app_name,
        '--source-entry', source_entry,
    ]
    if exe_names:
        cmd += ['--exe-names', ','.join(exe_names)]

    try:
        if sys.platform == 'win32':
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            subprocess.Popen(
                cmd, startupinfo=startupinfo,
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        else:
            subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
    except Exception as e:
        pass
