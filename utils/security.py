# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
"""

import os
import hashlib
import hmac
import secrets
import json
import time
from datetime import datetime
from functools import wraps

try:
    import bcrypt
    _BCRYPT_AVAILABLE = True
except ImportError:
    _BCRYPT_AVAILABLE = False
    bcrypt = None
import config


class SecurityManager:
    """
    安全管理器 - 处理安全相关的功能
    """
    
    def __init__(self):
        self.failed_attempts = {}
        self.lockout_duration = 300  # 5分钟锁定
        self.max_attempts = 5
        self.session_timeout = 3600  # 1小时会话超时
        self.sessions = {}
    
    def hash_password(self, password):
        """密码哈希"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, password, hashed):
        """验证密码"""
        return hmac.compare_digest(self.hash_password(password), hashed)
    
    def check_login_attempts(self, username):
        """检查登录尝试次数"""
        if username in self.failed_attempts:
            attempts, last_attempt = self.failed_attempts[username]
            if time.time() - last_attempt < self.lockout_duration:
                if attempts >= self.max_attempts:
                    remaining = int(self.lockout_duration - (time.time() - last_attempt))
                    return False, f"账户已锁定，请{remaining}秒后重试"
                return True, None
            else:
                del self.failed_attempts[username]
        return True, None
    
    def record_failed_attempt(self, username):
        """记录失败尝试"""
        if username not in self.failed_attempts:
            self.failed_attempts[username] = [0, time.time()]
        self.failed_attempts[username][0] += 1
        self.failed_attempts[username][1] = time.time()
        
        attempts = self.failed_attempts[username][0]
        remaining = self.max_attempts - attempts
        
        if remaining > 0:
            return f"密码错误，剩余{remaining}次尝试机会"
        else:
            return "账户已锁定，请5分钟后重试"
    
    def clear_failed_attempts(self, username):
        """清除失败记录"""
        if username in self.failed_attempts:
            del self.failed_attempts[username]
    
    def create_session(self, username, role):
        """创建会话"""
        session_id = secrets.token_urlsafe(32)
        self.sessions[session_id] = {
            'username': username,
            'role': role,
            'created_at': time.time(),
            'last_active': time.time()
        }
        return session_id
    
    def validate_session(self, session_id):
        """验证会话"""
        if session_id not in self.sessions:
            return False, "会话无效"
        
        session = self.sessions[session_id]
        if time.time() - session['last_active'] > self.session_timeout:
            del self.sessions[session_id]
            return False, "会话已过期"
        
        session['last_active'] = time.time()
        return True, session
    
    def destroy_session(self, session_id):
        """销毁会话"""
        if session_id in self.sessions:
            del self.sessions[session_id]
    
    def generate_csrf_token(self):
        """生成CSRF令牌"""
        return secrets.token_urlsafe(32)
    
    def sanitize_input(self, user_input):
        """清理用户输入，防止注入攻击"""
        if isinstance(user_input, str):
            # 先处理多字符危险模式（在单字符替换之前）
            multi_char_patterns = ['--', '/*', '*/', 'xp_', 'sp_', 'exec', 'execute', 'eval']
            for pattern in multi_char_patterns:
                user_input = user_input.replace(pattern, '')
            # 再处理单字符
            single_chars = ['<', '>', '"', "'", ';']
            for char in single_chars:
                user_input = user_input.replace(char, '')
        return user_input


