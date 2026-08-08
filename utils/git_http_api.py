# -*- coding: utf-8 -*-
"""
Git HTTP API 模块

混合访问策略：
  - 读取操作（http_read_file / http_list_dir / http_read_all_files）：
    使用 GitCode / Gitee REST API 直接读取公开仓库，不携带 access_token。
    保留双源回退（GitCode 优先，Gitee 备用）。
  - 写入操作（http_update_file / http_update_files）：
    使用 dulwich + SSH 替代 REST API。流程为
    clone(SSH URL, depth=1, branch) -> 修改文件 -> add -> commit -> push。

SSH 远程地址采用 SCP 风格，例如：
    git@gitcode.com:owner/repo.git
    git@gitee.com:owner/repo.git

所有公开函数签名与返回值格式保持不变，仅内部实现变更。

依赖：
  - requests          （读取操作）
  - dulwich           （写入操作）
  - 系统自带 ssh 客户端  （dulwich 通过 SubprocessSSHVendor 调用）
"""

import os
import sys
import re
import base64
import shutil
import tempfile
import logging
from urllib.parse import quote

logger = logging.getLogger('Liaoran')

# 请求超时（秒）
_READ_TIMEOUT = 15
_WRITE_TIMEOUT = 20
_LIST_TIMEOUT = 20

# dulwich 默认提交者（公开仓库不存储敏感信息）
_DEFAULT_AUTHOR = b"Liaoran Sync Bot <liaoran-bot@users.noreply.gitcode.com>"

# SSH 命令模板：自动接受新主机密钥 + 批处理模式（无交互）
# 优先使用注册表中的密钥（DPAPI 加密），回退到 ~/.ssh/ 默认行为
try:
    from utils.ssh_registry import get_ssh_command, setup_ssh_env as _reg_setup_ssh
    _SSH_COMMAND = get_ssh_command()
except ImportError:
    _SSH_COMMAND = "ssh -o StrictHostKeyChecking=accept-new -o BatchMode=yes"
    _reg_setup_ssh = None


# ============================================================
# SSL 证书修复（PyInstaller 打包后可能找不到证书）
# ============================================================
def _fix_ssl_certs():
    """修复 PyInstaller 打包后 SSL 证书问题"""
    try:
        import certifi
        os.environ.setdefault('SSL_CERT_FILE', certifi.where())
        os.environ.setdefault('REQUESTS_CA_BUNDLE', certifi.where())
    except ImportError:
        pass

    # PyInstaller _MEIPASS 目录下可能包含 cacert.pem
    meipass = getattr(sys, '_MEIPASS', None)
    if meipass:
        for cert_name in ('cacert.pem', 'certifi.pem'):
            cert_path = os.path.join(meipass, cert_name)
            if os.path.exists(cert_path):
                os.environ.setdefault('SSL_CERT_FILE', cert_path)
                os.environ.setdefault('REQUESTS_CA_BUNDLE', cert_path)
                break


# ============================================================
# SSH 环境设置（dulwich 写入操作需要）
# ============================================================
def _setup_ssh():
    """配置 SSH 环境，确保 dulwich 通过 SSH 访问远程仓库时：
       - 自动接受未知主机密钥（StrictHostKeyChecking=accept-new）
       - 不进入交互式密码/主机确认（BatchMode=yes），缺失密钥时直接报错而非挂起。
       - 优先使用注册表中的 DPAPI 加密密钥，回退到 ~/.ssh/ 默认行为。

    说明：dulwich 的 porcelain 层不会自动读取 GIT_SSH_COMMAND 环境变量，
    因此本模块在调用 porcelain.clone / porcelain.push 时会显式传入 ssh_command
    参数；同时这里也设置环境变量，便于系统 git 或其它工具复用同一配置。
    """
    # 优先使用注册表密钥管理
    if _reg_setup_ssh:
        _reg_setup_ssh()
        # 更新全局 SSH 命令（可能包含 -i 参数指向注册表解密的临时密钥文件）
        global _SSH_COMMAND
        _SSH_COMMAND = get_ssh_command()
    else:
        os.environ.setdefault('GIT_SSH_COMMAND', _SSH_COMMAND)
        os.environ.setdefault('GIT_SSH', _SSH_COMMAND)
        # Windows 下确保使用系统 OpenSSH 客户端（Windows 10+ 自带）
        if sys.platform == 'win32':
            system32 = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32')
            openssh = os.path.join(system32, 'OpenSSH')
            ssh_exe = os.path.join(openssh, 'ssh.exe')
            if os.path.exists(ssh_exe):
                if openssh not in os.environ.get('PATH', ''):
                    os.environ['PATH'] = openssh + os.pathsep + os.environ.get('PATH', '')
            else:
                if not shutil.which('ssh'):
                    logger.warning(
                        "[SSH] 未找到 ssh.exe：写入操作（推送日志/激活码）将不可用。"
                        "请通过「设置 > 应用 > 可选功能」安装 OpenSSH 客户端。"
                    )


