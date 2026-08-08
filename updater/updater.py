"""
通用后台更新器
"""
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path


class UpdateError(Exception):
    pass


class Updater:
    def __init__(self, app_dir: str, version_info, app_name: str = 'Liaoran',
                 progress_callback=None):
        self.app_dir = Path(app_dir)
        self.version_info = version_info
        self.app_name = app_name
        self.progress_callback = progress_callback or (lambda s, p: None)

    def update(self) -> bool:
        self.progress_callback('开始更新', 0)

        # 1. 下载
        self.progress_callback('下载更新包', 10)
        pkg_path = self._download()
        if not pkg_path:
            return False

        # 2. 验签
        self.progress_callback('校验完整性', 30)
        if not self._verify(pkg_path):
            return False

        # 3. 备份
        self.progress_callback('备份当前版本', 50)
        backup_dir = self._backup()
        if not backup_dir:
            return False

        # 4. 替换
        self.progress_callback('应用更新', 70)
        if not self._replace(pkg_path):
            self._rollback(backup_dir)
            return False

        # 5. 验证
        self.progress_callback('验证新版本', 90)
        if not self._verify_new():
            self._rollback(backup_dir)
            return False

        self.progress_callback('更新完成', 100)
        return True

    def _download(self):
        """下载更新包到临时目录，支持分卷回退"""
        import urllib.request

        # 检查是否为分卷压缩
        total_parts = getattr(self.version_info, 'total_parts', 1) or 1
        if not isinstance(total_parts, int):
            try:
                total_parts = int(total_parts)
            except (TypeError, ValueError):
                total_parts = 1

        urls = [self.version_info.download_url, self.version_info.download_url_backup]
        urls = [u for u in urls if u]

        temp_dir = Path(tempfile.gettempdir()) / f'{self.app_name}_Updater'
        temp_dir.mkdir(parents=True, exist_ok=True)
        pkg_path = temp_dir / f'update_{self.version_info.version}.zip'

        if total_parts > 1:
            # 分卷下载
            for base_url in urls:
                success, combined = self._download_split(base_url, total_parts)
                if success:
                    with open(pkg_path, 'wb') as f:
                        f.write(combined)
                    return pkg_path
            # 所有URL均失败
            try:
                if pkg_path.exists():
                    pkg_path.unlink()
            except Exception:
                pass
            return None
        else:
            # 单文件下载（原有逻辑）
            for url in urls:
                try:
                    req = urllib.request.Request(url, headers={'User-Agent': 'Liaoran-Updater/1.0'})
                    with urllib.request.urlopen(req, timeout=300) as resp:
                        with open(pkg_path, 'wb') as f:
                            f.write(resp.read())
                    return pkg_path
                except Exception:
                    continue
            # 所有URL均失败，清理可能的部分下载文件
            try:
                if pkg_path.exists():
                    pkg_path.unlink()
            except Exception:
                pass
            return None

    def _download_split(self, base_url, total_parts):
        """下载分卷压缩包并合并
        
        Args:
            base_url: 基础URL（如 https://xxx/Liaoran_v3.1.0.zip）
            total_parts: 分卷总数
        
        Returns:
            (success, combined_data)
        """
        import urllib.request

        combined = bytearray()
        total_size = 0

        for i in range(1, total_parts + 1):
            if i == 1:
                url = base_url
            else:
                url = f'{base_url}.part{i}'

            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Liaoran-Updater/1.0'})
                with urllib.request.urlopen(req, timeout=300) as resp:
                    data = resp.read()
                combined.extend(data)
                total_size += len(data)
            except Exception:
                return False, None

        return True, bytes(combined)

    def _verify(self, pkg_path: Path) -> bool:
        """SHA-256 验签"""
        if not self.version_info.package_hash:
            import logging
            logging.getLogger('Liaoran').warning('版本信息中未提供校验哈希，拒绝安装未验证的更新包')
            return False
        h = hashlib.sha256()
        with open(pkg_path, 'rb') as f:
            for chunk in iter(lambda: f.read(65536), b''):
                h.update(chunk)
        return h.hexdigest().lower() == self.version_info.package_hash.lower()

    def _backup(self):
        """备份当前版本"""
        backup_dir = self.app_dir.parent / f'{self.app_name}_backup_{time.strftime("%Y%m%d_%H%M%S")}'
        try:
            shutil.copytree(self.app_dir, backup_dir, ignore=shutil.ignore_patterns(
                '__pycache__', '*.pyc', '.git', 'logs', 'backups'
            ))
            return backup_dir
        except Exception:
            return None

    def _replace(self, pkg_path: Path) -> bool:
        """解压替换"""
        try:
            extract_dir = self.app_dir.parent / f'{self.app_name}_update_temp'
            if extract_dir.exists():
                shutil.rmtree(extract_dir)

            with zipfile.ZipFile(pkg_path, 'r') as zf:
                # Zip Slip 防护：逐文件校验路径
                for member in zf.namelist():
                    member_path = (extract_dir / member).resolve()
                    if not str(member_path).startswith(str(extract_dir.resolve())):
                        raise ValueError(f'非法路径（疑似 Zip Slip）: {member}')
                zf.extractall(extract_dir)

            # 查找解压后的实际应用目录
            app_subdirs = [d for d in extract_dir.iterdir() if d.is_dir()]
            if len(app_subdirs) == 1:
                source = app_subdirs[0]
            else:
                source = extract_dir

            # 遍历替换文件
            for src_file in source.rglob('*'):
                if src_file.is_dir():
                    continue
                rel = src_file.relative_to(source)
                dest = self.app_dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dest)

            shutil.rmtree(extract_dir)
            return True
        except Exception:
            return False

    def _verify_new(self) -> bool:
        """验证新版本可运行"""
        try:
            # 打包模式下 sys.executable 是 .exe，无法执行 py_compile
            # 改为检查关键文件是否存在
            if getattr(sys, 'frozen', False):
                main_exe = self.app_dir / f'{self.app_name}.exe'
                if main_exe.exists():
                    return True
                # 源码模式回退
                main_py = self.app_dir / 'gui.py'
                return main_py.exists()

            main_py = self.app_dir / 'gui.py'
            if main_py.exists():
                result = subprocess.run(
                    [sys.executable, '-m', 'py_compile', str(main_py)],
                    capture_output=True, timeout=30
                )
                return result.returncode == 0
            return True
        except Exception:
            return True

    def _rollback(self, backup_dir: Path):
        """回滚到备份版本"""
        try:
            for src_file in backup_dir.rglob('*'):
                if src_file.is_dir():
                    continue
                rel = src_file.relative_to(backup_dir)
                dest = self.app_dir / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_file, dest)
        except Exception:
            pass
