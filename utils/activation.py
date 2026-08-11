import os
import re
import json
import uuid
import hashlib
import platform
import logging
from datetime import datetime, timedelta

import config

logger = logging.getLogger(config.APP_NAME)

# 使用 HTTP API 进行远程仓库操作（读取=REST API 免认证，写入=REST API+Token）
try:
    from utils.git_http_api import http_read_file, http_read_all_files, http_update_file
    _HTTP_API_AVAILABLE = True
except Exception as e:
    logger.warning(f"[激活] HTTP API 模块加载失败: {e}")
    _HTTP_API_AVAILABLE = False

_ACTIVATION_FILE = os.path.join(config.APP_DATA_PATH, '.activation')

# 试用激活码前缀和天数
TRIAL_CODE_PREFIX = '#'
TRIAL_DAYS = 30


def _get_device_fingerprint() -> str:
    """生成设备硬件指纹（SHA256）"""
    # 组合：主机名 + MAC地址 + 磁盘序列号
    info = []
    try:
        info.append(platform.node())
    except Exception:
        info.append('unknown')
    try:
        info.append(str(uuid.getnode()))
    except Exception:
        info.append('unknown')
    try:
        import psutil
        for part in psutil.disk_partitions():
            if part.mountpoint:
                try:
                    stat = os.stat(part.mountpoint)
                    if hasattr(stat, 'st_serial'):
                        info.append(str(stat.st_serial))
                    else:
                        info.append(str(stat.st_ino))
                except Exception:
                    continue
                break
    except Exception:
        info.append('unknown')

    raw = '|'.join(info)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:32]


def _get_device_name() -> str:
    """获取设备名称"""
    return platform.node() or 'Unknown'


# --- 远程仓库操作（使用 REST API + Token） ---

def _fetch_code_from_remote(code):
    """
    从远程仓库获取激活码信息。
    优先使用 HTTP API（打包后无需 git），回退到 git clone。
    """
    if not _HTTP_API_AVAILABLE:
        logger.error("[激活] HTTP API 不可用，无法读取远程激活码")
        return None

    try:
        file_path = f'dev_toolkit/codes/{code}.json'
        content, sha, source = http_read_file(file_path, 'activation')
        if content is not None:
            return json.loads(content)
        return None
    except Exception as e:
        logger.error(f"[激活] HTTP API 读取失败: {type(e).__name__}")
        return None


# --- 核心激活逻辑 ---

