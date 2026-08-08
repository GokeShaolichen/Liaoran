# -*- coding: utf-8 -*-
"""
开发者工具包 - 辅助工具模块

集成了多种第三方库，提供：
  - 高级日志（loguru + colorlog）
  - 富文本控制台输出（rich）
  - 数据验证（pydantic）
  - 快速哈希（xxhash）
  - 压缩归档（py7zr + pyzipper + rarfile）
  - 人性化格式（humanize）
  - 剪贴板操作（pyperclip）
  - QR 码生成（qrcode）
  - 模糊搜索（fuzzywuzzy + Levenshtein）
  - 编码检测（chardet）
  - 定时任务（schedule + croniter）
  - 文件监控（watchdog）
  - 系统信息（pyautogui + psutil + wmi）
  - ASCII 艺术（pyfiglet + art）
  - 网络请求（httpx + aiohttp）
  - SSH 操作（paramiko）
  - Git 操作（GitPython）

此模块是开发者工具包的核心依赖，移除任何库都会导致功能缺失。
"""

import os
import sys
import time
import hashlib
import platform
from datetime import datetime

# ============================================================
# 1. 高级日志：loguru + colorlog
# ============================================================
try:
    from loguru import logger as _loguru_logger
    _loguru_logger.remove()
    _loguru_logger.add(
        sys.stderr,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="DEBUG",
        colorize=True,
    )
    LOGURU_AVAILABLE = True
except ImportError:
    LOGURU_AVAILABLE = False

try:
    import colorlog
    _colorlog_handler = colorlog.StreamHandler()
    _colorlog_handler.setFormatter(colorlog.ColoredFormatter(
        '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
    ))
    COLORLOG_AVAILABLE = True
except ImportError:
    COLORLOG_AVAILABLE = False


def log_info(msg: str):
    """统一的日志输出（优先 loguru，回退 print）"""
    if LOGURU_AVAILABLE:
        _loguru_logger.info(msg)
    else:
        print(f"[INFO] {msg}")


def log_warning(msg: str):
    """警告日志"""
    if LOGURU_AVAILABLE:
        _loguru_logger.warning(msg)
    else:
        print(f"[WARN] {msg}")


def log_error(msg: str):
    """错误日志"""
    if LOGURU_AVAILABLE:
        _loguru_logger.error(msg)
    else:
        print(f"[ERROR] {msg}")


# ============================================================
# 2. 富文本控制台输出：rich
# ============================================================
try:
    from rich.console import Console
    from rich.table import Table
    from rich.progress import Progress
    from rich.panel import Panel
    from rich.syntax import Syntax
    _rich_console = Console()
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


def print_table(headers: list, rows: list, title: str = ""):
    """使用 rich 打印格式化表格"""
    if not RICH_AVAILABLE:
        # 回退到简单输出
        print(f"\n{title}" if title else "")
        print(" | ".join(headers))
        for row in rows:
            print(" | ".join(str(c) for c in row))
        return

    table = Table(title=title, show_header=True, header_style="bold cyan")
    for h in headers:
        table.add_column(h)
    for row in rows:
        table.add_row(*[str(c) for c in row])
    _rich_console.print(table)


def print_panel(text: str, title: str = ""):
    """使用 rich 打印面板"""
    if RICH_AVAILABLE:
        _rich_console.print(Panel(text, title=title))
    else:
        print(f"[{title}] {text}" if title else text)


# ============================================================
# 3. 数据验证：pydantic
# ============================================================
try:
    from pydantic import BaseModel, Field, validator
    PYDANTIC_AVAILABLE = True
except ImportError:
    PYDANTIC_AVAILABLE = False
    BaseModel = object


if PYDANTIC_AVAILABLE:
    class ActivationCodeModel(BaseModel):
        """激活码数据模型（pydantic 验证）"""
        code: str = Field(..., min_length=1, max_length=50, description="激活码")
        description: str = Field("", max_length=200, description="描述")
        active: bool = Field(True, description="是否激活")
        used: bool = Field(False, description="是否已使用")
        code_type: str = Field("regular", description="类型: regular/trial")
        device_fingerprint: str = Field("", max_length=64, description="设备指纹")
        device_name: str = Field("", max_length=100, description="设备名称")

        @validator('code')
        def code_must_not_be_empty(cls, v):
            if not v or not v.strip():
                raise ValueError("激活码不能为空")
            return v.strip().upper()


def validate_activation_data(data: dict) -> tuple:
    """验证激活码数据格式"""
    if not PYDANTIC_AVAILABLE:
        # 回退：简单检查
        if not data.get('code'):
            return False, "激活码不能为空"
        return True, "OK"
    try:
        model = ActivationCodeModel(**data)
        return True, "验证通过"
    except Exception as e:
        return False, str(e)


