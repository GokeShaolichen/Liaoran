================================================================
  了然 v3.0.0 - Windows7 兼容版 说明文档
================================================================

一、版本说明
------------
本版本专门针对 Windows 7 系统优化。
原版使用 PyQt6（要求 Windows 10+），本版本使用 PyQt5 作为替代，
通过兼容层（qt_compat.py）让项目代码几乎不用改动即可在 Win7 上运行。


二、系统要求
------------
- 操作系统：Windows 7 SP1（建议 64 位）
- Python：3.8.x（推荐 3.8.10）
  注意：Python 3.9+ 在 Windows 7 上可能无法正常运行
  下载地址：https://www.python.org/ftp/python/3.8.10/python-3.8.10-amd64.exe
  安装时务必勾选 "Add Python to PATH"

- 内存：4GB 以上
- 磁盘空间：500MB 以上


三、安装步骤
------------
  1. 安装 Python 3.8.10
     下载地址：https://www.python.org/ftp/python/3.8.10/python-3.8.10-amd64.exe
     安装时勾选 "Add Python to PATH"

  2. 打开命令提示符（CMD），进入本目录：
     cd /d "本项目路径\Windows7"

  3. 安装依赖：
     pip install -r requirements_win7.txt

  4. 启动程序：
     双击 run_win7.bat
     或执行：python main_win7.py


四、文件说明
------------
  qt_compat.py          - PyQt6->PyQt5 兼容层（核心）
  requirements_win7.txt - Win7 版依赖清单（版本锁定）
  run_win7.bat          - 一键启动脚本
  main_win7.py          - Win7 入口文件（兼容层安装 + polyfill）
  README_WIN7.txt       - 本说明文件


五、兼容层工作原理
------------------
  1. main_win7.py 在启动时安装 sys.meta_path finder
  2. finder 拦截所有 "from PyQt6.QtWidgets import ..." 语句
  3. 将 PyQt6.QtWidgets/QtCore/QtGui 的导入重定向到 qt_compat 模块
  4. qt_compat 模块底层使用 PyQt5，但提供了与 PyQt6 相同的：
     - 枚举全限定名（如 Qt.AlignmentFlag.AlignCenter）
     - QMessageBox.StandardButton.Yes 等
     - QHeaderView.ResizeMode.Stretch 等
     - QFont.Weight.Bold 等
     - QDialog.DialogCode.Accepted 等
  5. 项目源代码无需任何修改


六、已知限制
------------
  1. 动画效果：PyQt5 的部分渲染效果不如 PyQt6，尤其在高 DPI 屏幕上
  2. Python 3.8 语法限制：
     - 不支持 walrus operator (:=)
     - 不支持 match/case 语句
     - 不支持 str.removeprefix/removesuffix（已 polyfill）
     - 不支持 dict | 合并运算符（已 polyfill）
     - 类型提示需使用 from typing import List, Dict
  3. 依赖版本限制：
     - pandas 1.x 替代 2.x，部分数据分析功能可能有细微差异
     - Pillow 9.x 替代 10.x，部分图像处理功能可能受限
     - cryptography 39.x 替代 42.x
  4. Windows 7 已停止官方支持，安全风险需自行承担


七、故障排除
------------
  Q: 启动报 "无法导入 qt_compat 兼容层"
  A: 请确认已安装 PyQt5: pip install PyQt5>=5.15.0

  Q: 报 "ModuleNotFoundError: No module named 'PyQt5'"
  A: 运行 pip install -r requirements_win7.txt 安装依赖

  Q: 启动后界面显示异常/字体模糊
  A: 右键程序 -> 属性 -> 兼容性 -> 禁用显示缩放
     或以管理员身份运行

  Q: 程序启动后立即崩溃
  A: 1. 确认 Python 版本为 3.8.x（python --version）
     2. 确认 PyQt5 版本为 5.15.x
     3. 确认系统已安装 VC++ 2015-2019 运行库

  Q: pip install 报错 "No matching distribution"
  A: Python 3.8 已于 2024-10 停止支持，可能需要使用旧版 pip
     或指定 --index-url: pip install --index-url https://pypi.org/simple/ ...


八、依赖版本对照（Win10/11 vs Win7）
--------------------------------------
  依赖          Win10/11 版本     Win7 版本
  PyQt          PyQt6>=6.6.0     PyQt5>=5.15.0
  pandas        >=2.2.0          >=1.5.0,<2.0.0
  Pillow        >=10.0.0         >=9.0.0,<10.0.0
  cryptography  >=42.0.0         >=39.0.0,<42.0.0
  python-docx   >=1.1.0          >=0.8.11
  requests      >=2.31.0         >=2.28.0
  其他依赖      相同              相同


================================================================
  Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System
================================================================
