# -*- coding: utf-8 -*-
"""
双源同步管理器

支持 GitCode / Gitee 双平台同步。
上传时优先 GitCode，失败回退 Gitee。
下载时按优先级尝试。

安全策略：
  - 读取：REST API 访问公开仓库（免认证，不带 token）
  - 写入：dulwich + SSH（认证由注册表 DPAPI 加密密钥提供，不进入代码）
  - 无明文 token、无私钥、无任何凭证硬编码
"""

import logging

logger = logging.getLogger('Liaoran')

# 使用 HTTP API 替代 git 命令行（打包后无需安装 git）
try:
    from utils.git_http_api import (
        http_push_to_remote, http_pull_from_remote, http_pull_all_files
    )
    _HTTP_API_AVAILABLE = True
except Exception as e:
    logger.warning(f"[同步] HTTP API 模块加载失败: {e}")
    _HTTP_API_AVAILABLE = False


def _load_sources(repo_type='main'):
    """加载同步源配置

    Args:
        repo_type: 'main' 使用主仓库URL, 'log' 使用日志仓库URL

    Returns:
        源列表，每个元素包含 name/ssh_url（写入用）和 url（读取用）
    """
    try:
        import remote_config as _rc
        sources = getattr(_rc, 'SYNC_SOURCES', [])
        if repo_type == 'log':
            return [
                {
                    'name': s.get('name', ''),
                    'ssh_url': s.get('log_ssh_url', '') or s.get('log_url', ''),
                    'url': s.get('log_url', ''),
                }
                for s in sources
                if s.get('log_ssh_url') or s.get('log_url')
            ]
        return [
            {
                'name': s.get('name', ''),
                'ssh_url': s.get('ssh_url', '') or s.get('url', ''),
                'url': s.get('url', ''),
            }
            for s in sources
        ]
    except Exception:
        return []


def sync_push_to_remote(branch, files_dict, commit_message, sources=None, primary_only=False, repo_type='main'):
    """
    推送数据到远程仓库（支持双源）

    使用 dulwich + SSH 进行写入，认证由 ~/.ssh/ 密钥文件提供。

    Args:
        branch: 目标分支名（如 'activation', 'users', 'feedback'）
        files_dict: {文件路径: 内容字符串}
        commit_message: 提交信息
        sources: 同步源列表（None 则使用默认配置）
        primary_only: 是否只推送到主源（GitCode）
        repo_type: 'main' 使用主仓库, 'log' 使用日志仓库

    Returns:
        (success, pushed_sources, errors)
    """
    if _HTTP_API_AVAILABLE and sources is None:
        try:
            success, pushed, errors = http_push_to_remote(
                branch, files_dict, commit_message,
                primary_only=primary_only, repo_type=repo_type
            )
            if success:
                return success, pushed, errors
            logger.warning(f'[同步] HTTP API 推送失败: {errors}')
        except Exception as e:
            logger.warning(f'[同步] HTTP API 异常: {e}')

    # 如果 HTTP API 不可用，直接返回失败（不再回退到 git 命令行）
    if not _HTTP_API_AVAILABLE:
        logger.error('[同步] dulwich HTTP API 不可用，无法推送')
        return False, [], {'error': 'dulwich HTTP API 不可用'}

    return False, [], {'error': '推送失败'}


def sync_pull_from_remote(branch, file_path, sources=None, repo_type='main'):
    """
    从远程仓库拉取单个文件（按源优先级尝试）

    使用 REST API 读取公开仓库（免认证）。

    Args:
        branch: 分支名
        file_path: 文件路径
        sources: 同步源列表
        repo_type: 'main' 使用主仓库, 'log' 使用日志仓库

    Returns:
        (success, content, source_name)
    """
    if _HTTP_API_AVAILABLE and sources is None:
        try:
            success, content, source_name = http_pull_from_remote(
                branch, file_path, repo_type=repo_type
            )
            if success:
                return success, content, source_name
        except Exception as e:
            logger.warning(f'[同步] HTTP API 拉取异常: {e}')

    if not _HTTP_API_AVAILABLE:
        logger.error('[同步] dulwich HTTP API 不可用，无法拉取')
        return False, None, ''

    return False, None, ''


