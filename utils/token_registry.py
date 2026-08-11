# -*- coding: utf-8 -*-
r"""
API Token 注册表管理模块

安全策略：
  - GitCode / Gitee 平台的 API 访问令牌（Personal Access Token）存储在
    Windows 注册表 HKCU\Software\Liaoran\Token 下
  - 使用 DPAPI（CryptProtectData）加密，绑定当前 Windows 用户账户
  - 令牌以 UTF-8 编码转为字节后加密，注册表中仅保存 DPAPI 加密二进制值
  - 只有同一用户在同一机器上才能解密，换用户/换机器均无法读取
  - 不在磁盘留持久文件，不上云，不进代码

依赖：
  - ctypes（Python 标准库，调用 Windows DPAPI）
  - winreg（Python 标准库，Windows 注册表操作）
  - logging / sys（Python 标准库）
  - 无需安装任何第三方库

平台支持：
  - Windows：完整功能（DPAPI 加密 + 注册表存储）
  - 非 Windows：模块可正常导入，所有函数返回 None / False，便于跨平台开发调试
"""

import sys
import logging

logger = logging.getLogger('Liaoran')

# 注册表路径
_REG_KEY_PATH = r"Software\Liaoran\Token"

# 平台名称到注册表值名的映射（注册表值名使用首字母大写形式）
_PLATFORM_MAP = {
    'gitcode': 'GitCode',
    'gitee': 'Gitee',
}


def _normalize_platform(platform: str) -> str:
    """
    将平台名称归一化为注册表值名。

    Args:
        platform: 平台标识（'gitcode' / 'gitee'，大小写不敏感）

    Returns:
        注册表值名（'GitCode' / 'Gitee'），无效平台返回空字符串
    """
    if not platform or not isinstance(platform, str):
        return ''
    return _PLATFORM_MAP.get(platform.strip().lower(), '')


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

def store_token(platform: str, token: str) -> bool:
    """
    将 API 令牌存储到注册表（DPAPI 加密）。

    令牌字符串经 UTF-8 编码后由 DPAPI 加密，以 REG_BINARY 形式写入
    HKCU\\Software\\Liaoran\\Token 下的对应值名（GitCode / Gitee）。
    加密结果绑定当前 Windows 用户账户，仅同一用户在同一机器可解密。

    Args:
        platform: 平台标识，'gitcode' 或 'gitee'（大小写不敏感）
        token:    API 访问令牌明文字符串

    Returns:
        True 表示存储成功；False 表示失败或非 Windows 平台
    """
    if sys.platform != 'win32':
        logger.warning('[Token注册表] 非 Windows 平台，跳过注册表存储')
        return False

    value_name = _normalize_platform(platform)
    if not value_name:
        logger.warning(f'[Token注册表] 不支持的平台: {platform!r}（仅支持 gitcode / gitee）')
        return False

    if not token:
        logger.warning(f'[Token注册表] 令牌为空，拒绝存储（平台: {value_name}）')
        return False

    try:
        import winreg
        encrypted = _dpapi_encrypt(token.encode('utf-8'))
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, _REG_KEY_PATH)
        try:
            winreg.SetValueEx(key, value_name, 0, winreg.REG_BINARY, encrypted)
            logger.info(f'[Token注册表] {value_name} 令牌已加密存储到注册表（DPAPI）')
            return True
        finally:
            winreg.CloseKey(key)
    except Exception as e:
        logger.error(f'[Token注册表] 存储 {value_name} 令牌失败: {type(e).__name__}: {e}')
        return False


def load_token(platform: str):
    """
    从注册表读取并解密 API 令牌。

    从 HKCU\\Software\\Liaoran\\Token 读取对应平台（GitCode / Gitee）的
    DPAPI 加密二进制值，解密后以 UTF-8 字符串返回。

    Args:
        platform: 平台标识，'gitcode' 或 'gitee'（大小写不敏感）

    Returns:
        令牌明文字符串；未存储、解密失败或非 Windows 平台时返回 None
    """
    if sys.platform != 'win32':
        return None

    value_name = _normalize_platform(platform)
    if not value_name:
        logger.debug(f'[Token注册表] 不支持的平台: {platform!r}（仅支持 gitcode / gitee）')
        return None

    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_KEY_PATH, 0, winreg.KEY_READ)
        try:
            encrypted, _ = winreg.QueryValueEx(key, value_name)
            winreg.CloseKey(key)
        except FileNotFoundError:
            winreg.CloseKey(key)
            return None
        decrypted = _dpapi_decrypt(bytes(encrypted))
        return decrypted.decode('utf-8')
    except FileNotFoundError:
        return None
    except Exception as e:
        logger.warning(f'[Token注册表] 读取 {value_name} 令牌失败: {type(e).__name__}: {e}')
        return None


