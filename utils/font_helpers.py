# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
设计系统工厂 - 字体、颜色、组件工厂 (PyQt6 版本)
提供统一的现代化深色主题设计系统和中文支持
"""

import platform
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QColor
from PyQt6.QtWidgets import (
    QLabel,
    QPushButton,
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QProgressBar,
    QWidget,
)

# ============================================================
# 颜色常量 - 深色主题
# ============================================================
BG_PRIMARY = '#1a1a2e'       # 深蓝黑 - 主背景
BG_SECONDARY = '#16213e'     # 深蓝 - 次要背景
BG_CARD = '#0f3460'          # 卡片蓝 - 卡片/面板背景
ACCENT = '#e94560'           # 强调红 - 主强调色
ACCENT_LIGHT = '#ff6b81'     # 浅强调红 - hover/高亮
TEXT_PRIMARY = '#ffffff'      # 白色 - 主要文字
TEXT_SECONDARY = '#a0a0b0'   # 灰蓝 - 次要文字
TEXT_MUTED = '#606070'       # 暗灰 - 辅助/禁用文字
SUCCESS = '#2ed573'          # 绿色 - 成功
WARNING = '#ffa502'          # 橙色 - 警告
ERROR = '#ff4757'            # 红色 - 错误
DANGER = '#f38ba8'           # 粉红 - 危险操作（删除、退出等）
BORDER = '#2a2a4a'           # 暗紫灰 - 边框

# ============================================================
# 圆角常量
# ============================================================
RADIUS_SM = 8
RADIUS_MD = 12
RADIUS_LG = 16
RADIUS_XL = 24

# ============================================================
# 间距常量
# ============================================================
SPACING_XS = 2
SPACING_SM = 4
SPACING_MD = 6
SPACING_LG = 8
SPACING_XL = 12

# ============================================================
# 字体设置
# ============================================================
_system = platform.system()
if _system == 'Windows':
    DEFAULT_FONT = 'Microsoft YaHei'
elif _system == 'Darwin':
    DEFAULT_FONT = 'PingFang SC'
else:
    DEFAULT_FONT = 'Noto Sans CJK SC'


def get_font(size=14, bold=False):
    """获取 QFont 对象

    Args:
        size: 字体大小 (默认 14)
        bold: 是否加粗 (默认 False)
    """
    font = QFont(DEFAULT_FONT, size)
    font.setBold(bold)
    return font


# ============================================================
# 深色主题全局样式表
# ============================================================
DARK_STYLESHEET = f"""
/* ---- 全局 ---- */
QWidget {{
    background-color: {BG_PRIMARY};
    color: {TEXT_PRIMARY};
    font-family: "{DEFAULT_FONT}", "Microsoft YaHei", "PingFang SC",
                 "Noto Sans CJK SC", "SimHei", sans-serif;
    font-size: 14px;
}}

/* ---- QLabel ---- */
QLabel {{
    background: transparent;
    color: {TEXT_PRIMARY};
    padding: 0px;
}}

/* ---- QPushButton ---- */
QPushButton {{
    background-color: {BG_CARD};
    color: {TEXT_PRIMARY};
    border: none;
    border-radius: {RADIUS_MD}px;
    padding: 8px 16px;
    font-size: 14px;
}}
QPushButton:hover {{
    background-color: {ACCENT_LIGHT};
}}
QPushButton:pressed {{
    background-color: {ACCENT};
}}

/* ---- QLineEdit ---- */
QLineEdit {{
    background-color: {BG_SECONDARY};
    color: {TEXT_PRIMARY};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_MD}px;
    padding: 8px 12px;
    font-size: 14px;
}}
QLineEdit:focus {{
    border: 1px solid {ACCENT};
}}
QLineEdit::placeholder-text {{
    color: {TEXT_MUTED};
}}

