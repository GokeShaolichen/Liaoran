# -*- coding: utf-8 -*-
"""
三源同步管理器

支持 GitCode / Gitee / GitHub 三平台同步。
上传时优先 GitCode，失败回退 Gitee -> GitHub。
下载时按优先级尝试。
"""

import os
import json
import tempfile
import shutil
import subprocess
import logging
from datetime import datetime

logger = logging.getLogger('Liaoran')


def _load_sources(repo_type='main'):
    """加载同步源配置

    Args:
        repo_type: 'main' 使用主仓库URL, 'log' 使用日志仓库URL
    """
    try:
        import remote_config as _rc
        sources = getattr(_rc, 'SYNC_SOURCES', [])
        if repo_type == 'log':
            return [
                {
                    'name': s['name'],
                    'url': s.get('log_url', ''),
                    'url_with_token': s.get('log_url_with_token', ''),
                }
                for s in sources
                if s.get('log_url_with_token') or s.get('log_url')
            ]
        return sources
    except Exception:
        if repo_type == 'log':
            try:
                import remote_config as _rc
                url = getattr(_rc, 'LOG_REPO_URL_WITH_TOKEN', '')
                if url:
                    return [{'name': 'GitCode Logs', 'url_with_token': url}]
            except Exception:
                pass
        return [{
            'name': 'GitCode',
            'url_with_token': 'https://awic6688:MEU2VuCKpeBbCgvj3DyRMJGz@gitcode.com/awic6688/Liaoran.git',
        }]


def _git_cmd(cwd, *args, timeout=30):
    """执行 git 命令，返回 (returncode, stdout, stderr)"""
    try:
        result = subprocess.run(
            ['git'] + list(args),
            cwd=cwd, capture_output=True, text=True, timeout=timeout
        )
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, '', 'timeout'
    except Exception as e:
        return -1, '', str(e)


def sync_push_to_remote(branch, files_dict, commit_message, sources=None, primary_only=False, repo_type='main'):
    """
    推送数据到远程仓库（支持三源）
    
    Args:
        branch: 目标分支名（如 'activation', 'users', 'feedback'）
        files_dict: {文件路径: 内容字符串}，如 {'codes/AAAAA.json': '{"code":"AAAAA"}'}
        commit_message: 提交信息
        sources: 同步源列表（None 则使用默认配置）
        primary_only: 是否只推送到主源（GitCode）
        repo_type: 'main' 使用主仓库, 'log' 使用日志仓库
    
    Returns:
        (success, pushed_sources, errors)
        success: 是否至少一个源成功
        pushed_sources: 成功推送的源名称列表
        errors: {源名称: 错误信息}
    """
    if sources is None:
        sources = _load_sources(repo_type)
    
    if primary_only:
        sources = sources[:1]
    
    pushed = []
    errors = {}
    
    for source in sources:
        name = source['name']
        push_url = source.get('url_with_token', '') or source.get('url', '')
        if not push_url:
            errors[name] = '未配置推送URL'
            continue
        
        temp_dir = tempfile.mkdtemp(prefix=f'liaoran_sync_{name}_')
        try:
            # 克隆指定分支
            rc, out, err = _git_cmd(temp_dir, 'clone', '--depth', '1',
                                     '--branch', branch, '--single-branch',
                                     push_url, temp_dir)
            if rc != 0:
                # 分支可能不存在，初始化空仓库
                _git_cmd(temp_dir, 'init')
                _git_cmd(temp_dir, 'remote', 'add', 'origin', push_url)
                _git_cmd(temp_dir, 'checkout', '-b', branch)
            
            # 写入文件
            for file_path, content in files_dict.items():
                full_path = os.path.join(temp_dir, file_path)
                os.makedirs(os.path.dirname(full_path), exist_ok=True)
                with open(full_path, 'w', encoding='utf-8') as f:
                    f.write(content)
            
            # 配置 git 用户
            _git_cmd(temp_dir, 'config', 'user.name', 'Liaoran Bot')
            _git_cmd(temp_dir, 'config', 'user.email', 'bot@liaoran.local')
            
            # 提交
            _git_cmd(temp_dir, 'add', '.')
            rc, out, err = _git_cmd(temp_dir, 'commit', '-m', commit_message)
            
            if rc != 0 and 'nothing to commit' not in err and 'nothing to commit' not in out:
                # 无变更，视为成功
                pushed.append(name)
                continue
            
            # 推送
            rc, out, err = _git_cmd(temp_dir, 'push', 'origin',
                                     f'HEAD:{branch}', timeout=60)
            if rc != 0:
                errors[name] = err or out or '推送失败'
                logger.warning(f'[同步] {name} 推送失败: {err}')
            else:
                pushed.append(name)
                logger.info(f'[同步] {name} 推送成功')
        
        except Exception as e:
            errors[name] = str(e)
            logger.error(f'[同步] {name} 异常: {e}')
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    return len(pushed) > 0, pushed, errors


