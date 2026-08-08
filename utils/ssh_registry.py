# -*- coding: utf-8 -*-
"""
SSH 密钥注册表管理模块

安全策略：
  - 私钥存储在 Windows 注册表 HKCU\Software\Liaoran\SSH 下
  - 使用 DPAPI（CryptProtectData）加密，绑定当前 Windows 用户账户
  - 运行时解密到临时文件供 SSH 客户端使用，退出时自动安全删除
  - 不在磁盘留持久文件，不上云，不进代码

依赖：
  - ctypes（Python 标准库，调用 Windows DPAPI）
  - winreg（Python 标准库，Windows 注册表操作）
  - 无需安装任何第三方库
"""

import os
import sys
import atexit
import logging

logger = logging.getLogger('Liaoran')

# 注册表路径
_REG_KEY_PATH = r"Software\Liaoran\SSH"
_REG_KEY_NAME = "PrivateKey"      # DPAPI 加密的私钥
_REG_PUB_NAME = "PublicKey"       # 明文公钥（公钥不敏感）

# 临时密钥文件路径（全局，atexit 时清理）
_temp_key_file = None


# ============================================================
# DPAPI 加解密（通过 ctypes 调用 Windows API，无需 pywin32）
# ============================================================

if sys.platform == 'win32':
    import ctypes
    from ctypes import wintypes

    class _DATA_BLOB(ctypes.Structure):
        _fields_ = [
            ("cbData", wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_char)),
        ]

    def _dpapi_encrypt(data: bytes) -> bytes:
        """使用 DPAPI 加密数据（绑定当前 Windows 用户）"""
        if not data:
            return b''
        blob_in = _DATA_BLOB(len(data), ctypes.cast(
            ctypes.create_string_buffer(data, len(data)),
            ctypes.POINTER(ctypes.c_char)
        ))
        blob_out = _DATA_BLOB()
        if not ctypes.windll.crypt32.CryptProtectData(
            ctypes.byref(blob_in), None, None, None, None,
            0, ctypes.byref(blob_out)
        ):
            raise OSError('DPAPI CryptProtectData 失败')
        try:
            encrypted = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(blob_out.pbData)
        return encrypted

    def _dpapi_decrypt(data: bytes) -> bytes:
        """使用 DPAPI 解密数据"""
        if not data:
            return b''
        blob_in = _DATA_BLOB(len(data), ctypes.cast(
            ctypes.create_string_buffer(data, len(data)),
            ctypes.POINTER(ctypes.c_char)
        ))
        blob_out = _DATA_BLOB()
        if not ctypes.windll.crypt32.CryptUnprotectData(
            ctypes.byref(blob_in), None, None, None, None,
            0, ctypes.byref(blob_out)
        ):
            raise OSError('DPAPI CryptUnprotectData 失败（可能不是同一用户/机器）')
        try:
            decrypted = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        finally:
            ctypes.windll.kernel32.LocalFree(blob_out.pbData)
        return decrypted
else:
    # 非 Windows 平台：不加密，直接返回原始数据（仅开发调试用）
    def _dpapi_encrypt(data: bytes) -> bytes:
        return data

    def _dpapi_decrypt(data: bytes) -> bytes:
        return data


# ============================================================
# 注册表读写
# ============================================================

def _open_reg_key(create=False):
    """打开或创建注册表键"""
    import winreg
    access = winreg.KEY_READ
    if create:
        access = winreg.KEY_WRITE
    try:
        return winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_KEY_PATH, 0, access)
    except FileNotFoundError:
        if create:
            return winreg.CreateKey(winreg.HKEY_CURRENT_USER, _REG_KEY_PATH)
        raise