_fix_ssl_certs()
_setup_ssh()


# ============================================================
# URL 解析：从 SSH 远程地址中提取 owner/repo/host/ssh_url
# ============================================================

def _parse_git_url(url):
    """
    解析 Git 远程地址，提取 owner/repo/host/ssh_url（不再处理 token）。

    支持三种格式（若地址中包含 user:token@ 凭证段会被忽略，不提取 token）：
      SCP 风格:    git@gitcode.com:awic6688/Liaoran.git
      ssh:// 风格: ssh://git@gitcode.com/awic6688/Liaoran.git
      HTTPS 风格:  https://gitcode.com/awic6688/Liaoran.git

    对于 HTTPS 地址，会自动转换为对应的 SCP 风格 SSH 地址（供 dulwich 写入使用）。

    示例:
      git@gitcode.com:awic6688/Liaoran.git
      → {'platform': 'gitcode', 'host': 'gitcode.com', 'owner': 'awic6688',
         'repo': 'Liaoran', 'ssh_url': 'git@gitcode.com:awic6688/Liaoran.git'}

      https://gitcode.com/awic6688/Liaoran.git
      → {'platform': 'gitcode', 'host': 'gitcode.com', 'owner': 'awic6688',
         'repo': 'Liaoran', 'ssh_url': 'git@gitcode.com:awic6688/Liaoran.git'}
    """
    if not url:
        return None

    u = url.strip()
    host = owner = repo = None

    # ssh://[user@]host[:port]/owner/repo(.git)
    m = re.match(
        r'^ssh://(?:[^@/\s]+@)?([^/:]+)(?::\d+)?/([^/]+)/([^/]+?)(?:\.git)?/?$',
        u,
    )
    if m:
        host = m.group(1)
        owner = m.group(2)
        repo = m.group(3)
    else:
        # SCP 风格: [user@]host:owner/repo(.git)
        m = re.match(
            r'^(?:[^@/\s]+@)?([^/:]+):([^/]+)/([^/]+?)(?:\.git)?/?$',
            u,
        )
        if m:
            host = m.group(1)
            owner = m.group(2)
            repo = m.group(3)
        else:
            # HTTPS: https://[user:token@]host[:port]/owner/repo(.git)
            # 凭证段（user:token@）会被匹配但忽略，不提取 token
            m = re.match(
                r'^https?://(?:[^@/\s]+@)?([^/:]+)(?::\d+)?/([^/]+)/([^/]+?)(?:\.git)?/?$',
                u,
            )
            if m:
                host = m.group(1)
                owner = m.group(2)
                repo = m.group(3)

    if not host or not owner or not repo:
        return None

    platform = _platform_from_host(host)
    # 统一规范化为 SCP 风格 SSH 地址（dulwich 写入使用）
    ssh_url = f"git@{host}:{owner}/{repo}.git"

    return {
        'platform': platform,
        'host': host,
        'owner': owner,
        'repo': repo,
        'ssh_url': ssh_url,
    }


def _platform_from_host(host):
    """根据主机名推断平台标识"""
    host = (host or '').lower()
    if 'gitcode' in host:
        return 'gitcode'
    if 'gitee' in host:
        return 'gitee'
    return host.split('.')[0] if host else 'unknown'