class ProcessManager:
    """
    进程管理器 - 管理后台任务和进程
    """
    
    def __init__(self):
        self.processes = {}
        self.process_id_counter = 0
    
    def start_process(self, name, func, *args, **kwargs):
        """启动后台进程"""
        import threading
        
        process_id = self.process_id_counter
        self.process_id_counter += 1
        
        result_holder = {'result': None, 'error': None, 'is_complete': False}
        
        def target():
            try:
                result_holder['result'] = func(*args, **kwargs)
            except Exception as e:
                result_holder['error'] = str(e)
            finally:
                result_holder['is_complete'] = True
        
        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        
        self.processes[process_id] = {
            'name': name,
            'thread': thread,
            'result': result_holder,
            'started_at': datetime.now()
        }
        
        return process_id
    
    def get_process_status(self, process_id):
        """获取进程状态"""
        if process_id not in self.processes:
            return None
        
        process = self.processes[process_id]
        return {
            'name': process['name'],
            'is_complete': process['result']['is_complete'],
            'has_error': process['result']['error'] is not None,
            'error': process['result']['error'],
            'started_at': process['started_at']
        }
    
    def get_process_result(self, process_id):
        """获取进程结果"""
        if process_id not in self.processes:
            return None, "进程不存在"
        
        process = self.processes[process_id]
        if not process['result']['is_complete']:
            return None, "进程尚未完成"
        
        if process['result']['error']:
            return None, process['result']['error']
        
        return process['result']['result'], None
    
    def wait_process(self, process_id, timeout=None):
        """等待进程完成"""
        if process_id not in self.processes:
            return None
        
        process = self.processes[process_id]
        process['thread'].join(timeout)
        
        return self.get_process_result(process_id)
    
    def cleanup_processes(self):
        """清理已完成进程"""
        completed = []
        for pid, process in self.processes.items():
            if process['result']['is_complete']:
                completed.append(pid)
        
        for pid in completed:
            del self.processes[pid]
        
        return len(completed)


class PermissionManager:
    """
    权限管理器 - 管理用户权限
    使用config.py中定义的权限配置
    """
    
    def __init__(self):
        self.security = SecurityManager()
    
    def has_permission(self, role, permission):
        """检查角色是否有指定权限"""
        if role not in config.ROLE_PERMISSIONS:
            return False
        
        role_perms = config.ROLE_PERMISSIONS[role]
        
        if role_perms == 'all':
            return True
        
        return permission in role_perms
    
    def get_role_permissions(self, role):
        """获取角色的所有权限"""
        if role not in config.ROLE_PERMISSIONS:
            return []
        
        role_perms = config.ROLE_PERMISSIONS[role]
        
        if role_perms == 'all':
            return list(config.PERMISSIONS.keys())
        
        return role_perms
    
    def check_permission(self, role, permission):
        """检查权限并返回结果"""
        if self.has_permission(role, permission):
            return True, None
        return False, f"权限不足：需要 {config.PERMISSIONS.get(permission, permission)}"
    
    def get_role_description(self, role):
        """获取角色描述"""
        return config.ROLE_DESCRIPTIONS.get(role, "")


def require_permission(permission):
    """权限装饰器"""
    def decorator(func):
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            if not hasattr(self, 'current_role'):
                return {'success': False, 'error': '未登录'}
            
            pm = PermissionManager()
            has_perm, error = pm.check_permission(self.current_role, permission)
            
            if not has_perm:
                return {'success': False, 'error': error}
            
            return func(self, *args, **kwargs)
        return wrapper
    return decorator


def sanitize_input(user_input):
    """清理用户输入，防止注入攻击（模块级函数）"""
    if isinstance(user_input, str):
        # 先处理多字符危险模式（在单字符替换之前）
        multi_char_patterns = ['--', '/*', '*/', 'xp_', 'sp_', 'exec', 'execute', 'eval']
        for pattern in multi_char_patterns:
            user_input = user_input.replace(pattern, '')
        # 再处理单字符
        single_chars = ['<', '>', '"', "'", ';']
        for char in single_chars:
            user_input = user_input.replace(char, '')
    return user_input


def verify_developer(password):
    """验证开发者密码（模块级函数）"""
    if not password or not config.DEVELOPER_PASSWORD_HASH:
        return False
    if not _BCRYPT_AVAILABLE:
        return False
    try:
        return bcrypt.checkpw(password.encode('utf-8'), config.DEVELOPER_PASSWORD_HASH.encode('utf-8'))
    except Exception:
        return False