def has_token(platform: str) -> bool:
    """
    检查注册表中是否已存储指定平台的 API 令牌。

    仅检查注册表值是否存在，不解密令牌内容。

    Args:
        platform: 平台标识，'gitcode' 或 'gitee'（大小写不敏感）

    Returns:
        True 表示已存储；False 表示未存储、平台无效或非 Windows 平台
    """
    if sys.platform != 'win32':
        return False

    value_name = _normalize_platform(platform)
    if not value_name:
        return False

    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_KEY_PATH, 0, winreg.KEY_READ)
        try:
            winreg.QueryValueEx(key, value_name)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            winreg.CloseKey(key)
            return False
    except FileNotFoundError:
        return False
    except Exception:
        return False


def delete_token(platform: str) -> bool:
    """
    从注册表删除指定平台的 API 令牌（用于令牌吊销 / 切换账户）。

    仅删除对应平台的注册表值，不影响其他平台令牌。

    Args:
        platform: 平台标识，'gitcode' 或 'gitee'（大小写不敏感）

    Returns:
        True 表示删除成功；False 表示未存储、平台无效或非 Windows 平台
    """
    if sys.platform != 'win32':
        return False

    value_name = _normalize_platform(platform)
    if not value_name:
        logger.warning(f'[Token注册表] 不支持的平台: {platform!r}（仅支持 gitcode / gitee）')
        return False

    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _REG_KEY_PATH, 0, winreg.KEY_WRITE)
        try:
            winreg.DeleteValue(key, value_name)
            winreg.CloseKey(key)
            logger.info(f'[Token注册表] {value_name} 令牌已从注册表删除')
            return True
        except FileNotFoundError:
            winreg.CloseKey(key)
            return False
    except FileNotFoundError:
        return False
    except Exception as e:
        logger.warning(f'[Token注册表] 删除 {value_name} 令牌失败: {type(e).__name__}: {e}')
        return False


def get_token_for_platform(platform: str):
    """
    获取指定平台的 API 令牌（load_token 的大小写不敏感别名）。

    供上层业务调用：传入任意大小写的平台名称，返回解密后的令牌字符串。
    与 load_token 行为完全一致，仅为提供更语义化的调用入口。

    Args:
        platform: 平台标识，'gitcode' 或 'gitee'（大小写不敏感）

    Returns:
        令牌明文字符串；未存储、解密失败或非 Windows 平台时返回 None
    """
    return load_token(platform)


if __name__ == '__main__':
    # 自测：store / has / load / delete 全流程
    logging.basicConfig(level=logging.DEBUG,
                        format='%(levelname)s %(name)s: %(message)s')

    test_platform = 'gitcode'
    test_token = 'glpat-test-1234567890abcdef'

    print(f'== 平台: {test_platform} ==')
    print(f'存储前 has_token: {has_token(test_platform)}')
    print(f'存储前 load_token: {load_token(test_platform)}')

    ok = store_token(test_platform, test_token)
    print(f'store_token 返回: {ok}')

    print(f'存储后 has_token: {has_token(test_platform)}')
    loaded = load_token(test_platform)
    print(f'存储后 load_token: {loaded!r}')
    print(f'令牌一致: {loaded == test_token}')

    alias = get_token_for_platform('GitCode')
    print(f'get_token_for_platform("GitCode"): {alias!r}')

    ok = delete_token(test_platform)
    print(f'delete_token 返回: {ok}')
    print(f'删除后 has_token: {has_token(test_platform)}')
    print(f'删除后 load_token: {load_token(test_platform)}')