def sync_pull_all_files(branch, subdir='', sources=None, repo_type='main'):
    """
    从远程仓库拉取分支下某个目录的所有文件

    使用 REST API 读取公开仓库（免认证）。

    Args:
        branch: 分支名
        subdir: 子目录
        sources: 同步源列表
        repo_type: 'main' 或 'log'

    Returns:
        (success, files_dict, source_name)
    """
    if _HTTP_API_AVAILABLE and sources is None:
        try:
            success, files_dict, source_name = http_pull_all_files(
                branch, subdir, repo_type=repo_type
            )
            if success:
                return success, files_dict, source_name
        except Exception as e:
            logger.warning(f'[同步] HTTP API 拉取目录异常: {e}')

    if not _HTTP_API_AVAILABLE:
        logger.error('[同步] dulwich HTTP API 不可用，无法拉取目录')
        return False, {}, ''

    return False, {}, ''


def sync_pull_log_repo(branches=None, file_filter=None):
    """
    从日志仓库拉取日志文件

    使用 REST API 读取公开仓库（免认证）。
    日志仓库结构：每个设备一个分支（如 device_048f3dac）

    Args:
        branches: 要拉取的分支列表，None 则拉取所有分支
        file_filter: 文件扩展名过滤

    Returns:
        (success, files_dict, source_name, empty_branches)
    """
    if file_filter is None:
        file_filter = ['.json', '.log', '.txt']

    if not _HTTP_API_AVAILABLE:
        logger.error('[同步] dulwich HTTP API 不可用，无法拉取日志')
        return False, {}, '', []

    # 获取日志仓库的源配置
    log_sources = _load_sources('log')
    if not log_sources:
        logger.warning('[同步] 未配置日志仓库')
        return False, {}, '', []

    from utils.git_http_api import _get_sources, http_list_dir, http_read_file
    sources = _get_sources('log')

    all_files = {}
    empty_branches = []

    for src in sources:
        name = src.get('platform', src.get('name', ''))
        branch = 'master'

        # 先尝试列出 master 分支的根目录
        files_list, source_name = http_list_dir('', branch, [src], 'log')
        if not files_list:
            # 尝试列出所有分支（通过 REST API 获取分支列表）
            try:
                import requests
                api_base = f"https://{src.get('host', '')}/api/v5"
                url = f"{api_base}/repos/{src.get('owner', '')}/{src.get('repo', '')}/branches"
                resp = requests.get(url, timeout=20)
                if resp.status_code != 200:
                    continue
                remote_branches = [b.get('name', '') for b in resp.json()]
            except Exception as e:
                logger.warning(f'[同步] 获取 {name} 日志仓库分支列表失败: {e}')
                continue

            if not remote_branches:
                logger.info(f'[同步] {name} 日志仓库为空（无分支）')
                continue

            target_branches = branches if branches else remote_branches
            found_any = False

            for b in target_branches:
                if b not in remote_branches:
                    continue

                b_files, _ = http_list_dir('', b, [src], 'log')
                if not b_files:
                    empty_branches.append(f'{name}/{b}')
                    continue

                for item in b_files:
                    fname = item.get('name', '')
                    if not any(fname.endswith(ext) for ext in file_filter):
                        continue
                    fpath = item.get('path', fname)
                    content, _, _ = http_read_file(fpath, b, [src], 'log')
                    if content is not None:
                        key = f'{b}/{fname}'
                        all_files[key] = content
                        found_any = True

                if found_any:
                    return True, all_files, name, empty_branches

        else:
            # master 分支有内容，直接读取
            for item in files_list:
                fname = item.get('name', '')
                if not any(fname.endswith(ext) for ext in file_filter):
                    continue
                fpath = item.get('path', fname)
                content, _, _ = http_read_file(fpath, branch, [src], 'log')
                if content is not None:
                    key = f'{branch}/{fname}'
                    all_files[fname] = content

            if all_files:
                return True, all_files, name, empty_branches

    if empty_branches and not all_files:
        return True, {}, '', empty_branches

    return False, {}, '', []