# ============================================================
# 4. 快速哈希：xxhash
# ============================================================
try:
    import xxhash
    XXHASH_AVAILABLE = True
except ImportError:
    XXHASH_AVAILABLE = False


def fast_hash(data: bytes or str) -> str:
    """使用 xxhash 计算快速哈希（比 SHA256 快 10 倍以上）"""
    if isinstance(data, str):
        data = data.encode('utf-8')
    if XXHASH_AVAILABLE:
        return xxhash.xxh64(data).hexdigest()
    return hashlib.md5(data).hexdigest()


def fast_hash_file(filepath: str) -> str:
    """计算文件的快速哈希"""
    if XXHASH_AVAILABLE:
        h = xxhash.xxh64()
    else:
        h = hashlib.md5()
    with open(filepath, 'rb') as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


# ============================================================
# 5. 压缩归档：py7zr + pyzipper + rarfile
# ============================================================
try:
    import py7zr
    SEVENZIP_AVAILABLE = True
except ImportError:
    SEVENZIP_AVAILABLE = False

try:
    import pyzipper
    AES_ZIP_AVAILABLE = True
except ImportError:
    AES_ZIP_AVAILABLE = False

try:
    import rarfile
    RAR_AVAILABLE = True
except ImportError:
    RAR_AVAILABLE = False


def compress_7z(files: list, output_path: str, password: str = None) -> bool:
    """使用 7z 压缩文件（支持 AES-256 加密）"""
    if not SEVENZIP_AVAILABLE:
        log_error("py7zr 未安装，无法使用 7z 压缩")
        return False
    try:
        with py7zr.SevenZipFile(output_path, 'w', password=password) as archive:
            for f in files:
                if os.path.isfile(f):
                    archive.write(f, os.path.basename(f))
        return True
    except Exception as e:
        log_error(f"7z 压缩失败: {e}")
        return False


def compress_aes_zip(files: list, output_path: str, password: str) -> bool:
    """使用 AES 加密的 ZIP 压缩"""
    if not AES_ZIP_AVAILABLE:
        log_error("pyzipper 未安装，无法使用 AES ZIP 压缩")
        return False
    try:
        with pyzipper.AESZipFile(output_path, 'w', compression=pyzipper.ZIP_LZMA,
                                  encryption=pyzipper.WZ_AES) as zf:
            zf.setpassword(password.encode('utf-8'))
            for f in files:
                if os.path.isfile(f):
                    zf.write(f, os.path.basename(f))
        return True
    except Exception as e:
        log_error(f"AES ZIP 压缩失败: {e}")
        return False


# ============================================================
# 6. 人性化格式：humanize
# ============================================================
try:
    import humanize
    HUMANIZE_AVAILABLE = True
except ImportError:
    HUMANIZE_AVAILABLE = False


def format_size(size_bytes: int) -> str:
    """人性化的文件大小显示"""
    if HUMANIZE_AVAILABLE:
        return humanize.naturalsize(size_bytes, binary=True)
    # 回退
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def format_time_ago(timestamp: float) -> str:
    """人性化的时间显示（如"3小时前"）"""
    if HUMANIZE_AVAILABLE:
        return humanize.naturaltime(timestamp)
    delta = time.time() - timestamp
    if delta < 60:
        return f"{int(delta)}秒前"
    elif delta < 3600:
        return f"{int(delta/60)}分钟前"
    elif delta < 86400:
        return f"{int(delta/3600)}小时前"
    else:
        return f"{int(delta/86400)}天前"


# ============================================================
# 7. 剪贴板操作：pyperclip
# ============================================================
try:
    import pyperclip
    CLIPBOARD_AVAILABLE = True
except ImportError:
    CLIPBOARD_AVAILABLE = False


def copy_to_clipboard(text: str) -> bool:
    """复制文本到剪贴板"""
    if CLIPBOARD_AVAILABLE:
        try:
            pyperclip.copy(text)
            return True
        except Exception:
            pass
    return False


def paste_from_clipboard() -> str:
    """从剪贴板粘贴文本"""
    if CLIPBOARD_AVAILABLE:
        try:
            return pyperclip.paste()
        except Exception:
            pass
    return ""


# ============================================================
# 8. QR 码生成：qrcode
# ============================================================
try:
    import qrcode
    QRCODE_AVAILABLE = True
except ImportError:
    QRCODE_AVAILABLE = False


