# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
Ollama自动管理模块
用于自动安装、启动、下载模型
- 国内镜像源加速
- 模型存储在工作目录
- 环境变量自动配置
"""
import os
import subprocess
import requests
import zipfile
import tarfile
import platform
import time
import shutil
import re
from pathlib import Path


try:
    import config
except ImportError:
    class _DummyConfig:
        OLLAMA_BASE_URL = 'http://localhost:11434'
        APP_DATA_PATH = os.path.join(os.path.expanduser('~'), '.liaoran')
    config = _DummyConfig()


class OllamaManager:
    """
    Ollama自动管理器
    - 自动检测系统
    - 下载对应平台的Ollama（国内镜像加速）
    - 启动/停止（环境变量自动配置）
    - 下载模型
    """

    def __init__(self):
        self.system = platform.system().lower()
        self.arch = self._detect_arch()
        self.ollama_install_dir = self._get_install_dir()
        self.ollama_bin = self._get_bin_path()
        self.models_dir = self._get_models_dir()

        # 断线检测相关
        self._health_check_running = False
        self._is_running_flag = False
        self._status_callback = None

    def _detect_arch(self):
        """检测CPU架构"""
        try:
            if self.system == "windows":
                return "amd64"
            elif self.system == "darwin":
                proc = platform.processor()
                return "arm64" if proc == "arm" else "amd64"
            else:
                machine = platform.machine()
                return "amd64" if machine == "x86_64" else machine
        except Exception:
            return "amd64"

    def _get_install_dir(self) -> Path:
        """Ollama安装目录（工作目录下）"""
        try:
            base = getattr(config, 'APP_DATA_PATH', None)
            if base:
                return Path(base) / "ollama"
        except Exception:
            pass
        return Path(os.path.expanduser("~")) / ".liaoran" / "ollama"

    def _get_bin_path(self) -> Path:
        """Ollama可执行文件路径"""
        if self.system == "windows":
            return self.ollama_install_dir / "ollama.exe"
        return self.ollama_install_dir / "ollama"

    def _get_models_dir(self) -> Path:
        """模型存储目录（工作目录下）"""
        return self.ollama_install_dir / "models"

    def _build_env(self):
        """构建Ollama运行所需的环境变量"""
        env = os.environ.copy()
        # 模型存储到工作目录
        env["OLLAMA_MODELS"] = str(self.models_dir)
        # Ollama监听地址
        env["OLLAMA_HOST"] = "127.0.0.1:11434"
        # 将ollama安装目录加入PATH
        env["PATH"] = os.pathsep.join([str(self.ollama_install_dir), env.get("PATH", "")])
        return env

    # ==================== 状态检查 ====================

    def is_installed(self) -> bool:
        """检查Ollama是否已安装"""
        return self.ollama_bin.exists()

    def is_running(self) -> bool:
        """检查Ollama服务是否运行"""
        try:
            with requests.get(f"{config.OLLAMA_BASE_URL}/api/tags", timeout=3) as resp:
                return resp.status_code == 200
        except Exception:
            return False

    def check_model(self, model_name: str) -> bool:
        """检查模型是否已下载"""
        try:
            env = self._build_env()
            result = subprocess.run(
                [str(self.ollama_bin), "list"],
                capture_output=True, text=True, env=env, timeout=10
            )
            # 精确匹配：按行分割后检查每行的第一个字段
            for line in result.stdout.strip().split('\n'):
                parts = line.split()
                if parts and parts[0] == model_name:
                    return True
            return False
        except Exception:
            return False

    def list_models(self):
        """列出已下载的模型"""
        try:
            env = self._build_env()
            result = subprocess.run(
                [str(self.ollama_bin), "list"],
                capture_output=True, text=True, env=env, timeout=10
            )
            return result.stdout.strip()
        except Exception as e:
            return f"错误: {e}"

    def list_local_models_parsed(self):
        """解析已下载的模型列表，返回结构化数据"""
        try:
            env = self._build_env()
            result = subprocess.run(
                [str(self.ollama_bin), "list"],
                capture_output=True, text=True, env=env, timeout=10
            )
            if result.returncode != 0:
                return []

            lines = result.stdout.strip().split('\n')
            models = []
            # 跳过表头
            for line in lines[1:]:
                parts = line.split()
                if len(parts) >= 4:
                    models.append({
                        'name': parts[0],
                        'id': parts[1] if len(parts) > 1 else '',
                        'size': parts[2] if len(parts) > 2 else '',
                        'modified': ' '.join(parts[3:]) if len(parts) > 3 else ''
                    })
            return models
        except Exception:
            return []

    def delete_model(self, model_name: str) -> bool:
        """删除本地模型"""
        try:
            env = self._build_env()
            result = subprocess.run(
                [str(self.ollama_bin), "rm", model_name],
                capture_output=True, text=True, env=env, timeout=60
            )
            return result.returncode == 0
        except Exception:
            return False

    def get_model_size(self, model_name: str) -> str:
        """获取模型大小"""
        try:
            models = self.list_local_models_parsed()
            for m in models:
                if m['name'] == model_name:
                    return m['size']
            return ''
        except Exception:
            return ''

    # ==================== 安装 ====================

    def install_ollama(self, callback=None) -> bool:
        """安装Ollama（国内镜像加速）"""
        if self.is_installed():
            if callback:
                callback("complete", 100, "Ollama已安装")
            return True

        try:
            self.ollama_install_dir.mkdir(parents=True, exist_ok=True)
            self.models_dir.mkdir(parents=True, exist_ok=True)

            # 探测最佳下载源
            if callback:
                callback("downloading", 0, "正在探测国内镜像源...")
            url = self._get_download_url()
            if not url:
                if callback:
                    callback("error", 0, f"不支持的平台: {self.system} {self.arch}")
                return False

            if callback:
                callback("downloading", 5, f"下载源: {url.split('/')[2]}")

            # 下载
            download_path = self._download_file(url, callback)
            if not download_path:
                return False

            # 解压
            if callback:
                callback("extracting", 70, "正在解压...")
            self._extract_archive(download_path)

            # 清理下载文件
            try:
                os.remove(download_path)
            except Exception:
                pass

            # Linux/Mac设置可执行权限
            if self.system != "windows":
                try:
                    os.chmod(self.ollama_bin, 0o755)
                except Exception:
                    pass

            if callback:
                callback("complete", 100, "Ollama安装成功")
            return True

        except Exception as e:
            if callback:
                callback("error", 0, f"安装失败: {str(e)}")
            return False

    def _get_download_url(self):
        """获取下载URL（优先国内镜像，依次探测）"""
        if self.system == "windows":
            filename = "ollama-windows-amd64.zip"
        elif self.system == "darwin":
            filename = "Ollama-darwin.zip"
        elif self.system == "linux":
            filename = f"ollama-linux-{self.arch}.tar.zst"
        else:
            return None

        # 版本号：与当前Ollama发布版本保持一致
        # 如需更新，请访问 https://github.com/ollama/ollama/releases
        version_tag = "v0.30.7"
        github_base = f"https://github.com/ollama/ollama/releases/download/{version_tag}/{filename}"

        # 国内镜像源（GitHub Release代理）
        mirrors = [
            f"https://mirror.ghproxy.com/{github_base}",
            f"https://ghps.cc/{github_base}",
            f"https://hub.gitmirror.com/{github_base}",
            f"https://github.moeyy.xyz/{github_base}",
            f"https://kkgithub.com/{github_base}",
            f"https://gh.7ed.net/{github_base}",
            f"https://gh.yzuu.cf/{github_base}",
            f"https://gh-proxy.com/{github_base}",
            f"https://cors.isteed.cc/github.com/{github_base}",
            f"https://gh.api.99988866.xyz/{github_base}",
        ]

        # 依次探测，用GET请求前4KB验证连通性
        for url in mirrors:
            try:
                resp = requests.get(
                    url, timeout=5, stream=True,
                    headers={'Range': 'bytes=0-4095'},
                    allow_redirects=True
                )
                if resp.status_code in (200, 206):
                    # 验证返回的是二进制文件而非HTML错误页
                    content_type = resp.headers.get('content-type', '')
                    if 'text/html' not in content_type:
                        return url
            except Exception:
                continue

        # 所有镜像失败，回退GitHub
        return github_base

    def _download_file(self, url, callback=None):
        """流式下载文件（支持大文件，含下载速度显示）"""
        filename = os.path.basename(url)
        # 下载到临时文件
        temp_path = self.ollama_install_dir / f"_download_{filename}"

        resp = None
        try:
            resp = requests.get(url, stream=True, timeout=300, allow_redirects=True)
            resp.raise_for_status()

            total = int(resp.headers.get('content-length', 0))
            downloaded = 0
            last_report = 0
            last_size = 0
            last_time = time.time()

            with open(temp_path, 'wb') as f:
                for chunk in resp.iter_content(chunk_size=65536):  # 64KB chunks
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if callback and total > 0:
                            progress = int(downloaded / total * 60) + 5  # 5-65%
                            # 每2%报告一次
                            if progress - last_report >= 2:
                                last_report = progress
                                mb = downloaded / (1024 * 1024)
                                total_mb = total / (1024 * 1024)
                                # 计算下载速度
                                now = time.time()
                                speed = (downloaded - last_size) / (now - last_time) / 1024 / 1024 if now > last_time else 0
                                last_size = downloaded
                                last_time = now
                                if speed > 0.1:
                                    speed_str = f"{speed:.1f}MB/s"
                                else:
                                    speed_str = f"{speed*1024:.0f}KB/s"
                                callback("downloading", progress,
                                         f"下载中 {mb:.0f}MB/{total_mb:.0f}MB ({speed_str})")

            return str(temp_path)
        except Exception as e:
            print(f"下载失败: {e}")
            # 清理不完整的文件
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception:
                pass
            return None
        finally:
            # 确保响应关闭，避免资源泄漏
            if resp is not None:
                resp.close()

    def _is_safe_path(self, base, target):
        """校验目标路径是否在基础目录内，防止路径遍历（Zip Slip/Tar Slip）"""
        base = os.path.realpath(base)
        target = os.path.realpath(target)
        try:
            return os.path.commonpath([base, target]) == base
        except ValueError:
            # 不同驱动器等无法比较的情况，视为不安全
            return False

    def _extract_archive(self, path):
        """解压安装包（不依赖系统 zstd/tar 命令）"""
        target_dir = str(self.ollama_install_dir)
        if path.endswith('.zip'):
            with zipfile.ZipFile(path, 'r') as zf:
                # Zip Slip 防护：校验所有成员路径均在目标目录内
                for name in zf.namelist():
                    dest = os.path.join(target_dir, name)
                    if not self._is_safe_path(target_dir, dest):
                        raise RuntimeError(f"检测到不安全的解压路径（Zip Slip）: {name}")
                zf.extractall(self.ollama_install_dir)
        elif path.endswith('.tar.gz'):
            with tarfile.open(path, 'r:gz') as tf:
                # Tar Slip 防护：校验所有成员路径均在目标目录内
                for member in tf.getmembers():
                    dest = os.path.join(target_dir, member.name)
                    if not self._is_safe_path(target_dir, dest):
                        raise RuntimeError(f"检测到不安全的解压路径（Tar Slip）: {member.name}")
                tf.extractall(self.ollama_install_dir)
        elif path.endswith('.tar.zst'):
            # 优先使用 zstandard Python 库（不依赖系统命令）
            try:
                import zstandard as zstd
                import io
                dctx = zstd.ZstdDecompressor()
                with open(path, 'rb') as f:
                    decompressed = dctx.decompress(f.read())
                with tarfile.open(fileobj=io.BytesIO(decompressed), mode='r:') as tf:
                    # Tar Slip 防护：校验所有成员路径均在目标目录内
                    for member in tf.getmembers():
                        dest = os.path.join(target_dir, member.name)
                        if not self._is_safe_path(target_dir, dest):
                            raise RuntimeError(f"检测到不安全的解压路径（Tar Slip）: {member.name}")
                    tf.extractall(self.ollama_install_dir)
            except Exception as zstd_err:
                # zstandard 库不可用或解压失败，尝试系统命令（最后手段）
                print(f"[Ollama] zstandard 库解压失败: {zstd_err}，尝试系统命令回退")
                if shutil.which('zstd') is not None:
                    result = subprocess.run(['zstd', '-d', path, '-o', str(self.ollama_install_dir / 'ollama')],
                           check=False, capture_output=True)
                    if result.returncode != 0:
                        raise RuntimeError(f"系统 zstd 命令解压失败: {result.stderr.decode(errors='replace')}")
                elif shutil.which('tar') is not None and '--zstd' in subprocess.run(
                    ['tar', '--help'], capture_output=True, text=True).stdout:
                    result = subprocess.run(['tar', '--zstd', '-xf', path, '-C', str(self.ollama_install_dir)],
                           check=False, capture_output=True)
                    if result.returncode != 0:
                        raise RuntimeError(f"系统 tar 命令解压失败: {result.stderr.decode(errors='replace')}")
                else:
                    raise RuntimeError(
                        "无法解压 .tar.zst：zstandard 库解压失败且系统无 zstd/tar 命令。"
                        f"原始错误: {zstd_err}"
                    )
        else:
            shutil.move(path, str(self.ollama_bin))

    # ==================== 启动/停止 ====================

    def start_ollama(self) -> bool:
        """启动Ollama服务"""
        if not self.is_installed():
            return False

        try:
            env = self._build_env()

            if self.system == "windows":
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startupinfo.wShowWindow = subprocess.SW_HIDE
                subprocess.Popen(
                    [str(self.ollama_bin), "serve"],
                    env=env,
                    startupinfo=startupinfo,
                    creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)
                )
            else:
                subprocess.Popen(
                    [str(self.ollama_bin), "serve"],
                    env=env,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )

            # 等待服务就绪
            for i in range(15):
                time.sleep(1)
                if self.is_running():
                    return True
            return self.is_running()

        except Exception as e:
            print(f"启动Ollama失败: {e}")
            return False

    def stop_ollama(self):
        """停止Ollama服务（使用 psutil，不依赖系统 taskkill/pkill 命令）"""
        try:
            import psutil
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    name = (proc.info.get('name') or '').lower()
                    cmdline = proc.info.get('cmdline') or []
                    cmdline_str = ' '.join(str(c) for c in cmdline).lower()

                    # 匹配 ollama 进程
                    if 'ollama' in name or ('ollama' in cmdline_str and 'serve' in cmdline_str):
                        proc.terminate()
                        try:
                            proc.wait(timeout=5)
                        except psutil.TimeoutExpired:
                            proc.kill()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
        except Exception:
            pass

    # ==================== 模型管理 ====================

    def pull_model(self, model_name: str, callback=None) -> bool:
        """拉取模型（使用正确的环境变量）"""
        if not self.is_installed():
            return False

        process = None
        try:
            env = self._build_env()
            process = subprocess.Popen(
                [str(self.ollama_bin), "pull", model_name],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                env=env,
                bufsize=1
            )

            for line in process.stdout:
                line = line.strip()
                if callback:
                    try:
                        match = re.search(r'(\d+)%', line)
                        if match:
                            progress = int(match.group(1))
                            callback("pulling", progress, f"拉取模型 {model_name}: {progress}%")
                        else:
                            callback("pulling", 50, line)
                    except Exception:
                        pass

            process.wait()
            return process.returncode == 0
        except Exception as e:
            print(f"拉取模型失败: {e}")
            return False
        finally:
            # 确保进程资源被正确清理
            if process is not None:
                try:
                    if process.stdout is not None:
                        process.stdout.close()
                except Exception:
                    pass
                try:
                    if process.poll() is None:
                        process.terminate()
                        try:
                            process.wait(timeout=5)
                        except Exception:
                            process.kill()
                except Exception:
                    pass

    def run_inference(self, model_name: str, prompt: str, timeout=120) -> str:
        """运行推理（使用正确的环境变量）"""
        if not self.is_installed():
            return "[错误] Ollama未安装"

        try:
            env = self._build_env()
            result = subprocess.run(
                [str(self.ollama_bin), "run", model_name, prompt],
                capture_output=True, text=True, env=env, timeout=timeout
            )
            return result.stdout.strip()
        except subprocess.TimeoutExpired:
            return "[错误] 推理超时"
        except Exception as e:
            return f"[错误] 推理失败: {e}"

    # ==================== 断线检测 ====================

    def _check_running_internal(self) -> bool:
        """内部方法：检查Ollama是否运行（不依赖requests超时阻塞）"""
        try:
            resp = requests.get(f"{config.OLLAMA_BASE_URL}/api/tags", timeout=3)
            return resp.status_code == 200
        except Exception:
            return False

    def start_health_check(self, callback=None):
        """启动后台心跳检测 Ollama 服务状态"""
        import threading
        self._status_callback = callback
        self._health_check_running = True
        self._is_running_flag = self._check_running_internal()

        def _check():
            while self._health_check_running:
                time.sleep(10)
                if not self._health_check_running:
                    break
                was_running = self._is_running_flag
                self._is_running_flag = self._check_running_internal()
                if was_running and not self._is_running_flag:
                    try:
                        if self._status_callback:
                            self._status_callback("disconnected", 0, "Ollama 服务断开")
                    except Exception:
                        pass

        t = threading.Thread(target=_check, daemon=True)
        t.start()

    def stop_health_check(self):
        """停止后台心跳检测"""
        self._health_check_running = False


# 全局实例
ollama_manager = OllamaManager()