def _get_api_base(parsed):
    """获取 REST API 基础 URL（公开仓库读取用，无需 token）"""
    return f"https://{parsed['host']}/api/v5"


def _make_source(name, host, owner, repo, ssh_url):
    """构造统一的 source 字典。

    若 host/owner/repo 缺失或传入的不是 SSH 地址，则通过 _parse_git_url
    解析（HTTPS 会被自动转换为 SCP 风格 SSH 地址）。
    """
    if not ssh_url:
        return None
    parsed = _parse_git_url(ssh_url)
    if parsed:
        host = host or parsed['host']
        owner = owner or parsed['owner']
        repo = repo or parsed['repo']
        # 优先使用规范化后的 SSH 地址（HTTPS 输入会被转换）
        ssh_url = parsed['ssh_url']
    if not (host and owner and repo):
        return None
    return {
        'platform': _platform_from_host(host),
        'name': name or _platform_from_host(host),
        'host': host,
        'owner': owner,
        'repo': repo,
        'ssh_url': ssh_url,
    }


def _get_sources(repo_type='main'):
    """
    从 remote_config 加载同步源配置，返回解析后的列表。

    新的 remote_config 格式（不再包含 token）：
        REMOTE_SSH_URL / REMOTE_OWNER / REMOTE_REPO / REMOTE_HOST
        LOG_SSH_URL
        GITEE_SSH_URL / GITEE_LOG_SSH_URL
        SYNC_SOURCES = [
            {'name': 'GitCode', 'host': ..., 'owner': ..., 'repo': ...,
             'ssh_url': ..., 'log_ssh_url': ...},
            ...
        ]

    Args:
        repo_type: 'main' 使用主仓库, 'log' 使用日志仓库

    Returns:
        List[dict] - 每个元素包含 platform/name/host/owner/repo/ssh_url
    """
    sources = []
    try:
        import remote_config as _rc

        # 优先使用 SYNC_SOURCES
        sync_sources = getattr(_rc, 'SYNC_SOURCES', [])
        if sync_sources:
            for s in sync_sources:
                if not isinstance(s, dict):
                    continue
                name = s.get('name', '')
                host = s.get('host', '')
                owner = s.get('owner', '')
                repo = s.get('repo', '')
                if repo_type == 'log':
                    ssh_url = s.get('log_ssh_url', '') or s.get('log_url', '')
                else:
                    ssh_url = s.get('ssh_url', '') or s.get('url', '')
                src = _make_source(name, host, owner, repo, ssh_url)
                if src:
                    sources.append(src)

        # 回退：直接读取单独的 SSH URL 变量（其次回退到公开 HTTPS URL）
        if not sources:
            if repo_type == 'log':
                items = [
                    ('GitCode',
                     getattr(_rc, 'LOG_SSH_URL', '') or getattr(_rc, 'LOG_REPO_URL', ''),
                     getattr(_rc, 'REMOTE_HOST', 'gitcode.com'),
                     getattr(_rc, 'REMOTE_OWNER', ''),
                     getattr(_rc, 'REMOTE_REPO', '')),
                    ('Gitee',
                     getattr(_rc, 'GITEE_LOG_SSH_URL', '') or getattr(_rc, 'GITEE_LOG_REPO_URL', ''),
                     getattr(_rc, 'GITEE_HOST', 'gitee.com'),
                     getattr(_rc, 'GITEE_OWNER', ''),
                     getattr(_rc, 'GITEE_REPO', '')),
                ]
            else:
                items = [
                    ('GitCode',
                     getattr(_rc, 'REMOTE_SSH_URL', '') or getattr(_rc, 'REMOTE_URL', ''),
                     getattr(_rc, 'REMOTE_HOST', 'gitcode.com'),
                     getattr(_rc, 'REMOTE_OWNER', ''),
                     getattr(_rc, 'REMOTE_REPO', '')),
                    ('Gitee',
                     getattr(_rc, 'GITEE_SSH_URL', '') or getattr(_rc, 'GITEE_URL', ''),
                     getattr(_rc, 'GITEE_HOST', 'gitee.com'),
                     getattr(_rc, 'GITEE_OWNER', ''),
                     getattr(_rc, 'GITEE_REPO', '')),
                ]
            for name, ssh_url, host, owner, repo in items:
                src = _make_source(name, host, owner, repo, ssh_url)
                if src:
                    sources.append(src)

    except Exception as e:
        logger.warning(f"[HTTP API] 加载远程配置失败: {e}")

    return sources