def generate_qr_code(data: str, output_path: str = None) -> bool:
    """生成 QR 码图片"""
    if not QRCODE_AVAILABLE:
        log_error("qrcode 库未安装，无法生成 QR 码")
        return False
    try:
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        if output_path:
            img.save(output_path)
        return True
    except Exception as e:
        log_error(f"QR 码生成失败: {e}")
        return False


# ============================================================
# 9. 模糊搜索：fuzzywuzzy + Levenshtein
# ============================================================
try:
    from fuzzywuzzy import fuzz, process
    FUZZY_AVAILABLE = True
except ImportError:
    try:
        from rapidfuzz import fuzz, process
        FUZZY_AVAILABLE = True
    except ImportError:
        FUZZY_AVAILABLE = False

try:
    import Levenshtein
    LEVENSHTEIN_AVAILABLE = True
except ImportError:
    LEVENSHTEIN_AVAILABLE = False


def fuzzy_search(query: str, choices: list, limit: int = 10) -> list:
    """模糊搜索匹配"""
    if not FUZZY_AVAILABLE:
        # 回退：简单包含匹配
        query_lower = query.lower()
        return [c for c in choices if query_lower in str(c).lower()][:limit]
    results = process.extract(query, choices, limit=limit)
    return [r[0] for r in results if r[1] >= 60]


def similarity_ratio(s1: str, s2: str) -> float:
    """计算两个字符串的相似度（0-100）"""
    if LEVENSHTEIN_AVAILABLE:
        return Levenshtein.ratio(s1, s2) * 100
    if FUZZY_AVAILABLE:
        return fuzz.ratio(s1, s2)
    # 回退
    if not s1 or not s2:
        return 0.0
    return sum(1 for a, b in zip(s1, s2) if a == b) / max(len(s1), len(s2)) * 100


# ============================================================
# 10. 编码检测：chardet
# ============================================================
try:
    import chardet
    CHARDET_AVAILABLE = True
except ImportError:
    CHARDET_AVAILABLE = False


def detect_encoding(data: bytes) -> str:
    """检测字节数据的编码"""
    if CHARDET_AVAILABLE:
        result = chardet.detect(data)
        return result.get('encoding', 'utf-8') or 'utf-8'
    return 'utf-8'


def safe_decode(data: bytes) -> str:
    """安全解码字节数据（自动检测编码）"""
    encoding = detect_encoding(data)
    try:
        return data.decode(encoding)
    except Exception:
        return data.decode('utf-8', errors='replace')


# ============================================================
# 11. 定时任务：schedule + croniter
# ============================================================
try:
    import schedule
    SCHEDULE_AVAILABLE = True
except ImportError:
    SCHEDULE_AVAILABLE = False

try:
    from croniter import croniter
    CRONITER_AVAILABLE = True
except ImportError:
    CRONITER_AVAILABLE = False


def get_next_cron_time(cron_expr: str, base_time: datetime = None) -> datetime:
    """获取 cron 表达式的下一次执行时间"""
    if not CRONITER_AVAILABLE:
        return None
    if base_time is None:
        base_time = datetime.now()
    try:
        cron = croniter(cron_expr, base_time)
        return cron.get_next(datetime)
    except Exception:
        return None


# ============================================================
# 12. 文件监控：watchdog
# ============================================================
try:
    from watchdog.observers import Observer
    WATCHDOG_AVAILABLE = True
except ImportError:
    WATCHDOG_AVAILABLE = False


# ============================================================
# 13. 系统信息：pyautogui + psutil + wmi
# ============================================================
try:
    import pyautogui
    PYAUTOGUI_AVAILABLE = True
except ImportError:
    PYAUTOGUI_AVAILABLE = False

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

try:
    import wmi
    WMI_AVAILABLE = True
except ImportError:
    WMI_AVAILABLE = False


def get_screen_size() -> tuple:
    """获取屏幕分辨率"""
    if PYAUTOGUI_AVAILABLE:
        return pyautogui.size()
    return (0, 0)


def get_system_info() -> dict:
    """获取系统信息（使用 psutil）"""
    info = {
        'platform': platform.platform(),
        'python': platform.python_version(),
        'machine': platform.machine(),
    }
    if PSUTIL_AVAILABLE:
        info['cpu_count'] = psutil.cpu_count()
        info['memory_total'] = psutil.virtual_memory().total
        info['memory_available'] = psutil.virtual_memory().available
        info['disk_usage'] = psutil.disk_usage(os.path.splitdrive(os.path.abspath(__file__))[0] + os.sep).percent
    return info


# ============================================================
# 14. ASCII 艺术：pyfiglet + art
# ============================================================
try:
    import pyfiglet
    PYFIGLET_AVAILABLE = True
except ImportError:
    PYFIGLET_AVAILABLE = False

