# -*- coding: utf-8 -*-
"""
激活码管理核心类
负责激活码的生成、保存、加载、修改状态、删除、查询
"""

import os
import json
import random
import string
from datetime import datetime, timedelta

# codes 目录位于 dev_toolkit 目录下
_DIR = os.path.dirname(os.path.abspath(__file__))
CODES_DIR = os.path.join(_DIR, 'codes')


def _ensure_codes_dir():
    """确保 codes 目录存在"""
    os.makedirs(CODES_DIR, exist_ok=True)


def generate_custom_code(code: str, description: str = "") -> bool:
    """
    生成指定文本的激活码（如 88888, AAAAA, ABCDE 等"幸运码"）
    格式: 5位大写字母+数字

    Args:
        code: 用户指定的激活码文本
        description: 描述文本

    Returns:
        bool: 是否成功（False 表示该码已存在）
    """
    _ensure_codes_dir()
    code = code.strip().upper()
    if len(code) != 5:
        return False
    existing = _get_existing_codes()
    if code in existing:
        return False
    data = {
        "code": code,
        "description": description,
        "created": datetime.now().isoformat(),
        "active": True,
        "used": False,
        "used_at": None,
        "device_fingerprint": None,
        "device_name": None,
        "activated_at": None,
        "type": "regular",
    }
    _save_code_file(code, data)
    return True


def assign_trial_code() -> str:
    """
    自动从线上获取一个未使用的试用码并分配给当前设备
    返回激活码字符串，如果没有可用码返回空字符串
    """
    # 先从本地找可用试用码
    codes = load_all_codes()
    for c in codes:
        if c.get('type') == 'trial' and c.get('active', True) and not c.get('used', False):
            return c['code']
    return ""


def get_available_trial_count() -> int:
    """获取当前可用的试用码数量"""
    codes = load_all_codes()
    return sum(1 for c in codes if c.get('type') == 'trial' and c.get('active', True) and not c.get('used', False))


def generate_codes(count: int, length: int = 5, description: str = "") -> list:
    """
    批量生成激活码
    格式: 大写字母 + 数字，指定长度
    自动跳过已存在的激活码

    Args:
        count: 生成数量
        length: 激活码长度（默认5位）
        description: 激活码描述文本（可选）

    Returns:
        list: 生成的激活码列表
    """
    _ensure_codes_dir()
    existing = _get_existing_codes()
    chars = string.ascii_uppercase + string.digits
    result = []
    attempts = 0
    max_attempts = count * 100

    while len(result) < count and attempts < max_attempts:
        attempts += 1
        code = ''.join(random.choices(chars, k=length))
        if code in existing:
            continue
        existing.add(code)
        result.append(code)

    # 保存每个激活码为独立的 JSON 文件
    for code in result:
        data = {
            "code": code,
            "description": description,
            "created": datetime.now().isoformat(),
            "active": True,
            "used": False,
            "used_at": None,
            "device_fingerprint": None,
            "device_name": None,
            "activated_at": None,
            "type": "regular",
        }
        _save_code_file(code, data)

    return result


def _get_existing_codes() -> set:
    """获取已存在的所有激活码集合"""
    _ensure_codes_dir()
    codes = set()
    for filename in os.listdir(CODES_DIR):
        if filename.endswith('.json'):
            codes.add(filename[:-5])  # 去掉 .json
    return codes


