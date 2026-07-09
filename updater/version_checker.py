"""
版本检查器 - 支持版本状态控制
"""
import json
import urllib.request
import urllib.error
from PyQt6.QtCore import QThread, pyqtSignal


class VersionInfo:
    """版本信息"""
    STATUS_BETA = 'beta'        # 测试版 - 用户可选择
    STATUS_RELEASE = 'release'  # 正式版 - 支持自动更新
    STATUS_DEPRECATED = 'deprecated'  # 下架 - 提示更新
    STATUS_DISABLED = 'disabled'      # 停用 - 强制更新

    def __init__(self, data: dict):
        self.version = data.get('version', '')
        self.status = data.get('status', 'release')
        self.download_url = data.get('download_url', '')
        self.download_url_backup = data.get('download_url_backup', '')
        self.package_hash = data.get('package_hash', '')
        self.package_size = data.get('package_size', 0)
        self.release_notes = data.get('release_notes', '')
        self.force_update = data.get('force_update', False)
        self.min_version = data.get('min_version', '0.0.0')
        self.deprecated_versions = data.get('deprecated_versions', [])

    def to_dict(self) -> dict:
        return {
            'version': self.version,
            'status': self.status,
            'download_url': self.download_url,
            'download_url_backup': self.download_url_backup,
            'package_hash': self.package_hash,
            'package_size': self.package_size,
            'release_notes': self.release_notes,
            'force_update': self.force_update,
            'min_version': self.min_version,
            'deprecated_versions': self.deprecated_versions,
        }

    def is_force_update(self, current_version: str) -> bool:
        """当前版本是否需要强制更新"""
        if self.status == self.STATUS_DISABLED:
            return True
        if self.force_update:
            return True
        if current_version in self.deprecated_versions:
            return True
        return False

    def is_beta(self) -> bool:
        return self.status == self.STATUS_BETA


def _compare_versions(v1: str, v2: str) -> int:
    """比较版本号，v1>v2返回1，v1<v2返回-1，相等返回0"""
    try:
        a = [int(x) for x in v1.split('.')]
        b = [int(x) for x in v2.split('.')]
        for i in range(max(len(a), len(b))):
            av = a[i] if i < len(a) else 0
            bv = b[i] if i < len(b) else 0
            if av > bv:
                return 1
            if av < bv:
                return -1
        return 0
    except Exception:
        return 0


class VersionChecker(QThread):
    """后台版本检查线程"""
    check_finished = pyqtSignal(bool, object, str)  # (has_update, version_info, error_msg)

    def __init__(self, current_version: str, version_urls: list, parent=None):
        super().__init__(parent)
        self.current_version = current_version
        self.version_urls = version_urls

    def run(self):
        version_info = None
        last_error = ''

        for url in self.version_urls:
            if not url:
                continue
            try:
                req = urllib.request.Request(
                    url,
                    headers={'User-Agent': 'Liaoran-Updater/1.0'}
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    data = json.loads(resp.read().decode('utf-8'))
                    version_info = VersionInfo(data)
                    break
            except Exception as e:
                last_error = str(e)
                continue

        if version_info is None:
            self.check_finished.emit(False, None, last_error)
            return

        cmp = _compare_versions(version_info.version, self.current_version)
        has_update = cmp > 0
        self.check_finished.emit(has_update, version_info, '')
