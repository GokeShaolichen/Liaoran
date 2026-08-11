# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
日志自动上传模块
将本地日志文件定期上传到 GitCode 日志仓库的对应设备分支

安全策略：
  - 通过 REST API + Token 推送，认证令牌存储在 Windows 注册表
    （HKCU\\Software\\Liaoran\\Token），使用 DPAPI 加密绑定当前用户
  - 令牌不在磁盘留持久文件，不上云，不进代码
  - 非 Windows 平台可通过环境变量 REMOTE_TOKEN 提供令牌
"""

import os
import re
import threading
import logging
from datetime import datetime

import config

from utils.token_registry import load_token as _load_token, has_token as _has_token
from utils.git_http_api import http_update_file as _http_update_file

logger = logging.getLogger(config.APP_NAME)

# HTTPS 仓库地址（REST API 使用，不含凭证）
try:
    import remote_config
    _PUSH_URL = getattr(remote_config, 'LOG_REPO_URL', '') or getattr(remote_config, 'GITEE_LOG_REPO_URL', '')
except Exception:
    _PUSH_URL = getattr(config, 'LOG_UPLOAD_REPO_URL', '')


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
        self._git_available = self._check_api_available()

    def _check_api_available(self):
        """检查 API 令牌是否可用且 HTTPS URL 已配置"""
        # 检查令牌是否已配置（注册表或环境变量）
        if not _has_token('gitcode'):
            env_token = os.environ.get('REMOTE_TOKEN', '')
            if not env_token:
                logger.warning("[日志上传] 未配置 GitCode API 令牌，日志自动上传功能不可用")
                return False

        # 检查 HTTPS URL 是否已配置
        if not _PUSH_URL:
            logger.warning("[日志上传] 未配置日志上传仓库 HTTPS URL，日志自动上传功能不可用")
            return False

        if not (_PUSH_URL.startswith('http://') or _PUSH_URL.startswith('https://')):
            logger.warning("[日志上传] 无效的仓库 URL，日志自动上传功能不可用")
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

    def upload_logs(self):
        """执行日志上传（每个设备推送到独立分支）"""
        if not config.LOG_UPLOAD_ENABLED or not self._git_available:
            return False

        # 检查令牌
        token = _load_token('gitcode')
        if not token:
            token = os.environ.get('REMOTE_TOKEN', '')
        if not token:
            logger.warning('[日志上传] 未配置 GitCode API 令牌，跳过上传')
            return False

        # 收集日志文件
        log_files = self._collect_log_files()
        if not log_files:
            return True

        # 获取设备分支名
        branch_name = self._get_device_branch_name()

        # 通过 REST API 上传每个日志文件
        uploaded = 0
        for src_path, dest_name in log_files:
            try:
                with open(src_path, 'r', encoding='utf-8', errors='replace') as f:
                    content = f.read()

                file_path = f"{config.LOG_UPLOAD_REMOTE_DIR}/{dest_name}"
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                commit_msg = f'[auto] 上传日志 {dest_name} {timestamp}'

                success, pushed, errors = _http_update_file(
                    file_path, content, commit_msg, branch_name,
                    repo_type='log', primary_only=True
                )
                if success:
                    uploaded += 1
                else:
                    err_msg = '; '.join(str(v) for v in errors.values()) if errors else '未知错误'
                    logger.warning(f'[日志上传] 上传 {dest_name} 失败: {err_msg}')
            except Exception as e:
                logger.error(f'[日志上传] 读取日志 {dest_name} 失败: {type(e).__name__}')

        if uploaded > 0:
            logger.info(f'[日志上传] 成功上传 {uploaded}/{len(log_files)} 个日志文件到分支 {branch_name}')

        return uploaded > 0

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