def sync_pull_from_remote(branch, file_path, sources=None, repo_type='main'):
    """
    从远程仓库拉取单个文件（按源优先级尝试）
    
    Args:
        branch: 分支名
        file_path: 文件路径（相对于仓库根，如 'codes/AAAAA.json'）
        sources: 同步源列表
        repo_type: 'main' 使用主仓库, 'log' 使用日志仓库
    
    Returns:
        (success, content, source_name)
        content: 文件内容字符串或 None
    """
    if sources is None:
        sources = _load_sources(repo_type)
    
    for source in sources:
        name = source['name']
        clone_url = source.get('url_with_token', '') or source.get('url', '')
        if not clone_url:
            continue
        
        temp_dir = tempfile.mkdtemp(prefix=f'liaoran_pull_{name}_')
        try:
            rc, out, err = _git_cmd(temp_dir, 'clone', '--depth', '1',
                                     '--branch', branch, '--single-branch',
                                     clone_url, temp_dir, timeout=30)
            if rc != 0:
                continue
            
            target = os.path.join(temp_dir, file_path)
            if os.path.exists(target):
                with open(target, 'r', encoding='utf-8') as f:
                    content = f.read()
                logger.info(f'[同步] 从 {name} 拉取 {file_path} 成功')
                return True, content, name
        except Exception as e:
            logger.warning(f'[同步] 从 {name} 拉取失败: {e}')
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    return False, None, ''


def sync_pull_all_files(branch, subdir='', sources=None, repo_type='main'):
    """
    从远程仓库拉取分支下某个目录的所有文件
    
    Args:
        branch: 分支名
        subdir: 子目录（如 'codes', 'users', 'feedback'）
        sources: 同步源列表
        repo_type: 'main' 使用主仓库, 'log' 使用日志仓库
    
    Returns:
        (success, files_dict, source_name)
        files_dict: {文件名: 内容}
    """
    if sources is None:
        sources = _load_sources(repo_type)
    
    for source in sources:
        name = source['name']
        clone_url = source.get('url_with_token', '') or source.get('url', '')
        if not clone_url:
            continue
        
        temp_dir = tempfile.mkdtemp(prefix=f'liaoran_pullall_{name}_')
        try:
            rc, out, err = _git_cmd(temp_dir, 'clone', '--depth', '1',
                                     '--branch', branch, '--single-branch',
                                     clone_url, temp_dir, timeout=30)
            if rc != 0:
                continue
            
            target_dir = os.path.join(temp_dir, subdir) if subdir else temp_dir
            if not os.path.isdir(target_dir):
                continue
            
            files_dict = {}
            for fname in os.listdir(target_dir):
                fpath = os.path.join(target_dir, fname)
                if os.path.isfile(fpath):
                    try:
                        with open(fpath, 'r', encoding='utf-8') as f:
                            files_dict[fname] = f.read()
                    except Exception:
                        pass
            
            if files_dict:
                logger.info(f'[同步] 从 {name} 拉取 {subdir} 目录 {len(files_dict)} 个文件')
                return True, files_dict, name
        except Exception as e:
            logger.warning(f'[同步] 从 {name} 拉取 {subdir} 失败: {e}')
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)
    
    return False, {}, ''


