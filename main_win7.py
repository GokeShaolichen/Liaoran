"""
了然 v3.0.0 - Windows 7 入口
直接使用 PyQt5，无需兼容层
"""
import sys
import os

win7_dir = os.path.dirname(os.path.abspath(__file__))
if win7_dir not in sys.path:
    sys.path.insert(0, win7_dir)

from gui import run_gui
run_gui()