/* ---- QProgressBar ---- */
QProgressBar {{
    background-color: {BORDER};
    border: none;
    border-radius: {RADIUS_SM}px;
    height: 8px;
    text-align: center;
    color: {TEXT_PRIMARY};
    font-size: 12px;
}}
QProgressBar::chunk {{
    background-color: {ACCENT};
    border-radius: {RADIUS_SM}px;
}}

/* ---- QFrame 卡片 ---- */
QFrame[class="card"] {{
    background-color: {BG_CARD};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_LG}px;
}}

/* ---- 滚动条 ---- */
QScrollBar:vertical {{
    background: {BG_PRIMARY};
    width: 8px;
    border: none;
}}
QScrollBar::handle:vertical {{
    background: {BORDER};
    border-radius: 4px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {ACCENT};
}}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{
    height: 0px;
}}
QScrollBar:horizontal {{
    background: {BG_PRIMARY};
    height: 8px;
    border: none;
}}
QScrollBar::handle:horizontal {{
    background: {BORDER};
    border-radius: 4px;
    min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {ACCENT};
}}
QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

/* ---- 分割线 ---- */
QFrame[class="divider"] {{
    background-color: {BORDER};
    border: none;
    max-height: 1px;
}}
"""


# ============================================================
# 辅助函数
# ============================================================
def _parse_color(color_str):
    """将十六进制颜色字符串解析为 (r, g, b, a) 元组，范围 0-1"""
    color_str = color_str.lstrip('#')
    if len(color_str) == 6:
        r = int(color_str[0:2], 16) / 255.0
        g = int(color_str[2:4], 16) / 255.0
        b = int(color_str[4:6], 16) / 255.0
        return (r, g, b, 1.0)
    elif len(color_str) == 8:
        r = int(color_str[0:2], 16) / 255.0
        g = int(color_str[2:4], 16) / 255.0
        b = int(color_str[4:6], 16) / 255.0
        a = int(color_str[6:8], 16) / 255.0
        return (r, g, b, a)
    return (1, 1, 1, 1)


def _hex_to_qcolor(color_str):
    """将十六进制颜色字符串转为 QColor"""
    rgba = _parse_color(color_str)
    return QColor(
        int(rgba[0] * 255),
        int(rgba[1] * 255),
        int(rgba[2] * 255),
        int(rgba[3] * 255),
    )


# ============================================================
# 基础组件工厂
# ============================================================

def create_chinese_label(text, **kwargs):
    """创建支持中文的 QLabel，默认深色主题样式

    Args:
        text: 显示文本
        bold: 是否加粗 (bool)
        color: 文字颜色 (str, 十六进制)
        size: 字体大小 (pt)
        halign: 水平对齐 ('left', 'center', 'right')
        valign: 垂直对齐 ('top', 'middle', 'bottom')
        **kwargs: 其他传递给 QLabel 的参数
    """
    bold = kwargs.pop('bold', False)
    color = kwargs.pop('color', TEXT_PRIMARY)
    # 兼容 size 和 font_size 两种参数名
    size = kwargs.pop('size', kwargs.pop('font_size', 14))
    # 对齐参数（不传给 QLabel 构造函数）
    halign = kwargs.pop('halign', 'left')
    valign = kwargs.pop('valign', 'middle')

    label = QLabel(str(text), **kwargs)

    font = QFont(DEFAULT_FONT, size)
    font.setBold(bold)
    label.setFont(font)

    label.setStyleSheet(f"color: {color}; background: transparent;")

    # 水平对齐
    align_map_h = {'left': Qt.AlignmentFlag.AlignLeft, 'center': Qt.AlignmentFlag.AlignHCenter,
                   'right': Qt.AlignmentFlag.AlignRight}
    # 垂直对齐
    align_map_v = {'top': Qt.AlignmentFlag.AlignTop, 'middle': Qt.AlignmentFlag.AlignVCenter,
                   'bottom': Qt.AlignmentFlag.AlignBottom}

    label.setAlignment(align_map_h.get(halign, Qt.AlignmentFlag.AlignLeft)
                        | align_map_v.get(valign, Qt.AlignmentFlag.AlignVCenter))

    return label


def create_chinese_button(text, **kwargs):
    """创建支持中文的 QPushButton，深色主题 + 圆角 + hover 效果

    Args:
        text: 按钮文字
        bg_color: 背景颜色 (默认 BG_CARD)
        text_color: 文字颜色 (默认 TEXT_PRIMARY)
        radius: 圆角半径 (默认 RADIUS_MD)
        font_size: 字体大小
        height: 按钮高度
        **kwargs: 其他传递给 QPushButton 的参数
    """
    bg_color = kwargs.pop('bg_color', BG_CARD)
    text_color = kwargs.pop('text_color', TEXT_PRIMARY)
    radius = kwargs.pop('radius', RADIUS_MD)
    font_size = kwargs.pop('font_size', 12)
    height = kwargs.pop('height', 32)

    btn = QPushButton(str(text), **kwargs)

    font = QFont(DEFAULT_FONT, font_size)
    btn.setFont(font)

    btn.setFixedHeight(height)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)

    btn.setStyleSheet(f"""
        QPushButton {{
            background-color: {bg_color};
            color: {text_color};
            border: none;
            border-radius: {radius}px;
            padding: 4px 16px;
        }}
        QPushButton:hover {{
            background-color: {ACCENT_LIGHT};
        }}
        QPushButton:pressed {{
            background-color: {ACCENT};
        }}
    """)

    return btn


# ============================================================
# 设计系统工厂函数
# ============================================================

def create_card(**kwargs):
    """创建卡片容器 QFrame - 深色背景、圆角、内边距

    Args:
        padding: 内边距 (默认 SPACING_MD)
        radius: 圆角半径 (默认 RADIUS_LG)
        bg_color: 背景颜色 (默认 BG_CARD)
        orientation: 布局方向 ('vertical' / 'horizontal'，默认 'vertical')
        **kwargs: 其他传递给 QFrame 的参数
    """
    padding = kwargs.pop('padding', SPACING_MD)
    radius = kwargs.pop('radius', RADIUS_LG)
    bg_color = kwargs.pop('bg_color', BG_CARD)
    orientation = kwargs.pop('orientation', 'vertical')

    card = QFrame(**kwargs)
    card.setProperty("class", "card")

    if orientation == 'horizontal':
        layout = QHBoxLayout(card)
    else:
        layout = QVBoxLayout(card)

    layout.setContentsMargins(padding, padding, padding, padding)
    layout.setSpacing(SPACING_SM)

    card.setStyleSheet(f"""
        QFrame {{
            background-color: {bg_color};
            border: 1px solid {BORDER};
            border-radius: {radius}px;
        }}
    """)

    return card


def create_section_header(text):
    """创建区域标题 QLabel - 大号、白色、左对齐

    Args:
        text: 标题文本
    """
    return create_chinese_label(
        text,
        size=22,
        bold=True,
        color=TEXT_PRIMARY,
        halign='left',
    )


def create_icon_button(text, icon_char='', **kwargs):
    """创建带图标字符的 QPushButton

    Args:
        text: 按钮文字
        icon_char: 图标 Unicode 字符
        bg_color: 背景颜色
        text_color: 文字颜色
        radius: 圆角半径
        **kwargs: 其他传递给底层按钮的参数
    """
    display_text = f'{icon_char} {text}' if icon_char else str(text)
    return create_chinese_button(display_text, **kwargs)


def create_status_badge(text, color=ACCENT, bg_color=None):
    """创建状态标签 QLabel - 小号圆角标签

    Args:
        text: 标签文本
        color: 标签背景颜色 (默认 ACCENT)，兼容 bg_color 别名
        bg_color: color 的别名，用于兼容调用方
    """
    # 兼容两种参数名
    if bg_color is not None:
        color = bg_color

    badge = QLabel(f'  {str(text)}  ')
    font = QFont(DEFAULT_FONT, 12)
    badge.setFont(font)
    badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

    badge.setStyleSheet(f"""
        QLabel {{
            background-color: {color};
            color: {TEXT_PRIMARY};
            border: none;
            border-radius: {RADIUS_SM}px;
            padding: {SPACING_XS}px {SPACING_SM}px;
        }}
    """)

    return badge


def create_progress_bar(max_value=100):
    """创建 QProgressBar 组件

    Args:
        max_value: 最大值 (默认 100)
    """
    bar = QProgressBar()
    bar.setRange(0, max_value)
    bar.setValue(0)
    bar.setTextVisible(True)
    bar.setFormat('%p%')
    bar.setFixedHeight(28)

    bar.setStyleSheet(f"""
        QProgressBar {{
            background-color: {BORDER};
            border: none;
            border-radius: {RADIUS_SM}px;
            height: 8px;
            text-align: center;
            color: {TEXT_PRIMARY};
            font-size: 12px;
            font-family: "{DEFAULT_FONT}";
        }}
        QProgressBar::chunk {{
            background-color: {ACCENT};
            border-radius: {RADIUS_SM}px;
        }}
    """)

    return bar


def create_search_input(hint_text=''):
    """创建搜索框 QWidget - 带圆角，内含 QLineEdit

    Args:
        hint_text: 占位提示文字
    """
    container = QWidget()
    layout = QHBoxLayout(container)
    layout.setContentsMargins(SPACING_SM, SPACING_XS, SPACING_SM, SPACING_XS)
    layout.setSpacing(SPACING_SM)

    # 搜索图标标签
    icon = QLabel('\U0001f50d')
    icon.setFixedSize(36, 36)
    icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
    icon.setStyleSheet(f"background: transparent; font-size: 18px;")
    layout.addWidget(icon)

    # 输入框
    input_field = QLineEdit()
    input_field.setPlaceholderText(hint_text or '\u641c\u7d22...')
    input_field.setFrame(False)
    input_field.setStyleSheet(f"""
        QLineEdit {{
            background-color: {BG_SECONDARY};
            color: {TEXT_PRIMARY};
            border: 1px solid {BORDER};
            border-radius: {RADIUS_MD}px;
            padding: {SPACING_SM}px {SPACING_SM}px;
            font-size: 14px;
            font-family: "{DEFAULT_FONT}";
        }}
        QLineEdit:focus {{
            border: 1px solid {ACCENT};
        }}
    """)
    layout.addWidget(input_field)

    container.setFixedHeight(44)

    # 将 input_field 暴露为属性，方便外部访问
    container.search_input = input_field
    return container


def create_divider():
    """创建水平分割线 QFrame"""
    divider = QFrame()
    divider.setFrameShape(QFrame.Shape.HLine)
    divider.setFrameShadow(QFrame.Shadow.Plain)
    divider.setFixedHeight(1)
    divider.setStyleSheet(f"""
        QFrame {{
            background-color: {BORDER};
            border: none;
            max-height: 1px;
        }}
    """)
    return divider


def create_empty_state(message=''):
    """创建空状态提示 QWidget

    Args:
        message: 提示信息文本
    """
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(SPACING_XL, SPACING_XL, SPACING_XL, SPACING_XL)
    layout.setSpacing(SPACING_MD)

    icon_label = create_chinese_label(
        '\U0001f4ed',
        size=48,
        halign='center',
        valign='middle',
    )
    icon_label.setFixedHeight(60)
    layout.addWidget(icon_label, 0, Qt.AlignmentFlag.AlignHCenter)

    msg_label = create_chinese_label(
        message or '\u6682\u65e0\u6570\u636e',
        size=16,
        color=TEXT_MUTED,
        halign='center',
        valign='middle',
    )
    layout.addWidget(msg_label, 0, Qt.AlignmentFlag.AlignHCenter)

    layout.addStretch()
    return container