try:
    import art
    ART_AVAILABLE = True
except ImportError:
    ART_AVAILABLE = False


def generate_banner(text: str, font: str = "slant") -> str:
    """生成 ASCII 艺术横幅"""
    if PYFIGLET_AVAILABLE:
        return pyfiglet.figlet_format(text, font=font)
    return f"=== {text} ==="


def generate_ascii_art(text: str) -> str:
    """生成 ASCII 艺术"""
    if ART_AVAILABLE:
        return art.text2art(text)
    return text


# ============================================================
# 15. 网络请求：httpx
# ============================================================
try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False


def http_get(url: str, timeout: int = 15) -> str:
    """使用 httpx 发送 GET 请求"""
    if not HTTPX_AVAILABLE:
        import requests
        resp = requests.get(url, timeout=timeout)
        return resp.text
    with httpx.Client(timeout=timeout) as client:
        resp = client.get(url)
        return resp.text


# ============================================================
# 16. SSH 操作：paramiko
# ============================================================
try:
    import paramiko
    PARAMIKO_AVAILABLE = True
except ImportError:
    PARAMIKO_AVAILABLE = False


def test_ssh_connection(host: str, port: int = 22, username: str = "git",
                        key_filename: str = None, timeout: int = 10) -> tuple:
    """测试 SSH 连接（使用 paramiko）"""
    if not PARAMIKO_AVAILABLE:
        return False, "paramiko 未安装"
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(host, port=port, username=username,
                       key_filename=key_filename, timeout=timeout)
        client.close()
        return True, "SSH 连接成功"
    except Exception as e:
        return False, str(e)


# ============================================================
# 17. Git 操作：GitPython
# ============================================================
try:
    import git
    GITPYTHON_AVAILABLE = True
except ImportError:
    GITPYTHON_AVAILABLE = False


def get_git_version() -> str:
    """获取 GitPython 版本"""
    if GITPYTHON_AVAILABLE:
        return git.__version__
    return "unavailable"


# ============================================================
# 环境自检
# ============================================================

def self_check() -> dict:
    """开发者工具包环境自检，返回所有依赖库的可用状态"""
    checks = {
        'loguru': LOGURU_AVAILABLE,
        'colorlog': COLORLOG_AVAILABLE,
        'rich': RICH_AVAILABLE,
        'pydantic': PYDANTIC_AVAILABLE,
        'xxhash': XXHASH_AVAILABLE,
        'py7zr': SEVENZIP_AVAILABLE,
        'pyzipper': AES_ZIP_AVAILABLE,
        'rarfile': RAR_AVAILABLE,
        'humanize': HUMANIZE_AVAILABLE,
        'pyperclip': CLIPBOARD_AVAILABLE,
        'qrcode': QRCODE_AVAILABLE,
        'fuzzywuzzy': FUZZY_AVAILABLE,
        'Levenshtein': LEVENSHTEIN_AVAILABLE,
        'chardet': CHARDET_AVAILABLE,
        'schedule': SCHEDULE_AVAILABLE,
        'croniter': CRONITER_AVAILABLE,
        'watchdog': WATCHDOG_AVAILABLE,
        'pyautogui': PYAUTOGUI_AVAILABLE,
        'psutil': PSUTIL_AVAILABLE,
        'wmi': WMI_AVAILABLE,
        'pyfiglet': PYFIGLET_AVAILABLE,
        'art': ART_AVAILABLE,
        'httpx': HTTPX_AVAILABLE,
        'paramiko': PARAMIKO_AVAILABLE,
        'GitPython': GITPYTHON_AVAILABLE,
    }
    total = len(checks)
    available = sum(1 for v in checks.values() if v)
    return {
        'total': total,
        'available': available,
        'missing': total - available,
        'details': checks,
        'all_ok': available == total,
    }


if __name__ == '__main__':
    # 环境自检
    result = self_check()
    if RICH_AVAILABLE:
        print_panel(
            f"开发者工具包环境自检\n"
            f"总计: {result['total']} 个库\n"
            f"可用: {result['available']} 个\n"
            f"缺失: {result['missing']} 个\n"
            f"状态: {'全部正常' if result['all_ok'] else '部分缺失'}",
            title="环境自检"
        )
        if result['missing'] > 0:
            headers = ["库名", "状态"]
            rows = [[name, "OK" if ok else "MISSING"]
                    for name, ok in result['details'].items() if not ok]
            print_table(headers, rows, title="缺失的依赖")
    else:
        print(f"环境自检: {result['available']}/{result['total']} 个库可用")
        for name, ok in result['details'].items():
            if not ok:
                print(f"  MISSING: {name}")
