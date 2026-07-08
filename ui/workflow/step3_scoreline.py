# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-

"""
Step 3: Configure Subject Max Scores and ABC Lines.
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

import math
import pandas as pd


class Step3Mixin:
    """Step 3: Configure score lines for each subject."""

    def _setup_step3(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_LG)

        # 标题
        title_card = create_card()
        title_layout = QVBoxLayout()
        title = create_label('设置各科满分与ABC线', size=18, bold=True)
        title_layout.addWidget(title)
        desc = create_label(
            '为每个科目设置满分和ABC线分数线，用于生成图表和评价。',
            color=TEXT_SECONDARY
        )
        desc.setWordWrap(True)
        title_layout.addWidget(desc)
        title_card.layout().addLayout(title_layout)
        layout.addWidget(title_card)

        # 配置表格区域
        config_card = create_card()
        config_layout = QVBoxLayout()
        config_layout.setSpacing(SPACING_MD)

        # 表头
        header_layout = QHBoxLayout()
        header_layout.addWidget(create_label('科目', size=14, bold=True), stretch=2)
        header_layout.addWidget(create_label('满分', size=14, bold=True), stretch=1)
        header_layout.addWidget(create_label('A线', size=14, bold=True), stretch=1)
        header_layout.addWidget(create_label('B线', size=14, bold=True), stretch=1)
        header_layout.addWidget(create_label('C线', size=14, bold=True), stretch=1)
        config_layout.addLayout(header_layout)
        config_layout.addWidget(create_divider())

        # 科目配置行容器
        self.subject_config_container = QVBoxLayout()
        self.subject_config_container.setSpacing(SPACING_MD)
        config_layout.addLayout(self.subject_config_container)

        config_card.layout().addLayout(config_layout)
        layout.addWidget(config_card)

        # 按钮区域
        btn_card = create_card()
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(SPACING_MD)

        load_config_btn = create_button('从配置加载', bg_color=BG_CARD, font_size=13, height=40)
        load_config_btn.clicked.connect(self._load_config_to_step3)
        btn_layout.addWidget(load_config_btn)

        auto_estimate_btn = create_button('自动估算', bg_color=BG_CARD, font_size=13, height=40)
        auto_estimate_btn.clicked.connect(self._auto_estimate_config)
        btn_layout.addWidget(auto_estimate_btn)

        save_config_btn = create_button('保存到配置', bg_color=ACCENT_LIGHT, font_size=13, height=40)
        save_config_btn.clicked.connect(self._save_config_from_step3)
        btn_layout.addWidget(save_config_btn)

        btn_layout.addStretch()

        back_btn = create_button('上一步', bg_color=BG_CARD, font_size=14, height=40)
        back_btn.clicked.connect(lambda: self._goto_step(1))
        btn_layout.addWidget(back_btn)

        self.step3_next_btn = create_button('下一步', bg_color=ACCENT, font_size=16, height=48)
        self.step3_next_btn.clicked.connect(lambda: self._goto_step(3))
        btn_layout.addWidget(self.step3_next_btn)

        btn_card.layout().addLayout(btn_layout)
        layout.addWidget(btn_card)

        layout.addStretch()
        self.stack.addWidget(page)

    def _prepare_step3(self):
        """准备步骤3：根据检测到的科目生成配置行"""
        # 清空现有行
        while self.subject_config_container.count():
            item = self.subject_config_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.subject_config_rows = {}

        subjects = list(self.subject_ids.keys()) if self.subject_ids else []
        if not subjects and self.current_structure:
            subjects = self.current_structure.get('detected_subjects', [])

        if not subjects:
            no_data_label = create_label('暂无科目数据，请先导入数据', color=TEXT_MUTED)
            self.subject_config_container.addWidget(no_data_label)
            return

        # 获取默认配置
        default_max = config.DEFAULT_SUBJECT_MAX_SCORES
        default_abc = config.DEFAULT_ABC_LINES

        for subject in subjects:
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(SPACING_MD)

            # 科目名
            name_label = create_label(subject, size=14)
            row_layout.addWidget(name_label, stretch=2)

            # 满分输入
            max_input = QLineEdit()
            max_input.setPlaceholderText('满分')
            max_score = default_max.get(subject, 100)
            max_input.setText(str(max_score))
            max_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(max_input, stretch=1)

            # A线输入
            a_input = QLineEdit()
            a_input.setPlaceholderText('A线')
            a_line = int(max_score * default_abc.get('A', 0.80))
            a_input.setText(str(a_line))
            a_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(a_input, stretch=1)

            # B线输入
            b_input = QLineEdit()
            b_input.setPlaceholderText('B线')
            b_line = int(max_score * default_abc.get('B', 0.60))
            b_input.setText(str(b_line))
            b_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(b_input, stretch=1)

            # C线输入
            c_input = QLineEdit()
            c_input.setPlaceholderText('C线')
            c_line = int(max_score * default_abc.get('C', 0.40))
            c_input.setText(str(c_line))
            c_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(c_input, stretch=1)

            self.subject_config_container.addWidget(row_widget)
            self.subject_config_rows[subject] = {
                'max': max_input,
                'A': a_input,
                'B': b_input,
                'C': c_input
            }

    def _load_config_to_step3(self):
        """从持久化配置加载到步骤3"""
        saved_max = config.get_subject_max_scores()
        saved_abc = config.get_abc_lines()

        for subject, widgets in self.subject_config_rows.items():
            if subject in saved_max:
                widgets['max'].setText(str(saved_max[subject]))
                max_score = saved_max[subject]
                widgets['A'].setText(str(int(max_score * saved_abc.get('A', 0.80))))
                widgets['B'].setText(str(int(max_score * saved_abc.get('B', 0.60))))
                widgets['C'].setText(str(int(max_score * saved_abc.get('C', 0.40))))

        QMessageBox.information(self, '加载完成', '已从配置文件加载科目配置')

    def _auto_estimate_config(self):
        """根据导入的数据自动估算满分和ABC线"""
        if self.current_df is None or self.current_structure is None:
            QMessageBox.warning(self, '无数据', '请先导入数据')
            return

        score_cols = self.current_structure.get('score_columns', [])
        subjects = self.current_structure.get('detected_subjects', [])

        for col in score_cols:
            subject_name = None
            for subj in subjects:
                if subj in str(col):
                    subject_name = subj
                    break

            if not subject_name or subject_name not in self.subject_config_rows:
                continue

            try:
                scores = pd.to_numeric(self.current_df[col], errors='coerce').dropna()
                if len(scores) == 0:
                    continue

                max_val = scores.max()
                # 向上取整到常见满分
                estimated_max = self._round_to_common_max(max_val)

                widgets = self.subject_config_rows[subject_name]
                widgets['max'].setText(str(estimated_max))
                widgets['A'].setText(str(int(estimated_max * 0.80)))
                widgets['B'].setText(str(int(estimated_max * 0.60)))
                widgets['C'].setText(str(int(estimated_max * 0.40)))
            except Exception:
                continue

        QMessageBox.information(self, '估算完成', '已根据数据自动估算满分和ABC线')

    def _round_to_common_max(self, max_score):
        """将最高分向上取整到常见满分"""
        common_maxes = [60, 100, 120, 150, 200, 300, 750]
        for cm in common_maxes:
            if max_score <= cm:
                return cm
        return int(math.ceil(max_score / 10.0)) * 10

    def _save_config_from_step3(self):
        """保存步骤3的配置到持久化存储"""
        scores_dict = {}
        for subject, widgets in self.subject_config_rows.items():
            try:
                max_score = int(widgets['max'].text() or 100)
                scores_dict[subject] = max_score
            except ValueError:
                scores_dict[subject] = 100

        # 计算ABC线比例（以第一个科目为基准，或总分）
        first_subject = list(self.subject_config_rows.keys())[0] if self.subject_config_rows else None
        if first_subject:
            widgets = self.subject_config_rows[first_subject]
            try:
                max_score = int(widgets['max'].text() or 100)
                a_line = int(widgets['A'].text() or int(max_score * 0.80))
                b_line = int(widgets['B'].text() or int(max_score * 0.60))
                c_line = int(widgets['C'].text() or int(max_score * 0.40))

                lines_dict = {
                    'A': round(a_line / max_score, 2) if max_score > 0 else 0.80,
                    'B': round(b_line / max_score, 2) if max_score > 0 else 0.60,
                    'C': round(c_line / max_score, 2) if max_score > 0 else 0.40
                }
            except ValueError:
                lines_dict = config.DEFAULT_ABC_LINES.copy()
        else:
            lines_dict = config.DEFAULT_ABC_LINES.copy()

        config.set_subject_max_scores(scores_dict)
        config.set_abc_lines(lines_dict)

        # 更新内存中的配置
        self.subject_max_scores = scores_dict
        self.abc_lines = lines_dict

        QMessageBox.information(self, '保存成功', '配置已保存到配置文件')

    def _collect_step3_config(self):
        """收集步骤3的配置到内存"""
        scores_dict = {}
        for subject, widgets in self.subject_config_rows.items():
            try:
                max_score = int(widgets['max'].text() or 100)
                scores_dict[subject] = max_score
            except ValueError:
                scores_dict[subject] = 100
        self.subject_max_scores = scores_dict

        first_subject = list(self.subject_config_rows.keys())[0] if self.subject_config_rows else None
        if first_subject:
            widgets = self.subject_config_rows[first_subject]
            try:
                max_score = int(widgets['max'].text() or 100)
                a_line = int(widgets['A'].text() or int(max_score * 0.80))
                b_line = int(widgets['B'].text() or int(max_score * 0.60))
                c_line = int(widgets['C'].text() or int(max_score * 0.40))
                self.abc_lines = {
                    'A': round(a_line / max_score, 2) if max_score > 0 else 0.80,
                    'B': round(b_line / max_score, 2) if max_score > 0 else 0.60,
                    'C': round(c_line / max_score, 2) if max_score > 0 else 0.40
                }
            except ValueError:
                self.abc_lines = config.DEFAULT_ABC_LINES.copy()

    def _save_step3_snapshot(self):
        """保存步骤3的用户输入快照"""
        snapshot = {}
        for subject, widgets in getattr(self, 'subject_config_rows', {}).items():
            snapshot[subject] = {
                'max': widgets['max'].text(),
                'A': widgets['A'].text(),
                'B': widgets['B'].text(),
                'C': widgets['C'].text(),
            }
        self._step_snapshots['step3'] = snapshot

    def _restore_step3_snapshot(self):
        """恢复步骤3的用户输入快照"""
        snap = self._step_snapshots.get('step3')
        if not snap:
            return
        rows = getattr(self, 'subject_config_rows', {})
        for subject, values in snap.items():
            if subject in rows:
                w = rows[subject]
                w['max'].setText(values['max'])
                w['A'].setText(values['A'])
                w['B'].setText(values['B'])
                w['C'].setText(values['C'])

    # =====================================================================
    # 步骤4 - AI模式选择
    # =====================================================================