def is_activated() -> bool:
    """检查本地是否已激活"""
    try:
        if os.path.exists(_ACTIVATION_FILE):
            with open(_ACTIVATION_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('activated', False)
    except Exception:
        pass
    return False


def activate_with_code(code: str) -> tuple:
    """
    使用激活码在线激活
    流程：验证码格式 -> 远程验证码有效性 -> 检查是否已使用 -> 注册设备指纹 -> 本地激活
    Returns: (success, message)
    """
    code = code.strip().upper()
    is_trial = is_trial_code(code)

    if is_trial:
        # 试用码格式: # + 4位数字
        if not re.match(r'^#\d{4}$', code):
            return False, '试用激活码格式应为 #0000（井号加4位数字）'
    else:
        if len(code) != config.ACTIVATION_CODE_LENGTH:
            return False, f'激活码应为{config.ACTIVATION_CODE_LENGTH}位'

    # 检查本地是否已有指纹匹配的激活记录（设备恢复）
    fingerprint = _get_device_fingerprint()
    local_info = _get_local_activation_info()
    if local_info.get('device_fingerprint') == fingerprint and local_info.get('code') == code:
        return True, '设备已激活，无需重复激活'

    # 远程验证
    remote_data = _fetch_code_from_remote(code)
    if remote_data is None:
        return False, '无法连接服务器验证激活码'

    if not remote_data.get('active', True):
        return False, '该激活码已被停用'

    if remote_data.get('used', False):
        # 检查是否同一设备
        if remote_data.get('device_fingerprint') == fingerprint:
            # 同一设备，本地恢复即可
            code_type = 'trial' if is_trial else 'regular'
            return _do_activate(code, remote_data.get('description', ''), fingerprint, True, code_type)
        return False, '该激活码已被其他设备使用'

    # 注册设备到远程（本地暂存，待推送）
    code_type = 'trial' if is_trial else 'regular'
    return _do_activate(code, remote_data.get('description', ''), fingerprint, False, code_type)


def _find_remote_code_by_fingerprint(fingerprint):
    """
    遍历远程 activation 分支的所有激活码，查找与给定指纹匹配的。
    返回匹配的 (code, description, code_type) 或 (None, None, None)。
    """
    if not _HTTP_API_AVAILABLE:
        logger.error("[激活] HTTP API 不可用，无法遍历远程激活码")
        return None, None, None

    try:
        files_dict, source = http_read_all_files('dev_toolkit/codes', 'activation')
        if files_dict:
            for fname, content in files_dict.items():
                try:
                    data = json.loads(content)
                    if data.get('device_fingerprint') == fingerprint:
                        matched_code = data.get('code', '')
                        if is_trial_code(matched_code):
                            continue
                        return matched_code, data.get('description', '设备恢复'), data.get('type', 'regular')
                except Exception:
                    continue
        return None, None, None
    except Exception as e:
        logger.error(f"[激活] HTTP API 遍历失败: {type(e).__name__}")
        return None, None, None


def reactivate_device() -> tuple:
    """
    已激活设备恢复激活
    优先检查本地记录，无记录则查询远程指纹库匹配恢复
    Returns: (success, message)
    """
    fingerprint = _get_device_fingerprint()

    # 先查本地记录
    local_info = _get_local_activation_info()
    if local_info and local_info.get('device_fingerprint') == fingerprint:
        return _do_activate(
            local_info.get('code', 'UNKNOWN'),
            local_info.get('description', '设备恢复'),
            fingerprint,
            True,
            local_info.get('type', 'regular')
        )

    # 本地无记录，查询远程所有激活码的指纹
    code, description, remote_type = _find_remote_code_by_fingerprint(fingerprint)
    if code:
        return _do_activate(code, description or '设备恢复', fingerprint, True, remote_type or 'regular')

    return False, '未找到与该设备匹配的激活记录，请重新输入激活码。'


def _do_activate(code, description, fingerprint=None, is_reactivation=False, code_type='regular') -> tuple:
    """执行激活（本地 + 远程标记已使用）"""
    try:
        if fingerprint is None:
            fingerprint = _get_device_fingerprint()
        device_name = _get_device_name()
        now = datetime.now().isoformat()

        # 计算过期时间（试用码）
        expires_at = None
        if code_type == 'trial':
            expires_at = (datetime.now() + timedelta(days=TRIAL_DAYS)).isoformat()

        # 1. 本地激活
        data = {
            'activated': True,
            'code': code,
            'description': description,
            'device_fingerprint': fingerprint,
            'device_name': device_name,
            'activated_at': now,
            'reactivation': is_reactivation,
            'type': code_type,
            'expires_at': expires_at,
            'last_verified_date': now,  # 最后验证日期（用于离线防篡改）
            'last_online_check': now,   # 最后在线验证时间
        }
        os.makedirs(os.path.dirname(_ACTIVATION_FILE), exist_ok=True)
        with open(_ACTIVATION_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        # 2. 远程标记已使用（异步不影响主流程）
        try:
            _mark_code_used_remote(code, fingerprint, device_name, now)
        except Exception as e:
            logger.warning(f"[激活] 远程标记已使用失败（不影响本地激活）: {e}")

        action = '恢复激活' if is_reactivation else '激活成功'
        logger.info(f"[激活] {action}: {code} ({description})")
        return True, f'{action}！'
    except Exception as e:
        logger.error(f"[激活] 操作失败: {type(e).__name__}")
        return False, f'激活失败: {type(e).__name__}'


def _mark_code_used_remote(code, fingerprint, device_name, activated_at):
    """
    将远程激活码标记为已使用。
    优先使用 HTTP API，回退到 git clone + push。
    """
    if not _HTTP_API_AVAILABLE:
        logger.warning("[激活] HTTP API 不可用，无法远程标记已使用")
        return

    try:
        file_path = f'dev_toolkit/codes/{code}.json'
        content, sha, source = http_read_file(file_path, 'activation')
        if content is None:
            raise FileNotFoundError(f"远程不存在激活码文件: {code}.json")

        remote_data = json.loads(content)
        remote_data['used'] = True
        remote_data['used_at'] = activated_at
        remote_data['device_fingerprint'] = fingerprint
        remote_data['device_name'] = device_name
        remote_data['activated_at'] = activated_at

        new_content = json.dumps(remote_data, ensure_ascii=False, indent=2)
        success, pushed, errors = http_update_file(
            file_path, new_content,
            f'[auto] 标记 {code} 已使用 ({device_name})',
            'activation', sha=sha, primary_only=True
        )
        if success:
            logger.info(f"[激活] HTTP API 标记 {code} 已使用成功")
            return
        raise RuntimeError(f"推送失败: {errors}")
    except Exception as e:
        logger.warning(f"[激活] HTTP API 标记失败: {e}")
        raise


def deactivate():
    """取消激活"""
    try:
        if os.path.exists(_ACTIVATION_FILE):
            os.remove(_ACTIVATION_FILE)
            logger.info("[激活] 已取消激活")
    except Exception:
        pass


def get_activation_info() -> dict:
    """获取本地激活信息"""
    return _get_local_activation_info()


def _get_local_activation_info() -> dict:
    """获取本地激活信息（内部）"""
    try:
        if os.path.exists(_ACTIVATION_FILE):
            with open(_ACTIVATION_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def _save_local_activation(data: dict):
    """保存激活信息到本地文件"""
    try:
        os.makedirs(os.path.dirname(_ACTIVATION_FILE), exist_ok=True)
        with open(_ACTIVATION_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# --- 试用码逻辑 ---

def is_trial_code(code: str) -> bool:
    """判断是否为试用激活码"""
    return code.strip().startswith(TRIAL_CODE_PREFIX)


def is_trial_active() -> bool:
    """检查当前是否为有效的试用激活"""
    info = _get_local_activation_info()
    if not info or info.get('type') != 'trial':
        return False
    expires_at = info.get('expires_at')
    if not expires_at:
        return False
    try:
        expire_dt = datetime.fromisoformat(expires_at)
        return datetime.now() < expire_dt
    except Exception:
        return False


def get_remaining_days() -> int:
    """获取试用剩余天数，返回 -1 表示非试用或已过期"""
    info = _get_local_activation_info()
    if info.get('type') != 'trial':
        return -1
    expires_at = info.get('expires_at')
    if not expires_at:
        return -1
    try:
        expire_dt = datetime.fromisoformat(expires_at)
        remaining = (expire_dt - datetime.now()).total_seconds() / 86400
        return max(0, int(remaining))
    except Exception:
        return -1


def is_ollama_allowed() -> bool:
    """检查是否允许使用 Ollama 引擎"""
    info = _get_local_activation_info()
    # 试用版禁用 Ollama
    if info.get('type') == 'trial':
        return False
    return info.get('activated', False)


def auto_assign_trial_code() -> tuple:
    """
    自动分配试用激活码。
    从远程仓库查找未使用的试用码，标记为已使用并本地激活。
    Returns: (success, trial_code, message)
    """
    if not _HTTP_API_AVAILABLE:
        return False, '', '激活服务不可用，无法自动分配试用码'

    try:
        files_dict, source = http_read_all_files('dev_toolkit/codes', 'activation')
        if not files_dict:
            return False, '', '激活服务器数据异常'

        # 查找未使用的试用码
        available_code = None
        code_data = None
        code_filename = None
        for fname, content in files_dict.items():
            try:
                data = json.loads(content)
                code = data.get('code', '')
                if not is_trial_code(code):
                    continue
                if data.get('used', False):
                    continue
                if data.get('active', True) is False:
                    continue
                available_code = code
                code_data = data
                code_filename = fname
                break
            except Exception:
                continue

        if not available_code:
            return False, '', '试用版发行数量有限，暂无剩余发行量，敬请谅解！\n详情请咨询mashangxiangfeng@qq.com'

        # 标记为已使用
        fingerprint = _get_device_fingerprint()
        device_name = _get_device_name()
        now = datetime.now().isoformat()

        code_data['used'] = True
        code_data['used_at'] = now
        code_data['device_fingerprint'] = fingerprint
        code_data['device_name'] = device_name
        code_data['activated_at'] = now

        new_content = json.dumps(code_data, ensure_ascii=False, indent=2)
        file_path = f'dev_toolkit/codes/{code_filename}'

        # 读取 SHA 用于更新
        _, sha, _ = http_read_file(file_path, 'activation')

        success, pushed, errors = http_update_file(
            file_path, new_content,
            f'auto: assign trial code {available_code}',
            'activation', sha=sha, primary_only=True
        )
        if not success:
            return False, '', '同步激活服务器失败'

        # 本地激活
        success, msg = _do_activate(
            available_code,
            '试用激活（自动分配）',
            fingerprint,
            False,
            'trial',
        )
        if success:
            return True, available_code, f'试用码 {available_code} 已激活，有效期 {TRIAL_DAYS} 天'
        return False, available_code, msg

    except Exception as e:
        logger.error(f"[激活] HTTP API 分配试用码失败: {type(e).__name__}")
        return False, '', f'自动分配试用码失败: {type(e).__name__}'


def check_trial_expired() -> tuple:
    """检查试用是否过期（兼容旧调用）"""
    info = _get_local_activation_info()
    if info.get('type') != 'trial':
        return False, ''

    # 尝试在线验证
    code = info.get('code', '')
    if code and code != '#TEMP':
        remote_data = _fetch_code_from_remote(code)
        if remote_data is not None:
            # 在线
            formal_code = remote_data.get('converted_to')
            if formal_code:
                return False, ''  # check_and_apply_conversion 会处理

            used_at = remote_data.get('used_at')
            if used_at:
                try:
                    activate_dt = datetime.fromisoformat(used_at)
                    expire_dt = activate_dt + timedelta(days=TRIAL_DAYS)
                    if datetime.now() >= expire_dt:
                        return True, '试用已过期，请购买正式版激活码'
                    return False, ''
                except Exception:
                    pass

    # 离线验证
    status, msg, _ = _verify_trial_offline(info)
    if status == 'expired':
        return True, msg
    return False, ''


def _verify_trial_offline(info: dict) -> tuple:
    """试用版离线验证，含防篡改"""
    expires_at = info.get('expires_at')
    activated_at = info.get('activated_at')
    last_verified = info.get('last_verified_date')

    now = datetime.now()

    # 防篡改：如果当前时间比上次验证时间还早，说明用户调了时钟
    if last_verified:
        try:
            last_dt = datetime.fromisoformat(last_verified)
            if now < last_dt - timedelta(hours=1):  # 允许1小时时差
                return 'expired', '检测到系统时间异常，请调整时间后联网验证', True
        except Exception:
            pass

    if expires_at:
        try:
            expire_dt = datetime.fromisoformat(expires_at)
            if now >= expire_dt:
                return 'expired', '试用已过期，请购买正式版激活码', True
            remaining = (expire_dt - now).total_seconds() / 86400
            return 'offline_trial', f'试用版离线模式，剩余 {int(remaining)} 天', False
        except Exception:
            pass

    # 没有过期时间，从激活时间计算
    if activated_at:
        try:
            activate_dt = datetime.fromisoformat(activated_at)
            expire_dt = activate_dt + timedelta(days=TRIAL_DAYS)
            if now >= expire_dt:
                return 'expired', '试用已过期，请购买正式版激活码', True
            remaining = (expire_dt - now).total_seconds() / 86400
            # 写入 expires_at 供下次使用
            info['expires_at'] = expire_dt.isoformat()
            _save_local_activation(info)
            return 'offline_trial', f'试用版离线模式，剩余 {int(remaining)} 天', False
        except Exception:
            pass

    return 'ok', '', False


def _fall_back_to_temp_trial(original_code: str, fingerprint: str):
    """正式版被停用时，降级为1天临时试用"""
    now = datetime.now()
    expires_at = (now + timedelta(days=1)).isoformat()

    data = {
        'activated': True,
        'code': '#TEMP',
        'description': f'临时试用（原激活码 {original_code} 被停用）',
        'device_fingerprint': fingerprint,
        'device_name': _get_device_name(),
        'activated_at': now.isoformat(),
        'reactivation': False,
        'type': 'trial',
        'expires_at': expires_at,
        'last_verified_date': now.isoformat(),
        'last_online_check': now.isoformat(),
        'temp_trial': True,
    }

    try:
        os.makedirs(os.path.dirname(_ACTIVATION_FILE), exist_ok=True)
        with open(_ACTIVATION_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def verify_activation() -> tuple:
    """
    启动时验证激活状态。
    返回 (status, message, should_show_dialog)
    status:
      'ok' - 验证通过，可正常使用
      'expired' - 试用过期
      'degraded' - 正式版被停用，降级为1天临时试用
      'upgraded' - 试用转正式成功
      'offline_trial' - 试用版离线模式（继续使用）
      'offline_formal' - 正式版离线模式（继续使用）
      'error' - 验证出错
    """
    info = _get_local_activation_info()
    if not info or not info.get('activated', False):
        return 'error', '未激活', True

    code = info.get('code', '')
    code_type = info.get('type', 'regular')
    fingerprint = _get_device_fingerprint()

    # 尝试在线验证
    remote_data = _fetch_code_from_remote(code)

    if remote_data is None:
        # 离线模式
        if code_type == 'trial':
            # 试用版离线验证
            return _verify_trial_offline(info)
        else:
            # 正式版离线 - 允许使用，但记录状态
            return 'offline_formal', '正式版离线模式', False

    # 在线验证
    if code_type == 'trial':
        # 检查是否已转正式
        formal_code = remote_data.get('converted_to')
        if formal_code:
            formal_data = _fetch_code_from_remote(formal_code)
            if formal_data:
                _do_activate(formal_code, formal_data.get('description', ''),
                             fingerprint, True, 'regular')
                return 'upgraded', formal_code, False

        # 检查试用码是否被停用
        if not remote_data.get('active', True):
            return 'expired', '试用码已被停用', True

        # 在线验证剩余天数（从服务器的 used_at 计算）
        used_at = remote_data.get('used_at')
        if used_at:
            try:
                activate_dt = datetime.fromisoformat(used_at)
                expire_dt = activate_dt + timedelta(days=TRIAL_DAYS)
                remaining = (expire_dt - datetime.now()).total_seconds() / 86400
                if remaining <= 0:
                    return 'expired', '试用已过期，请购买正式版激活码', True
                # 更新本地过期时间（以服务器为准）
                info['expires_at'] = expire_dt.isoformat()
                info['last_verified_date'] = datetime.now().isoformat()
                info['last_online_check'] = datetime.now().isoformat()
                _save_local_activation(info)
                return 'ok', f'试用剩余 {int(remaining)} 天', False
            except Exception:
                pass

        # 服务器没有 used_at，回退到本地计算
        return _verify_trial_offline(info)

    else:
        # 正式版在线验证
        if not remote_data.get('active', True):
            # 激活码被开发者停用 → 降级为1天临时试用
            _fall_back_to_temp_trial(code, fingerprint)
            return 'degraded', '激活授权已被取消，已临时降级为试用版（1天）', False

        # 检查设备指纹是否匹配
        remote_fp = remote_data.get('device_fingerprint', '')
        if remote_fp and remote_fp != fingerprint:
            return 'expired', '该激活码已绑定其他设备', True

        # 正常
        info['last_verified_date'] = datetime.now().isoformat()
        info['last_online_check'] = datetime.now().isoformat()
        _save_local_activation(info)
        return 'ok', '正式版验证通过', False


# --- 试用转正式 ---

def convert_trial_to_formal(trial_code: str, formal_code: str) -> tuple:
    """
    开发者操作：将试用码升级为正式码。
    在远程 activation 分支中：
    1. 更新试用码 JSON：添加 converted_to=formal_code, converted_at=now
    2. 更新正式码 JSON：标记 used=True, device_fingerprint=试用码的device_fingerprint, device_name=试用码的device_name
    Returns: (success, message)
    """
    if not _HTTP_API_AVAILABLE:
        return False, 'HTTP API 不可用，无法执行转正式操作'

    try:
        # 1. 读取试用码 JSON
        trial_path = f'dev_toolkit/codes/{trial_code}.json'
        trial_content, trial_sha, _ = http_read_file(trial_path, 'activation')
        if trial_content is None:
            return False, f'远程不存在试用码文件: {trial_code}.json'
        trial_data = json.loads(trial_content)

        device_fingerprint = trial_data.get('device_fingerprint', '')
        device_name = trial_data.get('device_name', '')

        # 2. 读取正式码 JSON
        formal_path = f'dev_toolkit/codes/{formal_code}.json'
        formal_content, formal_sha, _ = http_read_file(formal_path, 'activation')
        if formal_content is None:
            return False, f'远程不存在正式激活码文件: {formal_code}.json'
        formal_data = json.loads(formal_content)

        if not formal_data.get('active', True):
            return False, f'正式码 {formal_code} 已被停用'
        if formal_data.get('used', False):
            return False, f'正式码 {formal_code} 已被使用'

        now = datetime.now().isoformat()

        # 3. 更新试用码 JSON
        trial_data['converted_to'] = formal_code
        trial_data['converted_at'] = now
        new_trial_content = json.dumps(trial_data, ensure_ascii=False, indent=2)

        success1, _, errs1 = http_update_file(
            trial_path, new_trial_content,
            f'[auto] 试用码 {trial_code} 升级为正式码 {formal_code}',
            'activation', sha=trial_sha, primary_only=True
        )
        if not success1:
            return False, f'更新试用码失败: {errs1}'

        # 4. 更新正式码 JSON
        formal_data['used'] = True
        formal_data['used_at'] = now
        formal_data['device_fingerprint'] = device_fingerprint
        formal_data['device_name'] = device_name
        formal_data['activated_at'] = now
        new_formal_content = json.dumps(formal_data, ensure_ascii=False, indent=2)

        success2, _, errs2 = http_update_file(
            formal_path, new_formal_content,
            f'[auto] 试用码 {trial_code} 升级为正式码 {formal_code}',
            'activation', sha=formal_sha, primary_only=True
        )
        if not success2:
            return False, f'更新正式码失败: {errs2}'

        logger.info(f"[激活] HTTP API: 试用码 {trial_code} 已升级为正式码 {formal_code}")
        return True, f'试用码 {trial_code} 已升级为正式码 {formal_code}'

    except Exception as e:
        logger.error(f"[激活] HTTP API 转正式失败: {type(e).__name__}: {e}")
        return False, f'转正式操作失败: {type(e).__name__}: {e}'


def check_and_apply_conversion() -> tuple:
    """
    检查当前试用码是否已被开发者升级为正式码。
    如果是，更新本地激活文件为正式版，返回 (True, formal_code)。
    否则返回 (False, None)。
    """
    try:
        info = _get_local_activation_info()
        # 不是试用类型，直接返回
        if not info or info.get('type') != 'trial':
            return False, None

        trial_code = info.get('code', '')
        if not trial_code or not is_trial_code(trial_code):
            return False, None

        # 远程获取试用码 JSON
        trial_data = _fetch_code_from_remote(trial_code)
        if trial_data is None:
            return False, None

        # 检查是否有 converted_to 字段
        formal_code = trial_data.get('converted_to')
        if not formal_code:
            return False, None

        # 读取正式码的远程信息（获取 device_fingerprint）
        formal_data = _fetch_code_from_remote(formal_code)
        if formal_data is None:
            logger.warning(f"[激活] 试用码已升级但无法读取正式码 {formal_code} 信息")
            return False, None

        fingerprint = formal_data.get('device_fingerprint') or info.get('device_fingerprint', '')
        description = formal_data.get('description', '')

        # 调用 _do_activate() 用正式码重新激活本地
        _do_activate(formal_code, description, fingerprint, True, 'regular')

        logger.info(f"[激活] 试用码 {trial_code} 已自动升级为正式码 {formal_code}")
        return True, formal_code
    except Exception as e:
        logger.error(f"[激活] 检查试用转正式失败: {type(e).__name__}")
        return False, None
