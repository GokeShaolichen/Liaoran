# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)

# -*- coding: utf-8 -*-
"""
SSH 密钥配发工具 - 部署阶段（首次运行时自动调用）

功能：
  1. 查找应用目录下的加密密钥包 ssh_key.bin
  2. 解密获取 SSH 私钥
  3. 调用 ssh_registry.store_ssh_key() 存储到注册表（DPAPI 加密）
  4. 安全删除密钥包文件（部署完成后不再需要）

此脚本可被两种方式调用：
  a) 应用首次运行时自动调用（由 main.py 中的 _auto_deploy_ssh_key() 触发）
  b) 安装程序自定义动作调用（Advanced Installer Custom Action）

安全说明：
  - 解密后的私钥仅在内存中停留极短时间，立即写入注册表（DPAPI 加密）
  - 密钥包文件部署后安全删除（覆写 + 删除）
  - 不产生任何明文私钥文件
"""

import os
import sys
import json
import base64
import hashlib
import logging

# 复用 prepare_ssh_key.py 中的密钥派生逻辑（保持一致）
_SALT = b'LiaoranSSHKey2024_GokeShaolichen_DeployKey_v3'
_KEY_MATERIAL = b'l1aoran_ssh_deploy_key_f8a2c6e4b9d1'

logger = logging.getLogger('Liaoran')


def _derive_fernet_key() -> bytes:
    """从内置盐值派生 Fernet 密钥（与 prepare_ssh_key.py 一致）"""
    raw = hashlib.pbkdf2_hmac('sha256', _KEY_MATERIAL, _SALT, iterations=100000, dklen=32)
    return base64.urlsafe_b64encode(raw)


def _find_key_bundle() -> str:
    """
    查找加密密钥包文件。

    搜索顺序：
      1. 打包环境：sys._MEIPASS / 可执行文件同目录下的 assets/ssh_key.bin
      2. 开发环境：项目根目录下的 assets/ssh_key.bin

    Returns:
        密钥包文件路径，未找到返回 None
    """
    candidates = []

    # 打包环境
    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
        candidates.append(os.path.join(base, 'assets', 'ssh_key.bin'))
        # _internal 目录（PyInstaller onedir 新版结构）
        candidates.append(os.path.join(base, '_internal', 'assets', 'ssh_key.bin'))
        # 旧版结构
        meipass = getattr(sys, '_MEIPASS', None)
        if meipass:
            candidates.append(os.path.join(meipass, 'assets', 'ssh_key.bin'))
    else:
        # 开发环境
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)
        candidates.append(os.path.join(project_root, 'assets', 'ssh_key.bin'))
        candidates.append(os.path.join(os.getcwd(), 'assets', 'ssh_key.bin'))

    for path in candidates:
        if os.path.exists(path):
            return path

    return None


def _secure_delete(filepath: str):
    """安全删除文件（覆写随机数据后删除）"""
    try:
        if os.path.exists(filepath):
            size = os.path.getsize(filepath)
            with open(filepath, 'wb') as f:
                f.write(os.urandom(size))
            os.remove(filepath)
            logger.info(f'[SSH配发] 密钥包已安全删除: {filepath}')
    except Exception as e:
        logger.warning(f'[SSH配发] 安全删除失败: {e}')
        try:
            os.remove(filepath)
        except Exception:
            pass


def decrypt_and_deploy() -> bool:
    """
    解密密钥包并部署到注册表。

    流程：
      1. 查找密钥包文件
      2. 解析 JSON、解密私钥
      3. 调用 ssh_registry.store_ssh_key() 存储到注册表
      4. 安全删除密钥包文件

    Returns:
        True 表示部署成功，False 表示失败或无需部署
    """
    # 导入注册表模块
    try:
        from utils.ssh_registry import store_ssh_key, has_ssh_key
    except ImportError:
        logger.warning('[SSH配发] 无法导入 ssh_registry 模块')
        return False

    # 如果注册表已有密钥，无需重复部署
    if has_ssh_key():
        logger.debug('[SSH配发] 注册表已有密钥，跳过部署')
        # 仍然清理可能残留的密钥包文件
        bundle_path = _find_key_bundle()
        if bundle_path:
            _secure_delete(bundle_path)
        return True

    # 查找密钥包
    bundle_path = _find_key_bundle()
    if not bundle_path:
        logger.debug('[SSH配发] 未找到密钥包文件，跳过自动部署')
        return False

    logger.info(f'[SSH配发] 发现密钥包: {bundle_path}')

    # 读取并解析
    try:
        with open(bundle_path, 'rb') as f:
            bundle_data = f.read()

        bundle = json.loads(bundle_data.decode('utf-8'))

        if bundle.get('version') != 1:
            logger.error(f'[SSH配发] 不支持的密钥包版本: {bundle.get("version")}')
            return False

        encrypted_priv = base64.b64decode(bundle['encrypted_priv'])
        public_key = bundle.get('public_key', '').encode('utf-8') if bundle.get('public_key') else b''

    except Exception as e:
        logger.error(f'[SSH配发] 解析密钥包失败: {e}')
        return False

    # 解密私钥
    try:
        from cryptography.fernet import Fernet
        fernet_key = _derive_fernet_key()
        fernet = Fernet(fernet_key)
        private_key_data = fernet.decrypt(encrypted_priv)
    except Exception as e:
        logger.error(f'[SSH配发] 解密私钥失败: {e}')
        return False

    # 部署到注册表
    if store_ssh_key(private_key_data, public_key):
        logger.info('[SSH配发] SSH 密钥已成功部署到注册表（DPAPI 加密）')
        # 安全删除密钥包
        _secure_delete(bundle_path)
        return True
    else:
        logger.error('[SSH配发] 部署到注册表失败')
        return False


if __name__ == '__main__':
    # 独立运行模式（供安装程序自定义动作调用）
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    print('[SSH配发] 开始部署...')
    if decrypt_and_deploy():
        print('[SSH配发] 部署成功！')
        sys.exit(0)
    else:
        print('[SSH配发] 部署失败或无需部署')
        sys.exit(1)
