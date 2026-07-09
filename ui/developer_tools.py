# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
开发者工具界面 - PyQt6 现代化设计
单页密集布局，除数据库/配置信息外无分页
"""

import sys
import os
import json
import sqlite3
import csv
from datetime import datetime
from PyQt6.QtCore import Qt, pyqtSignal, QThread

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextBrowser, QMessageBox,
    QScrollArea, QFrame, QDialog,
    QCheckBox, QLineEdit
)
from PyQt6.QtGui import QFont, QCursor

import config
from data.database import DatabaseManager
from utils.logger import Logger
from utils.export_helper import ExportHelper
from utils.font_helpers import (
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    create_card, create_section_header, create_icon_button,
    create_divider, create_status_badge,
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, SUCCESS, WARNING, ERROR,
    BORDER, RADIUS_SM, RADIUS_MD, RADIUS_LG, SPACING_XS, SPACING_SM, SPACING_MD, SPACING_LG,
)


# ============================================================
# 导出工作线程
# ============================================================
class ExportWorker(QThread):
    """后台导出数据线程"""

    finished = pyqtSignal(bool, str)  # (success, message)

    def __init__(self, format_type, db, export_helper, compress=False,
                 password_enabled=False, password='', parent=None):
        super().__init__(parent)
        self.format_type = format_type
        self.db = db
        self.export_helper = export_helper
        self.compress = compress
        self.password_enabled = password_enabled
        self.password = password

    def run(self):
        try:
            result_text = self._do_export()
            self.finished.emit(True, result_text)
        except Exception as e:
            self.finished.emit(False, f'导出失败：{str(e)}')

    def _do_export(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        # 收集所有数据
        data = {
            'exams': self.db.get_all_exams(),
            'classes': self.db.get_all_classes(),
            'students': self.db.get_all_students(),
            'subjects': self.db.get_all_subjects(),
            'scores': [],
        }
        for exam in data['exams']:
            exam_scores = self.db.get_scores_by_exam(exam['id'])
            data['scores'].extend(exam_scores)

        if self.format_type == 'JSON':
            output_file = f'export_all_data_{timestamp}.json'
            output_path = os.path.join(config.EXPORT_DIR, output_file)
            os.makedirs(config.EXPORT_DIR, exist_ok=True)
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            if self.compress:
                zip_path = self.export_helper.zip_export(
                    config.EXPORT_DIR,
                    password=self.password if self.password_enabled else None)
                encrypt_info = '已加密保护' if (self.password_enabled and self.password) else '已压缩'
                return f'导出成功 (JSON)\n位置：{zip_path}\n{encrypt_info}'
            else:
                return f'导出成功 (JSON)\n位置：{output_path}\n（未压缩）'

        elif self.format_type == 'SQL':
            output_file = f'export_all_data_{timestamp}.sql'
            output_path = os.path.join(config.EXPORT_DIR, output_file)
            os.makedirs(config.EXPORT_DIR, exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                f.write('-- Liaoran 数据导出 SQL 脚本\n')
                f.write(f'-- 导出时间: {datetime.now().isoformat()}\n\n')

                f.write('-- 考试数据\n')
                f.write('DELETE FROM exams;\n')
                for row in data['exams']:
                    f.write(f"INSERT INTO exams (id, name, date, grade) VALUES ({row['id']}, "
                            + "'" + str(row['name']).replace("'", "''") + "', '"
                            + str(row['date']).replace("'", "''") + "', '"
                            + str(row.get('grade') or '').replace("'", "''") + "');\n")
                f.write('\n')

                f.write('-- 班级数据\n')
                f.write('DELETE FROM classes;\n')
                for row in data['classes']:
                    f.write(f"INSERT INTO classes (id, name, grade) VALUES ({row['id']}, "
                            + "'" + str(row['name']).replace("'", "''") + "', '"
                            + str(row.get('grade') or '').replace("'", "''") + "');\n")
                f.write('\n')

                f.write('-- 学生数据\n')
                f.write('DELETE FROM students;\n')
                for row in data['students']:
                    f.write(f"INSERT INTO students (id, name, class_id, student_id) "
                            f"VALUES ({row['id']}, "
                            + "'" + str(row['name']).replace("'", "''") + "', "
                            + f"{row.get('class_id')}, '"
                            + str(row.get('student_id') or '').replace("'", "''") + "');\n")
                f.write('\n')

                f.write('-- 科目数据\n')
                f.write('DELETE FROM subjects;\n')
                for row in data['subjects']:
                    f.write(f"INSERT INTO subjects (id, name, full_score) VALUES ({row['id']}, "
                            + "'" + str(row['name']).replace("'", "''") + "', "
                            + f"{row.get('full_score', 100)});\n")
                f.write('\n')

                f.write('-- 成绩数据\n')
                f.write('DELETE FROM scores;\n')
                for row in data['scores']:
                    f.write(f"INSERT INTO scores (id, student_id, exam_id, subject_id, score, "
                            f"rank, class_rank, grade_rank) VALUES ({row['id']}, "
                            f"{row['student_id']}, {row['exam_id']}, {row['subject_id']}, "
                            f"{row['score']}, {row.get('rank')}, {row.get('class_rank')}, "
                            f"{row.get('grade_rank')});\n")

            if self.compress:
                zip_path = self.export_helper.zip_export(
                    config.EXPORT_DIR,
                    password=self.password if self.password_enabled else None)
                encrypt_info = '已加密保护' if (self.password_enabled and self.password) else '已压缩'
                return f'导出成功 (SQL)\n位置：{zip_path}\n{encrypt_info}'
            else:
                return f'导出成功 (SQL)\n位置：{output_path}\n（未压缩）'

        elif self.format_type == 'CSV':
            output_dir = os.path.join(config.EXPORT_DIR, f'export_csv_{timestamp}')
            os.makedirs(output_dir, exist_ok=True)

            table_mapping = {
                'exams': ['id', 'name', 'date', 'grade'],
                'classes': ['id', 'name', 'grade'],
                'students': ['id', 'name', 'class_id', 'student_id'],
                'subjects': ['id', 'name', 'full_score'],
                'scores': ['id', 'student_id', 'exam_id', 'subject_id',
                           'score', 'rank', 'class_rank', 'grade_rank']
            }

            for table_name, headers in table_mapping.items():
                csv_file = os.path.join(output_dir, f'{table_name}.csv')
                with open(csv_file, 'w', encoding='utf-8-sig', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(headers)
                    for row in data[table_name]:
                        writer.writerow([row.get(h) for h in headers])

            if self.compress:
                zip_path = self.export_helper.zip_export(
                    config.EXPORT_DIR,
                    password=self.password if self.password_enabled else None)
                encrypt_info = '已加密保护' if (self.password_enabled and self.password) else '已压缩'
                return f'导出成功 (CSV)\n位置：{zip_path}\n{encrypt_info}'
            else:
                return f'导出成功 (CSV)\n位置：{output_dir}\n（未压缩）'

        else:
            return f'{self.format_type} 格式暂未实现，请使用 JSON 格式'


class DeveloperToolsScreen(QWidget):
    go_back = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.db = DatabaseManager()
        self.logger = Logger()
        self.export_helper = ExportHelper()
        self._selected_format = 'JSON'
        self._log_browser = None
        self._recycle_browser = None
        self._recycle_stats_widgets = {}
        self._export_result_label = None
        self._format_buttons = {}
        self._export_worker = None
        self._compress_checkbox = None
        self._password_checkbox = None
        self._password_input = None
        self._build_ui()

    def set_role(self, role_key):
        """设置角色（兼容接口，开发者工具不需要特殊处理）"""
        pass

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

        title_label = create_label('开发者工具', size=22, bold=True,
                                   color=TEXT_PRIMARY, halign='left')
        top_bar.addWidget(title_label, 1)

        dev_badge = create_status_badge('⚠ 开发者模式', color=ERROR)
        top_bar.addWidget(dev_badge)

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

        # ---------- Section 1: 日志管理 ----------
        main_layout.addWidget(create_section_header('日志管理'))

        log_btn_row = QHBoxLayout()
        log_btn_row.setSpacing(SPACING_SM)

        view_log_btn = create_icon_button('查看日志', '📋', bg_color=BG_CARD,
                                         text_color=TEXT_PRIMARY, height=44,
                                         radius=RADIUS_SM, font_size=14)
        view_log_btn.clicked.connect(self._load_logs)
        log_btn_row.addWidget(view_log_btn)

        export_log_btn = create_icon_button('导出日志', '📤', bg_color=BG_CARD,
                                           text_color=TEXT_PRIMARY, height=44,
                                           radius=RADIUS_SM, font_size=14)
        export_log_btn.clicked.connect(self._export_logs)
        log_btn_row.addWidget(export_log_btn)
        main_layout.addLayout(log_btn_row)

        # 日志内容卡片
        log_card = create_card(orientation='vertical', padding=SPACING_MD,
                               bg_color=BG_SECONDARY, radius=RADIUS_MD)

        log_header = QHBoxLayout()
        log_header.setSpacing(SPACING_SM)
        log_header.addWidget(
            create_label('日志内容', size=14, color=TEXT_SECONDARY, halign='left')
        )
        log_header.addStretch()

        refresh_log_btn = create_icon_button('刷新', '🔄', bg_color=BG_CARD,
                                             text_color=TEXT_SECONDARY, height=28,
                                             radius=RADIUS_SM, font_size=12)
        refresh_log_btn.clicked.connect(self._load_logs)
        log_header.addWidget(refresh_log_btn)
        log_card.layout().addLayout(log_header)

        self._log_browser = QTextBrowser()
        self._log_browser.setMinimumHeight(200)
        self._log_browser.setMaximumHeight(600)
        self._log_browser.setOpenExternalLinks(False)
        self._log_browser.setReadOnly(True)
        self._log_browser.setStyleSheet(f"""
            QTextBrowser {{
                background-color: {BG_PRIMARY};
                color: {TEXT_MUTED};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_SM}px;
                padding: {SPACING_SM}px;
                font-size: 12px;
                font-family: "Microsoft YaHei", "PingFang SC", "Consolas", monospace;
            }}
        """)
        self._log_browser.setPlainText('点击"查看日志"加载日志内容...')
        log_card.layout().addWidget(self._log_browser)

        main_layout.addWidget(log_card)
        main_layout.addWidget(create_divider())

        # ---------- Section 2: 数据导出 ----------
        main_layout.addWidget(create_section_header('数据导出'))

        format_row = QHBoxLayout()
        format_row.setSpacing(SPACING_SM)

        for fmt in ('JSON', 'SQL', 'CSV'):
            btn = create_button(fmt, bg_color=BG_CARD, text_color=TEXT_SECONDARY,
                                height=44, radius=RADIUS_SM, font_size=14)
            btn.clicked.connect(lambda checked, f=fmt: self._select_format(f))
            self._format_buttons[fmt] = btn
            format_row.addWidget(btn, 1)
        main_layout.addLayout(format_row)
        self._select_format('JSON')

        # 压缩输出复选框
        compress_row = QHBoxLayout()
        compress_row.setSpacing(SPACING_SM)
        self._compress_checkbox = QCheckBox('压缩输出')
        self._compress_checkbox.setChecked(config.EXPORT_COMPRESS)
        self._compress_checkbox.stateChanged.connect(self._on_compress_changed)
        compress_row.addWidget(self._compress_checkbox)
        compress_row.addStretch()
        main_layout.addLayout(compress_row)

        # 密码保护复选框 + 密码输入框
        pwd_row = QHBoxLayout()
        pwd_row.setSpacing(SPACING_SM)
        self._password_checkbox = QCheckBox('密码保护')
        self._password_checkbox.setChecked(config.EXPORT_PASSWORD_ENABLED)
        self._password_checkbox.stateChanged.connect(self._on_password_changed)
        pwd_row.addWidget(self._password_checkbox)

        self._password_input = QLineEdit()
        self._password_input.setPlaceholderText('输入压缩密码')
        self._password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self._password_input.setText(config.EXPORT_PASSWORD)
        self._password_input.setVisible(config.EXPORT_PASSWORD_ENABLED)
        self._password_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 6px 10px;
            }}
        """)
        pwd_row.addWidget(self._password_input)
        pwd_row.addStretch()
        main_layout.addLayout(pwd_row)

        export_btn = create_icon_button('确认导出', '💾', bg_color=ACCENT,
                                        text_color=TEXT_PRIMARY, height=48,
                                        radius=RADIUS_MD, font_size=16)
        export_btn.clicked.connect(lambda: self._do_export(self._selected_format))
        main_layout.addWidget(export_btn)

        # 导出结果提示
        self._export_result_label = create_label('', size=13, color=TEXT_MUTED,
                                                  halign='left')
        self._export_result_label.setWordWrap(True)
        main_layout.addWidget(self._export_result_label)

        main_layout.addWidget(create_divider())

        # ---------- Section 3: 回收站管理 ----------
        main_layout.addWidget(create_section_header('回收站管理'))

        # 统计信息行
        stats_row = QHBoxLayout()
        stats_row.setSpacing(SPACING_SM)

        self._recycle_stats_widgets['classes'] = create_status_badge(
            '班级: --', color=BG_CARD)
        self._recycle_stats_widgets['students'] = create_status_badge(
            '学生: --', color=BG_CARD)
        self._recycle_stats_widgets['scores'] = create_status_badge(
            '成绩: --', color=BG_CARD)
        self._recycle_stats_widgets['retention'] = create_status_badge(
            f'保留: {config.RECYCLE_BIN_RETENTION_DAYS}天', color=BG_CARD)
        for w in self._recycle_stats_widgets.values():
            stats_row.addWidget(w)
        stats_row.addStretch()
        main_layout.addLayout(stats_row)

        # 已删除数据卡片
        recycle_card = create_card(orientation='vertical', padding=SPACING_MD,
                                   bg_color=BG_SECONDARY, radius=RADIUS_MD)

        recycle_header = QHBoxLayout()
        recycle_header.setSpacing(SPACING_SM)
        recycle_header.addWidget(
            create_label('已删除数据', size=14, color=TEXT_SECONDARY, halign='left')
        )
        recycle_header.addStretch()

        refresh_recycle_btn = create_icon_button('刷新', '🔄', bg_color=BG_CARD,
                                                 text_color=TEXT_SECONDARY,
                                                 height=28, radius=RADIUS_SM,
                                                 font_size=12)
        refresh_recycle_btn.clicked.connect(self._load_recycle_bin)
        recycle_header.addWidget(refresh_recycle_btn)
        recycle_card.layout().addLayout(recycle_header)

        self._recycle_browser = QTextBrowser()
        self._recycle_browser.setMinimumHeight(150)
        self._recycle_browser.setMaximumHeight(500)
        self._recycle_browser.setOpenExternalLinks(False)
        self._recycle_browser.setReadOnly(True)
        self._recycle_browser.setStyleSheet(f"""
            QTextBrowser {{
                background-color: {BG_PRIMARY};
                color: {TEXT_MUTED};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_SM}px;
                padding: {SPACING_SM}px;
                font-size: 12px;
                font-family: "Microsoft YaHei", "PingFang SC", "Consolas", monospace;
            }}
        """)
        self._recycle_browser.setPlainText('点击"刷新"加载回收站数据...')
        recycle_card.layout().addWidget(self._recycle_browser)

        main_layout.addWidget(recycle_card)

        recycle_btn_row = QHBoxLayout()
        recycle_btn_row.setSpacing(SPACING_SM)

        restore_all_btn = create_icon_button('恢复所有数据', '♻', bg_color=WARNING,
                                            text_color=TEXT_PRIMARY, height=48,
                                            radius=RADIUS_MD, font_size=14)
        restore_all_btn.clicked.connect(self._restore_data)
        recycle_btn_row.addWidget(restore_all_btn)

        refresh2_btn = create_icon_button('刷新回收站', '🔄', bg_color=BG_CARD,
                                         text_color=TEXT_PRIMARY, height=48,
                                         radius=RADIUS_MD, font_size=14)
        refresh2_btn.clicked.connect(self._load_recycle_bin)
        recycle_btn_row.addWidget(refresh2_btn)
        main_layout.addLayout(recycle_btn_row)

        main_layout.addWidget(create_divider())

        # ---------- Section 4: 本地模型管理 ----------
        main_layout.addWidget(create_section_header('本地模型管理'))

        # 模型管理说明
        model_hint = create_label(
            '查看、禁用或删除本地已下载的AI大模型。禁用后该模型将禁止在工作流中部署使用。',
            size=12, color=TEXT_SECONDARY
        )
        model_hint.setWordWrap(True)
        main_layout.addWidget(model_hint)

        # 模型列表卡片
        model_card = create_card(orientation='vertical', padding=SPACING_MD,
                                 bg_color=BG_SECONDARY, radius=RADIUS_MD)

        model_header = QHBoxLayout()
        model_header.setSpacing(SPACING_SM)
        model_header.addWidget(
            create_label('已下载模型', size=14, color=TEXT_SECONDARY, halign='left')
        )
        model_header.addStretch()

        refresh_model_btn = create_icon_button('刷新', '🔄', bg_color=BG_CARD,
                                               text_color=TEXT_SECONDARY, height=28,
                                               radius=RADIUS_SM, font_size=12)
        refresh_model_btn.clicked.connect(self._load_local_models)
        model_header.addWidget(refresh_model_btn)
        model_card.layout().addLayout(model_header)

        # 模型列表容器
        self._model_list_widget = QWidget()
        self._model_list_layout = QVBoxLayout(self._model_list_widget)
        self._model_list_layout.setContentsMargins(0, 0, 0, 0)
        self._model_list_layout.setSpacing(SPACING_SM)
        self._model_list_layout.addStretch()
        model_card.layout().addWidget(self._model_list_widget)

        main_layout.addWidget(model_card)

        # 可用模型列表（配置中的模型）
        avail_card = create_card(orientation='vertical', padding=SPACING_MD,
                                 bg_color=BG_SECONDARY, radius=RADIUS_MD)
        avail_header = QHBoxLayout()
        avail_header.addWidget(
            create_label('系统模型列表（可禁用）', size=14, color=TEXT_SECONDARY, halign='left')
        )
        avail_header.addStretch()
        refresh_avail_btn = create_icon_button('刷新', '🔄', bg_color=BG_CARD,
                                               text_color=TEXT_SECONDARY, height=28,
                                               radius=RADIUS_SM, font_size=12)
        refresh_avail_btn.clicked.connect(self._load_available_models)
        avail_header.addWidget(refresh_avail_btn)
        avail_card.layout().addLayout(avail_header)

        self._avail_model_widget = QWidget()
        self._avail_model_layout = QVBoxLayout(self._avail_model_widget)
        self._avail_model_layout.setContentsMargins(0, 0, 0, 0)
        self._avail_model_layout.setSpacing(SPACING_SM)
        self._avail_model_layout.addStretch()
        avail_card.layout().addWidget(self._avail_model_widget)

        main_layout.addWidget(avail_card)
        main_layout.addWidget(create_divider())

        # ---------- Section 5: 数据库与配置 ----------
        main_layout.addWidget(create_section_header('数据库与配置'))

        db_btn_row = QHBoxLayout()
        db_btn_row.setSpacing(SPACING_SM)

        db_info_btn = create_icon_button('数据库信息', '🔍', bg_color=BG_CARD,
                                         text_color=TEXT_PRIMARY, height=48,
                                         radius=RADIUS_MD, font_size=14)
        db_info_btn.clicked.connect(self._show_db_info)
        db_btn_row.addWidget(db_info_btn)

        config_info_btn = create_icon_button('配置信息', '⚙', bg_color=BG_CARD,
                                             text_color=TEXT_PRIMARY, height=48,
                                             radius=RADIUS_MD, font_size=14)
        config_info_btn.clicked.connect(self._show_config_info)
        db_btn_row.addWidget(config_info_btn)
        main_layout.addLayout(db_btn_row)

        # 一键初始化 + 恢复出厂设置按钮
        reset_btn_row = QHBoxLayout()
        reset_btn_row.setSpacing(SPACING_SM)

        init_btn = create_icon_button('一键初始化', '🔄', bg_color=ACCENT_LIGHT,
                                      text_color=TEXT_PRIMARY, height=48,
                                      radius=RADIUS_MD, font_size=14)
        init_btn.clicked.connect(self._one_click_init)
        reset_btn_row.addWidget(init_btn)

        factory_reset_btn = create_icon_button('恢复出厂设置', '⚠', bg_color=ERROR,
                                               text_color=TEXT_PRIMARY, height=48,
                                               radius=RADIUS_MD, font_size=14)
        factory_reset_btn.clicked.connect(self._factory_reset)
        reset_btn_row.addWidget(factory_reset_btn)
        main_layout.addLayout(reset_btn_row)

        # ---------- Section: 激活管理 ----------
        main_layout.addWidget(create_section_header('激活管理'))

        # 手动激活按钮
        manual_activate_btn = create_icon_button('手动激活（无需验证码）', '🔑', bg_color=SUCCESS,
                                                text_color=TEXT_PRIMARY, height=44,
                                                radius=RADIUS_SM, font_size=14)
        manual_activate_btn.clicked.connect(self._manual_activate)
        main_layout.addWidget(manual_activate_btn)

        # 取消当前激活按钮
        deactivate_btn = create_icon_button('取消当前激活', '❌', bg_color=WARNING,
                                             text_color=TEXT_PRIMARY, height=40,
                                             radius=RADIUS_SM, font_size=13)
        deactivate_btn.clicked.connect(self._deactivate_current)
        main_layout.addWidget(deactivate_btn)

        # 我已激活按钮（已激活设备快速恢复）
        self._reactivate_btn = create_icon_button('我已激活过（设备恢复）', '📱', bg_color=BG_CARD,
                                                  text_color=TEXT_PRIMARY, height=40,
                                                  radius=RADIUS_SM, font_size=13)
        self._reactivate_btn.clicked.connect(self._reactivate_device)
        main_layout.addWidget(self._reactivate_btn)

        # 激活状态显示
        self._activation_status_label = create_label('正在检查激活状态...', size=12, color=TEXT_MUTED)
        main_layout.addWidget(self._activation_status_label)

        # 底部留白
        main_layout.addStretch()

        scroll.setWidget(scroll_widget)
        root_layout.addWidget(scroll)

        # 初始加载
        self._load_logs()
        self._load_recycle_bin()
        self._update_activation_status()

    # ===== Section 1: 日志管理 =====
    def _load_logs(self):
        try:
            log_lines = self.logger.get_logs(100)
            if log_lines:
                log_text = ''.join(log_lines)
            else:
                log_text = '暂无日志记录'
            self._log_browser.setPlainText(log_text)
        except Exception as e:
            self._log_browser.setPlainText(f'加载日志失败：{str(e)}')

    def _export_logs(self):
        try:
            output_path = os.path.join(
                config.LOG_DIR,
                f'logs_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.zip'
            )
            self.logger.export_logs(output_path)
            QMessageBox.information(self, '成功',
                                   f'日志已导出\n位置：{output_path}')
            self.logger.info('导出系统日志')
        except Exception as e:
            QMessageBox.critical(self, '错误', f'导出失败：{str(e)}')

    # ===== Section 2: 数据导出 =====
    def _select_format(self, fmt):
        self._selected_format = fmt
        for key, btn in self._format_buttons.items():
            if key == fmt:
                btn.setStyleSheet(f"""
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
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {BG_CARD};
                        color: {TEXT_SECONDARY};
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
                """)

    def _on_compress_changed(self, state):
        """压缩复选框状态变化"""
        config.EXPORT_COMPRESS = state == Qt.CheckState.Checked.value

    def _on_password_changed(self, state):
        """密码保护复选框状态变化"""
        enabled = state == Qt.CheckState.Checked.value
        config.EXPORT_PASSWORD_ENABLED = enabled
        self._password_input.setVisible(enabled)

    def _do_export(self, format_type):
        # 禁用导出按钮，显示进度
        self._export_result_label.setText('正在导出数据，请稍候...')
        self._export_result_label.setStyleSheet(
            f"color: {WARNING}; background: transparent;"
        )

        # 保存密码到配置
        if config.EXPORT_PASSWORD_ENABLED:
            config.EXPORT_PASSWORD = self._password_input.text()

        # 使用后台线程执行导出
        self._export_worker = ExportWorker(
            format_type, self.db, self.export_helper,
            compress=self._compress_checkbox.isChecked(),
            password_enabled=self._password_checkbox.isChecked(),
            password=self._password_input.text(),
            parent=self
        )
        self._export_worker.finished.connect(self._on_export_finished)
        self._export_worker.start()

    def _on_export_finished(self, success, message):
        if success:
            self._export_result_label.setText(message)
            self._export_result_label.setStyleSheet(
                f"color: {SUCCESS}; background: transparent;"
            )
            self.logger.info(f'导出所有数据（{self._selected_format}）成功')
        else:
            self._export_result_label.setText(message)
            self._export_result_label.setStyleSheet(
                f"color: {ERROR}; background: transparent;"
            )
            self.logger.error('导出失败')

        self._export_worker = None

    # ===== Section 3: 回收站管理 =====
    def _load_recycle_bin(self):
        try:
            recycle_data = self.db.get_recycle_bin_data()

            # 更新统计
            classes_count = len(recycle_data.get('classes', []))
            students_count = len(recycle_data.get('students', []))
            scores_count = recycle_data.get('scores_count', 0)

            self._recycle_stats_widgets['classes'].setText(f'  班级: {classes_count}  ')
            self._recycle_stats_widgets['students'].setText(f'  学生: {students_count}  ')
            self._recycle_stats_widgets['scores'].setText(f'  成绩: {scores_count}  ')

            # 更新列表内容
            info_lines = []
            if recycle_data.get('classes'):
                info_lines.append('已删除的班级：')
                for cls in recycle_data['classes']:
                    info_lines.append(f'  {cls["name"]} ({cls.get("grade", "")})')
                    info_lines.append(f'    删除时间：{cls.get("deleted_at", "未知")}')
                    info_lines.append('')
            else:
                info_lines.append('回收站为空')

            self._recycle_browser.setPlainText('\n'.join(info_lines))
        except Exception as e:
            self._recycle_browser.setPlainText(f'加载回收站数据失败：{str(e)}')

    def _restore_data(self):
        reply = QMessageBox.question(
            self, '确认恢复',
            '确定要恢复回收站中所有数据吗？',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self._do_restore()

    def _do_restore(self):
        try:
            recycle_data = self.db.get_recycle_bin_data()
            restored_count = 0

            for table in ['classes', 'students', 'exams', 'subjects']:
                for item in recycle_data.get(table, []):
                    item_id = item['id'] if isinstance(item, dict) else item[0]
                    self.db.restore_data(table, item_id)
                    restored_count += 1

            self.logger.info(f'恢复所有回收站数据：{restored_count}条记录')
            QMessageBox.information(self, '成功',
                                   f'已恢复 {restored_count} 条记录')
            self._load_recycle_bin()
        except Exception as e:
            self.logger.error(f'恢复数据失败：{type(e).__name__}')
            QMessageBox.critical(self, '错误', f'恢复失败：{str(e)}')

    # ===== Section 4: 数据库与配置（QDialog弹窗） =====
    def _show_db_info(self):
        try:
            tables = ['classes', 'students', 'scores', 'exams', 'subjects', 'chart_configs']

            info_lines = []
            conn = self.db.get_connection()
            try:
                cursor = conn.cursor()
                for table in tables:
                    try:
                        cursor.execute(f'SELECT COUNT(*) FROM {table}')
                        count = cursor.fetchone()[0]
                        cursor.execute(
                            f'SELECT COUNT(*) FROM {table} WHERE deleted_at IS NOT NULL')
                        deleted = cursor.fetchone()[0]
                        line = f'{table}：{count} 条记录'
                        if deleted > 0:
                            line += f'（已删除：{deleted}）'
                        info_lines.append(line)
                    except Exception:
                        info_lines.append(f'{table}：表不存在或错误')
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

            info_lines.append('')
            info_lines.append(f'数据库文件：{config.DATABASE_PATH}')
            db_size = os.path.getsize(config.DATABASE_PATH) / 1024
            info_lines.append(f'数据库大小：{db_size:.2f} KB')

            info_text = '\n'.join(info_lines)
            self._show_info_dialog('数据库信息', info_text)

        except Exception as e:
            QMessageBox.critical(self, '错误', f'获取数据库信息失败：{str(e)}')

    def _show_config_info(self):
        info_lines = [
            '配置文件信息：',
            '',
            '开发者配置：',
            f'  开发者密码：{"已设置" if hasattr(config, "DEVELOPER_PASSWORD_HASH") and config.DEVELOPER_PASSWORD_HASH else "未设置"}',
            f'  压缩包密码：{"已设置" if config.EXPORT_PASSWORD else "未设置"}',
            '',
            '回收站配置：',
            f'  保留天数：{config.RECYCLE_BIN_RETENTION_DAYS}天',
            '',
            'AI配置：',
            f'  Ollama地址：{getattr(config, "OLLAMA_BASE_URL", "http://localhost:11434")}',
            f'  默认模型：{getattr(config, "DEFAULT_AI_MODEL", "llama2")}',
            f'  反馈长度限制：{getattr(config, "AI_FEEDBACK_MAX_LENGTH", 1000)}字',
            '',
            '文件路径：',
            f'  数据库：{os.path.basename(config.DATABASE_PATH)}',
            f'  输出目录：{os.path.basename(config.OUTPUT_DIR)}/',
            f'  导出目录：{os.path.basename(config.EXPORT_DIR)}/',
            f'  日志目录：{os.path.basename(config.LOG_DIR)}/',
            '',
            '提示：敏感信息已隐藏，请查看config.py获取完整信息',
        ]
        info_text = '\n'.join(info_lines)
        self._show_info_dialog('配置文件信息', info_text)

    def _one_click_init(self):
        """一键初始化所有配置为默认值"""
        reply = QMessageBox.question(
            self, '确认初始化',
            '确定要初始化所有配置吗？',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            # 加载持久化配置然后重置
            config._load_persisted_config()
            config.set_subject_max_scores(config.DEFAULT_SUBJECT_MAX_SCORES)
            config.set_abc_lines(config.DEFAULT_ABC_LINES)
            config.set_ai_config({'use_ollama': True, 'model': config.DEFAULT_AI_MODEL})

            self.logger.info('一键初始化：配置已恢复为默认值')
            QMessageBox.information(self, '成功', '配置已恢复为默认值')
        except Exception as e:
            self.logger.error(f'一键初始化失败: {type(e).__name__}')
            QMessageBox.critical(self, '错误', f'初始化失败：{str(e)}')

    def _factory_reset(self):
        """恢复出厂设置：初始化配置 + 清空数据库（保留日志）"""
        reply = QMessageBox.question(
            self, '确认恢复出厂设置',
            '确定要恢复出厂设置吗？这将清空所有数据但保留日志！',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            # 1. 先执行一键初始化的所有操作
            config._load_persisted_config()
            config.set_subject_max_scores(config.DEFAULT_SUBJECT_MAX_SCORES)
            config.set_abc_lines(config.DEFAULT_ABC_LINES)
            config.set_ai_config({'use_ollama': True, 'model': config.DEFAULT_AI_MODEL})

            # 2. 清空回收站
            self.db.empty_recycle_bin(is_developer=True)

            # 3. 清空所有表数据（保留表结构），但跳过日志相关操作
            tables = ['scores', 'students', 'classes', 'exams', 'subjects', 'chart_configs', 'exam_params']
            conn = self.db.get_connection()
            try:
                cursor = conn.cursor()
                for table in tables:
                    try:
                        cursor.execute(f'DELETE FROM {table}')
                    except Exception:
                        pass
                conn.commit()
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

            self.logger.info('恢复出厂设置：所有数据已清空，配置已恢复为默认值')
            QMessageBox.information(self, '成功', '已恢复出厂设置，所有数据已清空')
        except Exception as e:
            self.logger.error(f'恢复出厂设置失败: {type(e).__name__}')
            QMessageBox.critical(self, '错误', f'恢复出厂设置失败：{str(e)}')

    def _show_info_dialog(self, title, info_text):
        """通用信息弹窗 QDialog"""
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setMinimumSize(560, 480)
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
        layout.addWidget(create_label(title, size=18, bold=True, color=TEXT_PRIMARY))
        layout.addWidget(create_divider())

        # 信息文本浏览器
        browser = QTextBrowser()
        browser.setReadOnly(True)
        browser.setOpenExternalLinks(False)
        browser.setStyleSheet(f"""
            QTextBrowser {{
                background-color: {BG_SECONDARY};
                color: {TEXT_SECONDARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_SM}px;
                padding: {SPACING_SM}px;
                font-size: 13px;
                font-family: "Microsoft YaHei", "PingFang SC", "Consolas", monospace;
            }}
        """)
        browser.setPlainText(info_text)
        layout.addWidget(browser, 1)

        # 关闭按钮
        close_btn = create_button('关闭', bg_color=BG_CARD, text_color=TEXT_SECONDARY,
                                   height=44, radius=RADIUS_MD, font_size=14)
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn)

        dialog.exec()

    # ===== Section 4: 本地模型管理 =====
    def _load_local_models(self):
        """加载本地已下载的模型列表"""
        try:
            from ai.ollama_manager import ollama_manager
            models = ollama_manager.list_local_models_parsed()

            # 清空现有列表
            while self._model_list_layout.count() > 1:
                item = self._model_list_layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()

            if not models:
                empty_label = create_label('暂无已下载的本地模型', size=12, color=TEXT_MUTED)
                self._model_list_layout.insertWidget(0, empty_label)
                return

            for m in models:
                row = QHBoxLayout()
                row.setSpacing(SPACING_SM)

                name_label = create_label(
                    f"{m['name']}", size=13, color=TEXT_PRIMARY
                )
                row.addWidget(name_label)

                size_label = create_label(
                    f"体积: {m['size']}", size=12, color=TEXT_SECONDARY
                )
                row.addWidget(size_label)

                row.addStretch()

                delete_btn = create_icon_button('删除', '🗑', bg_color=ERROR,
                                                text_color=TEXT_PRIMARY, height=28,
                                                radius=RADIUS_SM, font_size=11)
                delete_btn.clicked.connect(lambda checked, name=m['name']: self._delete_model(name))
                row.addWidget(delete_btn)

                row_widget = QWidget()
                row_widget.setLayout(row)
                row_widget.setStyleSheet(f"""
                    QWidget {{
                        background-color: {BG_PRIMARY};
                        border: 1px solid {BORDER};
                        border-radius: {RADIUS_SM}px;
                        padding: 4px 8px;
                    }}
                """)
                self._model_list_layout.insertWidget(
                    self._model_list_layout.count() - 1, row_widget
                )

        except Exception as e:
            error_label = create_label(f'加载模型列表失败: {str(e)}', size=12, color=ERROR)
            while self._model_list_layout.count() > 1:
                item = self._model_list_layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()
            self._model_list_layout.insertWidget(0, error_label)

    def _delete_model(self, model_name):
        """删除本地模型"""
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除模型 "{model_name}" 吗？\n此操作不可恢复！',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            from ai.ollama_manager import ollama_manager
            success = ollama_manager.delete_model(model_name)
            if success:
                QMessageBox.information(self, '成功', f'模型 "{model_name}" 已删除')
                self.logger.info(f'删除本地模型: {model_name}')
            else:
                QMessageBox.critical(self, '错误', f'删除模型 "{model_name}" 失败')
            self._load_local_models()
        except Exception as e:
            QMessageBox.critical(self, '错误', f'删除失败: {str(e)}')

    def _load_available_models(self):
        """加载系统配置的模型列表（带禁用功能）"""
        try:
            tiers = config.get_models_by_tier()
            disabled = config.get_disabled_models()

            # 清空现有列表
            while self._avail_model_layout.count() > 1:
                item = self._avail_model_layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()

            for tier_name, models in tiers.items():
                if not models:
                    continue

                # 档位标题
                tier_label = create_label(
                    f"【{tier_name}】", size=14, bold=True, color=ACCENT
                )
                self._avail_model_layout.insertWidget(
                    self._avail_model_layout.count() - 1, tier_label
                )

                for m in models:
                    is_disabled = m['id'] in disabled

                    row = QHBoxLayout()
                    row.setSpacing(SPACING_SM)

                    status_text = '【已禁用】' if is_disabled else '【正常】'
                    status_color = ERROR if is_disabled else SUCCESS
                    status_label = create_label(status_text, size=11, color=status_color)
                    row.addWidget(status_label)

                    name_label = create_label(
                        f"{m['name']}", size=13, color=TEXT_PRIMARY
                    )
                    row.addWidget(name_label)

                    size_label = create_label(
                        f"体积: {m['size']}", size=12, color=TEXT_SECONDARY
                    )
                    row.addWidget(size_label)

                    desc_label = create_label(
                        m['desc'], size=11, color=TEXT_MUTED
                    )
                    desc_label.setWordWrap(True)
                    row.addWidget(desc_label, stretch=1)

                    if is_disabled:
                        enable_btn = create_icon_button('启用', '✓', bg_color=SUCCESS,
                                                        text_color=TEXT_PRIMARY, height=28,
                                                        radius=RADIUS_SM, font_size=11)
                        enable_btn.clicked.connect(
                            lambda checked, mid=m['id']: self._toggle_model(mid, True)
                        )
                        row.addWidget(enable_btn)
                    else:
                        disable_btn = create_icon_button('禁用', '✕', bg_color=WARNING,
                                                         text_color=TEXT_PRIMARY, height=28,
                                                         radius=RADIUS_SM, font_size=11)
                        disable_btn.clicked.connect(
                            lambda checked, mid=m['id']: self._toggle_model(mid, False)
                        )
                        row.addWidget(disable_btn)

                    row_widget = QWidget()
                    row_widget.setLayout(row)
                    row_widget.setStyleSheet(f"""
                        QWidget {{
                            background-color: {BG_PRIMARY};
                            border: 1px solid {BORDER};
                            border-radius: {RADIUS_SM}px;
                            padding: 4px 8px;
                        }}
                    """)
                    self._avail_model_layout.insertWidget(
                        self._avail_model_layout.count() - 1, row_widget
                    )

        except Exception as e:
            error_label = create_label(f'加载模型列表失败: {str(e)}', size=12, color=ERROR)
            while self._avail_model_layout.count() > 1:
                item = self._avail_model_layout.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()
            self._avail_model_layout.insertWidget(0, error_label)

    def _toggle_model(self, model_id, enable):
        """启用或禁用模型"""
        try:
            if enable:
                config.enable_model(model_id)
                self.logger.info(f'启用模型: {model_id}')
            else:
                config.disable_model(model_id)
                self.logger.info(f'禁用模型: {model_id}')
            self._load_available_models()
        except Exception as e:
            QMessageBox.critical(self, '错误', f'操作失败: {str(e)}')

    # ===== 激活管理 =====
    def _manual_activate(self):
        """一键激活（开发者专用，无需验证码）"""
        try:
            from utils.activation import _do_activate
            success, msg = _do_activate('DEVELOPER', '开发者一键激活')
            if success:
                QMessageBox.information(self, '成功', '一键激活成功！')
                self._update_activation_status()
            else:
                QMessageBox.warning(self, '失败', msg)
        except Exception as e:
            QMessageBox.critical(self, '错误', f'一键激活失败: {str(e)}')

    def _deactivate_current(self):
        """取消当前激活"""
        reply = QMessageBox.question(
            self, '取消激活',
            '确定要取消当前激活吗？',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            from utils.activation import deactivate
            deactivate()
            QMessageBox.information(self, '成功', '已取消激活')
            self._update_activation_status()
        except Exception as e:
            QMessageBox.critical(self, '错误', f'取消激活失败: {str(e)}')

    def _update_activation_status(self):
        """更新激活状态显示"""
        try:
            from utils.activation import is_activated, get_activation_info
            if is_activated():
                info = get_activation_info()
                code = info.get('code', '?')
                desc = info.get('description', '')
                time_str = info.get('activated_at', '')[:16]
                self._activation_status_label.setText(
                    f'✅ 已激活 | 码: {code} | {desc} | {time_str}'
                )
                self._activation_status_label.setStyleSheet(f"color: {SUCCESS};")
            else:
                self._activation_status_label.setText('❌ 未激活')
                self._activation_status_label.setStyleSheet(f"color: {ERROR};")
        except Exception:
            self._activation_status_label.setText('检查激活状态失败')
            self._activation_status_label.setStyleSheet(f"color: {WARNING};")

    def _reactivate_device(self):
        """已激活设备快速恢复激活"""
        try:
            from utils.activation import reactivate_device
            success, msg = reactivate_device()
            if success:
                QMessageBox.information(self, '成功', msg)
                self._update_activation_status()
            else:
                QMessageBox.warning(self, '失败', msg)
        except Exception as e:
            QMessageBox.critical(self, '错误', f'设备恢复失败: {str(e)}')
