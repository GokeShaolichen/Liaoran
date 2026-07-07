# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
系统设置界面 - PyQt6 现代化设计
卡片列表布局，所有设置直接在页面内展示
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox,
    QMessageBox, QScrollArea, QFrame, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCursor

import config
from utils.logger import Logger
from utils.font_helpers import (
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    create_card, create_section_header, create_icon_button,
    create_divider, create_status_badge,
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, SUCCESS, WARNING, ERROR,
    BORDER, RADIUS_SM, RADIUS_MD, RADIUS_LG, SPACING_XS, SPACING_SM, SPACING_MD, SPACING_LG,
)


class SchemeButton(QFrame):
    """色系预览按钮 - 包含名称和色块预览"""

    clicked = pyqtSignal(str)  # 发射 scheme_name

    def __init__(self, scheme_name='', display_name='', colors=None, parent=None):
        super().__init__(parent)
        self.scheme_name = scheme_name
        self._is_selected = False
        self._colors = colors or []

        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._apply_default_style()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACING_SM, SPACING_SM, SPACING_SM, SPACING_SM)
        layout.setSpacing(4)

        # 色系名称
        name_label = create_label(display_name, size=13, color=TEXT_PRIMARY,
                                   halign='center')
        name_label.setMinimumHeight(24)
        layout.addWidget(name_label)

        # 色块预览行
        color_row = QHBoxLayout()
        color_row.setSpacing(2)
        color_row.setContentsMargins(0, 0, 0, 0)
        for color_hex in self._colors:
            swatch = QLabel()
            swatch.setMinimumHeight(20)
            swatch.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            swatch.setStyleSheet(f"""
                QLabel {{
                    background-color: {color_hex};
                    border: none;
                    border-radius: 4px;
                }}
            """)
            color_row.addWidget(swatch)
        layout.addLayout(color_row)

    def _apply_default_style(self):
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {BG_CARD};
                border: 2px solid {BORDER};
                border-radius: {RADIUS_MD}px;
            }}
        """)

    def set_selected(self, selected):
        self._is_selected = selected
        if selected:
            self.setStyleSheet(f"""
                QFrame {{
                    background-color: {BG_CARD};
                    border: 2px solid {ACCENT};
                    border-radius: {RADIUS_MD}px;
                }}
            """)
        else:
            self._apply_default_style()

    def mousePressEvent(self, event):
        self.clicked.emit(self.scheme_name)
        super().mousePressEvent(event)


class SystemSettingsScreen(QWidget):
    go_back = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.logger = Logger()
        self._template_input = None
        self._chart_combo = None
        self._scheme_buttons = {}
        self._selected_scheme = 'default'
        self._build_ui()

    def _build_ui(self):
        # 主布局
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ===== 顶部栏 =====
        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(SPACING_LG, SPACING_MD, SPACING_LG, SPACING_MD)

        back_btn = create_icon_button('返回', '<-', bg_color=BG_CARD,
                                      text_color=TEXT_PRIMARY, height=40,
                                      radius=RADIUS_SM, font_size=14)
        back_btn.clicked.connect(self.go_back.emit)
        top_bar.addWidget(back_btn)

        title_label = create_label('系统设置', size=22, bold=True,
                                   color=TEXT_PRIMARY, halign='left')
        top_bar.addWidget(title_label, 1)
        root_layout.addLayout(top_bar)
        root_layout.addWidget(create_divider())

        # ===== 主体 QScrollArea =====
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: {BG_PRIMARY};
                border: none;
            }}
        """)

        scroll_widget = QWidget()
        main_layout = QVBoxLayout(scroll_widget)
        main_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        main_layout.setSpacing(SPACING_LG)

        # ---------- 卡片1: 图表标题自定义 ----------
        main_layout.addWidget(create_section_header('图表标题自定义'))

        card1 = create_card(orientation='vertical', padding=SPACING_MD,
                            bg_color=BG_SECONDARY, radius=RADIUS_LG)

        # 图表类型选择
        card1.layout().addWidget(
            create_label('选择图表类型', size=14, color=TEXT_SECONDARY, halign='left')
        )

        self._chart_combo = QComboBox()
        self._chart_combo.setMinimumHeight(44)
        self._chart_combo.setEditable(False)
        chart_types = list(config.CHART_TITLE_TEMPLATES.keys())
        self._chart_combo.addItems(chart_types)
        self._chart_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {BG_CARD};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 8px 12px;
                font-size: 14px;
                font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
            }}
            QComboBox::drop-down {{
                border: none;
                width: 30px;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: 6px solid transparent;
                border-right: 6px solid transparent;
                border-top: 8px solid {TEXT_SECONDARY};
                margin-right: 10px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                selection-background-color: {ACCENT};
                outline: none;
            }}
        """)
        self._chart_combo.currentTextChanged.connect(self._on_chart_type_changed)
        card1.layout().addWidget(self._chart_combo)

        # 当前模板显示
        card1.layout().addWidget(
            create_label('标题模板', size=14, color=TEXT_SECONDARY, halign='left')
        )

        self._template_input = QLineEdit()
        self._template_input.setMinimumHeight(44)
        self._template_input.setPlaceholderText('输入标题模板，如：{班级} {科目} 成绩分布图')
        self._template_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {BG_CARD};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 8px 12px;
                font-size: 14px;
                font-family: "Microsoft YaHei", "PingFang SC", sans-serif;
            }}
            QLineEdit:focus {{
                border: 1px solid {ACCENT};
            }}
        """)
        card1.layout().addWidget(self._template_input)

        # 按钮行
        btn_row1 = QHBoxLayout()
        btn_row1.setSpacing(SPACING_SM)

        save_btn = create_icon_button('保存', '💾', bg_color=ACCENT,
                                      text_color=TEXT_PRIMARY, height=48,
                                      radius=RADIUS_MD, font_size=14)
        save_btn.clicked.connect(self._save_chart_title)
        btn_row1.addWidget(save_btn)

        reset_btn = create_icon_button('恢复默认', '<->', bg_color=BG_CARD,
                                        text_color=TEXT_SECONDARY, height=48,
                                        radius=RADIUS_MD, font_size=14)
        reset_btn.clicked.connect(self._reset_chart_title)
        btn_row1.addWidget(reset_btn)
        card1.layout().addLayout(btn_row1)

        # 保存状态提示
        self._save_status = QLabel('')
        self._save_status.setStyleSheet(f"color: {SUCCESS}; font-size: 12px;")
        self._save_status.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._save_status.setFixedHeight(20)
        card1.layout().addWidget(self._save_status)

        main_layout.addWidget(card1)
        main_layout.addWidget(create_divider())

        # ---------- 卡片2: 色系自定义 ----------
        main_layout.addWidget(create_section_header('色系自定义'))

        card2 = create_card(orientation='vertical', padding=SPACING_MD,
                            bg_color=BG_SECONDARY, radius=RADIUS_LG)

        card2.layout().addWidget(
            create_label('选择色系', size=14, color=TEXT_SECONDARY, halign='left')
        )

        # 色系预览按钮行
        scheme_row = QHBoxLayout()
        scheme_row.setSpacing(SPACING_SM)

        scheme_labels = {
            'default': '默认',
            'warm': '暖色',
            'cool': '冷色',
            'nature': '自然',
        }
        for scheme_name in config.COLOR_SCHEMES:
            display_name = scheme_labels.get(scheme_name, scheme_name)
            scheme_btn = SchemeButton(
                scheme_name=scheme_name,
                display_name=display_name,
                colors=config.COLOR_SCHEMES[scheme_name]
            )
            scheme_btn.clicked.connect(self._select_scheme)
            self._scheme_buttons[scheme_name] = scheme_btn
            scheme_row.addWidget(scheme_btn, 1)

        card2.layout().addLayout(scheme_row)

        # 应用按钮
        apply_btn = create_icon_button('应用色系', '🎨', bg_color=ACCENT,
                                       text_color=TEXT_PRIMARY, height=48,
                                       radius=RADIUS_MD, font_size=14)
        apply_btn.clicked.connect(lambda: self._apply_color_scheme(self._selected_scheme))
        card2.layout().addWidget(apply_btn)

        main_layout.addWidget(card2)
        main_layout.addWidget(create_divider())

        # ---------- 卡片3: 占位符说明 ----------
        main_layout.addWidget(create_section_header('占位符说明'))

        card3 = create_card(orientation='vertical', padding=SPACING_MD,
                            bg_color=BG_SECONDARY, radius=RADIUS_LG)

        card3.layout().addWidget(
            create_label('可用占位符', size=14, color=TEXT_SECONDARY, halign='left')
        )

        placeholders = [
            ('{班级}', '班级名称'),
            ('{科目}', '科目名称'),
            ('{学生}', '学生姓名'),
            ('{考试}', '考试名称'),
            ('{日期}', '当前日期'),
            ('{年级}', '年级名称'),
        ]

        for ph, desc in placeholders:
            ph_row = QHBoxLayout()
            ph_row.setSpacing(SPACING_SM)
            ph_row.setContentsMargins(0, 2, 0, 2)

            # 占位符标签
            ph_badge = create_status_badge(ph, color=BG_CARD)
            ph_row.addWidget(ph_badge)

            # 箭头
            ph_row.addWidget(create_label('->', size=14, color=TEXT_MUTED, halign='center'))

            # 说明
            ph_row.addWidget(create_label(desc, size=14, color=TEXT_PRIMARY, halign='left'))
            ph_row.addStretch()
            card3.layout().addLayout(ph_row)

        card3.layout().addWidget(create_divider())

        # 使用示例
        card3.layout().addWidget(
            create_label('使用示例', size=14, color=TEXT_SECONDARY, halign='left')
        )
        card3.layout().addWidget(
            create_label('模板：{班级} {科目} 成绩分布图',
                         size=13, color=TEXT_MUTED, halign='left')
        )
        card3.layout().addWidget(
            create_label('效果：高三(1)班 数学 成绩分布图',
                         size=13, color=ACCENT_LIGHT, halign='left')
        )

        main_layout.addWidget(card3)

        # 底部留白
        main_layout.addStretch()

        scroll.setWidget(scroll_widget)
        root_layout.addWidget(scroll)

        # 初始化模板输入框
        self._on_chart_type_changed(self._chart_combo.currentText())

    # ===== 卡片1: 图表标题自定义 =====
    def _on_chart_type_changed(self, text):
        if text in config.CHART_TITLE_TEMPLATES:
            self._template_input.setText(config.CHART_TITLE_TEMPLATES[text])

    def _save_chart_title(self):
        template_text = self._template_input.text().strip()
        if not template_text:
            QMessageBox.information(self, '提示', '请输入标题模板')
            return

        try:
            chart_type = self._chart_combo.currentText()
            config.CHART_TITLE_TEMPLATES[chart_type] = template_text
            self.logger.info(f'保存图表标题模板：{chart_type} = {template_text}')
            self._save_status.setText('配置已保存')
            # 3秒后自动清除
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(3000, lambda: self._save_status.setText(''))
        except Exception as e:
            self._save_status.setStyleSheet(f"color: {ERROR}; font-size: 12px;")
            self._save_status.setText(f'保存失败: {str(e)[:30]}')
            from PyQt6.QtCore import QTimer
            QTimer.singleShot(3000, lambda: self._save_status.setText(''))
            QTimer.singleShot(3000, lambda: self._save_status.setStyleSheet(f"color: {SUCCESS}; font-size: 12px;"))

    def _reset_chart_title(self):
        try:
            default_templates = {
                'bar': '{班级} {科目} 成绩分布图',
                'line': '{学生} {科目} 成绩变化趋势',
                'pie': '{班级} ABC线占比',
                'radar': '{班级} 各科成绩雷达图',
                'scatter': '{班级} {科目} 成绩散点图',
                'boxplot': '{班级} {科目} 成绩箱线图',
                'gauge': '{班级} {科目} 班级均分仪表盘',
                'funnel': '{班级} {科目} 漏斗图',
                'heatmap': '{班级} {科目} 成绩热力图',
                'treemap': '{班级} {科目} 矩形树图',
                'wordcloud': '{班级} 学习关键词云',
                'polar': '{班级} {科目} 极坐标图',
                'parallel': '{班级} 多维度分析',
            }
            config.CHART_TITLE_TEMPLATES.update(default_templates)
            # 刷新输入框
            self._on_chart_type_changed(self._chart_combo.currentText())
            QMessageBox.information(self, '成功', '已恢复默认设置')
            self.logger.info('恢复图表标题默认设置')
        except Exception as e:
            QMessageBox.critical(self, '错误', f'恢复失败：{str(e)}')

    # ===== 卡片2: 色系自定义 =====
    def _select_scheme(self, scheme_name):
        self._selected_scheme = scheme_name
        for key, btn in self._scheme_buttons.items():
            btn.set_selected(key == scheme_name)

    def _apply_color_scheme(self, scheme_name):
        try:
            config.CURRENT_COLOR_SCHEME = scheme_name
            self.logger.info(f'应用色系：{scheme_name}')
            QMessageBox.information(self, '成功', f'色系 "{scheme_name}" 已应用')
        except Exception as e:
            QMessageBox.critical(self, '错误', f'应用失败：{str(e)}')
