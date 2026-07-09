import os
import sys
import re
import json
import uuid
import hashlib
import platform
import logging
from datetime import datetime, timedelta

import config

logger = logging.getLogger(config.APP_NAME)

# 远程仓库 URL（带 token，用于推送和克隆）
try:
    from remote_config import REMOTE_URL_WITH_TOKEN
except Exception:
    REMOTE_URL_WITH_TOKEN = ''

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


# --- 远程仓库操作（使用 dulwich） ---

def _get_repo_root() -> str:
    """查找Git仓库根目录"""
    current = config.BASE_DIR
    for _ in range(10):
        if os.path.exists(os.path.join(current, '.git')):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None


def _fetch_code_from_remote(code):
    """
    从远程仓库获取激活码信息。
    使用 subprocess + git clone --depth=1 浅克隆 activation 分支，
    然后读取 dev_toolkit/codes/{code}.json。
    比 dulwich bare fetch 快 8 倍以上。
    """
    import tempfile
    import shutil
    import subprocess

    tmp_dir = None
    try:
        tmp_dir = tempfile.mkdtemp(prefix=f'liaoran_act_{code}_')

        # 浅克隆 activation 分支（仅最新 commit）
        result = subprocess.run(
            [
                'git', 'clone',
                '--depth=1',
                '--branch=activation',
                '--single-branch',
                REMOTE_URL_WITH_TOKEN,
                tmp_dir,
            ],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode != 0:
            logger.error(f"[激活] 克隆失败 (returncode={result.returncode})")
            return None

        # 读取激活码文件
        filepath = os.path.join(tmp_dir, 'dev_toolkit', 'codes', f'{code}.json')
        if not os.path.exists(filepath):
            return None

        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)

    except subprocess.TimeoutExpired:
        logger.error("[激活] 克隆超时")
        return None
    except Exception as e:
        logger.error(f"[激活] 从远程读取激活码失败: {type(e).__name__}")
        return None
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)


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
    返回匹配的 (code, description) 或 (None, None)。
    """
    import subprocess
    import tempfile
    import shutil

    tmp_dir = None
    try:
        tmp_dir = tempfile.mkdtemp(prefix='liaoran_act_react_')

        result = subprocess.run(
            ['git', 'clone', '--depth=1', '--branch=activation',
             '--single-branch', REMOTE_URL_WITH_TOKEN, tmp_dir],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode != 0:
            return None, None

        codes_dir = os.path.join(tmp_dir, 'dev_toolkit', 'codes')
        if not os.path.isdir(codes_dir):
            return None, None

        for filename in os.listdir(codes_dir):
            if not filename.endswith('.json'):
                continue
            filepath = os.path.join(codes_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                if data.get('device_fingerprint') == fingerprint:
                    matched_code = data.get('code', '')
                    if is_trial_code(matched_code):
                        continue
                    return matched_code, data.get('description', '设备恢复')
            except Exception:
                continue

        return None, None
    except Exception:
        return None, None
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)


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
            True
        )

    # 本地无记录，查询远程所有激活码的指纹
    code, description = _find_remote_code_by_fingerprint(fingerprint)
    if code:
        return _do_activate(code, description or '设备恢复', fingerprint, True)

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
    克隆 activation 分支，更新 JSON 文件，推回远程。
    """
    import subprocess
    import tempfile
    import shutil

    tmp_dir = None
    try:
        tmp_dir = tempfile.mkdtemp(prefix=f'liaoran_act_mark_{code}_')

        # 浅克隆 activation 分支
        result = subprocess.run(
            ['git', 'clone', '--depth=1', '--branch=activation',
             '--single-branch', REMOTE_URL_WITH_TOKEN, tmp_dir],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode != 0:
            raise RuntimeError(f"克隆失败: {result.stderr}")

        # 更新激活码文件
        filepath = os.path.join(tmp_dir, 'dev_toolkit', 'codes', f'{code}.json')
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"远程不存在激活码文件: {code}.json")

        with open(filepath, 'r', encoding='utf-8') as f:
            remote_data = json.load(f)

        remote_data['used'] = True
        remote_data['used_at'] = activated_at
        remote_data['device_fingerprint'] = fingerprint
        remote_data['device_name'] = device_name
        remote_data['activated_at'] = activated_at

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(remote_data, f, ensure_ascii=False, indent=2)

        # 提交并推送
        subprocess.run(['git', 'add', '.'], cwd=tmp_dir,
                       capture_output=True, check=True, timeout=5)
        # 先检查是否有变更需要提交，避免无变更时 commit 报错
        status = subprocess.run(['git', 'status', '--porcelain'], cwd=tmp_dir,
                               capture_output=True, text=True, timeout=5)
        if status.stdout.strip():
            subprocess.run(
                ['git', 'commit', '-m', f'[auto] 标记 {code} 已使用 ({device_name})'],
                cwd=tmp_dir, capture_output=True, check=True, timeout=5,
                env={**os.environ, 'GIT_AUTHOR_NAME': 'Liaoran Bot',
                     'GIT_AUTHOR_EMAIL': 'bot@liaoran.com',
                     'GIT_COMMITTER_NAME': 'Liaoran Bot',
                     'GIT_COMMITTER_EMAIL': 'bot@liaoran.com'}
            )
        subprocess.run(['git', 'push'], cwd=tmp_dir,
                       capture_output=True, check=True, timeout=15)

        logger.info(f"[激活] 远程标记 {code} 已使用成功")

    except Exception as e:
        logger.warning(f"[激活] 远程标记失败: {e}")
        raise
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)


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
    if not REMOTE_URL_WITH_TOKEN:
        return False, '', '远程仓库未配置，无法自动分配试用码'

    tmp_dir = None
    try:
        tmp_dir = tempfile.mkdtemp(prefix='liaoran_act_trial_')

        # 浅克隆 activation 分支
        result = subprocess.run(
            ['git', 'clone', '--depth=1', '--branch=activation',
             '--single-branch', REMOTE_URL_WITH_TOKEN, tmp_dir],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode != 0:
            return False, '', '无法连接激活服务器'

        codes_dir = os.path.join(tmp_dir, 'dev_toolkit', 'codes')
        if not os.path.isdir(codes_dir):
            return False, '', '激活服务器数据异常'

        # 查找未使用的试用码
        available_code = None
        code_data = None
        code_file = None
        for filename in os.listdir(codes_dir):
            if not filename.endswith('.json'):
                continue
            filepath = os.path.join(codes_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                code = data.get('code', '')
                if not is_trial_code(code):
                    continue
                if data.get('used', False):
                    continue
                if data.get('active', True) is False:
                    continue
                available_code = code
                code_data = data
                code_file = filepath
                break
            except Exception:
                continue

        if not available_code:
            return False, '', '暂无可用的试用激活码，请联系管理员'

        # 标记为已使用
        fingerprint = _get_device_fingerprint()
        device_name = _get_device_name()
        now = datetime.now().isoformat()

        code_data['used'] = True
        code_data['used_at'] = now
        code_data['device_fingerprint'] = fingerprint
        code_data['device_name'] = device_name
        code_data['activated_at'] = now

        with open(code_file, 'w', encoding='utf-8') as f:
            json.dump(code_data, f, ensure_ascii=False, indent=2)

        # 提交并推送
        subprocess.run(
            ['git', '-C', tmp_dir, 'config', 'user.email', 'bot@liaoran.local'],
            capture_output=True, timeout=5,
        )
        subprocess.run(
            ['git', '-C', tmp_dir, 'config', 'user.name', 'Liaoran Bot'],
            capture_output=True, timeout=5,
        )
        subprocess.run(
            ['git', '-C', tmp_dir, 'add', '.'],
            capture_output=True, timeout=5,
        )
        status = subprocess.run(
            ['git', '-C', tmp_dir, 'status', '--porcelain'],
            capture_output=True, text=True, timeout=5,
        )
        if status.stdout.strip():
            commit = subprocess.run(
                ['git', '-C', tmp_dir, 'commit', '-m',
                 f'auto: assign trial code {available_code}'],
                capture_output=True, text=True, timeout=10,
            )
            if commit.returncode != 0:
                return False, '', '标记试用码失败'
            push = subprocess.run(
                ['git', '-C', tmp_dir, 'push', 'origin', 'activation'],
                capture_output=True, text=True, timeout=15,
            )
            if push.returncode != 0:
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
        return False, '', f'自动分配试用码失败: {type(e).__name__}'
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def check_trial_expired() -> tuple:
    """检查试用是否过期，返回 (expired, message)"""
    info = _get_local_activation_info()
    if info.get('type') != 'trial':
        return False, ''
    expires_at = info.get('expires_at')
    if not expires_at:
        return False, ''
    try:
        expire_dt = datetime.fromisoformat(expires_at)
        if datetime.now() >= expire_dt:
            return True, '试用已过期，请购买正式版激活码'
        return False, ''
    except Exception:
        return False, ''


# --- 试用转正式 ---

def convert_trial_to_formal(trial_code: str, formal_code: str) -> tuple:
    """
    开发者操作：将试用码升级为正式码。
    在远程 activation 分支中：
    1. 更新试用码 JSON：添加 converted_to=formal_code, converted_at=now
    2. 更新正式码 JSON：标记 used=True, device_fingerprint=试用码的device_fingerprint, device_name=试用码的device_name
    Returns: (success, message)
    """
    import subprocess
    import tempfile
    import shutil

    tmp_dir = None
    try:
        tmp_dir = tempfile.mkdtemp(prefix='liaoran_act_convert_')

        # 浅克隆 activation 分支
        result = subprocess.run(
            ['git', 'clone', '--depth=1', '--branch=activation',
             '--single-branch', REMOTE_URL_WITH_TOKEN, tmp_dir],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode != 0:
            return False, f'克隆远程仓库失败: {result.stderr}'

        codes_dir = os.path.join(tmp_dir, 'dev_toolkit', 'codes')

        # 1. 读取试用码 JSON，获取 device_fingerprint 和 device_name
        trial_filepath = os.path.join(codes_dir, f'{trial_code}.json')
        if not os.path.exists(trial_filepath):
            return False, f'远程不存在试用码文件: {trial_code}.json'
        with open(trial_filepath, 'r', encoding='utf-8') as f:
            trial_data = json.load(f)

        device_fingerprint = trial_data.get('device_fingerprint', '')
        device_name = trial_data.get('device_name', '')

        # 2. 检查正式码是否存在且未被使用
        formal_filepath = os.path.join(codes_dir, f'{formal_code}.json')
        if not os.path.exists(formal_filepath):
            return False, f'远程不存在正式激活码文件: {formal_code}.json'
        with open(formal_filepath, 'r', encoding='utf-8') as f:
            formal_data = json.load(f)

        if not formal_data.get('active', True):
            return False, f'正式码 {formal_code} 已被停用'
        if formal_data.get('used', False):
            return False, f'正式码 {formal_code} 已被使用'

        now = datetime.now().isoformat()

        # 3. 更新试用码 JSON：converted_to, converted_at
        trial_data['converted_to'] = formal_code
        trial_data['converted_at'] = now
        with open(trial_filepath, 'w', encoding='utf-8') as f:
            json.dump(trial_data, f, ensure_ascii=False, indent=2)

        # 4. 更新正式码 JSON：used, used_at, device_fingerprint, device_name
        formal_data['used'] = True
        formal_data['used_at'] = now
        formal_data['device_fingerprint'] = device_fingerprint
        formal_data['device_name'] = device_name
        formal_data['activated_at'] = now
        with open(formal_filepath, 'w', encoding='utf-8') as f:
            json.dump(formal_data, f, ensure_ascii=False, indent=2)

        # 5. git add → commit → push
        subprocess.run(['git', 'add', '.'], cwd=tmp_dir,
                       capture_output=True, check=True, timeout=5)
        # 检查是否有变更需要提交，避免无变更时 commit 报错
        status = subprocess.run(['git', 'status', '--porcelain'], cwd=tmp_dir,
                                capture_output=True, text=True, timeout=5)
        if status.stdout.strip():
            subprocess.run(
                ['git', 'commit', '-m',
                 f'[auto] 试用码 {trial_code} 升级为正式码 {formal_code}'],
                cwd=tmp_dir, capture_output=True, check=True, timeout=5,
                env={**os.environ, 'GIT_AUTHOR_NAME': 'Liaoran Bot',
                     'GIT_AUTHOR_EMAIL': 'bot@liaoran.com',
                     'GIT_COMMITTER_NAME': 'Liaoran Bot',
                     'GIT_COMMITTER_EMAIL': 'bot@liaoran.com'}
            )
        subprocess.run(['git', 'push'], cwd=tmp_dir,
                       capture_output=True, check=True, timeout=15)

        logger.info(f"[激活] 试用码 {trial_code} 已升级为正式码 {formal_code}")
        return True, f'试用码 {trial_code} 已升级为正式码 {formal_code}'

    except subprocess.CalledProcessError as e:
        err = ''
        try:
            if isinstance(e.stderr, bytes):
                err = e.stderr.decode('utf-8', errors='ignore')
            else:
                err = e.stderr or ''
        except Exception:
            pass
        logger.warning(f"[激活] 转正式提交/推送失败: {err}")
        return False, f'提交或推送失败: {err}'
    except Exception as e:
        logger.error(f"[激活] 转正式操作失败: {type(e).__name__}: {e}")
        return False, f'转正式操作失败: {type(e).__name__}: {e}'
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)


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
