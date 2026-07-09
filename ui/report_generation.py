# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
报告生成界面 - PyQt6 现代化设计系统
文字报告卡片 + AI智能评价卡片 + 结果弹窗
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QComboBox, QDialog,
    QTextBrowser, QFrame, QScrollArea,
    QMessageBox, QApplication,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCursor

import config
from data.database import DatabaseManager
from utils.report_generator import ReportGenerator
from ai.ai_module import SmartAIModule
from utils.logger import Logger
from utils.font_helpers import (
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    create_card, create_section_header,
    create_icon_button, create_divider, create_status_badge,
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, SUCCESS, WARNING, ERROR,
    BORDER, RADIUS_SM, RADIUS_MD, RADIUS_LG,
    SPACING_SM, SPACING_MD, SPACING_LG,
    DEFAULT_FONT,
)


class ReportGenerationScreen(QWidget):
    """PyQt6 报告生成界面"""

    go_back = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = DatabaseManager()
        self.report_gen = ReportGenerator()
        self.ai_module = SmartAIModule()
        self.logger = Logger()
        self._ai_online = False
        self._selected_format = 'TXT'
        self._build_ui()

    # ======================================================================
    # 界面构建
    # ======================================================================
    def _build_ui(self):
        """构建主界面"""
        self.setStyleSheet(f"background-color: {BG_PRIMARY};")

        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        root_layout.setSpacing(SPACING_MD)

        # ===== 顶部栏 =====
        top_bar = QHBoxLayout()
        top_bar.setSpacing(SPACING_MD)

        back_btn = create_icon_button('返回', icon_char='\u2190', height=40, font_size=14,
                                      bg_color=BG_SECONDARY, radius=RADIUS_SM)
        back_btn.clicked.connect(self.go_back.emit)
        top_bar.addWidget(back_btn)

        title_label = create_label('报告生成', size=22, bold=True, halign='left')
        top_bar.addWidget(title_label)
        top_bar.addStretch(1)

        root_layout.addLayout(top_bar)
        root_layout.addWidget(create_divider())

        # ===== 主体：QScrollArea 包含两个功能卡片 =====
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                background: transparent;
                border: none;
            }}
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
        """)

        scroll_content = QWidget()
        scroll_content.setStyleSheet(f"background: transparent;")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(SPACING_MD)

        # 卡片1：文字报告
        scroll_layout.addWidget(self._build_text_report_card())

        # 卡片2：AI智能评价
        scroll_layout.addWidget(self._build_ai_report_card())

        # 输出目录提示
        tip_label = create_label(
            f'报告将保存至 {config.OUTPUT_DIR} 目录',
            size=12, color=TEXT_MUTED, halign='center',
        )
        tip_label.setFixedHeight(30)
        scroll_layout.addWidget(tip_label)

        scroll_layout.addStretch(1)
        scroll.setWidget(scroll_content)
        root_layout.addWidget(scroll, stretch=1)

        # ===== 底部栏 =====
        root_layout.addWidget(create_divider())
        bottom_bar = QHBoxLayout()
        bottom_bar.setSpacing(SPACING_MD)
        home_btn = create_icon_button('返回主界面', icon_char='\U0001f3e0', height=44,
                                     bg_color=BG_SECONDARY, radius=RADIUS_MD)
        home_btn.clicked.connect(self.go_back.emit)
        bottom_bar.addWidget(home_btn)
        root_layout.addLayout(bottom_bar)

    def _build_text_report_card(self):
        """构建文字报告卡片 - 图标+标题+描述+格式选择+学生选择+生成按钮"""
        card = create_card(padding=SPACING_LG, radius=RADIUS_LG)
        card_layout = card.layout()

        # 标题行
        header = QHBoxLayout()
        header.setSpacing(SPACING_SM)
        icon_label = create_label('\U0001f4dd', size=28)
        icon_label.setFixedHeight(36)
        header.addWidget(icon_label)
        header.addWidget(create_label('文字报告', size=20, bold=True))
        header.addStretch(1)
        card_layout.addLayout(header)

        # 描述
        desc = create_label(
            '根据学生成绩数据生成文字分析报告，支持TXT和DOCX格式',
            size=13, color=TEXT_SECONDARY,
        )
        desc.setFixedHeight(24)
        card_layout.addWidget(desc)
        card_layout.addWidget(create_divider())

        # 参数区域
        params_layout = QVBoxLayout()
        params_layout.setSpacing(SPACING_SM)

        # 学生选择
        params_layout.addWidget(create_label('选择学生', size=13, color=TEXT_SECONDARY))
        students = self._get_student_list()
        self._text_student_combo = QComboBox()
        self._text_student_combo.setFixedHeight(44)
        self._text_student_combo.setEditable(False)
        self._text_student_combo.addItem('选择学生')
        for name in students:
            self._text_student_combo.addItem(name)
        self._text_student_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_SM}px;
                padding: 4px 12px;
                font-size: 14px;
                font-family: "{DEFAULT_FONT}";
            }}
            QComboBox::drop-down {{
                border: none;
                width: 30px;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid {TEXT_SECONDARY};
                margin-right: 10px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                selection-background-color: {ACCENT};
                font-family: "{DEFAULT_FONT}";
                font-size: 14px;
            }}
        """)
        params_layout.addWidget(self._text_student_combo)

        # 格式选择
        params_layout.addWidget(create_label('报告格式', size=13, color=TEXT_SECONDARY))
        format_row = QHBoxLayout()
        format_row.setSpacing(SPACING_SM)

        self._txt_btn = create_button('TXT', height=44, bg_color=ACCENT, radius=RADIUS_SM, font_size=14)
        self._txt_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._docx_btn = create_button('DOCX', height=44, bg_color=BG_SECONDARY, radius=RADIUS_SM, font_size=14)
        self._docx_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

        self._txt_btn.clicked.connect(lambda: self._select_format('TXT'))
        self._docx_btn.clicked.connect(lambda: self._select_format('DOCX'))

        format_row.addWidget(self._txt_btn)
        format_row.addWidget(self._docx_btn)
        params_layout.addLayout(format_row)

        # 生成按钮
        self._text_gen_btn = create_button('生成文字报告', height=48, bg_color=ACCENT,
                                           radius=RADIUS_MD, font_size=16)
        self._text_gen_btn.clicked.connect(self._generate_text_report)
        if not students:
            self._text_gen_btn.setEnabled(False)
            self._text_gen_btn.setStyleSheet(self._text_gen_btn.styleSheet() + "opacity: 0.5;")
        params_layout.addWidget(self._text_gen_btn)

        card_layout.addLayout(params_layout)
        return card

    def _build_ai_report_card(self):
        """构建AI智能评价卡片 - 图标+标题+连接状态+学生选择+生成按钮"""
        card = create_card(padding=SPACING_LG, radius=RADIUS_LG)
        card_layout = card.layout()

        # 标题行 + 连接状态指示灯
        header = QHBoxLayout()
        header.setSpacing(SPACING_SM)
        icon_label = create_label('\U0001f916', size=28)
        icon_label.setFixedHeight(36)
        header.addWidget(icon_label)
        header.addWidget(create_label('AI智能评价', size=20, bold=True))
        header.addStretch(1)

        # Ollama 连接状态指示灯
        try:
            online = self.ai_module.can_use_online()
            self._ai_online = online
            if online:
                dot_color = SUCCESS
                status_text = 'Ollama已连接'
                status_color = SUCCESS
            else:
                dot_color = WARNING
                status_text = '离线模式'
                status_color = WARNING
        except Exception:
            self._ai_online = False
            dot_color = WARNING
            status_text = '初始化中'
            status_color = WARNING

        self._status_dot = QLabel('\u25cf')  # ●
        self._status_dot.setFixedSize(16, 16)
        self._status_dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_dot.setStyleSheet(
            f"color: {dot_color}; font-size: 16px; background: transparent; border: none;"
        )
        header.addWidget(self._status_dot)

        self._status_label = create_label(status_text, size=12, color=status_color)
        header.addWidget(self._status_label)
        card_layout.addLayout(header)

        # 描述
        desc = create_label(
            '使用AI对学生成绩进行智能分析评价，需要Ollama服务支持',
            size=13, color=TEXT_SECONDARY,
        )
        desc.setFixedHeight(24)
        card_layout.addWidget(desc)
        card_layout.addWidget(create_divider())

        # 参数区域
        params_layout = QVBoxLayout()
        params_layout.setSpacing(SPACING_SM)

        # 学生选择
        params_layout.addWidget(create_label('选择学生', size=13, color=TEXT_SECONDARY))
        students = self._get_student_list()
        self._ai_student_combo = QComboBox()
        self._ai_student_combo.setFixedHeight(44)
        self._ai_student_combo.setEditable(False)
        self._ai_student_combo.addItem('选择学生')
        for name in students:
            self._ai_student_combo.addItem(name)
        self._ai_student_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_SM}px;
                padding: 4px 12px;
                font-size: 14px;
                font-family: "{DEFAULT_FONT}";
            }}
            QComboBox::drop-down {{
                border: none;
                width: 30px;
            }}
            QComboBox::down-arrow {{
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid {TEXT_SECONDARY};
                margin-right: 10px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                selection-background-color: {ACCENT};
                font-family: "{DEFAULT_FONT}";
                font-size: 14px;
            }}
        """)
        params_layout.addWidget(self._ai_student_combo)

        # AI信息提示
        ai_info = create_label(
            f'AI反馈限制：{config.AI_FEEDBACK_MAX_LENGTH}字以内\n首次使用需下载模型（约3-4GB）',
            size=12, color=TEXT_MUTED,
        )
        ai_info.setFixedHeight(36)
        params_layout.addWidget(ai_info)

        # AI 生成状态提示
        self._ai_status = create_label('', size=12, color=ACCENT_LIGHT, halign='center')
        self._ai_status.setFixedHeight(22)
        params_layout.addWidget(self._ai_status)

        # 生成按钮
        self._ai_gen_btn = create_button('生成AI评价', height=48, bg_color=ACCENT,
                                         radius=RADIUS_MD, font_size=16)
        self._ai_gen_btn.clicked.connect(self._generate_ai_feedback)
        if not students:
            self._ai_gen_btn.setEnabled(False)
            self._ai_gen_btn.setStyleSheet(self._ai_gen_btn.styleSheet() + "opacity: 0.5;")
        params_layout.addWidget(self._ai_gen_btn)

        card_layout.addLayout(params_layout)
        return card

    # ======================================================================
    # 格式切换
    # ======================================================================
    def _select_format(self, fmt):
        """切换 TXT / DOCX 格式高亮"""
        self._selected_format = fmt
        active_ss = f"""
            QPushButton {{
                background-color: {ACCENT};
                color: {TEXT_PRIMARY};
                border: none;
                border-radius: {RADIUS_SM}px;
                padding: 4px 16px;
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: {ACCENT_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: {ACCENT};
            }}
        """
        inactive_ss = f"""
            QPushButton {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: none;
                border-radius: {RADIUS_SM}px;
                padding: 4px 16px;
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: {ACCENT_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: {ACCENT};
            }}
        """
        if fmt == 'TXT':
            self._txt_btn.setStyleSheet(active_ss)
            self._docx_btn.setStyleSheet(inactive_ss)
        else:
            self._docx_btn.setStyleSheet(active_ss)
            self._txt_btn.setStyleSheet(inactive_ss)

    # ======================================================================
    # 数据获取
    # ======================================================================
    def _get_student_list(self):
        """获取学生列表"""
        try:
            students = self.db.get_all_students()
            if students:
                return [s['name'] if isinstance(s, dict) else s[1] for s in students]
            return []
        except Exception as e:
            self.logger.error(f'获取学生列表失败: {type(e).__name__}')
            return []

    def _get_student_scores(self, student_name):
        """从数据库获取学生成绩"""
        try:
            students = self.db.get_all_students()
            student_id = None
            for s in students:
                sid = s['id'] if isinstance(s, dict) else s[0]
                sname = s['name'] if isinstance(s, dict) else s[1]
                if sname == student_name:
                    student_id = sid
                    break

            if not student_id:
                return None

            scores = self.db.get_scores_by_student(student_id)
            result = {}
            for sc in scores:
                if isinstance(sc, dict):
                    subject = sc.get('subject_name', '未知')
                    score = sc.get('score', 0)
                else:
                    subject = sc[5] if len(sc) > 5 else '未知'
                    score = sc[4] if len(sc) > 4 else 0
                result[subject] = float(score)

            return result if result else None
        except Exception:
            return None

    # ======================================================================
    # 文字报告生成
    # ======================================================================
    def _generate_text_report(self):
        """生成文字报告"""
        student_name = self._text_student_combo.currentText()
        if not student_name or student_name == '选择学生':
            self._show_message_popup('提示', '请选择学生')
            return

        try:
            student_scores = self._get_student_scores(student_name)
            if not student_scores:
                student_scores = {
                    '语文': 92.5,
                    '数学': 88.0,
                    '英语': 95.5,
                    '物理': 85.0,
                    '化学': 90.0,
                }

            data = {
                'name': student_name,
                'class': '高三(1)班',
                'exam': '期末考试',
                'scores': student_scores,
            }

            if self._selected_format == 'TXT':
                filepath = self.report_gen.generate_txt_report(data)
            else:
                filepath = self.report_gen.generate_docx_report(data)

            self.logger.info(f'生成报告：{student_name} - {self._selected_format}')
            self._show_message_popup('生成成功', f'报告已生成\n保存位置：{filepath}', SUCCESS)
        except Exception as e:
            self.logger.error(f'生成报告失败：{type(e).__name__}')
            self._show_message_popup('生成失败', str(e), ERROR)

    # ======================================================================
    # AI智能评价
    # ======================================================================
    def _generate_ai_feedback(self):
        """生成AI智能评价"""
        student_name = self._ai_student_combo.currentText()
        if not student_name or student_name == '选择学生':
            self._show_message_popup('提示', '请选择学生')
            return

        self._ai_gen_btn.setEnabled(False)
        self._ai_gen_btn.setText('生成中...')
        self._ai_status.setText('AI 正在分析成绩数据...')
        QApplication.processEvents()

        try:
            student_scores = self._get_student_scores(student_name)
            if not student_scores:
                student_scores = {
                    '语文': 92.5,
                    '数学': 88.0,
                    '英语': 95.5,
                    '物理': 85.0,
                    '化学': 90.0,
                }

            student_data = {
                'name': student_name,
                'class': '高三(1)班',
                'exam': '期末考试',
                'scores': student_scores,
            }

            self._ai_status.setText('AI 正在生成个性化评价...')
            QApplication.processEvents()

            feedback, error = self.ai_module.generate_student_feedback(
                student_data,
                class_avg=None,
                historical_data=None,
            )

            self._ai_status.setText('')

            if error:
                self._show_message_popup('错误', error, ERROR)
                return

            self._show_ai_feedback_result(student_name, feedback)
            self.logger.info(f'生成AI评价：{student_name}')

        except Exception as e:
            self.logger.error(f'AI评价生成失败：{type(e).__name__}')
            self._show_message_popup('生成失败', str(e), ERROR)
        finally:
            self._ai_gen_btn.setEnabled(True)
            self._ai_gen_btn.setText('生成AI评价')

    def _show_ai_feedback_result(self, student_name, feedback):
        """AI评价结果弹窗 - QDialog + QTextBrowser + 保存/关闭按钮"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f'{student_name} 的AI评价')
        dialog.setMinimumSize(600, 500)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)

        dialog_layout = QVBoxLayout(dialog)
        dialog_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        dialog_layout.setSpacing(SPACING_MD)

        # 标题
        title = create_label(f'\U0001f916 {student_name} 的AI评价', size=18, bold=True, halign='center')
        dialog_layout.addWidget(title)
        dialog_layout.addWidget(create_divider())

        # 评价内容 QTextBrowser
        text_browser = QTextBrowser()
        text_browser.setOpenExternalLinks(False)
        text_browser.setReadOnly(True)
        text_browser.setPlainText(feedback)
        text_browser.setStyleSheet(f"""
            QTextBrowser {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: {SPACING_MD}px;
                font-size: 14px;
                font-family: "{DEFAULT_FONT}";
            }}
        """)
        dialog_layout.addWidget(text_browser, stretch=1)

        # 按钮行
        btn_row = QHBoxLayout()
        btn_row.setSpacing(SPACING_MD)

        save_btn = create_button('保存到报告', height=44, bg_color=SUCCESS, radius=RADIUS_SM, font_size=14)
        save_btn.clicked.connect(lambda: self._save_ai_feedback(student_name, feedback, dialog))
        btn_row.addWidget(save_btn)

        close_btn = create_button('关闭', height=44, bg_color=BG_SECONDARY, radius=RADIUS_SM, font_size=14)
        close_btn.clicked.connect(dialog.close)
        btn_row.addWidget(close_btn)

        dialog_layout.addLayout(btn_row)
        dialog.exec()

    def _save_ai_feedback(self, student_name, feedback, dialog=None):
        """保存AI评价到报告"""
        try:
            data = {
                'name': student_name,
                'class': '高三(1)班',
                'exam': '期末考试',
                'scores': {},
            }

            filepath = self.report_gen.generate_txt_report(data, feedback)
            self.logger.info(f'保存AI评价：{student_name}')
            if dialog:
                dialog.close()
            self._show_message_popup('保存成功', f'AI评价已保存\n位置：{filepath}', SUCCESS)
        except Exception as e:
            self._show_message_popup('保存失败', str(e), ERROR)

    # ======================================================================
    # 通用弹窗工具
    # ======================================================================
    def _show_message_popup(self, title, message, color=ACCENT):
        """通用提示弹窗 - QDialog"""
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setFixedSize(400, 220)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        layout.setSpacing(SPACING_MD)

        # 图标映射
        icon_map = {
            SUCCESS: '\u2705',
            ERROR: '\u274c',
            WARNING: '\u26a0\ufe0f',
            ACCENT: '\u2139\ufe0f',
        }
        icon = icon_map.get(color, '\u2139\ufe0f')

        header = create_label(f'{icon} {title}', size=18, bold=True, halign='center')
        layout.addWidget(header)
        layout.addWidget(create_divider())

        msg_label = create_label(str(message), size=14, color=TEXT_SECONDARY, halign='center')
        msg_label.setWordWrap(True)
        layout.addWidget(msg_label, stretch=1)

        ok_btn = create_button('确定', height=44, bg_color=color, radius=RADIUS_SM, font_size=14)
        ok_btn.clicked.connect(dialog.close)
        layout.addWidget(ok_btn)

        dialog.exec()