def _save_code_file(code: str, data: dict = None):
    """
    保存单个激活码为 JSON 文件

    Args:
        code: 激活码
        data: 可选的数据字典，如果为 None 则创建默认数据
    """
    _ensure_codes_dir()
    if data is None:
        data = {
            "code": code,
            "description": "",
            "type": "regular",
            "created": datetime.now().isoformat(),
            "active": True,
            "used": False,
            "used_at": None,
            "device_fingerprint": None,
            "device_name": None,
            "activated_at": None
        }
    filepath = os.path.join(CODES_DIR, f"{code}.json")
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_all_codes() -> list:
    """
    加载所有激活码

    Returns:
        list: 激活码数据字典列表，按创建时间倒序排列
    """
    _ensure_codes_dir()
    codes = []
    for filename in os.listdir(CODES_DIR):
        if filename.endswith('.json'):
            filepath = os.path.join(CODES_DIR, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                # 过滤无效数据：必须是 dict 且有有效的 code 字段
                if isinstance(data, dict) and data.get('code'):
                    codes.append(data)
            except Exception:
                continue
    # 按创建时间倒序
    codes.sort(key=lambda x: x.get('created', ''), reverse=True)
    return codes


def get_code(code: str) -> dict:
    """
    查询单个激活码详情

    Args:
        code: 激活码

    Returns:
        dict: 激活码数据字典，如果不存在返回 None
    """
    code = code.strip().upper()
    filepath = os.path.join(CODES_DIR, f"{code}.json")
    if not os.path.exists(filepath):
        return None
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def set_active(code: str, active: bool) -> bool:
    """
    修改激活码状态（启用/停用）

    Args:
        code: 激活码
        active: 是否启用

    Returns:
        bool: 是否成功
    """
    code = code.strip().upper()
    data = get_code(code)
    if data is None:
        return False
    data['active'] = active
    _save_code_file(code, data)
    return True


def delete_code(code: str) -> bool:
    """
    删除激活码

    Args:
        code: 激活码

    Returns:
        bool: 是否成功
    """
    code = code.strip().upper()
    filepath = os.path.join(CODES_DIR, f"{code}.json")
    if os.path.exists(filepath):
        try:
            os.remove(filepath)
            return True
        except Exception:
            return False
    return False


def get_code_count() -> dict:
    """
    获取激活码统计信息

    Returns:
        dict: 包含 total, active, inactive, used, unused, trial, regular 的统计
    """
    codes = load_all_codes()
    total = len(codes)
    active = sum(1 for c in codes if c.get('active', True))
    inactive = total - active
    used = sum(1 for c in codes if c.get('used', False))
    unused = total - used
    trial = sum(1 for c in codes if c.get('type') == 'trial')
    regular = total - trial
    return {
        'total': total,
        'active': active,
        'inactive': inactive,
        'used': used,
        'unused': unused,
        'trial': trial,
        'regular': regular,
    }


def generate_trial_codes(count: int, description: str = "30天试用") -> list:
    """
    批量生成试用激活码
    格式: #0000（井号+4位数字）

    Args:
        count: 生成数量
        description: 描述文本

    Returns:
        list: 生成的试用激活码列表
    """
    _ensure_codes_dir()
    existing = _get_existing_codes()
    result = []
    attempts = 0
    max_attempts = count * 1000

    while len(result) < count and attempts < max_attempts:
        attempts += 1
        num = random.randint(0, 9999)
        code = f"#{num:04d}"
        if code in existing:
            continue
        existing.add(code)
        result.append(code)

    for code in result:
        data = {
            "code": code,
            "description": description,
            "created": datetime.now().isoformat(),
            "active": True,
            "used": False,
            "used_at": None,
            "device_fingerprint": None,
            "device_name": None,
            "activated_at": None,
            "type": "trial",
            "trial_days": 30,
            "expires_at": None,
            "renewed_at": None,
        }
        _save_code_file(code, data)

    return result


def renew_trial_code(code: str, days: int = 30) -> bool:
    """
    续期试用激活码

    Args:
        code: 试用激活码
        days: 续期天数

    Returns:
        bool: 是否成功
    """
    code = code.strip().upper()
    data = get_code(code)
    if data is None:
        return False
    if data.get('type') != 'trial':
        return False

    # 如果已激活，从当前过期时间续期；否则从当前时间开始
    current_expires = data.get('expires_at')
    if current_expires:
        try:
            base = datetime.fromisoformat(current_expires)
        except Exception:
            base = datetime.now()
    else:
        base = datetime.now()

    new_expires = (base + timedelta(days=days)).isoformat()
    data['expires_at'] = new_expires
    data['renewed_at'] = datetime.now().isoformat()
    data['trial_days'] = data.get('trial_days', 0) + days
    _save_code_file(code, data)
    return True


def get_trial_code() -> str:
    """
    自动获取一个可用的试用激活码
    返回激活码字符串，如果没有可用码返回空字符串
    """
    codes = load_all_codes()
    for c in codes:
        if c.get('type') == 'trial' and c.get('active', True) and not c.get('used', False):
            return c['code']
    return ""