def _get_author():
    """获取 dulwich 提交者标识（可由 remote_config 覆盖）"""
    try:
        import remote_config as _rc
        name = getattr(_rc, 'COMMIT_AUTHOR_NAME', None)
        email = getattr(_rc, 'COMMIT_AUTHOR_EMAIL', None)
        if name and email:
            return f"{name} <{email}>".encode('utf-8')
    except Exception:
        pass
    return _DEFAULT_AUTHOR


# ============================================================
# 读取操作：REST API（公开仓库，不带 access_token）
# ============================================================

def http_read_file(file_path, branch, sources=None, repo_type='main'):
    """
    通过 REST API 读取远程仓库中的单个文件（公开仓库免认证）。

    Args:
        file_path: 文件路径（相对于仓库根，如 'dev_toolkit/codes/AAAAA.json'）
        branch: 分支名
        sources: 解析后的源列表（None 则自动加载）
        repo_type: 'main' 或 'log'

    Returns:
        (content_str, sha, source_name) 或 (None, None, '')
    """
    if sources is None:
        sources = _get_sources(repo_type)

    import requests

    encoded_path = quote(file_path, safe='/')

    for src in sources:
        api_base = _get_api_base(src)
        url = f"{api_base}/repos/{src['owner']}/{src['repo']}/contents/{encoded_path}"
        # 公开仓库读取：不携带 access_token
        params = {'ref': branch}

        try:
            resp = requests.get(url, params=params, timeout=_READ_TIMEOUT)
            if resp.status_code == 404:
                logger.debug(f"[HTTP API] {src['platform']}: 文件不存在 {file_path}")
                continue
            if resp.status_code != 200:
                logger.warning(f"[HTTP API] {src['platform']}: 读取失败 HTTP {resp.status_code}")
                continue

            data = resp.json()
            content_b64 = data.get('content', '')
            sha = data.get('sha', '')

            if content_b64:
                # 去除换行符（API 返回的 base64 可能包含换行）
                content_b64 = content_b64.replace('\n', '').replace('\r', '')
                content_bytes = base64.b64decode(content_b64)
                content_str = content_bytes.decode('utf-8')
            else:
                content_str = ''

            logger.info(f"[HTTP API] {src['platform']}: 读取 {file_path} 成功")
            return content_str, sha, src['platform']

        except requests.exceptions.Timeout:
            logger.warning(f"[HTTP API] {src['platform']}: 读取超时")
        except requests.exceptions.ConnectionError:
            logger.warning(f"[HTTP API] {src['platform']}: 连接失败")
        except Exception as e:
            logger.warning(f"[HTTP API] {src['platform']}: 读取异常: {type(e).__name__}")

    return None, None, ''


