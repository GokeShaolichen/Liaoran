# -*- coding: utf-8 -*-
"""
Git 同步模块
负责将本地 codes/ 目录与 GitCode 仓库的 activation 分支同步
使用 SSH 协议（git 命令行），认证由注册表密钥提供

安全策略：
  - 不含任何 token / 密码 / 私钥
  - 通过 SSH 密钥认证（注册表 DPAPI 加密存储）
  - Token 回退：注册表 token_registry → 环境变量 REMOTE_TOKEN
  - 不硬编码任何凭证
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
    REMOTE_SSH_URL = getattr(remote_config, 'REMOTE_SSH_URL', '')
    REMOTE_URL = getattr(remote_config, 'REMOTE_URL', '')
    LOG_SSH_URL = getattr(remote_config, 'LOG_SSH_URL', '')
except Exception:
    REMOTE_SSH_URL = ''
    REMOTE_URL = ''
    LOG_SSH_URL = ''

# 尝试导入 Token 注册表模块和 SSH 注册表模块
try:
    from utils.token_registry import load_token as _load_token
    from utils.ssh_registry import setup_ssh_env as _setup_ssh_env
    _REGISTRY_AVAILABLE = True
except Exception:
    _REGISTRY_AVAILABLE = False

# 激活码分支
BRANCH_NAME = 'activation'
# dev_toolkit 下的本地 codes 目录
_LOCAL_DIR = os.path.dirname(os.path.abspath(__file__))
LOCAL_CODES_DIR = os.path.join(_LOCAL_DIR, 'codes')


def _get_push_url():
    """
    获取推送 URL（优先 Token HTTPS，回退到 SSH）

    认证优先级：
      1. HTTPS + 注册表 Token（DPAPI 加密）
      2. HTTPS + 环境变量 REMOTE_TOKEN（回退）
      3. SSH（注册表密钥或 ~/.ssh/）
    """
    # 优先使用 Token + HTTPS（避免 SSH 路径问题）
    token = ''
    if _REGISTRY_AVAILABLE:
        token = _load_token('gitcode') or ''
    if not token:
        token = os.environ.get('REMOTE_TOKEN', '')
    if token and REMOTE_URL:
        # REMOTE_URL 格式: https://gitcode.com/owner/repo.git
        # 构建: https://oauth2:token@gitcode.com/owner/repo.git
        return REMOTE_URL.replace('https://', f'https://oauth2:{token}@')

    # 回退：SSH（注册表密钥优先）
    if REMOTE_SSH_URL:
        if _REGISTRY_AVAILABLE:
            _setup_ssh_env()
            # 修复路径：MSYS2 shell 会吃掉反斜杠，改用正斜杠
            ssh_cmd = os.environ.get('GIT_SSH_COMMAND', '')
            ssh_cmd = ssh_cmd.replace('\\', '/')
            os.environ['GIT_SSH_COMMAND'] = ssh_cmd
            os.environ['GIT_SSH'] = ssh_cmd
        return REMOTE_SSH_URL

    return REMOTE_URL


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
    使用 SSH 协议，认证由 ~/.ssh/ 密钥文件提供
    Returns: (success, message)
    """
    push_url = _get_push_url()
    if not push_url:
        return False, "未配置远程仓库 URL，请检查 remote_config.py 或运行 tools/store_token.py 录入 Token"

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
            'push', '--force', push_url,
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
    使用 SSH 协议（或公开 HTTPS 克隆）
    Returns: (success, message)
    """
    pull_url = _get_push_url() or REMOTE_URL
    if not pull_url:
        return False, "未配置远程仓库 URL，请检查 remote_config.py 或运行 tools/store_token.py 录入 Token"

    tmp_dir = tempfile.mkdtemp(prefix='liaoran_act_pull_')
    try:

        # 浅克隆 activation 分支
        ok, out, err = _git_run([
            'clone', '--depth=1', '--branch', BRANCH_NAME,
            '--single-branch', pull_url, tmp_dir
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