def store_ssh_key(private_key_data: bytes, public_key_data: bytes = b''):
    """
    将 SSH 私钥存储到注册表（DPAPI 加密）。

    Args:
        private_key_data: 私钥内容（PEM 格式字节串）
        public_key_data: 公钥内容（可选，明文存储）

    Returns:
        True 表示成功
    """
    if sys.platform != 'win32':
        logger.warning('[SSH注册表] 非 Windows 平台，跳过注册表存储')
        return False

    try:
        import winreg
        encrypted = _dpapi_encrypt(private_key_data)
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, _REG_KEY_PATH)
        try:
            winreg.SetValueEx(key, _REG_KEY_NAME, 0, winreg.REG_BINARY, encrypted)
            if public_key_data:
                winreg.SetValueEx(key, _REG_PUB_NAME, 0, winreg.REG_SZ,
                                  public_key_data.decode('utf-8', errors='ignore'))
            logger.info('[SSH注册表] 私钥已加密存储到注册表（DPAPI）')
            return True
        finally:
            winreg.CloseKey(key)
    except Exception as e:
        logger.error(f'[SSH注册表] 存储私钥失败: {type(e).__name__}: {e}')
        return False


def load_ssh_key() -> bytes:
    """
    从注册表读取并解密 SSH 私钥。

    Returns:
        私钥内容（PEM 格式字节串），失败返回 None
    """
    if sys.platform != 'win32':
        return None

    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_KEY_PATH, 0, winreg.KEY_READ)
        try:
            encrypted, _ = winreg.QueryValueEx(key, _REG_KEY_NAME)
            winreg.CloseKey(key)
        except FileNotFoundError:
            winreg.CloseKey(key)
            return None
        return _dpapi_decrypt(bytes(encrypted))
    except FileNotFoundError:
        return None
    except Exception as e:
        logger.warning(f'[SSH注册表] 读取私钥失败: {type(e).__name__}: {e}')
        return None


def has_ssh_key() -> bool:
    """检查注册表中是否已存储 SSH 私钥"""
    if sys.platform != 'win32':
        return False
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_KEY_PATH, 0, winreg.KEY_READ)
        try:
            winreg.QueryValueEx(key, _REG_KEY_NAME)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            winreg.CloseKey(key)
            return False
    except FileNotFoundError:
        return False
    except Exception:
        return False


def delete_ssh_key():
    """从注册表删除 SSH 密钥（吊销用）"""
    if sys.platform != 'win32':
        return False
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_KEY_PATH, 0, winreg.KEY_WRITE)
        try:
            winreg.DeleteValue(key, _REG_KEY_NAME)
            try:
                winreg.DeleteValue(key, _REG_PUB_NAME)
            except FileNotFoundError:
                pass
            winreg.CloseKey(key)
            logger.info('[SSH注册表] 私钥已从注册表删除')
            return True
        except FileNotFoundError:
            winreg.CloseKey(key)
            return False
    except FileNotFoundError:
        return False
    except Exception as e:
        logger.warning(f'[SSH注册表] 删除私钥失败: {type(e).__name__}: {e}')
        return False


# ============================================================
# 临时密钥文件管理
# ============================================================

def _secure_delete(filepath):
    """安全删除文件（覆写后删除）"""
    try:
        if os.path.exists(filepath):
            # 覆写为随机数据
            size = os.path.getsize(filepath)
            with open(filepath, 'wb') as f:
                f.write(os.urandom(size))
            os.remove(filepath)
    except Exception:
        try:
            os.remove(filepath)
        except Exception:
            pass


def _cleanup_temp_key():
    """清理临时密钥文件（atexit 回调）"""
    global _temp_key_file
    if _temp_key_file:
        _secure_delete(_temp_key_file)
        _temp_key_file = None


