# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
日志自动上传模块
将本地日志文件定期上传到 GitCode 仓库的 _logs 目录
"""

import os
import shutil
import threading
import logging
from datetime import datetime

import config

logger = logging.getLogger(config.APP_NAME)

# 带 token 的推送 URL
try:
    import remote_config
    _PUSH_URL = remote_config.REMOTE_URL_WITH_TOKEN
except Exception:
    _PUSH_URL = 'https://gitcode.com/awic6688/Liaoran.git'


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
        """检查 dulwich 是否可用"""
        try:
            import dulwich.porcelain
            import dulwich.client
            return True
        except ImportError:
            logger.warning("[日志上传] dulwich 库未安装，日志自动上传功能不可用")
            return False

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
                    logger.error(f"[日志上传] 定时上传失败: {e}")

    def stop_periodic_upload(self):
        """停止定时上传"""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5)

    def upload_logs(self):
        """执行日志上传"""
        if not config.LOG_UPLOAD_ENABLED or not self._git_available:
            return False

        import dulwich.porcelain as porcelain
        from dulwich.repo import Repo

        # 查找仓库根目录
        repo_root = self._find_repo_root()
        if not repo_root:
            logger.warning("[日志上传] 未找到 Git 仓库，跳过上传")
            return False

        try:
            repo = Repo(repo_root)
        except Exception as e:
            logger.error(f"[日志上传] 无法打开仓库: {e}")
            return False

        # 收集要上传的日志文件
        log_files = self._collect_log_files()
        if not log_files:
            return True  # 没有新日志需要上传

        # 复制日志到仓库的 _logs 目录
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
                        continue  # 内容相同，跳过
                shutil.copy2(src_path, dest_path)
                uploaded += 1
            except Exception as e:
                logger.error(f"[日志上传] 复制日志失败 {dest_name}: {e}")

        if uploaded == 0:
            return True

        # Git add、commit、push
        try:
            porcelain.add(repo_root, paths=[config.LOG_UPLOAD_REMOTE_DIR])
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            porcelain.commit(
                repo_root,
                message=f'[auto] 上传日志 {timestamp}',
                author='Liaoran Bot <bot@liaoran.com>',
                committer='Liaoran Bot <bot@liaoran.com>'
            )

            # 推送到远程
            import urllib3
            urllib3.disable_warnings()

            try:
                porcelain.push(repo_root, _PUSH_URL, config.LOG_UPLOAD_BRANCH)
                logger.info(f"[日志上传] 成功上传 {uploaded} 个日志文件")
                return True
            except Exception as push_err:
                # 推送失败不影响本地提交，下次有机会再推
                logger.warning(f"[日志上传] 推送失败（已本地提交）: {push_err}")
                return True
        except Exception as e:
            logger.error(f"[日志上传] Git 操作失败: {e}")
            return False

    def _find_repo_root(self):
        """从当前目录向上查找 Git 仓库根目录"""
        current = config.BASE_DIR
        for _ in range(10):  # 最多向上查找10级
            if os.path.exists(os.path.join(current, '.git')):
                return current
            parent = os.path.dirname(current)
            if parent == current:
                break
            current = parent
        return None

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

            # 检查文件大小
            size = os.path.getsize(filepath)
            if size > config.LOG_UPLOAD_MAX_FILE_SIZE:
                logger.warning(f"[日志上传] 日志文件过大，跳过: {filename} ({size} bytes)")
                continue

            # 检查是否为空文件
            if size == 0:
                continue

            # 使用日期前缀避免覆盖
            mtime = os.path.getmtime(filepath)
            date_str = datetime.fromtimestamp(mtime).strftime('%Y%m%d')
            dest_name = f"{date_str}_{filename}"
            files.append((filepath, dest_name))

        return files
