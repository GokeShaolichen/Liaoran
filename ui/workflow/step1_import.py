# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-

"""
Step 1: Import Data - Excel file selection and preview.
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

import pandas as pd
from utils.excel_reader import ExcelReader


class Step1Mixin:
    """Step 1: Import data from Excel file."""

    def _setup_step1(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_LG)

        # 文件选择区域
        file_card = create_card()
        file_layout = QVBoxLayout()
        file_layout.setSpacing(SPACING_MD)

        file_title = create_label('选择Excel文件', size=16, bold=True)
        file_layout.addWidget(file_title)

        file_select_layout = QHBoxLayout()
        self.file_path_label = create_label('未选择文件', color=TEXT_MUTED)
        self.file_path_label.setWordWrap(True)
        file_select_layout.addWidget(self.file_path_label, stretch=1)

        select_btn = create_button('选择Excel文件', bg_color=ACCENT, font_size=14, height=40)
        select_btn.clicked.connect(self._select_excel_file)
        file_select_layout.addWidget(select_btn)
        file_layout.addLayout(file_select_layout)

        file_card.layout().addLayout(file_layout)
        layout.addWidget(file_card)

        # 预览表格
        preview_card = create_card()
        preview_layout = QVBoxLayout()
        preview_layout.setSpacing(SPACING_MD)

        preview_title = create_label('数据预览（前10行）', size=16, bold=True)
        preview_layout.addWidget(preview_title)

        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(0)
        self.preview_table.setRowCount(0)
        self.preview_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.preview_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.preview_table.setMinimumHeight(200)
        self.preview_table.setMaximumHeight(600)
        preview_layout.addWidget(self.preview_table)

        preview_card.layout().addLayout(preview_layout)
        layout.addWidget(preview_card)

        # 结构信息
        structure_card = create_card()
        structure_layout = QVBoxLayout()
        structure_layout.setSpacing(SPACING_MD)

        structure_title = create_label('检测到的结构信息', size=16, bold=True)
        structure_layout.addWidget(structure_title)

        self.structure_info_label = create_label('请先选择Excel文件', color=TEXT_MUTED)
        self.structure_info_label.setWordWrap(True)
        structure_layout.addWidget(self.structure_info_label)

        structure_card.layout().addLayout(structure_layout)
        layout.addWidget(structure_card)

        # 下一步按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.step1_next_btn = create_button('下一步', bg_color=ACCENT, font_size=16, height=48)
        self.step1_next_btn.setEnabled(False)
        self.step1_next_btn.clicked.connect(lambda: self._goto_step(1))
        btn_layout.addWidget(self.step1_next_btn)
        layout.addLayout(btn_layout)

        layout.addStretch()
        self.stack.addWidget(page)

    def _select_excel_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择Excel文件', '',
            'Excel文件 (*.xls *.xlsx);;所有文件 (*)'
        )
        if not file_path:
            return

        self.current_file_path = file_path
        self.file_path_label.setText(file_path)
        self.file_path_label.setStyleSheet(f"color: {TEXT_PRIMARY};")

        # 读取Excel（显示等待光标避免界面卡死）
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            df, error = self.excel_reader.read_excel(file_path)
            if error:
                QMessageBox.critical(self, '读取失败', error)
                return

            self.current_df = df

            # 检测结构
            structure = self.excel_reader.auto_detect_table(df)
            self.current_structure = structure

            # 显示预览
            self._update_preview_table(df)

            # 显示结构信息
            self._update_structure_info(structure)

            # 验证结构
            issues = self.excel_reader.validate_table_structure(df, structure)
            if issues:
                issue_text = '\n'.join([f'- {issue}' for issue in issues])
                QMessageBox.warning(self, '数据验证警告',
                                    f'检测到以下问题：\n\n{issue_text}\n\n请检查数据格式。')

            self.step1_next_btn.setEnabled(True)
            self.logger.info(f"导入文件: {file_path}, 结构置信度: {structure['confidence']}")
        finally:
            QApplication.restoreOverrideCursor()

    def _update_preview_table(self, df):
        preview_df = df.head(10)
        self.preview_table.setColumnCount(len(preview_df.columns))
        self.preview_table.setRowCount(len(preview_df))
        self.preview_table.setHorizontalHeaderLabels([str(c) for c in preview_df.columns])

        for i, row in preview_df.iterrows():
            for j, col in enumerate(preview_df.columns):
                val = row[col]
                if pd.isna(val):
                    item_text = ''
                else:
                    item_text = str(val)
                item = QTableWidgetItem(item_text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.preview_table.setItem(i, j, item)

    def _update_structure_info(self, structure):
        lines = []
        lines.append(f"姓名列: {structure['name_column'] or '未检测到'}")
        lines.append(f"班级列: {structure['class_column'] or '未检测到'}")
        lines.append(f"年级列: {structure['grade_column'] or '未检测到'}")
        lines.append(f"成绩列: {', '.join(structure['score_columns']) or '未检测到'}")
        lines.append(f"检测到的科目: {', '.join(structure['detected_subjects']) or '无'}")
        lines.append(f"包含总分列: {'是' if structure['has_total'] else '否'}")
        lines.append(f"结构置信度: {structure['confidence']*100:.1f}%")

        self.structure_info_label.setText('\n'.join(lines))
        self.structure_info_label.setStyleSheet(f"color: {TEXT_PRIMARY};")

    # =====================================================================
    # 步骤2 - 设置信息
    # =====================================================================