def sync_pull_log_repo(branches=None, file_filter=None):
    """
    从日志仓库拉取日志文件

    日志仓库结构：每个设备一个分支（如 device_048f3dac）
    master 分支存放元数据/索引

    Args:
        branches: 要拉取的分支列表，None 则拉取所有分支
        file_filter: 文件扩展名过滤，如 ['.json', '.log', '.txt']

    Returns:
        (success, files_dict, source_name, empty_branches)
        files_dict: {分支名_文件名: 内容}
        empty_branches: 存在但为空的仓库列表（用于区分"仓库为空"）
    """
    import os
    import tempfile
    import shutil

    if file_filter is None:
        file_filter = ['.json', '.log', '.txt']

    # 加载日志仓库配置
    log_sources = []
    try:
        import remote_config as _rc
        for key in ['LOG_REPO_URL_WITH_TOKEN', 'GITEE_LOG_REPO_URL_WITH_TOKEN', 'GITHUB_LOG_REPO_URL_WITH_TOKEN']:
            url = getattr(_rc, key, '')
            if url:
                log_sources.append({'name': key.split('_URL')[0], 'url_with_token': url})
    except Exception:
        pass

    if not log_sources:
        logger.warning('[同步] 未配置日志仓库')
        return False, {}, '', []

    all_files = {}
    empty_branches = []

    for source in log_sources:
        name = source['name']
        clone_url = source['url_with_token']

        temp_dir = tempfile.mkdtemp(prefix=f'liaoran_logs_{name}_')
        try:
            # 先获取所有分支列表
            rc, out, err = _git_cmd(temp_dir, 'ls-remote', '--heads', clone_url, timeout=15)
            if rc != 0:
                logger.warning(f'[同步] 无法列出 {name} 日志仓库分支: {err}')
                continue

            available_branches = []
            for line in out.splitlines():
                parts = line.strip().split()
                if len(parts) == 2 and parts[1].startswith('refs/heads/'):
                    branch = parts[1].replace('refs/heads/', '')
                    available_branches.append(branch)

            if not available_branches:
                logger.info(f'[同步] {name} 日志仓库为空（无分支）')
                continue

            target_branches = branches if branches else available_branches
            found_any = False

            for branch in target_branches:
                if branch not in available_branches:
                    continue

                branch_dir = os.path.join(temp_dir, branch)
                os.makedirs(branch_dir, exist_ok=True)

                rc, out, err = _git_cmd(branch_dir, 'clone', '--depth', '1',
                                         '--branch', branch, '--single-branch',
                                         clone_url, branch_dir, timeout=30)
                if rc != 0:
                    continue

                branch_files = []
                for dp, dn, fnames in os.walk(branch_dir):
                    for fn in fnames:
                        if any(fn.endswith(ext) for ext in file_filter):
                            fpath = os.path.join(dp, fn)
                            try:
                                with open(fpath, 'r', encoding='utf-8') as f:
                                    content = f.read()
                                key = f'{branch}/{fn}'
                                all_files[key] = content
                                branch_files.append(fn)
                            except Exception:
                                pass

                if branch_files:
                    found_any = True
                    logger.info(f'[同步] {name}/{branch} 拉取 {len(branch_files)} 个文件')
                else:
                    empty_branches.append(f'{name}/{branch}')

            if found_any:
                return True, all_files, name, empty_branches

        except Exception as e:
            logger.warning(f'[同步] 从 {name} 拉取日志失败: {e}')
        finally:
            shutil.rmtree(temp_dir, ignore_errors=True)

    if empty_branches and not all_files:
        # 仓库存在但所有分支都为空
        return True, {}, '', empty_branches

    return False, {}, '', []
