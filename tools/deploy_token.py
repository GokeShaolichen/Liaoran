# -*- coding: utf-8 -*-
"""
API Token 配发工具 - 部署阶段（首次运行时自动调用）

功能：
  1. 查找应用目录下的加密 Token 包 token_bundle.bin
  2. 解密获取 GitCode / Gitee API Token
  3. 调用 token_registry.store_token() 存储到注册表（DPAPI 加密）
  4. 安全删除 Token 包文件（部署完成后不再需要）

此脚本可被两种方式调用：
  a) 应用首次运行时自动调用（由 main.py 中的 _auto_deploy_token() 触发）
  b) 安装程序自定义动作调用（Advanced Installer Custom Action）

安全说明：
  - 解密后的 Token 仅在内存中停留极短时间，立即写入注册表（DPAPI 加密）
  - Token 包文件部署后安全删除（覆写 + 删除）
  - 不产生任何明文 Token 文件
"""

import os
import sys
import json
import base64
import hashlib
import logging

# 复用 prepare_token.py 中的密钥派生逻辑（保持一致）
_SALT = b'LiaoranToken2024_GokeShaolichen_DeployToken_v1'
_KEY_MATERIAL = b'l1aoran_token_deploy_key_a3b7c9d2e5f8'

logger = logging.getLogger('Liaoran')


def _derive_fernet_key() -> bytes:
    """从内置盐值派生 Fernet 密钥（与 prepare_token.py 一致）"""
    raw = hashlib.pbkdf2_hmac('sha256', _KEY_MATERIAL, _SALT, iterations=100000, dklen=32)
    return base64.urlsafe_b64encode(raw)


def _find_token_bundle():
    """
    查找加密 Token 包文件。

    搜索顺序：
      1. 打包环境：sys._MEIPASS / 可执行文件同目录下的 assets/token_bundle.bin
      2. 开发环境：项目根目录下的 assets/token_bundle.bin

    Returns:
        Token 包文件路径，未找到返回 None
    """
    candidates = []

    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
        candidates.append(os.path.join(base, 'assets', 'token_bundle.bin'))
        candidates.append(os.path.join(base, '_internal', 'assets', 'token_bundle.bin'))
        meipass = getattr(sys, '_MEIPASS', None)
        if meipass:
            candidates.append(os.path.join(meipass, 'assets', 'token_bundle.bin'))
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(script_dir)
        candidates.append(os.path.join(project_root, 'assets', 'token_bundle.bin'))
        candidates.append(os.path.join(os.getcwd(), 'assets', 'token_bundle.bin'))

    for path in candidates:
        if os.path.exists(path):
            return path

    return None


def _secure_delete(filepath):
    """安全删除文件（覆写随机数据后删除）"""
    try:
        if os.path.exists(filepath):
            size = os.path.getsize(filepath)
            with open(filepath, 'wb') as f:
                f.write(os.urandom(size))
            os.remove(filepath)
            logger.info(f'[Token配发] Token包已安全删除: {filepath}')
    except Exception as e:
        logger.warning(f'[Token配发] 安全删除失败: {e}')
        try:
            os.remove(filepath)
        except Exception:
            pass


def decrypt_and_deploy() -> bool:
    """
    解密 Token 包并部署到注册表。

    流程：
      1. 查找 Token 包文件
      2. 解析 JSON、解密各平台 Token
      3. 调用 token_registry.store_token() 存储到注册表
      4. 安全删除 Token 包文件

    Returns:
        True 表示部署成功，False 表示失败或无需部署
    """
    try:
        from utils.token_registry import store_token, has_token, load_token
    except ImportError:
        logger.warning('[Token配发] 无法导入 token_registry 模块')
        return False

    # 查找 Token 包
    bundle_path = _find_token_bundle()
    if not bundle_path:
        logger.debug('[Token配发] 未找到 Token 包文件，跳过自动部署')
        return False

    logger.info(f'[Token配发] 发现 Token 包: {bundle_path}')

    # 读取并解析
    try:
        with open(bundle_path, 'rb') as f:
            bundle_data = f.read()

        bundle = json.loads(bundle_data.decode('utf-8'))

        if bundle.get('version') != 1:
            logger.error(f'[Token配发] 不支持的 Token 包版本: {bundle.get("version")}')
            return False

        encrypted_tokens = bundle.get('tokens', {})
        if not encrypted_tokens:
            logger.warning('[Token配发] Token 包中无 Token 数据')
            return False

    except Exception as e:
        logger.error(f'[Token配发] 解析 Token 包失败: {e}')
        return False

    # 解密并部署
    try:
        from cryptography.fernet import Fernet
        fernet_key = _derive_fernet_key()
        fernet = Fernet(fernet_key)

        deployed = 0
        for platform, encrypted_b64 in encrypted_tokens.items():
            # 如果该平台已有 Token，跳过（不覆盖用户自行配置的 Token）
            if has_token(platform):
                logger.debug(f'[Token配发] {platform} Token 已存在，跳过')
                deployed += 1
                continue

            try:
                encrypted_data = base64.b64decode(encrypted_b64)
                token = fernet.decrypt(encrypted_data).decode('utf-8')
                if store_token(platform, token):
                    logger.info(f'[Token配发] {platform} Token 已部署到注册表（DPAPI 加密）')
                    deployed += 1
                else:
                    logger.error(f'[Token配发] {platform} Token 存储失败')
            except Exception as e:
                logger.error(f'[Token配发] {platform} Token 解密失败: {e}')

    except ImportError:
        logger.error('[Token配发] cryptography 库不可用，无法解密')
        return False
    except Exception as e:
        logger.error(f'[Token配发] 解密失败: {e}')
        return False

    if deployed > 0:
        # 安全删除 Token 包
        _secure_delete(bundle_path)
        logger.info(f'[Token配发] 部署完成，{deployed} 个平台 Token 已就绪')
        return True
    else:
        return False


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )

    print('[Token配发] 开始部署...')
    if decrypt_and_deploy():
        print('[Token配发] 部署成功！')
        sys.exit(0)
    else:
        print('[Token配发] 部署失败或无需部署')
        sys.exit(1)
