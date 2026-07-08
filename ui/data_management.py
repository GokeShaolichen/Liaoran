# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
数据管理界面 - PyQt6 现代化设计系统
功能卡片网格 + 分步导入流程 + 现代化弹窗
"""

import sys
import os
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox,
    QFileDialog, QDialog, QFrame,
    QComboBox, QTextBrowser,
    QListWidget, QListWidgetItem,
    QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCursor

import config
from data.database import DatabaseManager
from utils.excel_reader import ExcelReader
from utils.logger import Logger
from utils.font_helpers import (
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    create_card, create_section_header,
    create_icon_button, create_divider, create_status_badge,
    create_empty_state,
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, SUCCESS, WARNING, ERROR,
    BORDER, RADIUS_SM, RADIUS_MD, RADIUS_LG,
    SPACING_XS, SPACING_SM, SPACING_MD, SPACING_LG
)

try:
    from utils.font_helpers import DEFAULT_FONT
except ImportError:
    DEFAULT_FONT = '"Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif'


class FeatureCard(QFrame):
    """功能卡片 - 可点击的 2x2 网格卡片"""

    clicked = pyqtSignal()

    def __init__(self, icon='', title='', description='', color=ACCENT, parent=None):
        super().__init__(parent)
        self._color = color

        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFixedHeight(160)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACING_MD, SPACING_MD, SPACING_MD, SPACING_MD)
        layout.setSpacing(SPACING_SM)

        # 图标行
        icon_row = QHBoxLayout()
        icon_row.setSpacing(SPACING_SM)
        icon_label = QLabel(icon)
        icon_label.setStyleSheet(
            f"background: transparent; border: none; font-size: 28px;"
        )
        icon_row.addWidget(icon_label)
        title_label = QLabel(title)
        title_label.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 16px; font-weight: bold; "
            f"background: transparent; border: none;"
        )
        icon_row.addWidget(title_label)
        icon_row.addStretch()
        layout.addLayout(icon_row)

        # 描述
        desc_label = QLabel(description)
        desc_label.setFixedHeight(24)
        desc_label.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 12px; "
            f"background: transparent; border: none;"
        )
        layout.addWidget(desc_label)

        layout.addStretch()

        # 操作按钮
        self.action_btn = QPushButton('进入')
        self.action_btn.setFixedHeight(36)
        self.action_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.action_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: {TEXT_PRIMARY};
                border: none;
                border-radius: {RADIUS_SM}px;
                padding: 4px 16px;
                font-size: 13px;
                font-family: "{DEFAULT_FONT}";
            }}
            QPushButton:hover {{
                background-color: {ACCENT_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: {ACCENT};
            }}
        """)
        self.action_btn.clicked.connect(self.clicked.emit)
        layout.addWidget(self.action_btn)

        self._apply_style()

    def _apply_style(self):
        self.setStyleSheet(f"""
            FeatureCard {{
                background-color: {BG_CARD};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_LG}px;
            }}
        """)

    def set_disabled(self, disabled):
        if disabled:
            self.setEnabled(False)
            self.setStyleSheet(f"""
                FeatureCard {{
                    background-color: {BG_SECONDARY};
                    border: 1px solid {BORDER};
                    border-radius: {RADIUS_LG}px;
                    opacity: 0.3;
                }}
            """)


