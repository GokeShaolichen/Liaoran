了然 v3.0.0 - Windows 7 版本
================================

本版本直接使用 PyQt5 编写 GUI，专门为 Windows 7 优化。
项目源代码已从 PyQt6 转换为 PyQt5，无需兼容层。

系统要求
--------
- Windows 7 SP1 (64-bit)
- Python 3.8.x (推荐 3.8.10)
- 4GB+ RAM

安装步骤
--------
1. 安装 Python 3.8.10
2. 双击 run_win7.bat 自动安装依赖
   或手动: pip install -r requirements_win7.txt
3. 双击 run_win7.bat 启动

文件说明
--------
main_win7.py          - 启动入口
requirements_win7.txt - 依赖列表（PyQt5 5.15.x）
run_win7.bat          - 一键启动脚本
*.py                  - 项目源代码（已转换为 PyQt5）

与 Windows 10/11 版的区别
--------------------------
- GUI 框架: PyQt5 (原版 PyQt6)
- Python 版本: 3.8 (原版支持 3.9+)
- pandas 版本: 1.5.x (原版 2.x)
- 其他功能完全一致
- 数据格式兼容，可共享数据库文件

已知限制
--------
- Python 3.8 不支持 walrus operator (:=)
- pandas 1.x 部分 API 与 2.x 略有差异
- 部分动画效果可能不如 Win10/11 版流畅
- Pillow 9.x 不支持 AVIF 格式

依赖对照
--------
依赖         Win10/11版       Win7版
------       ----------       ------
PyQt         6.6+             5.15.x
pandas       2.2+             1.5.x
Pillow       10.0+            9.x
cryptography 42.0+            39.x
requests     2.31+            2.28+
openpyxl     3.1+             3.0.x
dulwich      0.22+            0.21.x

故障排除
--------
Q: 启动时报 "No module named 'PyQt5'"
A: 运行 pip install -r requirements_win7.txt

Q: 启动时报 "DLL load failed"
A: 安装 Visual C++ Redistributable 2015-2022
   https://aka.ms/vs/17/release/vc_redist.x64.exe

Q: 界面中文乱码
A: 确保 Windows 7 安装了中文字体（微软雅黑）
