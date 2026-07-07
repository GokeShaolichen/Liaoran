# -*- coding: utf-8 -*-
"""
了然 v3.0.0 - Windows7 入口
在导入项目模块之前，先安装 PyQt6->PyQt5 兼容层。
本文件应从 Windows7 目录执行: python main_win7.py

兼容策略：
  1. 通过 sys.meta_path 拦截所有 PyQt6 导入，重定向到 qt_compat
  2. qt_compat 底层使用 PyQt5，并提供 PyQt6 的枚举全限定名
  3. 添加 Python 3.8 polyfill（removeprefix/removesuffix 等）
"""

import sys
import os

# ============================================================
# 1. 路径配置
# ============================================================
win7_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(win7_dir)

# 将 Windows7 目录和项目根目录都加入 sys.path
for p in (win7_dir, project_root):
    if p not in sys.path:
        sys.path.insert(0, p)

# ============================================================
# 2. Python 3.8 兼容 polyfill
# ============================================================
if sys.version_info < (3, 9):
    # str.removeprefix / str.removesuffix（Python 3.9+）
    if not hasattr(str, 'removeprefix'):
        def _removeprefix(self, prefix):
            if self.startswith(prefix):
                return self[len(prefix):]
            return self
        str.removeprefix = _removeprefix

    if not hasattr(str, 'removesuffix'):
        def _removesuffix(self, suffix):
            if suffix and self.endswith(suffix):
                return self[:-len(suffix)]
            return self
        str.removesuffix = _removesuffix

    # dict merge operator | (Python 3.9+)
    if not hasattr(dict, '__or__'):
        def _dict_or(self, other):
            result = {**self}
            result.update(other)
            return result
        def _dict_ior(self, other):
            self.update(other)
            return self
        dict.__or__ = _dict_or
        dict.__ior__ = _dict_ior

    print("[Win7 兼容层] Python 3.8 polyfill 已加载")

# ============================================================
# 3. PyQt6 -> PyQt5 兼容层安装
# ============================================================
# 创建 meta_path finder，拦截所有 PyQt6.xxx 的导入请求，
# 将其重定向到 qt_compat 模块（该模块底层使用 PyQt5）。

import importlib

class PyQt6CompatFinder:
    """拦截 PyQt6 导入，重定向到 qt_compat（PyQt5 兼容层）"""

    def find_module(self, fullname, path=None):
        """旧式 finder API（Python 3.3-3.11 兼容）"""
        if fullname.startswith('PyQt6'):
            return self
        return None

    def load_module(self, fullname):
        """将 PyQt6.QtWidgets 等导入映射到 qt_compat 的对应子模块"""
        if fullname in sys.modules:
            return sys.modules[fullname]

        # 提取子模块名：PyQt6.QtWidgets -> QtWidgets
        # PyQt6.QtCore -> QtCore
        # PyQt6.QtGui -> QtGui
        sub = fullname.split('.', 1)[-1] if '.' in fullname else ''

        # 预加载 qt_compat 以确保兼容层初始化完成
        try:
            import qt_compat
        except ImportError:
            raise ImportError(
                "无法导入 qt_compat 兼容层。\n"
                "请确保 PyQt5 已安装: pip install PyQt5>=5.15.0\n"
                "并确认 qt_compat.py 位于: " + win7_dir
            )

        if not sub:
            # PyQt6（无子模块）-> qt_compat 本体
            sys.modules[fullname] = qt_compat
            return qt_compat

        # PyQt6.QtWidgets -> qt_compat (qt_compat 导出了所有 QtWidgets 的符号)
        # PyQt6.QtCore -> qt_compat (qt_compat 导出了所有 QtCore 的符号)
        # PyQt6.QtGui -> qt_compat (qt_compat 导出了所有 QtGui 的符号)
        # 所有子模块都指向同一个 qt_compat 模块，
        # 因为 qt_compat 已经从 PyQt5 的三个子包导出了所有符号
        sys.modules[fullname] = qt_compat
        return qt_compat

# 安装 finder（插入到最前面，优先于其他 finder）
sys.meta_path.insert(0, PyQt6CompatFinder())

print("[Win7 兼容层] PyQt6->PyQt5 兼容层已安装 (meta_path finder)")

# ============================================================
# 4. 启动主程序
# ============================================================
# 从 main.py 导入 main() 函数并执行
# 此时所有 from PyQt6.xxx import ... 语句都会被重定向到 qt_compat
try:
    from main import main
    main()
except Exception as e:
    print(f"[Win7 兼容层] 启动失败: {e}")
    import traceback
    traceback.print_exc()
    print()
    print("如果遇到兼容性问题，请检查:")
    print("  1. Python 版本是否为 3.8.x")
    print("  2. PyQt5 版本是否为 5.15.x")
    print("  3. 其他依赖是否使用 requirements_win7.txt 安装")
    input("按回车键退出...")