def http_list_dir(dir_path, branch, sources=None, repo_type='main'):
    """
    通过 REST API 列出远程仓库中某个目录下的所有文件（公开仓库免认证）。

    Args:
        dir_path: 目录路径（如 'dev_toolkit/codes'），空字符串表示根目录
        branch: 分支名
        sources: 解析后的源列表
        repo_type: 'main' 或 'log'

    Returns:
        (files_list, source_name)
        files_list: [{'name': 'AAAAA.json', 'path': 'dev_toolkit/codes/AAAAA.json', 'type': 'file'}]
        失败返回 ([], '')
    """
    if sources is None:
        sources = _get_sources(repo_type)

    import requests

    encoded_path = quote(dir_path, safe='/') if dir_path else ''

    for src in sources:
        api_base = _get_api_base(src)
        if encoded_path:
            url = f"{api_base}/repos/{src['owner']}/{src['repo']}/contents/{encoded_path}"
        else:
            url = f"{api_base}/repos/{src['owner']}/{src['repo']}/contents"

        # 公开仓库读取：不携带 access_token
        params = {'ref': branch}

        try:
            resp = requests.get(url, params=params, timeout=_LIST_TIMEOUT)
            if resp.status_code == 404:
                logger.debug(f"[HTTP API] {src['platform']}: 目录不存在 {dir_path}")
                continue
            if resp.status_code != 200:
                logger.warning(f"[HTTP API] {src['platform']}: 列目录失败 HTTP {resp.status_code}")
                continue

            data = resp.json()
            if not isinstance(data, list):
                # 可能是单个文件而非目录
                if isinstance(data, dict) and data.get('type') == 'file':
                    return [data], src['platform']
                continue

            files = [item for item in data if item.get('type') == 'file']
            logger.info(f"[HTTP API] {src['platform']}: 列目录 {dir_path} 获取 {len(files)} 个文件")
            return files, src['platform']

        except requests.exceptions.Timeout:
            logger.warning(f"[HTTP API] {src['platform']}: 列目录超时")
        except requests.exceptions.ConnectionError:
            logger.warning(f"[HTTP API] {src['platform']}: 连接失败")
        except Exception as e:
            logger.warning(f"[HTTP API] {src['platform']}: 列目录异常: {type(e).__name__}")

    return [], ''


def http_read_all_files(dir_path, branch, sources=None, repo_type='main'):
    """
    通过 REST API 读取目录下所有文件的内容（公开仓库免认证）。

    Args:
        dir_path: 目录路径
        branch: 分支名
        sources: 解析后的源列表
        repo_type: 'main' 或 'log'

    Returns:
        (files_dict, source_name)
        files_dict: {'AAAAA.json': '{"code":"AAAAA"}', ...}
        失败返回 ({}, '')
    """
    files_list, source_name = http_list_dir(dir_path, branch, sources, repo_type)
    if not files_list:
        return {}, ''

    # 找到成功的源，只从该源读取文件
    all_sources = sources if sources is not None else _get_sources(repo_type)
    sources_for_read = [s for s in all_sources if s['platform'] == source_name]
    if not sources_for_read:
        sources_for_read = all_sources

    files_dict = {}
    for item in files_list:
        fname = item.get('name', '')
        fpath = item.get('path', '')
        if not fpath:
            fpath = os.path.join(dir_path, fname) if dir_path else fname

        content, sha, _ = http_read_file(fpath, branch, sources_for_read, repo_type)
        if content is not None:
            files_dict[fname] = content

    return files_dict, source_name


# ============================================================
# 写入操作：dulwich + SSH
# ============================================================

def _ssh_err(e):
    """将 dulwich / SSH 异常转换为清晰的中文错误信息"""
    msg = str(e)
    low = msg.lower()

    if 'permission denied' in low:
        if 'publickey' in low:
            return 'SSH 公钥未配置或未授权（permission denied (publickey)）'
        return 'SSH 认证失败（permission denied）'
    if 'host key verification' in low or 'man-in-the-middle' in low:
        return 'SSH 主机密钥验证失败'
    if 'could not resolve hostname' in low:
        return 'SSH 无法解析主机名'
    if 'timed out' in low or 'timeout' in low:
        return 'SSH 连接超时'
    if 'connection refused' in low:
        return 'SSH 连接被拒绝'
    if 'no such file' in low and 'ssh' in low:
        return '未找到 ssh 客户端'
    if 'filenotfounderror' in type(e).__name__.lower() or 'no such file' in low:
        return '文件或路径不存在'

    # 截断过长的错误信息
    if len(msg) > 200:
        msg = msg[:200] + '...'
    return f'{type(e).__name__}: {msg}'