class DataManagementScreen(QWidget):
    """数据管理界面"""

    go_back = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = DatabaseManager()
        self.excel_reader = ExcelReader()
        self.logger = Logger()
        self._current_role = ''
        self._build_ui()

    # ======================================================================
    # 角色控制
    # ======================================================================
    def set_role(self, role_key):
        """设置当前角色，控制回收站可见性"""
        self._current_role = role_key
        is_developer = self._get_is_developer()
        if hasattr(self, '_recycle_card'):
            if is_developer:
                self._recycle_card.show()
                self._recycle_card.set_disabled(False)
            else:
                self._recycle_card.hide()

    def _get_is_developer(self):
        return (self._current_role == 'DEVELOPER'
                or config.role_has_permission(self._current_role, 'DEVELOPER'))

    # ======================================================================
    # 界面构建
    # ======================================================================
    def _build_ui(self):
        """构建主界面"""
        self.setStyleSheet(f"background-color: {BG_PRIMARY};")

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        main_layout.setSpacing(SPACING_MD)

        # ===== 顶部栏 =====
        top_bar = QHBoxLayout()
        top_bar.setSpacing(SPACING_MD)

        back_btn = create_icon_button('返回', icon_char='\u2190', height=40, font_size=14,
                                      bg_color=BG_SECONDARY, radius=RADIUS_SM)
        back_btn.clicked.connect(self._on_go_back)
        top_bar.addWidget(back_btn)

        title_label = create_label('数据管理', bold=True, font_size=22, halign='left')
        top_bar.addWidget(title_label)
        top_bar.addStretch()

        main_layout.addLayout(top_bar)
        main_layout.addWidget(create_divider())

        # ===== 主体：2x2 功能卡片网格 =====
        grid_layout = QGridLayout()
        grid_layout.setSpacing(SPACING_MD)

        # 卡片1：导入Excel数据
        import_card = FeatureCard(
            icon='\U0001f4e5',
            title='导入Excel数据',
            description='从Excel文件导入考试成绩数据',
            color=ACCENT,
        )
        import_card.clicked.connect(self._show_import_dialog)
        grid_layout.addWidget(import_card, 0, 0)

        # 卡片2：查看历史数据
        history_card = FeatureCard(
            icon='\U0001f4cb',
            title='查看历史数据',
            description='查看已导入的考试和成绩',
            color='#5470c6',
        )
        history_card.clicked.connect(self._show_history_dialog)
        grid_layout.addWidget(history_card, 0, 1)

        # 卡片3：批量删除数据
        delete_card = FeatureCard(
            icon='\U0001f5d1\ufe0f',
            title='批量删除数据',
            description='删除指定班级的数据',
            color=WARNING,
        )
        delete_card.clicked.connect(self._show_delete_dialog)
        grid_layout.addWidget(delete_card, 1, 0)

        # 卡片4：回收站（仅开发者可见）
        self._recycle_card = FeatureCard(
            icon='\U0001f504',
            title='回收站',
            description='查看和恢复已删除数据',
            color=SUCCESS,
        )
        self._recycle_card.clicked.connect(self._show_recycle_bin)
        self._recycle_card.hide()  # 默认隐藏，等 set_role 控制
        grid_layout.addWidget(self._recycle_card, 1, 1)

        main_layout.addLayout(grid_layout)

        # ===== 提示信息 =====
        tip_label = create_label(
            '提示：删除的数据会在30天后自动永久删除',
            font_size=12, color=TEXT_MUTED, halign='center',
        )
        tip_label.setFixedHeight(30)
        main_layout.addWidget(tip_label, 0, Qt.AlignmentFlag.AlignHCenter)

        main_layout.addStretch()

        # ===== 底部 =====
        main_layout.addWidget(create_divider())
        bottom_bar = QHBoxLayout()
        bottom_bar.setContentsMargins(0, SPACING_SM, 0, 0)
        home_btn = create_icon_button('返回主界面', icon_char='\U0001f3e0', height=44,
                                      bg_color=BG_SECONDARY, radius=RADIUS_MD)
        home_btn.clicked.connect(self._on_go_back)
        bottom_bar.addWidget(home_btn)
        main_layout.addLayout(bottom_bar)

    def _on_go_back(self):
        self.go_back.emit()

    # ======================================================================
    # 导入Excel数据 - 分步流程
    # ======================================================================
    def _show_import_dialog(self):
        """第1步：文件选择"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择Excel文件', '',
            'Excel文件 (*.xls *.xlsx);;所有文件 (*)'
        )
        if not file_path:
            return
        self._show_preview_dialog(file_path)

    def _show_preview_dialog(self, file_path):
        """第2步：预览确认"""
        df, error = self.excel_reader.read_excel(file_path)
        if error:
            QMessageBox.critical(self, '错误', f'读取文件失败：{error}')
            return

        structure = self.excel_reader.auto_detect_table(df)
        issues = self.excel_reader.validate_table_structure(df, structure)

        dialog = QDialog(self)
        dialog.setWindowTitle('预览确认')
        dialog.setFixedSize(520, 580)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        layout.setSpacing(SPACING_MD)

        # 标题
        title = create_label('\U0001f4cb 预览确认', bold=True, font_size=18, halign='center')
        layout.addWidget(title)

        # 步骤指示
        step_bar = QHBoxLayout()
        step_bar.setSpacing(SPACING_SM)
        step1_badge = create_status_badge('1. 选择文件', SUCCESS)
        step2_badge = create_status_badge('2. 预览确认', ACCENT)
        step_bar.addWidget(step1_badge)
        step_bar.addStretch()
        step_bar.addWidget(step2_badge)
        layout.addLayout(step_bar)

        layout.addWidget(create_divider())

        # 文件信息卡片
        info_card = create_card(padding=SPACING_MD, radius=RADIUS_MD, bg_color=BG_SECONDARY)
        info_card.layout().addWidget(
            create_label(f'\U0001f4c4 文件：{os.path.basename(file_path)}', bold=True, font_size=14)
        )
        info_card.layout().addWidget(
            create_label(f'行数：{len(df)}    列数：{len(df.columns)}', font_size=13, color=TEXT_SECONDARY)
        )
        info_card.layout().addWidget(create_divider())
        info_card.layout().addWidget(
            create_label('检测到的结构：', font_size=13, color=TEXT_SECONDARY)
        )
        name_col = structure.get('name_column', '未找到') or '未找到'
        score_cols = structure.get('score_columns', []) or []
        info_card.layout().addWidget(
            create_label(f'姓名列：{name_col}', font_size=13)
        )
        info_card.layout().addWidget(
            create_label(f'成绩列：{", ".join(score_cols) if score_cols else "未找到"}', font_size=13)
        )

        if issues:
            info_card.layout().addWidget(create_divider())
            info_card.layout().addWidget(
                create_label('警告：', font_size=13, color=WARNING, bold=True)
            )
            for issue in issues:
                info_card.layout().addWidget(
                    create_label(f'  - {issue}', font_size=12, color=WARNING)
                )
        layout.addWidget(info_card)

        # 表单输入
        form_card = create_card(padding=SPACING_MD, radius=RADIUS_MD, bg_color=BG_SECONDARY)
        form_card.layout().addWidget(
            create_label('考试名称', font_size=13, color=TEXT_SECONDARY)
        )
        exam_name_input = QLineEdit()
        exam_name_input.setPlaceholderText('输入考试名称')
        exam_name_input.setFixedHeight(44)
        exam_name_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 8px 12px;
                font-size: 14px;
                font-family: "{DEFAULT_FONT}";
            }}
            QLineEdit:focus {{
                border: 1px solid {ACCENT};
            }}
            QLineEdit::placeholder {{
                color: {TEXT_MUTED};
            }}
        """)
        form_card.layout().addWidget(exam_name_input)

        form_card.layout().addWidget(
            create_label('年级', font_size=13, color=TEXT_SECONDARY)
        )
        grade_input = QLineEdit()
        grade_input.setPlaceholderText('输入年级名称')
        grade_input.setFixedHeight(44)
        grade_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 8px 12px;
                font-size: 14px;
                font-family: "{DEFAULT_FONT}";
            }}
            QLineEdit:focus {{
                border: 1px solid {ACCENT};
            }}
            QLineEdit::placeholder {{
                color: {TEXT_MUTED};
            }}
        """)
        form_card.layout().addWidget(grade_input)
        layout.addWidget(form_card)

        layout.addStretch()

        # 按钮行
        btn_row = QHBoxLayout()
        btn_row.setSpacing(SPACING_MD)
        cancel_btn = create_button('取消', height=44, bg_color=BG_SECONDARY, radius=RADIUS_SM, font_size=14)
        cancel_btn.clicked.connect(dialog.reject)
        btn_row.addWidget(cancel_btn)

        import_btn = create_button('确认导入', height=44, bg_color=ACCENT, radius=RADIUS_SM, font_size=14,
                                   text_color=TEXT_PRIMARY)
        import_btn.clicked.connect(
            lambda: self._do_import(file_path, exam_name_input.text(), grade_input.text(), dialog)
        )
        btn_row.addWidget(import_btn)
        layout.addLayout(btn_row)

        dialog.exec()

    def _do_import(self, file_path, exam_name, grade, dialog=None):
        """执行数据导入"""
        if not exam_name:
            QMessageBox.warning(self, '提示', '请输入考试名称')
            return

        try:
            df, error = self.excel_reader.read_excel(file_path)
            if error:
                QMessageBox.critical(self, '错误', f'读取失败：{error}')
                return

            exam_id = self.db.add_exam(exam_name, '', grade)
            structure = self.excel_reader.auto_detect_table(df)

            for _, row in df.iterrows():
                student_name = row.get(structure.get('name_column', ''))
                if pd.isna(student_name):
                    continue

                grade_val = grade or ''
                class_id = self.db.add_class(f'{grade_val}班' if grade_val else '默认班级', grade)
                student_id = self.db.add_student(str(student_name), class_id)

                for subject in structure.get('score_columns', []):
                    if subject == '总分':
                        continue
                    score = row.get(subject)
                    if score is not None and not pd.isna(score):
                        subject_id = self.db.add_subject(subject)
                        self.db.add_score(student_id, exam_id, subject_id, float(score))

            self.logger.info(f'成功导入考试数据：{exam_name}')
            if dialog:
                dialog.accept()
            QMessageBox.information(self, '导入成功', f'成功导入 {len(df)} 条记录')
        except Exception as e:
            self.logger.error(f'导入失败：{type(e).__name__}')
            QMessageBox.critical(self, '导入失败', str(e))

    # ======================================================================
    # 查看历史数据
    # ======================================================================
    def _show_history_dialog(self):
        """查看历史数据弹窗"""
        is_developer = self._get_is_developer()
        exams = self.db.get_all_exams(is_developer)

        dialog = QDialog(self)
        dialog.setWindowTitle('查看历史数据')
        dialog.setFixedSize(480, 450)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        layout.setSpacing(SPACING_MD)

        title = create_label('\U0001f4cb 查看历史数据', bold=True, font_size=18, halign='center')
        layout.addWidget(title)
        layout.addWidget(create_divider())

        if not exams:
            empty = create_empty_state('暂无历史数据')
            layout.addWidget(empty)
        else:
            # 考试选择卡片
            select_card = create_card(padding=SPACING_MD, radius=RADIUS_MD, bg_color=BG_SECONDARY)
            select_card.layout().addWidget(
                create_label('选择考试', font_size=14, color=TEXT_SECONDARY)
            )
            exam_combo = QComboBox()
            exam_combo.setFixedHeight(44)
            exam_combo.setStyleSheet(f"""
                QComboBox {{
                    background-color: {BG_CARD};
                    color: {TEXT_PRIMARY};
                    border: 1px solid {BORDER};
                    border-radius: {RADIUS_MD}px;
                    padding: 8px 12px;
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
                    background-color: {BG_CARD};
                    color: {TEXT_PRIMARY};
                    border: 1px solid {BORDER};
                    selection-background-color: {ACCENT};
                    font-family: "{DEFAULT_FONT}";
                }}
            """)
            exam_combo.addItem('选择考试')
            for exam in exams:
                exam_combo.addItem(f"{exam['name']} ({exam['grade']})")
            select_card.layout().addWidget(exam_combo)

            view_btn = create_button('查看', height=44, bg_color=ACCENT, radius=RADIUS_SM, font_size=14,
                                    text_color=TEXT_PRIMARY)
            view_btn.clicked.connect(
                lambda: self._view_exam_data(exam_combo.currentText(), dialog)
            )
            select_card.layout().addWidget(view_btn)
            layout.addWidget(select_card)

        layout.addStretch()

        close_btn = create_button('关闭', height=44, bg_color=BG_SECONDARY, radius=RADIUS_SM, font_size=14)
        close_btn.clicked.connect(dialog.reject)
        layout.addWidget(close_btn)

        dialog.exec()

    def _view_exam_data(self, exam_text, parent_dialog=None):
        """查看考试数据详情"""
        if not exam_text or exam_text == '选择考试':
            QMessageBox.warning(self, '提示', '请选择一个考试')
            return

        exam_name = exam_text.split(' (')[0]
        is_developer = self._get_is_developer()
        classes = self.db.get_all_classes(is_developer)

        dialog = QDialog(self)
        dialog.setWindowTitle(f'{exam_name} - 数据详情')
        dialog.setFixedSize(480, 500)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        layout.setSpacing(SPACING_MD)

        title = create_label(f'\U0001f4c4 {exam_name}', bold=True, font_size=18, halign='center')
        layout.addWidget(title)
        layout.addWidget(create_divider())

        # 数据卡片（可滚动）
        data_card = create_card(padding=SPACING_MD, radius=RADIUS_MD, bg_color=BG_SECONDARY)
        data_card.layout().addWidget(
            create_label(f'班级数量：{len(classes)}', bold=True, font_size=14)
        )

        if classes:
            for cls in classes:
                cls_name = cls['name'] if isinstance(cls, dict) else (cls[1] if len(cls) > 1 else str(cls))
                cls_grade = cls.get('grade', '') if isinstance(cls, dict) else (cls[2] if len(cls) > 2 else '')
                data_card.layout().addWidget(
                    create_label(f'  {cls_name} ({cls_grade})', font_size=13, color=TEXT_SECONDARY)
                )
        else:
            data_card.layout().addWidget(
                create_label('暂无班级数据', font_size=13, color=TEXT_MUTED)
            )

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(data_card)
        scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: transparent;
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
        layout.addWidget(scroll)

        close_btn = create_button('关闭', height=44, bg_color=BG_SECONDARY, radius=RADIUS_SM, font_size=14)
        close_btn.clicked.connect(dialog.reject)
        layout.addWidget(close_btn)

        dialog.exec()

    # ======================================================================
    # 批量删除数据
    # ======================================================================
    def _show_delete_dialog(self):
        """批量删除数据弹窗"""
        is_developer = self._get_is_developer()

        dialog = QDialog(self)
        dialog.setWindowTitle('批量删除数据')
        dialog.setFixedSize(480, 420)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        layout.setSpacing(SPACING_MD)

        title = create_label('\U0001f5d1\ufe0f 批量删除数据', bold=True, font_size=18, halign='center')
        layout.addWidget(title)
        layout.addWidget(create_divider())

        # 警告卡片
        warn_card = create_card(padding=SPACING_MD, radius=RADIUS_MD, bg_color='#3d1f1f')
        warn_card.layout().addWidget(
            create_label('\u26a0\ufe0f 警告', bold=True, font_size=16, color=ERROR)
        )
        warn_card.layout().addWidget(
            create_label('删除后数据将移至回收站\n30天后自动永久删除', font_size=13, color=TEXT_SECONDARY)
        )
        layout.addWidget(warn_card)

        # 删除选项卡片
        option_card = create_card(padding=SPACING_MD, radius=RADIUS_MD, bg_color=BG_SECONDARY)

        if not is_developer:
            option_card.layout().addWidget(
                create_label('请输入要删除的班级全名进行验证：', font_size=13, color=TEXT_SECONDARY)
            )
            class_name_input = QLineEdit()
            class_name_input.setPlaceholderText('输入班级名称')
            class_name_input.setFixedHeight(44)
            class_name_input.setStyleSheet(f"""
                QLineEdit {{
                    background-color: {BG_PRIMARY};
                    color: {TEXT_PRIMARY};
                    border: 1px solid {BORDER};
                    border-radius: {RADIUS_MD}px;
                    padding: 8px 12px;
                    font-size: 14px;
                    font-family: "{DEFAULT_FONT}";
                }}
                QLineEdit:focus {{
                    border: 1px solid {ACCENT};
                }}
                QLineEdit::placeholder {{
                    color: {TEXT_MUTED};
                }}
            """)
            option_card.layout().addWidget(class_name_input)

            confirm_btn = create_button('确认删除', height=44, bg_color=ERROR, radius=RADIUS_SM, font_size=14,
                                         text_color=TEXT_PRIMARY)
            confirm_btn.clicked.connect(
                lambda: self._do_delete(class_name_input.text(), dialog)
            )
            option_card.layout().addWidget(confirm_btn)
        else:
            option_card.layout().addWidget(
                create_label('开发者模式：无需验证即可删除', font_size=13, color=WARNING)
            )

            classes = self.db.get_all_classes(is_developer)
            visible_classes = [cls for cls in classes if not cls.get('deleted_at')] if is_developer else classes

            if visible_classes:
                class_combo = QComboBox()
                class_combo.setFixedHeight(44)
                class_combo.setStyleSheet(f"""
                    QComboBox {{
                        background-color: {BG_CARD};
                        color: {TEXT_PRIMARY};
                        border: 1px solid {BORDER};
                        border-radius: {RADIUS_MD}px;
                        padding: 8px 12px;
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
                        background-color: {BG_CARD};
                        color: {TEXT_PRIMARY};
                        border: 1px solid {BORDER};
                        selection-background-color: {ACCENT};
                        font-family: "{DEFAULT_FONT}";
                    }}
                """)
                class_combo.addItem('选择班级')
                for cls in visible_classes:
                    class_combo.addItem(cls['name'])
                option_card.layout().addWidget(class_combo)

                confirm_btn = create_button('确认删除', height=44, bg_color=ERROR, radius=RADIUS_SM, font_size=14,
                                             text_color=TEXT_PRIMARY)
                confirm_btn.clicked.connect(
                    lambda: self._do_delete(class_combo.currentText(), dialog)
                )
                option_card.layout().addWidget(confirm_btn)
            else:
                option_card.layout().addWidget(
                    create_label('暂无可见的班级数据', font_size=13, color=TEXT_MUTED)
                )

        layout.addWidget(option_card)

        layout.addStretch()

        # 取消按钮
        cancel_btn = create_button('取消', height=44, bg_color=BG_SECONDARY, radius=RADIUS_SM, font_size=14)
        cancel_btn.clicked.connect(dialog.reject)
        layout.addWidget(cancel_btn)

        dialog.exec()

    def _do_delete(self, class_name, dialog=None):
        """执行删除"""
        if not class_name or class_name in ('选择班级', ''):
            QMessageBox.warning(self, '提示', '请输入班级名称')
            return

        # 二次确认
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除班级 "{class_name}" 及其所有学生数据吗？\n数据将移至回收站，30天后自动永久删除。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            classes = self.db.get_all_classes()
            target_class = None
            for cls in classes:
                cls_data = dict(cls) if hasattr(cls, 'keys') else {'id': cls[0], 'name': cls[1]}
                if cls_data.get('name') == class_name:
                    target_class = cls_data
                    break

            if not target_class:
                QMessageBox.critical(self, '错误', f'未找到班级：{class_name}')
                return

            class_id = target_class.get('id')
            is_developer = self._get_is_developer()

            self.db.delete_class(class_id, is_developer)

            students = self.db.get_all_students(is_developer)
            deleted_count = 0
            for s in students:
                s_data = dict(s) if hasattr(s, 'keys') else {'id': s[0], 'class_id': s[2]}
                if s_data.get('class_id') == class_id:
                    self.db.delete_student(s_data.get('id'), is_developer)
                    deleted_count += 1

            self.logger.info(f'删除班级数据：{class_name}（含{deleted_count}名学生）')
            if dialog:
                dialog.accept()
            QMessageBox.information(
                self, '删除成功',
                f'已删除班级 {class_name} 及其学生数据\n数据已移至回收站'
            )
        except Exception as e:
            self.logger.error(f'删除失败：{type(e).__name__}')
            QMessageBox.critical(self, '删除失败', str(e))

    # ======================================================================
    # 回收站
    # ======================================================================
    def _show_recycle_bin(self):
        """回收站弹窗"""
        is_developer = self._get_is_developer()
        recycle_data = self.db.get_recycle_bin_data()

        dialog = QDialog(self)
        dialog.setWindowTitle('回收站')
        dialog.setFixedSize(560, 580)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        layout.setSpacing(SPACING_MD)

        title = create_label('\U0001f504 回收站', bold=True, font_size=18, halign='center')
        layout.addWidget(title)
        layout.addWidget(create_divider())

        # 统计卡片
        stats_card = create_card(padding=SPACING_MD, radius=RADIUS_MD, bg_color=BG_SECONDARY)
        stats_card.layout().addWidget(
            create_label(
                f'班级数量：{len(recycle_data["classes"])}    '
                f'学生数量：{len(recycle_data["students"])}    '
                f'成绩记录：{recycle_data["scores_count"]}',
                bold=True, font_size=14
            )
        )
        stats_card.layout().addWidget(
            create_label(
                f'保留期限：{config.RECYCLE_BIN_RETENTION_DAYS}天后自动永久删除',
                font_size=12, color=TEXT_MUTED
            )
        )
        if is_developer:
            stats_card.layout().addWidget(
                create_label('开发者模式：可查看所有已删除数据', font_size=12, color=WARNING)
            )
        else:
            stats_card.layout().addWidget(
                create_label('普通模式：仅显示30天内的数据', font_size=12, color=TEXT_MUTED)
            )
        layout.addWidget(stats_card)

        # 已删除数据列表
        if recycle_data['classes']:
            list_card = create_card(padding=SPACING_MD, radius=RADIUS_MD, bg_color=BG_SECONDARY)
            list_card.layout().addWidget(
                create_label('已删除的班级（可恢复）：', bold=True, font_size=14)
            )

            text_browser = QTextBrowser()
            text_browser.setStyleSheet(f"""
                QTextBrowser {{
                    background-color: {BG_PRIMARY};
                    color: {TEXT_SECONDARY};
                    border: 1px solid {BORDER};
                    border-radius: {RADIUS_SM}px;
                    padding: 8px;
                    font-size: 12px;
                    font-family: "{DEFAULT_FONT}";
                }}
            """)
            for cls in recycle_data['classes']:
                cls_name = cls['name'] if isinstance(cls, dict) else cls[1]
                cls_grade = cls.get('grade', '') if isinstance(cls, dict) else (cls[2] if len(cls) > 2 else '')
                cls_deleted = cls.get('deleted_at', '') if isinstance(cls, dict) else (cls[3] if len(cls) > 3 else '未知')
                text_browser.append(
                    f'  {cls_name} ({cls_grade})\n'
                    f'    删除时间：{cls_deleted}\n'
                )
            text_browser.setFixedHeight(200)
            list_card.layout().addWidget(text_browser)
            layout.addWidget(list_card)
        else:
            empty = create_empty_state('回收站为空')
            layout.addWidget(empty)

        layout.addStretch()

        # 按钮行
        btn_row = QHBoxLayout()
        btn_row.setSpacing(SPACING_MD)

        restore_btn = create_button('恢复所有', height=44, bg_color=SUCCESS, radius=RADIUS_SM, font_size=14,
                                    text_color=TEXT_PRIMARY)
        restore_btn.clicked.connect(
            lambda: self._do_restore(dialog)
        )
        btn_row.addWidget(restore_btn)

        refresh_btn = create_button('刷新', height=44, bg_color=BG_SECONDARY, radius=RADIUS_SM, font_size=14)
        refresh_btn.clicked.connect(
            lambda: (dialog.reject(), self._show_recycle_bin())
        )
        btn_row.addWidget(refresh_btn)

        close_btn = create_button('关闭', height=44, bg_color=BG_SECONDARY, radius=RADIUS_SM, font_size=14)
        close_btn.clicked.connect(dialog.reject)
        btn_row.addWidget(close_btn)

        layout.addLayout(btn_row)

        dialog.exec()

    def _do_restore(self, parent_dialog=None):
        """恢复回收站数据"""
        recycle_data = self.db.get_recycle_bin_data()
        if not recycle_data['classes']:
            QMessageBox.information(self, '提示', '回收站为空，无需恢复')
            return

        # 确认弹窗
        reply = QMessageBox.question(
            self, '确认恢复',
            '确定要恢复回收站中所有数据吗？\n恢复后数据将恢复正常使用状态',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            if parent_dialog:
                parent_dialog.accept()

            recycle_data = self.db.get_recycle_bin_data()
            restored_count = 0

            for table in ['classes', 'students', 'exams', 'subjects']:
                for item in recycle_data.get(table, []):
                    item_id = item['id'] if isinstance(item, dict) else item[0]
                    self.db.restore_data(table, item_id)
                    restored_count += 1

            self.logger.info(f'恢复回收站数据：{restored_count}条记录')
            QMessageBox.information(self, '恢复成功', f'已恢复 {restored_count} 条记录')
        except Exception as e:
            self.logger.error(f'恢复数据失败：{type(e).__name__}')
            QMessageBox.critical(self, '恢复失败', str(e))
