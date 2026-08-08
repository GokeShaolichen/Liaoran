========================================
了然 (Liaoran) - 第三代 - 打包说明总览
========================================

项目结构：
packaging/
├── windows/          # Windows 打包脚本
│   ├── build_windows.bat     PyInstaller 打包
│   └── build_installer.bat   一键构建（PyInstaller + Advanced Installer）
├── linux/            # Linux 打包脚本
└── android/          # Android 打包脚本

各平台打包环境要求：

Windows 打包：
- 在 Windows 10 上进行打包
- 需要 Python 3.13+
- Advanced Installer 21.6（生成安装包）
- PyInstaller 打包脚本位于 .venv\pack_liaoran.py

Linux 打包：
- 在 KylinOS (银河麒麟) 上进行打包
- 需要 Python 3.13+
- 可以打包为可执行文件或 DEB 包

Android 打包：
- 在 Windows 10 上进行打包
- 需要 Python 3.13+
- Android 需要额外安装 Java JDK

打包步骤：

1. 选择目标平台
2. 进入对应目录
3. 阅读该目录下的 README.txt
4. 按照说明运行打包脚本

注意事项：
- 首次打包需要较长时间
- 确保网络连接正常
- 确保有足够的磁盘空间
- 各平台详细说明见各自目录下的 README.txt

========================================
