# -*- coding: utf-8 -*-
"""
Git HTTP API 模块

混合访问策略：
  - 读取操作（http_read_file / http_list_dir / http_read_all_files）：
    使用 GitCode / Gitee REST API 直接读取公开仓库，不携带 access_token。
    保留双源回退（GitCode 优先，Gitee 备用）。
  - 写入操作（http_update_file / http_update_files）：
    使用 REST API + Token 认证。流程为
    GET 文件检查是否存在并取 SHA -> POST(新建) / PUT(更新) 文件内容。
    Token 由 utils.token_registry 提供（Windows 注册表 + DPAPI 加密存储），
    回退到环境变量 REMOTE_TOKEN / GITEE_TOKEN。

API 基础地址：
    https://{host}/api/v5

所有公开函数签名与返回值格式保持不变，仅内部实现变更。

依赖：
  - requests  （读取与写入操作均使用）
"""

import os
import sys
import re
import base64
import logging
from urllib.parse import quote

from utils.token_registry import load_token as _load_token

logger = logging.getLogger('Liaoran')

# 请求超时（秒）
_READ_TIMEOUT = 15
_WRITE_TIMEOUT = 20
_LIST_TIMEOUT = 20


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


_fix_ssl_certs()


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

    对于 HTTPS 地址，会自动转换为对应的 SCP 风格 SSH 地址（兼容历史接口）。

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
    # 统一规范化为 SCP 风格 SSH 地址（兼容历史接口）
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
        # 始终以 SSH URL 解析结果为准（log 仓库 URL 不同于主仓库）
        host = parsed['host']
        owner = parsed['owner']
        repo = parsed['repo']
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
# 写入操作：REST API + Token
# ============================================================


def _ensure_branch_exists(src, branch, headers, body_extra):
    """
    确保目标分支存在，不存在则从默认分支创建。

    GitCode / Gitee 的文件创建 API 要求目标分支已存在，
    否则返回 403 "You can only create or edit files when you are on a branch"。

    Args:
        src: source 字典（含 platform/host/owner/repo）
        branch: 目标分支名
        headers: 已组装的请求头（含 Authorization）
        body_extra: 平台特定的 body 附加字段

    Returns:
        True 表示分支已存在或创建成功，False 表示创建失败
    """
    import requests

    platform = src.get('platform', '')
    api_base = _get_api_base(src)
    owner = src.get('owner', '')
    repo = src.get('repo', '')

    # 1) 检查分支是否已存在
    check_url = f"{api_base}/repos/{owner}/{repo}/branches/{quote(branch, safe='')}"
    try:
        resp = requests.get(check_url, headers=headers, timeout=_READ_TIMEOUT)
        if resp.status_code == 200:
            return True  # 分支已存在
    except Exception:
        pass

    # 2) 获取默认分支名
    default_branch = 'master'
    try:
        repo_url = f"{api_base}/repos/{owner}/{repo}"
        repo_resp = requests.get(repo_url, headers=headers, timeout=_READ_TIMEOUT)
        if repo_resp.status_code == 200:
            default_branch = repo_resp.json().get('default_branch', 'master')
    except Exception:
        pass

    # 3) 创建分支
    create_url = f"{api_base}/repos/{owner}/{repo}/branches"
    # GitCode 和 Gitee 均使用 branch_name + refs 参数格式
    create_body = {'branch_name': branch, 'refs': default_branch}
    create_body.update(body_extra)

    try:
        resp = requests.post(create_url, json=create_body, headers=headers, timeout=_WRITE_TIMEOUT)
        if resp.status_code in (200, 201):
            logger.info(f"[HTTP API] {platform}: 创建分支 {branch} 成功（基于 {default_branch}）")
            return True
        else:
            err_detail = ''
            try:
                err_json = resp.json()
                err_detail = err_json.get('message', '') or str(err_json)[:300]
            except Exception:
                err_detail = (resp.text or '')[:300]
            logger.warning(f"[HTTP API] {platform}: 创建分支 {branch} 失败 HTTP {resp.status_code}: {err_detail} (url={create_url})")
            return False
    except Exception as e:
        logger.warning(f"[HTTP API] {platform}: 创建分支 {branch} 异常: {type(e).__name__}")
        return False