def get_ssh_key_file() -> str:
    """
    获取用于 SSH 操作的临时密钥文件路径。

    首次调用时从注册表解密私钥，写入临时文件（设置权限），
    后续调用复用同一文件。程序退出时通过 atexit 自动安全删除。

    Returns:
        临时密钥文件路径，失败返回 None
    """
    global _temp_key_file

    if _temp_key_file and os.path.exists(_temp_key_file):
        return _temp_key_file

    key_data = load_ssh_key()
    if not key_data:
        return None

    # 创建临时文件
    import tempfile
    fd, path = tempfile.mkstemp(suffix='_key', prefix='liaoran_ssh_')
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(key_data)
    except Exception as e:
        logger.error(f'[SSH注册表] 写入临时密钥文件失败: {e}')
        _secure_delete(path)
        return None

    # 设置文件权限（仅当前用户可读写）
    if sys.platform == 'win32':
        try:
            import subprocess
            username = os.environ.get('USERNAME', '')
            if username:
                subprocess.run(
                    ['icacls', path, '/inheritance:r',
                     f'/grant:r', f'{username}:(R)'],
                    capture_output=True, timeout=5
                )
        except Exception:
            pass
    else:
        try:
            os.chmod(path, 0o600)
        except Exception:
            pass

    _temp_key_file = path
    atexit.register(_cleanup_temp_key)

    logger.debug(f'[SSH注册表] 临时密钥文件已创建: {path}')
    return path


def get_ssh_command(base_command: str = None) -> str:
    """
    构建包含注册表密钥的 SSH 命令。

    如果注册表中有密钥，返回带 -i 参数的 SSH 命令；
    否则返回原始命令（回退到 ~/.ssh/ 默认行为）。

    Args:
        base_command: 基础 SSH 命令（默认: ssh -o StrictHostKeyChecking=accept-new -o BatchMode=yes）

    Returns:
        完整的 SSH 命令字符串
    """
    if base_command is None:
        base_command = "ssh -o StrictHostKeyChecking=accept-new -o BatchMode=yes"

    key_file = get_ssh_key_file()
    if key_file:
        return f"{base_command} -i \"{key_file}\""
    return base_command


def setup_ssh_env():
    """
    配置 SSH 环境变量，使 dulwich / git / ssh 使用注册表中的密钥。

    设置 GIT_SSH_COMMAND 和 GIT_SSH 环境变量。
    """
    ssh_cmd = get_ssh_command()
    os.environ['GIT_SSH_COMMAND'] = ssh_cmd
    os.environ['GIT_SSH'] = ssh_cmd

    # Windows 下确保使用系统 OpenSSH 客户端
    if sys.platform == 'win32':
        system32 = os.path.join(os.environ.get('SystemRoot', r'C:\Windows'), 'System32')
        openssh = os.path.join(system32, 'OpenSSH')
        ssh_exe = os.path.join(openssh, 'ssh.exe')
        if os.path.exists(ssh_exe):
            if openssh not in os.environ.get('PATH', ''):
                os.environ['PATH'] = openssh + os.pathsep + os.environ.get('PATH', '')
        else:
            import shutil
            if not shutil.which('ssh'):
                logger.warning(
                    '[SSH注册表] 未找到 ssh.exe：写入操作不可用。'
                    '请通过「设置 > 应用 > 可选功能」安装 OpenSSH 客户端。'
                )

    key_file = get_ssh_key_file()
    if key_file:
        logger.info('[SSH注册表] SSH 环境已配置（使用注册表密钥）')
    else:
        logger.debug('[SSH注册表] 注册表无密钥，回退到 ~/.ssh/ 默认行为')

    return ssh_cmd


def deploy_key(private_key_path: str, public_key_path: str = None):
    """
    将密钥文件部署到注册表（供安装脚本/部署工具调用）。

    Args:
        private_key_path: 私钥文件路径
        public_key_path: 公钥文件路径（可选）

    Returns:
        True 表示成功
    """
    try:
        with open(private_key_path, 'rb') as f:
            priv_data = f.read()
        pub_data = b''
        if public_key_path and os.path.exists(public_key_path):
            with open(public_key_path, 'rb') as f:
                pub_data = f.read()

        if store_ssh_key(priv_data, pub_data):
            logger.info('[SSH注册表] 密钥部署成功')
            # 安全删除源文件
            _secure_delete(private_key_path)
            return True
        return False
    except Exception as e:
        logger.error(f'[SSH注册表] 部署密钥失败: {e}')
        return False
