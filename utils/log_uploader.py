# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
日志自动上传模块
将本地日志文件定期上传到 GitCode 日志仓库的对应设备分支

安全策略：
  - 通过 SSH 协议（dulwich）推送，认证由 ~/.ssh/ 密钥文件提供
  - 不含任何 token / 密码 / 私钥
  - 不上云任何凭证信息
"""

import os
import re
import shutil
import threading
import logging
from datetime import datetime

import config

logger = logging.getLogger(config.APP_NAME)

# SSH 推送 URL（不含凭证，凭证由注册表 DPAPI 加密密钥提供）
try:
    import remote_config
    _PUSH_URL = getattr(remote_config, 'LOG_SSH_URL', '') or getattr(remote_config, 'LOG_REPO_URL', '')
except Exception:
    _PUSH_URL = getattr(config, 'LOG_UPLOAD_REPO_URL', '')

# SSH 命令模板：优先使用注册表密钥，回退到 ~/.ssh/ 默认行为
try:
    from utils.ssh_registry import get_ssh_command, setup_ssh_env as _reg_setup_ssh
    _SSH_COMMAND = get_ssh_command()
except ImportError:
    _SSH_COMMAND = "ssh -o StrictHostKeyChecking=accept-new -o BatchMode=yes"
    _reg_setup_ssh = None


def _sanitize_url(url):
    """脱敏 URL 中的潜在凭证信息（日志输出用）"""
    if not url:
        return url
    sanitized = re.sub(r'://[^@]+@', '://***@', url)
    sanitized = re.sub(r'([?&])(token|access_token|private_token)=([^&]+)', r'\1\2=***', sanitized)
    return sanitized


class LogUploader:
    """日志自动上传器（单例）"""
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                instance = super(LogUploader, cls).__new__(cls)
                instance._initialized = False
                cls._instance = instance
            return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._timer = None
        self._thread = None
        self._stop_event = threading.Event()
        self._git_available = self._check_git_available()

    def _check_git_available(self):
        """检查 dulwich 是否可用且 SSH URL 已配置"""
        try:
            import dulwich.porcelain
            import dulwich.client
        except ImportError:
            logger.warning("[日志上传] dulwich 库未安装，日志自动上传功能不可用")
            return False

        if not _PUSH_URL:
            logger.warning("[日志上传] 未配置日志上传仓库 SSH URL，日志自动上传功能不可用")
            return False

        # 支持 SSH 和 HTTPS（HTTPS 不含 token 时可能无法写入，但保留兼容）
        if not (_PUSH_URL.startswith('git@') or _PUSH_URL.startswith('ssh://') or
                _PUSH_URL.startswith('http://') or _PUSH_URL.startswith('https://')):
            logger.warning(f"[日志上传] 无效的仓库 URL，日志自动上传功能不可用。URL: {_sanitize_url(_PUSH_URL)}")
            return False

        return True

    def start_periodic_upload(self):
        """启动定时上传（在后台线程中定期执行，不依赖 Qt）"""
        if not config.LOG_UPLOAD_ENABLED:
            return
        if not self._git_available:
            return

        self._stop_event.clear()
        self._thread = threading.Thread(target=self._upload_loop, daemon=True)
        self._thread.start()
        logger.info("[日志上传] 后台定时上传已启动，间隔 %d 秒" % config.LOG_UPLOAD_INTERVAL_SECONDS)

    def _upload_loop(self):
        """后台线程循环上传"""
        while not self._stop_event.is_set():
            self._stop_event.wait(config.LOG_UPLOAD_INTERVAL_SECONDS)
            if not self._stop_event.is_set():
                try:
                    self.upload_logs()
                except Exception as e:
                    logger.error(f"[日志上传] 定时上传失败: {type(e).__name__}")

    def stop_periodic_upload(self):
        """停止定时上传"""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

    def _get_device_branch_name(self):
        """获取当前设备的分支名（优先使用激活码）"""
        try:
            from utils.activation import get_activation_info
            info = get_activation_info()
            code = info.get('code', '')
            if code and code not in ('DEVELOPER', 'MANUAL', 'UNKNOWN'):
                return f'code_{code}'
        except Exception:
            pass
        # 回退到指纹
        try:
            from utils.activation import _get_device_fingerprint
            fp = _get_device_fingerprint()
            return f"device_{fp[:8]}"
        except Exception:
            import platform
            return f"device_{platform.node() or 'unknown'}"

    def _get_log_repo_path(self):
        """获取/初始化日志仓库的本地路径"""
        import urllib3
        urllib3.disable_warnings()

        # 设置 SSH 环境（优先注册表密钥）
        if _reg_setup_ssh:
            _reg_setup_ssh()
            global _SSH_COMMAND
            _SSH_COMMAND = get_ssh_command()
        else:
            os.environ.setdefault('GIT_SSH_COMMAND', _SSH_COMMAND)
            os.environ.setdefault('GIT_SSH', _SSH_COMMAND)

        log_repo_dir = os.path.join(config.APP_DATA_PATH, '_log_repo')
        git_dir = os.path.join(log_repo_dir, '.git')

        if os.path.exists(git_dir):
            return log_repo_dir

        # 本地仓库不存在，克隆远程
        os.makedirs(config.APP_DATA_PATH, exist_ok=True)
        try:
            import dulwich.porcelain as porcelain
            porcelain.clone(_PUSH_URL, log_repo_dir, ssh_command=_SSH_COMMAND)
            return log_repo_dir
        except Exception as e:
            logger.warning(f"[日志上传] 克隆日志仓库失败: {type(e).__name__}")
            # 回退：初始化空仓库
            os.makedirs(log_repo_dir, exist_ok=True)
            try:
                porcelain.init(log_repo_dir)
                readme = os.path.join(log_repo_dir, 'README.md')
                with open(readme, 'w', encoding='utf-8') as f:
                    f.write('# Liaoran 日志仓库\n\n自动上传的运行日志\n')
                porcelain.add(log_repo_dir, paths=['README.md'])
                porcelain.commit(log_repo_dir, message='初始化日志仓库',
                                author='Liaoran Bot <bot@liaoran.com>',
                                committer='Liaoran Bot <bot@liaoran.com>')
            except Exception as init_err:
                logger.warning(f"[日志上传] 初始化空仓库失败: {type(init_err).__name__}")
            return log_repo_dir

    def upload_logs(self):
        """执行日志上传（每个设备推送到独立分支）"""
        if not config.LOG_UPLOAD_ENABLED or not self._git_available:
            return False

        import dulwich.porcelain as porcelain
        from dulwich.repo import Repo
        import urllib3
        urllib3.disable_warnings()

        # 设置 SSH 环境（优先注册表密钥）
        if _reg_setup_ssh:
            _reg_setup_ssh()
        else:
            os.environ.setdefault('GIT_SSH_COMMAND', _SSH_COMMAND)
            os.environ.setdefault('GIT_SSH', _SSH_COMMAND)

        # 收集要上传的日志文件
        log_files = self._collect_log_files()
        if not log_files:
            return True

        # 获取/初始化日志仓库
        repo_root = self._get_log_repo_path()
        repo = Repo(repo_root)
        try:
            # 确定设备分支名
            branch_name = self._get_device_branch_name()
            branch_ref = f'refs/heads/{branch_name}'.encode()

            # 确保设备分支存在（基于 master 创建）
            try:
                repo.refs[branch_ref]
            except KeyError:
                try:
                    master_sha = repo.refs[b'refs/heads/master']
                    repo.refs[branch_ref] = master_sha
                except KeyError:
                    try:
                        repo.refs[branch_ref] = repo.head()
                    except Exception:
                        pass

            # 切换到设备分支（确保分支引用存在）
            if branch_ref in repo.refs:
                repo.refs.set_symbolic_ref(b'HEAD', branch_ref)
            else:
                # 空仓库且没有分支，创建初始空提交后再切换
                try:
                    from dulwich.objects import Blob, Tree, Commit, parse_timezone
                    import time
                    blob = Blob.from_string(b'\n')
                    tree = Tree()
                    tree.add(b'README.md', 0o100644, blob.id)
                    repo.object_store.add_object(blob)
                    repo.object_store.add_object(tree)
                    commit = Commit()
                    commit.tree = tree.id
                    commit.author = commit.committer = b'Liaoran Bot <bot@liaoran.com>'
                    commit.commit_time = commit.author_time = int(time.time())
                    tz = parse_timezone(b'+0000')[0]
                    commit.commit_timezone = commit.author_timezone = tz
                    commit.message = '初始化日志仓库\n'.encode('utf-8')
                    repo.object_store.add_object(commit)
                    repo.refs[branch_ref] = commit.id
                    repo.refs.set_symbolic_ref(b'HEAD', branch_ref)
                except Exception as init_err:
                    logger.warning(f"[日志上传] 初始化空分支失败: {type(init_err).__name__}")
                    return False

            # 复制日志到日志仓库的 _logs 目录
            logs_dest = os.path.join(repo_root, config.LOG_UPLOAD_REMOTE_DIR)
            os.makedirs(logs_dest, exist_ok=True)

            uploaded = 0
            for src_path, dest_name in log_files:
                dest_path = os.path.join(logs_dest, dest_name)
                try:
                    if os.path.exists(dest_path):
                        src_size = os.path.getsize(src_path)
                        dest_size = os.path.getsize(dest_path)
                        if src_size == dest_size:
                            continue
                    shutil.copy2(src_path, dest_path)
                    uploaded += 1
                except Exception as e:
                    logger.error(f"[日志上传] 复制日志失败 {dest_name}: {type(e).__name__}")

            if uploaded == 0:
                return True

            # Git add、commit、push（通过 SSH）
            try:
                porcelain.add(repo_root, paths=[config.LOG_UPLOAD_REMOTE_DIR])
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                porcelain.commit(
                    repo_root,
                    message=f'[auto] 上传日志 {timestamp}',
                    author='Liaoran Bot <bot@liaoran.com>',
                    committer='Liaoran Bot <bot@liaoran.com>'
                )

                try:
                    refspec = f'{branch_name}:{branch_name}'
                    porcelain.push(repo_root, _PUSH_URL, refspec, ssh_command=_SSH_COMMAND)
                    logger.info(f"[日志上传] 成功上传 {uploaded} 个日志文件到分支 {branch_name}")
                    return True
                except Exception as push_err:
                    logger.warning(f"[日志上传] 推送失败（已本地保存）: {type(push_err).__name__}")
                    return True
            except Exception as e:
                logger.error(f"[日志上传] Git 操作失败: {type(e).__name__}")
                return False
        finally:
            repo.close()

    def _collect_log_files(self):
        """收集需要上传的日志文件"""
        files = []
        log_dir = config.LOG_DIR

        if not os.path.exists(log_dir):
            return files

        for filename in os.listdir(log_dir):
            if not filename.endswith('.log'):
                continue

            filepath = os.path.join(log_dir, filename)
            if not os.path.isfile(filepath):
                continue

            size = os.path.getsize(filepath)
            if size > config.LOG_UPLOAD_MAX_FILE_SIZE:
                logger.warning(f"[日志上传] 日志文件过大，跳过: {filename} ({size} bytes)")
                continue

            if size == 0:
                continue

            mtime = os.path.getmtime(filepath)
            date_str = datetime.fromtimestamp(mtime).strftime('%Y%m%d')
            dest_name = f"{date_str}_{filename}"
            files.append((filepath, dest_name))

        return files
