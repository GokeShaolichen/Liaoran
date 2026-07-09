# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-

"""
Step 2: Set Exam and Class Information.
"""

import os
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QFileDialog, QMessageBox, QTableWidget, QTableWidgetItem,
    QLineEdit, QDateEdit, QTextBrowser,
    QCheckBox, QComboBox, QListWidget, QListWidgetItem,
    QHeaderView, QAbstractItemView,
    QLabel, QApplication
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from utils.font_helpers import (
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, SUCCESS, WARNING, ERROR, BORDER,
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    create_card, create_section_header,
    create_divider, create_status_badge, create_progress_bar,
    SPACING_SM, SPACING_MD, SPACING_LG, SPACING_XL, RADIUS_SM, RADIUS_LG
)

from PyQt6.QtCore import QDate
from utils.excel_reader import ExcelReader
from data.database import DatabaseManager
from utils.logger import Logger
from ui.workflow.shared import ImportWorker


class Step2Mixin:
    """Step 2: Configure exam and class information."""

    def _setup_step2(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_LG)

        info_card = create_card()
        info_layout = QVBoxLayout()
        info_layout.setSpacing(SPACING_MD)

        title = create_label('设置考试和班级信息', size=18, bold=True)
        info_layout.addWidget(title)
        info_layout.addWidget(create_divider())

        # 考试名称
        name_layout = QHBoxLayout()
        name_layout.addWidget(create_label('考试名称:', size=14))
        self.exam_name_input = QLineEdit()
        self.exam_name_input.setPlaceholderText('请输入考试名称')
        name_layout.addWidget(self.exam_name_input)
        info_layout.addLayout(name_layout)

        # 考试日期
        date_layout = QHBoxLayout()
        date_layout.addWidget(create_label('考试日期:', size=14))
        self.exam_date_input = QDateEdit()
        self.exam_date_input.setCalendarPopup(True)
        self.exam_date_input.setDate(QDate.currentDate())
        self.exam_date_input.setDisplayFormat('yyyy-MM-dd')
        date_layout.addWidget(self.exam_date_input)
        info_layout.addLayout(date_layout)

        # 年级
        grade_layout = QHBoxLayout()
        grade_layout.addWidget(create_label('年级:', size=14))
        self.grade_input = QLineEdit()
        self.grade_input.setPlaceholderText('如：高一、高二、高三')
        grade_layout.addWidget(self.grade_input)
        info_layout.addLayout(grade_layout)

        # 班级名称
        class_layout = QHBoxLayout()
        class_layout.addWidget(create_label('班级名称:', size=14))
        self.class_name_input = QLineEdit()
        self.class_name_input.setPlaceholderText('如：1班、2班')
        class_layout.addWidget(self.class_name_input)
        info_layout.addLayout(class_layout)

        # 科目列表
        subjects_layout = QHBoxLayout()
        subjects_layout.addWidget(create_label('检测到的科目:', size=14))
        self.subjects_label = create_label('无', color=TEXT_MUTED)
        self.subjects_label.setWordWrap(True)
        subjects_layout.addWidget(self.subjects_label)
        info_layout.addLayout(subjects_layout)

        info_card.layout().addLayout(info_layout)
        layout.addWidget(info_card)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        back_btn = create_button('上一步', bg_color=BG_CARD, font_size=14, height=40)
        back_btn.clicked.connect(lambda: self._goto_step(0))
        btn_layout.addWidget(back_btn)

        self.confirm_import_btn = create_button('确认导入', bg_color=ACCENT, font_size=16, height=48)
        self.confirm_import_btn.clicked.connect(self._confirm_import)
        btn_layout.addWidget(self.confirm_import_btn)

        # 导入进度条
        self._import_progress = create_progress_bar(100)
        self._import_progress.setValue(0)
        self._import_progress.setVisible(False)
        btn_layout.addWidget(self._import_progress)

        self._import_status = create_label('', color=TEXT_SECONDARY, halign='center')
        self._import_status.setVisible(False)
        btn_layout.addWidget(self._import_status)

        layout.addLayout(btn_layout)
        layout.addStretch()
        self.stack.addWidget(page)

    def _prepare_step2(self):
        """从步骤1的数据准备步骤2的默认值"""
        if not self.current_structure:
            return

        # 从文件名推断考试名称
        if self.current_file_path:
            basename = os.path.splitext(os.path.basename(self.current_file_path))[0]
            if not self.exam_name_input.text():
                self.exam_name_input.setText(basename)

        # 自动填充班级名称
        if self.current_structure.get('class_column') and self.current_df is not None:
            class_col = self.current_structure['class_column']
            unique_classes = self.current_df[class_col].dropna().unique()
            if len(unique_classes) > 0:
                class_name = str(unique_classes[0])
                if not self.class_name_input.text():
                    self.class_name_input.setText(class_name)

        # 自动填充年级
        if self.current_structure.get('grade_column') and self.current_df is not None:
            grade_col = self.current_structure['grade_column']
            unique_grades = self.current_df[grade_col].dropna().unique()
            if len(unique_grades) > 0:
                grade_name = str(unique_grades[0])
                if not self.grade_input.text():
                    self.grade_input.setText(grade_name)

        # 显示检测到的科目
        subjects = self.current_structure.get('detected_subjects', [])
        if subjects:
            self.subjects_label.setText('、'.join(subjects))
            self.subjects_label.setStyleSheet(f"color: {SUCCESS};")

    def _confirm_import(self):
        """确认导入数据到数据库"""
        exam_name = self.exam_name_input.text().strip()
        exam_date = self.exam_date_input.date().toString('yyyy-MM-dd')
        grade = self.grade_input.text().strip()
        class_name = self.class_name_input.text().strip()

        if not exam_name:
            QMessageBox.warning(self, '输入错误', '请输入考试名称')
            return
        if not class_name:
            QMessageBox.warning(self, '输入错误', '请输入班级名称')
            return

        try:
            # 清理数据
            df_clean = self.excel_reader.clean_data(self.current_df, self.current_structure)
        except Exception as e:
            QMessageBox.critical(self, '错误', f'数据清理失败: {e}')
            return

        subjects = self.current_structure.get('detected_subjects', [])

        # 禁用按钮，显示进度条
        self.confirm_import_btn.setEnabled(False)
        self.confirm_import_btn.setText('导入中...')
        self._import_progress.setVisible(True)
        self._import_progress.setValue(0)
        self._import_status.setVisible(True)
        self._import_status.setText('准备导入...')

        self._import_worker = ImportWorker(
            df_clean, self.current_structure, subjects,
            exam_name, exam_date, grade, class_name,
            self.db, self.logger, parent=self
        )
        self._import_worker.progress.connect(self._import_progress.setValue)
        self._import_worker.status.connect(self._import_status.setText)
        self._import_worker.finished_import.connect(self._on_import_finished)
        self._import_worker.start()

    def _on_import_finished(self, success, error_msg, imported_count):
        """导入完成回调"""
        self.confirm_import_btn.setEnabled(True)
        self.confirm_import_btn.setText('确认导入')

        if success:
            self._import_progress.setValue(100)
            self._import_status.setText(f'导入完成，共 {imported_count} 个学生')
            # 从 worker 获取 exam_id 和 class_id
            self.exam_id = self._import_worker.exam_id
            self.class_id = self._import_worker.class_id
            self.subject_ids = self._import_worker.subject_ids
            QMessageBox.information(
                self, '导入成功',
                f'成功导入 {imported_count} 个学生的成绩数据！\n'
                f'考试ID: {self.exam_id}, 班级ID: {self.class_id}'
            )
            self._goto_step(2)
        else:
            self._import_progress.setValue(0)
            self._import_status.setText('导入失败')
            QMessageBox.critical(self, '导入失败', f'数据导入失败:\n{error_msg}')

    def _save_step2_snapshot(self):
        """保存步骤2的用户输入快照"""
        self._step_snapshots['step2'] = {
            'exam_name': self.exam_name_input.text(),
            'exam_date': self.exam_date_input.date().toString('yyyy-MM-dd'),
            'grade': self.grade_input.text(),
            'class_name': self.class_name_input.text(),
        }

    def _restore_step2_snapshot(self):
        """恢复步骤2的用户输入快照"""
        snap = self._step_snapshots.get('step2')
        if not snap:
            return
        if snap.get('exam_name'):
            self.exam_name_input.setText(snap['exam_name'])
        if snap.get('exam_date'):
            self.exam_date_input.setDate(QDate.fromString(snap['exam_date'], 'yyyy-MM-dd'))
        if snap.get('grade'):
            self.grade_input.setText(snap['grade'])
        if snap.get('class_name'):
            self.class_name_input.setText(snap['class_name'])

    # =====================================================================
    # 步骤3 - 设置配置
    # =====================================================================