def _dulwich_push_files(src, branch, files_dict, commit_message):
    """
    通过 dulwich + SSH 完成克隆 -> 修改 -> 提交 -> 推送。

    Args:
        src: 单个 source 字典（含 ssh_url）
        branch: 目标分支
        files_dict: {文件路径: 内容字符串}
        commit_message: 提交信息

    Returns:
        (success: bool, error_msg: str)
    """
    ssh_url = src.get('ssh_url', '')
    if not ssh_url:
        return False, '未配置 SSH 远程地址（ssh_url）'

    _setup_ssh()

    try:
        from dulwich import porcelain
    except ImportError:
        return False, 'dulwich 未安装，无法执行 SSH 写入'

    author = _get_author()
    msg_bytes = commit_message.encode('utf-8') if isinstance(commit_message, str) else commit_message

    tmpdir = tempfile.mkdtemp(prefix='liaoran_dulwich_')
    try:
        # 1) 浅克隆目标分支
        try:
            porcelain.clone(
                ssh_url,
                tmpdir,
                depth=1,
                branch=branch,
                checkout=True,
                ssh_command=_SSH_COMMAND,
            )
        except Exception as e:
            logger.warning(f"[HTTP API] {src['platform']}: dulwich clone 失败: {e}")
            return False, f'clone 失败: {_ssh_err(e)}'

        # 2) 写入/覆盖文件到工作区
        try:
            for fpath, content in files_dict.items():
                # 转换为本地路径（兼容正反斜杠）
                local_rel = fpath.replace('/', os.sep).replace('\\', os.sep)
                full_path = os.path.normpath(os.path.join(tmpdir, local_rel))
                parent = os.path.dirname(full_path)
                if parent:
                    os.makedirs(parent, exist_ok=True)
                data = content.encode('utf-8') if isinstance(content, str) else content
                with open(full_path, 'wb') as f:
                    f.write(data)
        except Exception as e:
            logger.warning(f"[HTTP API] {src['platform']}: 写入文件失败: {e}")
            return False, f'写入文件失败: {_ssh_err(e)}'

        # 3) 暂存修改的文件（使用仓库内相对路径，正斜杠）
        rel_paths = list(files_dict.keys())
        try:
            porcelain.add(tmpdir, paths=rel_paths)
        except Exception as e:
            logger.warning(f"[HTTP API] {src['platform']}: dulwich add 失败: {e}")
            return False, f'add 失败: {_ssh_err(e)}'

        # 4) 创建提交
        try:
            porcelain.commit(
                tmpdir,
                message=msg_bytes,
                author=author,
                committer=author,
                no_verify=True,
            )
        except Exception as e:
            logger.warning(f"[HTTP API] {src['platform']}: dulwich commit 失败: {e}")
            return False, f'commit 失败: {_ssh_err(e)}'

        # 5) 推送到远程分支
        try:
            refspec = f"refs/heads/{branch}:refs/heads/{branch}"
            porcelain.push(
                tmpdir,
                ssh_url,
                refspecs=[refspec],
                ssh_command=_SSH_COMMAND,
                force=False,
            )
        except Exception as e:
            logger.warning(f"[HTTP API] {src['platform']}: dulwich push 失败: {e}")
            return False, f'push 失败: {_ssh_err(e)}'

        logger.info(
            f"[HTTP API] {src['platform']}: dulwich 推送成功 "
            f"({len(files_dict)} 个文件 -> {branch})"
        )
        return True, ''

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def http_update_file(file_path, content_str, commit_message, branch,
                     sha=None, sources=None, repo_type='main', primary_only=False):
    """
    通过 dulwich + SSH 创建或更新远程仓库中的单个文件。

    Args:
        file_path: 文件路径
        content_str: 文件内容字符串
        commit_message: 提交信息
        branch: 分支名
        sha: （兼容旧接口，dulwich 模式下忽略）
        sources: 解析后的源列表
        repo_type: 'main' 或 'log'
        primary_only: 是否只推送到主源

    Returns:
        (success, pushed_sources, errors)
        pushed_sources: 成功推送的平台列表
        errors: {platform: error_msg}
    """
    if sources is None:
        sources = _get_sources(repo_type)

    if primary_only:
        sources = sources[:1]

    pushed = []
    errors = {}
    files_dict = {file_path: content_str}

    for src in sources:
        ok, err = _dulwich_push_files(src, branch, files_dict, commit_message)
        if ok:
            pushed.append(src['platform'])
        else:
            errors[src['platform']] = err

    return len(pushed) > 0, pushed, errors


