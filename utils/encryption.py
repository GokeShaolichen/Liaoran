# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
加密模块 - 数据加密和解密功能
"""

import os
import json
try:
    from cryptography.fernet import Fernet
    _CRYPTO_AVAILABLE = True
except ImportError:
    _CRYPTO_AVAILABLE = False
    Fernet = None

import config


class EncryptionManager:
    """
    加密管理器
    使用Fernet对称加密算法
    """
    
    def __init__(self, key_file=None):
        if not _CRYPTO_AVAILABLE:
            raise RuntimeError('cryptography 库不可用，无法初始化加密管理器')
        if key_file is None:
            key_file = config.ENCRYPTION_KEY_FILE
        self.key_file = key_file
        self.key = self._load_or_generate_key()
        self.cipher = Fernet(self.key)
    
    def _load_or_generate_key(self):
        """加载或生成加密密钥"""
        if os.path.exists(self.key_file):
            try:
                with open(self.key_file, 'rb') as f:
                    key = f.read()
                # 验证密钥是否有效
                Fernet(key)
                return key
            except Exception:
                # 密钥无效，重新生成
                pass
        
        # 生成新密钥
        key = Fernet.generate_key()
        
        # 确保目录存在
        os.makedirs(os.path.dirname(self.key_file) if os.path.dirname(self.key_file) else '.', exist_ok=True)
        
        with open(self.key_file, 'wb') as f:
            f.write(key)
        
        # 设置文件权限（仅所有者可读写）
        try:
            os.chmod(self.key_file, 0o600)
        except Exception:
            pass
        
        return key
    
    def encrypt(self, data):
        """
        加密数据
        
        Args:
            data: 要加密的数据（字符串或字节）
        
        Returns:
            bytes: 加密后的数据
        """
        if isinstance(data, str):
            data = data.encode('utf-8')
        return self.cipher.encrypt(data)
    
    def decrypt(self, encrypted_data):
        """
        解密数据
        
        Args:
            encrypted_data: 加密的数据
        
        Returns:
            str: 解密后的字符串
        """
        decrypted = self.cipher.decrypt(encrypted_data)
        return decrypted.decode('utf-8')
    
    def encrypt_dict(self, data_dict):
        """
        加密字典数据
        
        Args:
            data_dict: 要加密的字典
        
        Returns:
            bytes: 加密后的数据
        """
        json_str = json.dumps(data_dict, ensure_ascii=False)
        return self.encrypt(json_str)
    
    def decrypt_dict(self, encrypted_data):
        """
        解密字典数据
        
        Args:
            encrypted_data: 加密的数据
        
        Returns:
            dict: 解密后的字典
        """
        json_str = self.decrypt(encrypted_data)
        return json.loads(json_str)
    
    def encrypt_file(self, input_path, output_path=None):
        """
        加密文件
        
        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径（可选）
        
        Returns:
            str: 输出文件路径
        """
        if output_path is None:
            output_path = input_path + '.enc'
        
        with open(input_path, 'rb') as f:
            data = f.read()
        
        encrypted = self.encrypt(data)
        
        with open(output_path, 'wb') as f:
            f.write(encrypted)
        
        return output_path
    
    def decrypt_file(self, input_path, output_path=None):
        """
        解密文件
        
        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径（可选）
        
        Returns:
            str: 输出文件路径
        """
        if output_path is None:
            if input_path.endswith('.enc'):
                output_path = input_path[:-4]
            else:
                output_path = input_path + '.dec'
        
        with open(input_path, 'rb') as f:
            encrypted_data = f.read()
        
        decrypted = self.cipher.decrypt(encrypted_data)
        
        with open(output_path, 'wb') as f:
            f.write(decrypted)
        
        return output_path
    
    def encrypt_database_backup(self, db_path, output_path=None):
        """
        加密数据库备份
        
        Args:
            db_path: 数据库文件路径
            output_path: 输出文件路径（可选）
        
        Returns:
            str: 输出文件路径
        """
        if output_path is None:
            from datetime import datetime
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = f'{db_path}.backup_{timestamp}.enc'
        
        return self.encrypt_file(db_path, output_path)
    
    def decrypt_database_backup(self, input_path, output_path=None):
        """
        解密数据库备份
        
        Args:
            input_path: 加密的备份文件路径
            output_path: 输出文件路径（可选）
        
        Returns:
            str: 输出文件路径
        """
        if output_path is None:
            base_name = input_path.replace('.enc', '').split('.backup_')[0]
            output_path = base_name + '.restored.db'
        
        return self.decrypt_file(input_path, output_path)


class DataProtector:
    """
    数据保护器 - 处理敏感数据的加密存储
    """
    
    def __init__(self):
        self.encryption_manager = EncryptionManager()
    
    def protect_student_data(self, student_info):
        """
        保护学生数据
        
        Args:
            student_info: 学生信息字典
        
        Returns:
            bytes: 加密后的数据
        """
        return self.encryption_manager.encrypt_dict(student_info)
    
    def unprotect_student_data(self, encrypted_data):
        """
        解密学生数据
        
        Args:
            encrypted_data: 加密的数据
        
        Returns:
            dict: 学生信息字典
        """
        return self.encryption_manager.decrypt_dict(encrypted_data)
    
    def protect_score_data(self, score_info):
        """
        保护成绩数据
        
        Args:
            score_info: 成绩信息字典
        
        Returns:
            bytes: 加密后的数据
        """
        return self.encryption_manager.encrypt_dict(score_info)
    
    def unprotect_score_data(self, encrypted_data):
        """
        解密成绩数据
        
        Args:
            encrypted_data: 加密的数据
        
        Returns:
            dict: 成绩信息字典
        """
        return self.encryption_manager.decrypt_dict(encrypted_data)
    
    def is_data_encrypted(self, file_path):
        """
        检查文件是否已加密
        
        Args:
            file_path: 文件路径
        
        Returns:
            bool: 是否已加密
        """
        if not os.path.exists(file_path):
            return False
        
        if file_path.endswith('.enc'):
            return True
        
        # 尝试读取并解密
        try:
            with open(file_path, 'rb') as f:
                data = f.read(100)  # 只读取前100字节测试
            self.encryption_manager.decrypt(data)
            return True
        except Exception:
            return False