def _api_push_files(src, branch, files_dict, commit_message, shas=None):
    """
    通过 REST API + Token 创建/更新远程仓库中的文件。

    流程：
      1. 从 token_registry 加载平台 token（回退到环境变量 REMOTE_TOKEN / GITEE_TOKEN）
      2. 对每个文件：
         a. 优先使用调用方提供的 sha；否则 GET 文件以检查是否存在并获取 SHA
         b. 存在（有 SHA）：PUT 更新
         c. 不存在（404）：POST 创建

    Args:
        src: 单个 source 字典（含 platform/host/owner/repo）
        branch: 目标分支
        files_dict: {文件路径: 内容字符串}
        commit_message: 提交信息
        shas: 可选，{文件路径: sha}，提供时跳过 GET 查询直接 PUT 更新

    Returns:
        (success: bool, error_msg: str)
    """
    platform = src.get('platform', '')
    api_base = _get_api_base(src)
    owner = src.get('owner', '')
    repo = src.get('repo', '')
    shas = shas or {}

    # 1) 获取 token：优先 token_registry，回退环境变量
    token = _load_token(platform)
    if not token:
        if platform == 'gitcode':
            token = os.environ.get('REMOTE_TOKEN', '')
        elif platform == 'gitee':
            token = os.environ.get('GITEE_TOKEN', '')
    if not token:
        return False, f'未配置 {platform} 的 API Token（token_registry 或环境变量）'

    # 按平台组装请求头与请求体附加字段
    headers = {}
    body_extra = {}
    if platform == 'gitee':
        # Gitee: Authorization: Bearer <token>，body 中也带 access_token
        headers['Authorization'] = f'Bearer {token}'
        body_extra['access_token'] = token
    else:
        # GitCode: Authorization: Bearer <token>（v5 API 不支持 token 前缀格式）
        headers['Authorization'] = f'Bearer {token}'

    import requests

    # 确保目标分支存在（GitCode 不支持向不存在的分支创建文件）
    if not _ensure_branch_exists(src, branch, headers, body_extra):
        return False, f'目标分支 {branch} 不存在且创建失败'

    for fpath, content in files_dict.items():
        encoded_path = quote(fpath, safe='/')
        url = f"{api_base}/repos/{owner}/{repo}/contents/{encoded_path}"

        # 内容 base64 编码
        data_bytes = content.encode('utf-8') if isinstance(content, str) else content
        content_b64 = base64.b64encode(data_bytes).decode('ascii')

        body = {
            'content': content_b64,
            'message': commit_message,
            'branch': branch,
        }
        body.update(body_extra)

        # a) 确定 sha：优先使用调用方提供的，否则 GET 查询
        existing_sha = shas.get(fpath)
        if existing_sha is None:
            try:
                get_resp = requests.get(
                    url,
                    params={'ref': branch},
                    headers=headers,
                    timeout=_READ_TIMEOUT,
                )
                if get_resp.status_code == 200:
                    existing_sha = get_resp.json().get('sha', '')
                elif get_resp.status_code == 404:
                    existing_sha = None
                else:
                    logger.warning(
                        f"[HTTP API] {platform}: 检查文件 {fpath} 失败 HTTP {get_resp.status_code}"
                    )
            except Exception as e:
                logger.warning(
                    f"[HTTP API] {platform}: 检查文件 {fpath} 异常: {type(e).__name__}"
                )

        # b/c) POST 创建 或 PUT 更新
        try:
            if existing_sha:
                body['sha'] = existing_sha
                resp = requests.put(
                    url,
                    json=body,
                    headers=headers,
                    timeout=_WRITE_TIMEOUT,
                )
                action = '更新'
            else:
                resp = requests.post(
                    url,
                    json=body,
                    headers=headers,
                    timeout=_WRITE_TIMEOUT,
                )
                action = '创建'

            if resp.status_code in (200, 201):
                logger.info(
                    f"[HTTP API] {platform}: {action} {fpath} 成功 -> {branch}"
                )
                continue
            else:
                err_detail = ''
                try:
                    err_detail = resp.json().get('message', '')
                except Exception:
                    err_detail = (resp.text or '')[:200]
                logger.warning(
                    f"[HTTP API] {platform}: {action} {fpath} 失败 "
                    f"HTTP {resp.status_code}: {err_detail}"
                )
                return False, f'{action}文件 {fpath} 失败: HTTP {resp.status_code} {err_detail}'

        except requests.exceptions.Timeout:
            return False, f'写入超时（文件: {fpath}）'
        except requests.exceptions.ConnectionError:
            return False, f'连接失败（文件: {fpath}）'
        except Exception as e:
            return False, f'写入异常（文件: {fpath}）: {type(e).__name__}: {e}'

    logger.info(
        f"[HTTP API] {platform}: REST API 推送成功 "
        f"({len(files_dict)} 个文件 -> {branch})"
    )
    return True, ''


def http_update_file(file_path, content_str, commit_message, branch,
                     sha=None, sources=None, repo_type='main', primary_only=False):
    """
    通过 REST API + Token 创建或更新远程仓库中的单个文件。

    Args:
        file_path: 文件路径
        content_str: 文件内容字符串
        commit_message: 提交信息
        branch: 分支名
        sha: 已知文件的 SHA（可选）。提供时跳过 GET 查询直接 PUT 更新；
             为 None 时自动 GET 查询文件是否存在。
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
    shas = {file_path: sha} if sha else None

    for src in sources:
        ok, err = _api_push_files(src, branch, files_dict, commit_message, shas=shas)
        if ok:
            pushed.append(src['platform'])
        else:
            errors[src['platform']] = err

    return len(pushed) > 0, pushed, errors


def http_update_files(files_dict, commit_message, branch,
                      sources=None, repo_type='main', primary_only=False):
    """
    通过 REST API + Token 批量更新多个文件（逐文件 GET/POST/PUT）。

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
        ok, err = _api_push_files(src, branch, files_dict, commit_message)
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
    测试与远程仓库的连接（读取侧：REST API 公开访问；写入侧：Token 是否可用）。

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

        # 写入连通性：检查 Token 是否已配置（不实际推送）
        platform = src.get('platform', '')
        token = _load_token(platform)
        if not token:
            if platform == 'gitcode':
                token = os.environ.get('REMOTE_TOKEN', '')
            elif platform == 'gitee':
                token = os.environ.get('GITEE_TOKEN', '')

        if token:
            write_msg = '写入(Token) 已配置'
        else:
            write_msg = f'写入(Token) 未配置（{platform}）'

        ok = read_ok
        msg = f"{read_msg} | {write_msg}"
        results.append((src['platform'], ok, msg))

    return results