def http_update_files(files_dict, commit_message, branch,
                      sources=None, repo_type='main', primary_only=False):
    """
    通过 dulwich + SSH 批量更新多个文件（单次克隆 + 单次提交 + 单次推送）。

    Args:
        files_dict: {文件路径: 内容字符串}
        commit_message: 提交信息
        branch: 分支名
        sources: 解析后的源列表
        repo_type: 'main' 或 'log'
        primary_only: 是否只推送到主源

    Returns:
        (success, pushed_sources, errors)
        pushed_sources: 成功推送的平台列表
        errors: {file_path: {platform: error_msg}}
    """
    if sources is None:
        sources = _get_sources(repo_type)

    if primary_only:
        sources = sources[:1]

    if not files_dict:
        return True, [], {}

    all_pushed = []
    all_errors = {}

    for src in sources:
        ok, err = _dulwich_push_files(src, branch, files_dict, commit_message)
        if ok:
            all_pushed.append(src['platform'])
        else:
            # 该源失败时，所有文件均标记为失败
            for fpath in files_dict:
                all_errors.setdefault(fpath, {})[src['platform']] = err

    return len(all_pushed) > 0, all_pushed, all_errors


# ============================================================
# 兼容接口：模拟 sync_manager 的 push/pull 接口
# ============================================================

def http_push_to_remote(branch, files_dict, commit_message, sources=None,
                        primary_only=False, repo_type='main'):
    """
    推送数据到远程仓库（兼容 sync_manager.sync_push_to_remote 接口）

    Args:
        branch: 目标分支名
        files_dict: {文件路径: 内容字符串}
        commit_message: 提交信息
        sources: 同步源列表
        primary_only: 是否只推送到主源
        repo_type: 'main' 或 'log'

    Returns:
        (success, pushed_sources, errors)
    """
    return http_update_files(
        files_dict, commit_message, branch,
        sources=sources, repo_type=repo_type, primary_only=primary_only
    )


def http_pull_from_remote(branch, file_path, sources=None, repo_type='main'):
    """
    从远程仓库拉取单个文件（兼容 sync_manager.sync_pull_from_remote 接口）

    Returns:
        (success, content, source_name)
    """
    content, sha, source_name = http_read_file(file_path, branch, sources, repo_type)
    if content is not None:
        return True, content, source_name
    return False, None, ''


def http_pull_all_files(branch, subdir='', sources=None, repo_type='main'):
    """
    从远程仓库拉取目录下所有文件（兼容 sync_manager.sync_pull_all_files 接口）

    Returns:
        (success, files_dict, source_name)
    """
    files_dict, source_name = http_read_all_files(subdir, branch, sources, repo_type)
    if files_dict:
        return True, files_dict, source_name
    return False, {}, ''


# ============================================================
# 连接测试
# ============================================================

def test_connection(sources=None, repo_type='main'):
    """
    测试与远程仓库的连接（读取侧：REST API 公开访问；写入侧：dulwich SSH）。

    Returns:
        [(platform, success, message), ...]
    """
    if sources is None:
        sources = _get_sources(repo_type)

    import requests
    results = []

    for src in sources:
        # 读取连通性：GET 仓库信息（不带 token）
        api_base = _get_api_base(src)
        url = f"{api_base}/repos/{src['owner']}/{src['repo']}"

        read_ok = False
        read_msg = ''
        try:
            resp = requests.get(url, timeout=10)
            if resp.status_code == 200:
                read_ok = True
                read_msg = '读取(REST) OK'
            elif resp.status_code == 404:
                read_msg = '仓库不存在'
            else:
                read_msg = f'读取 HTTP {resp.status_code}'
        except Exception as e:
            read_msg = f'读取异常: {type(e).__name__}'

        # 写入连通性：检查 ssh_url 是否配置（不实际推送）
        write_msg = ''
        if src.get('ssh_url'):
            write_msg = '写入(SSH) 已配置'
        else:
            write_msg = '写入(SSH) 未配置 ssh_url'

        ok = read_ok
        msg = f"{read_msg} | {write_msg}"
        results.append((src['platform'], ok, msg))

    return results