class DeveloperTools:
    """
    开发者工具 - 仅开发者可用
    """
    
    def __init__(self):
        self.security = SecurityManager()
        self._developer_hash = config.DEVELOPER_PASSWORD_HASH
    
    def verify_developer(self, password):
        """验证开发者密码（使用 bcrypt）"""
        if not password or not self._developer_hash:
            return False
        if not _BCRYPT_AVAILABLE:
            return False
        try:
            return bcrypt.checkpw(password.encode('utf-8'), self._developer_hash.encode('utf-8'))
        except Exception:
            return False
    
    def get_protected_constants(self):
        """获取受保护的常量列表"""
        return config.PROTECTED_CONSTANTS
    
    def get_editable_constants(self):
        """获取可编辑的常量"""
        return config.DEVELOPER_EDITABLE_CONSTANTS
    
    def update_constant(self, constant_name, new_value):
        """更新常量值"""
        if constant_name in config.PROTECTED_CONSTANTS:
            return False, "此常量受保护，无法修改"
        
        if constant_name not in config.DEVELOPER_EDITABLE_CONSTANTS:
            return False, "此常量不在可编辑列表中"
        
        constant_info = config.DEVELOPER_EDITABLE_CONSTANTS[constant_name]
        
        expected_type = constant_info['type']
        if expected_type == 'int':
            try:
                new_value = int(new_value)
            except ValueError:
                return False, "值必须是整数"
            
            if 'min' in constant_info and new_value < constant_info['min']:
                return False, f"值不能小于{constant_info['min']}"
            if 'max' in constant_info and new_value > constant_info['max']:
                return False, f"值不能大于{constant_info['max']}"
        
        elif expected_type == 'str':
            new_value = str(new_value)
        
        elif expected_type == 'bool':
            if isinstance(new_value, str):
                new_value = new_value.lower() in ['true', '1', 'yes', '是']
            new_value = bool(new_value)
        
        elif expected_type == 'dict':
            try:
                if isinstance(new_value, str):
                    new_value = json.loads(new_value)
            except json.JSONDecodeError:
                return False, "JSON格式错误"
        
        if hasattr(config, constant_name):
            setattr(config, constant_name, new_value)
            config.DEVELOPER_EDITABLE_CONSTANTS[constant_name]['value'] = new_value
            
            return True, f"常量 {constant_name} 已更新（重启后生效）"
        
        return False, "常量更新失败"
    
    def get_system_info(self):
        """获取系统信息"""
        import platform
        import psutil

        # 动态检测系统盘（不硬编码 C:/）
        if os.name == 'nt':
            _sys_drive = os.environ.get('SystemDrive', 'C:') + os.sep
        else:
            _sys_drive = '/'

        info = {
            'platform': platform.platform(),
            'python_version': platform.python_version(),
            'cpu_count': psutil.cpu_count(),
            'memory_total': psutil.virtual_memory().total,
            'memory_available': psutil.virtual_memory().available,
            'disk_usage': psutil.disk_usage(_sys_drive).percent,
            'process_count': len(psutil.pids()),
            'app_version': config.VERSION,
            'app_name': config.APP_NAME,
            'export_password_enabled': config.EXPORT_PASSWORD_ENABLED,
            'data_encryption_enabled': config.DATA_ENCRYPTION_ENABLED,
            'resource_limit_level': config.RESOURCE_LIMIT_LEVEL
        }
        
        return info
    
    def get_role_menu_items(self, role):
        """获取角色可用的菜单项"""
        menu_items = {
            'STUDENT': [
                {'name': '我的成绩', 'icon': '📊', 'permission': 'VIEW_OWN_DATA'},
                {'name': '成绩报告', 'icon': '📝', 'permission': 'GENERATE_REPORT'},
                {'name': '图表分析', 'icon': '📈', 'permission': 'GENERATE_CHART'},
                {'name': 'AI评价', 'icon': '🤖', 'permission': 'USE_AI'},
                {'name': '回收站', 'icon': '🗑️', 'permission': 'VIEW_RECYCLE_BIN'}
            ],
            'PARENT': [
                {'name': '孩子成绩', 'icon': '👨‍👩‍👧', 'permission': 'VIEW_OWN_DATA'},
                {'name': '成绩报告', 'icon': '📝', 'permission': 'GENERATE_REPORT'},
                {'name': '图表分析', 'icon': '📈', 'permission': 'GENERATE_CHART'},
                {'name': 'AI评价', 'icon': '🤖', 'permission': 'USE_AI'},
                {'name': '回收站', 'icon': '🗑️', 'permission': 'VIEW_RECYCLE_BIN'}
            ],
            'TEACHER': [
                {'name': '科目成绩', 'icon': '📚', 'permission': 'VIEW_SUBJECT_DATA'},
                {'name': '编辑成绩', 'icon': '✏️', 'permission': 'EDIT_DATA'},
                {'name': '导入数据', 'icon': '📥', 'permission': 'IMPORT_DATA'},
                {'name': '导出数据', 'icon': '📤', 'permission': 'EXPORT_DATA'},
                {'name': '成绩报告', 'icon': '📝', 'permission': 'GENERATE_REPORT'},
                {'name': '图表分析', 'icon': '📈', 'permission': 'GENERATE_CHART'},
                {'name': 'AI评价', 'icon': '🤖', 'permission': 'USE_AI'},
                {'name': '回收站', 'icon': '🗑️', 'permission': 'VIEW_RECYCLE_BIN'},
                {'name': '系统日志', 'icon': '📜', 'permission': 'VIEW_LOGS'}
            ],
            'CLASS_TEACHER': [
                {'name': '班级成绩', 'icon': '🏫', 'permission': 'VIEW_CLASS_DATA'},
                {'name': '编辑成绩', 'icon': '✏️', 'permission': 'EDIT_DATA'},
                {'name': '导入数据', 'icon': '📥', 'permission': 'IMPORT_DATA'},
                {'name': '导出数据', 'icon': '📤', 'permission': 'EXPORT_DATA'},
                {'name': '成绩报告', 'icon': '📝', 'permission': 'GENERATE_REPORT'},
                {'name': '图表分析', 'icon': '📈', 'permission': 'GENERATE_CHART'},
                {'name': 'AI评价', 'icon': '🤖', 'permission': 'USE_AI'},
                {'name': '回收站', 'icon': '🗑️', 'permission': 'VIEW_RECYCLE_BIN'},
                {'name': '系统日志', 'icon': '📜', 'permission': 'VIEW_LOGS'}
            ],
            'GRADE_LEADER_SB': [
                {'name': '科目分析', 'icon': '📊', 'permission': 'VIEW_ALL_CLASS_DATA'},
                {'name': '编辑成绩', 'icon': '✏️', 'permission': 'EDIT_DATA'},
                {'name': '导入数据', 'icon': '📥', 'permission': 'IMPORT_DATA'},
                {'name': '导出数据', 'icon': '📤', 'permission': 'EXPORT_DATA'},
                {'name': '成绩报告', 'icon': '📝', 'permission': 'GENERATE_REPORT'},
                {'name': '图表分析', 'icon': '📈', 'permission': 'GENERATE_CHART'},
                {'name': 'AI评价', 'icon': '🤖', 'permission': 'USE_AI'},
                {'name': '回收站', 'icon': '🗑️', 'permission': 'VIEW_RECYCLE_BIN'},
                {'name': '系统日志', 'icon': '📜', 'permission': 'VIEW_LOGS'}
            ],
            'GRADE_LEADER_NJ': [
                {'name': '年级分析', 'icon': '🏢', 'permission': 'VIEW_GRADE_DATA'},
                {'name': '编辑成绩', 'icon': '✏️', 'permission': 'EDIT_DATA'},
                {'name': '导入数据', 'icon': '📥', 'permission': 'IMPORT_DATA'},
                {'name': '导出数据', 'icon': '📤', 'permission': 'EXPORT_DATA'},
                {'name': '成绩报告', 'icon': '📝', 'permission': 'GENERATE_REPORT'},
                {'name': '图表分析', 'icon': '📈', 'permission': 'GENERATE_CHART'},
                {'name': 'AI评价', 'icon': '🤖', 'permission': 'USE_AI'},
                {'name': '回收站', 'icon': '🗑️', 'permission': 'VIEW_RECYCLE_BIN'},
                {'name': '系统日志', 'icon': '📜', 'permission': 'VIEW_LOGS'}
            ],
            'DEVELOPER': [
                {'name': '数据管理', 'icon': '🗄️', 'permission': 'VIEW_ALL_DATA'},
                {'name': '已删除数据', 'icon': '🗑️', 'permission': 'VIEW_DELETED'},
                {'name': '导入数据', 'icon': '📥', 'permission': 'IMPORT_DATA'},
                {'name': '导出所有数据', 'icon': '📤', 'permission': 'EXPORT_ALL_DATA'},
                {'name': '系统配置', 'icon': '⚙️', 'permission': 'EDIT_CONFIG'},
                {'name': '系统日志', 'icon': '📜', 'permission': 'VIEW_LOGS'},
                {'name': '系统管理', 'icon': '🔧', 'permission': 'MANAGE_SYSTEM'}
            ]
        }
        
        return menu_items.get(role, [])
