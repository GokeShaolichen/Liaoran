# -*- coding: utf-8 -*-
"""
Git 同步模块
负责将本地 codes/ 目录与 GitCode 仓库的 activation 分支同步
使用 subprocess git 命令行操作，避免 dulwich 兼容性和锁定问题
"""

import os
import sys
import shutil
import subprocess
import tempfile
import urllib3
from datetime import datetime

urllib3.disable_warnings()

# 导入远程仓库配置
_parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _parent)
try:
    import remote_config
    REMOTE_URL_WITH_TOKEN = remote_config.REMOTE_URL_WITH_TOKEN
except Exception:
    REMOTE_URL_WITH_TOKEN = ""

# 激活码分支
BRANCH_NAME = 'activation'
# dev_toolkit 下的本地 codes 目录
_LOCAL_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_CODES_DIR = os.path.join(_LOCAL_DIR, 'codes')
# 日志仓库配置
try:
    import remote_config as _rc2
    LOG_REPO_URL_WITH_TOKEN = _rc2.LOG_REPO_URL_WITH_TOKEN
except Exception:
    LOG_REPO_URL_WITH_TOKEN = ""


def _git_run(args, cwd=None, timeout=30):
    """运行 git 命令并返回 (success, stdout, stderr)"""
    try:
        result = subprocess.run(
            ['git'] + args,
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            timeout=timeout,
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, '', '超时'
    except FileNotFoundError:
        return False, '', 'git 命令未找到'


def push_codes() -> tuple:
    """
    将本地 codes/ 目录推送到 GitCode 的 activation 分支
    使用临时目录 + subprocess git 命令
    Returns: (success, message)
    """
    if not REMOTE_URL_WITH_TOKEN:
        return False, "未配置远程仓库 URL，请检查 remote_config.py"

    json_files = [f for f in os.listdir(LOCAL_CODES_DIR) if f.endswith('.json')] if os.path.isdir(LOCAL_CODES_DIR) else []
    if not json_files:
        return False, "本地 codes 目录为空，没有可推送的文件"

    tmp_dir = tempfile.mkdtemp(prefix='liaoran_act_push_')
    try:

        ok, out, err = _git_run(['init'], cwd=tmp_dir)
        if not ok:
            return False, f"初始化仓库失败: {err}"

        # 创建孤儿分支
        ok, out, err = _git_run(['checkout', '--orphan', BRANCH_NAME], cwd=tmp_dir)
        if not ok:
            return False, f"创建分支失败: {err}"

        # 复制 codes 文件
        tmp_codes_dir = os.path.join(tmp_dir, 'dev_toolkit', 'codes')
        os.makedirs(tmp_codes_dir, exist_ok=True)
        for filename in json_files:
            shutil.copy2(os.path.join(LOCAL_CODES_DIR, filename),
                         os.path.join(tmp_codes_dir, filename))

        # 配置用户信息并提交
        ok, out, err = _git_run([
            '-c', 'user.name=Liaoran Bot',
            '-c', 'user.email=bot@liaoran.com',
            'add', '.'
        ], cwd=tmp_dir)
        if not ok:
            return False, f"add 失败: {err}"

        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        ok, out, err = _git_run([
            '-c', 'user.name=Liaoran Bot',
            '-c', 'user.email=bot@liaoran.com',
            'commit', '-m', f'[DevToolkit] 更新激活码 ({timestamp})'
        ], cwd=tmp_dir)
        if not ok:
            return False, f"commit 失败: {err}"

        # 强制推送到远程
        ok, out, err = _git_run([
            'push', '--force', REMOTE_URL_WITH_TOKEN,
            f'{BRANCH_NAME}:{BRANCH_NAME}'
        ], cwd=tmp_dir, timeout=60)
        if not ok:
            return False, f"推送失败: {err.strip() or out.strip()}"

        return True, f"推送成功！已推送 {len(json_files)} 个激活码文件到 activation 分支"

    except Exception as e:
        return False, f"推送失败: {str(e)}"
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def pull_codes() -> tuple:
    """
    从 GitCode 的 activation 分支拉取 codes/ 目录的内容
    使用 subprocess git clone --depth=1
    Returns: (success, message)
    """
    if not REMOTE_URL_WITH_TOKEN:
        return False, "未配置远程仓库 URL，请检查 remote_config.py"

    tmp_dir = tempfile.mkdtemp(prefix='liaoran_act_pull_')
    try:

        # 浅克隆 activation 分支
        ok, out, err = _git_run([
            'clone', '--depth=1', '--branch', BRANCH_NAME,
            '--single-branch', REMOTE_URL_WITH_TOKEN, tmp_dir
        ], timeout=30)
        if not ok:
            return False, f"克隆失败: {err}"

        # 确保本地 codes 目录存在
        os.makedirs(LOCAL_CODES_DIR, exist_ok=True)

        # 读取 codes 文件到本地
        src_codes_dir = os.path.join(tmp_dir, 'dev_toolkit', 'codes')
        if not os.path.isdir(src_codes_dir):
            return True, "拉取成功，但 activation 分支上没有找到 codes 文件"

        pulled_count = 0
        for filename in os.listdir(src_codes_dir):
            if filename.endswith('.json'):
                shutil.copy2(os.path.join(src_codes_dir, filename),
                             os.path.join(LOCAL_CODES_DIR, filename))
                pulled_count += 1

        if pulled_count == 0:
            return True, "拉取成功，但 activation 分支上没有找到 codes 文件"

        return True, f"拉取成功！从 activation 分支获取了 {pulled_count} 个激活码文件"

    except Exception as e:
        return False, f"拉取失败: {str(e)}"
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)