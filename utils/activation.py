import os
import sys
import json
import uuid
import hashlib
import platform
import logging
from datetime import datetime

import config

logger = logging.getLogger(config.APP_NAME)

_ACTIVATION_FILE = os.path.join(config.APP_DATA_PATH, '.activation')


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
    from remote_config import REMOTE_URL, REMOTE_URL_WITH_TOKEN
    current = config.BASE_DIR
    for _ in range(10):
        if os.path.exists(os.path.join(current, '.git')):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None


def _pull_activation_branch(repo_root):
    """拉取 activation 分支"""
    try:
        import dulwich.porcelain as porcelain
        import urllib3
        urllib3.disable_warnings()
        from remote_config import REMOTE_URL_WITH_TOKEN

        repo_path = repo_root or _get_repo_root()
        if not repo_path:
            return False

        from dulwich.repo import Repo
        repo = Repo(repo_path)

        # 临时切换remote URL为带token的
        cfg = repo.get_config()
        cfg.set((b'remote', b'origin'), b'url', REMOTE_URL_WITH_TOKEN.encode())
        cfg.write_to_path()

        # fetch activation branch
        porcelain.fetch(repo_path, 'origin',
                        f'refs/heads/{config.ACTIVATION_BRANCH}:refs/remotes/origin/{config.ACTIVATION_BRANCH}')

        # 恢复不带token的URL
        cfg2 = repo.get_config()
        cfg2.set((b'remote', b'origin'), b'url', b'https://gitcode.com/awic6688/Liaoran.git')
        cfg2.write_to_path()

        return True
    except Exception as e:
        logger.error(f"拉取activation分支失败: {e}")
        return False


def _fetch_code_from_remote(code):
    """从远程仓库获取激活码信息"""
    repo_root = _get_repo_root()
    if not repo_root:
        return None

    codes_dir = os.path.join(repo_root, 'codes')
    code_file = os.path.join(codes_dir, f'{code}.json')

    # 先尝试拉取最新数据
    _pull_activation_branch(repo_root)

    # 读取本地git中activation分支的文件
    try:
        from dulwich.repo import Repo
        repo = Repo(repo_root)

        # 尝试从 refs/remotes/origin/activation 读取
        ref = f'refs/remotes/origin/{config.ACTIVATION_BRANCH}'.encode()
        if ref in repo.refs:
            commit = repo.refs[ref]
            tree = repo.get_object(commit.tree)

            # 查找 codes/{code}.json
            codes_tree = None
            for item in tree.items():
                name = item.path.decode() if isinstance(item.path, bytes) else item.path
                if name == 'codes':
                    codes_tree = repo.get_object(item.sha)
                    break

            if codes_tree:
                target = f'{code}.json'.encode()
                for item in codes_tree.items():
                    fname = item.path.decode() if isinstance(item.path, bytes) else item.path
                    if fname == target:
                        blob = repo.get_object(item.sha)
                        data = json.loads(blob.data.decode('utf-8'))
                        return data
    except Exception as e:
        logger.error(f"从远程读取激活码失败: {e}")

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
            return _do_activate(code, remote_data.get('description', ''), fingerprint, True)
        return False, '该激活码已被其他设备使用'

    # 注册设备到远程（本地暂存，待推送）
    return _do_activate(code, remote_data.get('description', ''), fingerprint, False)


def reactivate_device() -> tuple:
    """
    已激活设备恢复激活
    检查本地激活记录中的指纹是否匹配，匹配则恢复
    Returns: (success, message)
    """
    local_info = _get_local_activation_info()
    if not local_info:
        return False, '未找到本地激活记录'

    fingerprint = _get_device_fingerprint()
    if local_info.get('device_fingerprint') != fingerprint:
        return False, '设备指纹不匹配，无法自动恢复。请重新输入激活码。'

    # 恢复激活状态
    return _do_activate(
        local_info.get('code', 'UNKNOWN'),
        local_info.get('description', '设备恢复'),
        fingerprint,
        True
    )


def _do_activate(code, description, fingerprint=None, is_reactivation=False) -> tuple:
    """执行激活（本地）"""
    try:
        if fingerprint is None:
            fingerprint = _get_device_fingerprint()

        data = {
            'activated': True,
            'code': code,
            'description': description,
            'device_fingerprint': fingerprint,
            'device_name': _get_device_name(),
            'activated_at': datetime.now().isoformat(),
            'reactivation': is_reactivation,
        }
        os.makedirs(os.path.dirname(_ACTIVATION_FILE), exist_ok=True)
        with open(_ACTIVATION_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        action = '恢复激活' if is_reactivation else '激活成功'
        logger.info(f"[激活] {action}: {code} ({description})")
        return True, f'{action}！'
    except Exception as e:
        logger.error(f"[激活] 操作失败: {e}")
        return False, f'激活失败: {e}'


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
