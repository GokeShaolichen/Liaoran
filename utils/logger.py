# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
日志模块 - 系统日志记录和管理
"""

import logging
import logging.handlers
import os
import threading
from datetime import datetime
import json

import config


class Logger:
    """
    日志管理器（单例模式）
    日志保存在项目根目录 logs/ 下，只增不减，超过10MB自动备份
    """
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(Logger, cls).__new__(cls)
                cls._instance._init_logger()
        return cls._instance

    def _init_logger(self):
        """初始化日志系统"""
        self.log_dir = config.LOG_DIR
        os.makedirs(self.log_dir, exist_ok=True)

        log_file = os.path.join(self.log_dir, 'liaoran.log')

        self.logger = logging.getLogger(config.APP_NAME)
        self.logger.setLevel(logging.DEBUG)

        # 清除已有处理器，避免重复
        if self.logger.handlers:
            self.logger.handlers.clear()

        # 使用 RotatingFileHandler，模式为追加('a')，最大10MB，备份1个
        file_handler = logging.handlers.RotatingFileHandler(
            log_file, mode='a', maxBytes=10*1024*1024, backupCount=1,
            encoding='utf-8'
        )
        file_handler.setLevel(logging.DEBUG)

        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)

        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

    def debug(self, message):
        """调试信息"""
        self.logger.debug(message)

    def info(self, message):
        """一般信息"""
        self.logger.info(message)

    def warning(self, message):
        """警告信息"""
        self.logger.warning(message)

    def error(self, message):
        """错误信息"""
        self.logger.error(message)

    def critical(self, message):
        """严重错误"""
        self.logger.critical(message)

    def exception(self, message):
        """异常信息（包含堆栈跟踪）"""
        self.logger.exception(message)

    def log_user_action(self, user_role, action, details=None):
        """记录用户操作"""
        log_entry = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'user_role': user_role,
            'action': action,
            'details': details or {}
        }
        self.info(f"[用户操作] {json.dumps(log_entry, ensure_ascii=False)}")

    def log_data_operation(self, operation, table, record_id=None, details=None):
        """记录数据操作"""
        log_entry = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'operation': operation,
            'table': table,
            'record_id': record_id,
            'details': details or {}
        }
        self.info(f"[数据操作] {json.dumps(log_entry, ensure_ascii=False)}")

    def log_system_event(self, event_type, message, details=None):
        """记录系统事件"""
        log_entry = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'event_type': event_type,
            'message': message,
            'details': details or {}
        }
        self.info(f"[系统事件] {json.dumps(log_entry, ensure_ascii=False)}")

    def get_logs(self, lines=100, date=None):
        """获取最新日志（从 liaoran.log 和备份文件）"""
        log_files = []
        main_log = os.path.join(self.log_dir, 'liaoran.log')
        if os.path.exists(main_log):
            log_files.append(main_log)
        backup_log = os.path.join(self.log_dir, 'liaoran.log.1')
        if os.path.exists(backup_log):
            log_files.append(backup_log)

        if not log_files:
            return []

        all_lines = []
        for log_file in log_files:
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    all_lines.extend(f.readlines())
            except Exception:
                continue

        return all_lines[-lines:] if all_lines else []

    def search_logs(self, keyword, date=None):
        """搜索日志"""
        log_files = []
        main_log = os.path.join(self.log_dir, 'liaoran.log')
        if os.path.exists(main_log):
            log_files.append(main_log)
        backup_log = os.path.join(self.log_dir, 'liaoran.log.1')
        if os.path.exists(backup_log):
            log_files.append(backup_log)

        matching_lines = []
        for log_file in log_files:
            try:
                with open(log_file, 'r', encoding='utf-8') as f:
                    for line in f:
                        if keyword.lower() in line.lower():
                            matching_lines.append(line)
            except Exception:
                continue

        return matching_lines

    def export_logs(self, output_path, start_date=None, end_date=None):
        """导出日志"""
        import zipfile

        log_files = []
        main_log = os.path.join(self.log_dir, 'liaoran.log')
        if os.path.exists(main_log):
            log_files.append(('liaoran.log', main_log))
        backup_log = os.path.join(self.log_dir, 'liaoran.log.1')
        if os.path.exists(backup_log):
            log_files.append(('liaoran.log.1', backup_log))

        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for arcname, file_path in log_files:
                zipf.write(file_path, arcname)

        return output_path

    def clear_old_logs(self, days=30):
        """清理旧日志（保留当前日志，只清理备份）"""
        backup_log = os.path.join(self.log_dir, 'liaoran.log.1')
        deleted_count = 0
        if os.path.exists(backup_log):
            try:
                os.remove(backup_log)
                deleted_count += 1
            except Exception:
                pass
        return deleted_count

    def get_log_stats(self):
        """获取日志统计"""
        log_files = [
            ('liaoran.log', os.path.join(self.log_dir, 'liaoran.log')),
            ('liaoran.log.1', os.path.join(self.log_dir, 'liaoran.log.1')),
        ]

        stats = {
            'total_files': 0,
            'total_size': 0,
            'oldest_log': None,
            'newest_log': None,
            'files': []
        }

        for name, file_path in log_files:
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                stats['total_files'] += 1
                stats['total_size'] += file_size
                stats['files'].append({
                    'name': name,
                    'size': file_size,
                    'size_human': self._format_size(file_size)
                })

        if stats['files']:
            stats['oldest_log'] = stats['files'][0]['name']
            stats['newest_log'] = stats['files'][-1]['name']

        stats['total_size_human'] = self._format_size(stats['total_size'])

        return stats

    def _format_size(self, size):
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f'{size:.2f} {unit}'
            size /= 1024
        return f'{size:.2f} TB'
