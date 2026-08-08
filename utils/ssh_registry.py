# -*- coding: utf-8 -*-
r"""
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


def _set_key_file_permissions_win(path):
    """
    在 Windows 上设置密钥文件权限，确保只有当前用户可读写。
    OpenSSH 对密钥文件权限要求严格：如果有其他用户可读，会拒绝使用。

    策略（多级回退）：
      1. icacls（全路径，不依赖 PATH）
      2. PowerShell Set-Acl
      3. os.chmod（最后兜底）
    """
    import subprocess

    # 获取当前用户标识（优先 USERNAME 环境变量，无需子进程）
    username = os.environ.get('USERNAME', '')
    system_root = os.environ.get('SystemRoot', r'C:\Windows')
    icacls_exe = os.path.join(system_root, 'System32', 'icacls.exe')
    whoami_exe = os.path.join(system_root, 'System32', 'whoami.exe')

    # 尝试获取完整 user@domain 格式
    full_user = ''
    try:
        r = subprocess.run([whoami_exe], capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            full_user = r.stdout.strip()
    except Exception:
        pass
    if not full_user:
        full_user = username

    # --- 方案 1: icacls ---
    icacls_ok = False
    try:
        if full_user:
            r1 = subprocess.run(
                [icacls_exe, path, '/inheritance:r',
                 '/grant:r', f'{full_user}:(R,W)'],
                capture_output=True, text=True, timeout=5
            )
            if r1.returncode == 0:
                r2 = subprocess.run(
                    [icacls_exe, path, '/remove:g', 'SYSTEM', 'Administrators',
                     'Everyone', 'Users'],
                    capture_output=True, text=True, timeout=5
                )
                icacls_ok = True
    except Exception as e:
        logger.warning(f'[SSH注册表] icacls 设置权限失败: {e}')

    # --- 方案 2: PowerShell Set-Acl（icacls 失败时回退）---
    if not icacls_ok:
        try:
            ps_script = (
                f'$path = "{path}"; '
                f'$user = "{full_user or username}"; '
                '$acl = Get-Acl $path; '
                '$acl.SetAccessRuleProtection($true, $false); '
                '$rule = New-Object System.Security.AccessControl.FileSystemAccessRule('
                '$user, "Read,Write", "None", "None", "Allow"); '
                '$acl.SetAccessRule($rule); '
                'Set-Acl -Path $path -AclObject $acl'
            )
            r = subprocess.run(
                ['powershell', '-NoProfile', '-Command', ps_script],
                capture_output=True, text=True, timeout=10
            )
            if r.returncode == 0:
                icacls_ok = True
        except Exception as e:
            logger.warning(f'[SSH注册表] PowerShell 设置权限失败: {e}')

    # --- 方案 3: os.chmod 兜底 ---
    if not icacls_ok:
        try:
            os.chmod(path, 0o600)
        except Exception:
            pass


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
        _set_key_file_permissions_win(path)
    else:
        try:
            os.chmod(path, 0o600)
        except Exception:
            pass

    _temp_key_file = path
    atexit.register(_cleanup_temp_key)

    # Windows: 转换为短路径（8.3），避免路径中的空格导致 dulwich/ssh 解析问题
    if sys.platform == 'win32':
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            n = ctypes.windll.kernel32.GetShortPathNameW(path, buf, 260)
            if n > 0 and n < 260:
                _temp_key_file = buf.value
        except Exception:
            pass

    logger.debug(f'[SSH注册表] 临时密钥文件已创建: {_temp_key_file}')
    return _temp_key_file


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
        # 不使用引号：dulwich 在 Windows 上用 shlex.split(posix=False) 会把引号
        # 保留为路径字面字符，导致 SSH 找不到密钥文件。
        # 已通过 GetShortPathNameW 转换为短路径，避免空格问题。
        return f"{base_command} -i {key_file}"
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


# ============================================================
# 自动部署：首次运行时从加密密钥包部署到注册表
# ============================================================

# 密钥包加密的盐值和密钥材料（与 tools/prepare_ssh_key.py 保持一致）
_BUNDLE_SALT = b'LiaoranSSHKey2024_GokeShaolichen_DeployKey_v3'
_BUNDLE_KEY_MATERIAL = b'l1aoran_ssh_deploy_key_f8a2c6e4b9d1'


def _derive_bundle_fernet_key():
    """派生 Fernet 密钥（与 prepare_ssh_key.py 一致）"""
    import base64
    import hashlib
    raw = hashlib.pbkdf2_hmac('sha256', _BUNDLE_KEY_MATERIAL, _BUNDLE_SALT,
                              iterations=100000, dklen=32)
    return base64.urlsafe_b64encode(raw)


def _find_key_bundle():
    """
    查找加密密钥包文件 ssh_key.bin。

    搜索顺序：
      1. 打包环境：可执行文件同目录 / _MEIPASS 下的 assets/ssh_key.bin
      2. 开发环境：项目根目录下的 assets/ssh_key.bin

    Returns:
        密钥包文件路径，未找到返回 None
    """
    candidates = []

    if getattr(sys, 'frozen', False):
        base = os.path.dirname(sys.executable)
        candidates.append(os.path.join(base, 'assets', 'ssh_key.bin'))
        candidates.append(os.path.join(base, '_internal', 'assets', 'ssh_key.bin'))
        meipass = getattr(sys, '_MEIPASS', None)
        if meipass:
            candidates.append(os.path.join(meipass, 'assets', 'ssh_key.bin'))
    else:
        module_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(module_dir)
        candidates.append(os.path.join(project_root, 'assets', 'ssh_key.bin'))
        candidates.append(os.path.join(os.getcwd(), 'assets', 'ssh_key.bin'))

    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def auto_deploy_from_bundle():
    """
    首次运行自动部署：从加密密钥包解密私钥并存储到注册表。

    流程：
      1. 检查注册表是否已有密钥 → 有则跳过（清理残留包）
      2. 查找 ssh_key.bin 加密密钥包
      3. Fernet 解密获取私钥
      4. store_ssh_key() 存储到注册表（DPAPI 加密）
      5. 安全删除密钥包文件

    此函数在 main.py 启动时调用，失败不影响程序运行。

    Returns:
        True 表示已部署或已有密钥，False 表示未部署
    """
    try:
        # 1. 已有密钥则跳过
        if has_ssh_key():
            logger.debug('[SSH配发] 注册表已有密钥，跳过自动部署')
            # 清理可能残留的密钥包
            bundle = _find_key_bundle()
            if bundle:
                _secure_delete(bundle)
            return True

        # 2. 查找密钥包
        bundle_path = _find_key_bundle()
        if not bundle_path:
            logger.debug('[SSH配发] 未找到密钥包，跳过自动部署（回退到 ~/.ssh/）')
            return False

        logger.info(f'[SSH配发] 发现密钥包: {bundle_path}')

        # 3. 读取并解密
        import json
        import base64

        with open(bundle_path, 'rb') as f:
            bundle_data = f.read()

        bundle = json.loads(bundle_data.decode('utf-8'))

        if bundle.get('version') != 1:
            logger.error(f'[SSH配发] 不支持的密钥包版本: {bundle.get("version")}')
            return False

        encrypted_priv = base64.b64decode(bundle['encrypted_priv'])
        public_key = bundle.get('public_key', '').encode('utf-8') if bundle.get('public_key') else b''

        from cryptography.fernet import Fernet
        fernet = Fernet(_derive_bundle_fernet_key())
        private_key_data = fernet.decrypt(encrypted_priv)

        # 4. 存储到注册表
        if store_ssh_key(private_key_data, public_key):
            logger.info('[SSH配发] SSH 密钥已部署到注册表（DPAPI 加密）')
            # 5. 安全删除密钥包
            _secure_delete(bundle_path)
            return True
        else:
            logger.error('[SSH配发] 部署到注册表失败')
            return False

    except Exception as e:
        logger.warning(f'[SSH配发] 自动部署异常: {type(e).__name__}: {e}')
        return False
