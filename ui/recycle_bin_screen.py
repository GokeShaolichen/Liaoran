# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""数据中心页面 - 开发者专属：查看全部数据 + 回收站管理"""
import os
import sys
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QMessageBox, QPushButton, QTabWidget, QSizePolicy
)
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.database import DatabaseManager
from utils.logger import Logger
from utils.font_helpers import (
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, SUCCESS, WARNING, ERROR, BORDER,
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    create_card, create_section_header, create_divider,
    create_status_badge, create_empty_state,
    SPACING_MD, SPACING_LG, RADIUS_MD
)


class DeveloperDataCenterScreen(QWidget):
    go_back = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.role_key = 'TEACHER'
        self.db = DatabaseManager()
        self.logger = Logger()
        self._setup_ui()

    def set_role(self, role_key):
        self.role_key = role_key
        self._load_all_data()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        layout.setSpacing(SPACING_LG)

        # 标题栏
        header = QHBoxLayout()
        header.addWidget(create_section_header('数据中心'))
        header.addStretch()
        back_btn = create_button('返回主界面', bg_color=BG_CARD, font_size=13, height=36)
        back_btn.clicked.connect(self.go_back.emit)
        header.addWidget(back_btn)
        layout.addLayout(header)
        layout.addWidget(create_divider())

        # 提示
        self.hint_label = create_label('开发者专属：查看全部数据和管理已删除数据', color=TEXT_SECONDARY)
        self.hint_label.setWordWrap(True)
        layout.addWidget(self.hint_label)

        # QTabWidget 包含 2 个标签页
        self.tabs = QTabWidget()
        self.tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                border: 1px solid {BORDER};
                background-color: {BG_SECONDARY};
                border-radius: {RADIUS_MD}px;
            }}
            QTabBar::tab {{
                background-color: {BG_CARD};
                color: {TEXT_SECONDARY};
                padding: 8px 20px;
                border-top-left-radius: {RADIUS_MD}px;
                border-top-right-radius: {RADIUS_MD}px;
                margin-right: 4px;
            }}
            QTabBar::tab:selected {{
                background-color: {ACCENT};
                color: {TEXT_PRIMARY};
            }}
            QTabBar::tab:hover:!selected {{
                background-color: {ACCENT_LIGHT};
                color: {TEXT_PRIMARY};
            }}
        """)

        # 标签页1：全部数据
        self.all_data_tab = QWidget()
        self.all_data_layout = QVBoxLayout(self.all_data_tab)
        self.all_data_layout.setContentsMargins(SPACING_MD, SPACING_MD, SPACING_MD, SPACING_MD)
        self.all_data_table = self._create_table(['类型', '名称', '其他信息', '状态'])
        self.all_data_layout.addWidget(self.all_data_table)
        self.tabs.addTab(self.all_data_tab, '全部数据')

        # 标签页2：已删除数据
        self.deleted_tab = QWidget()
        self.deleted_layout = QVBoxLayout(self.deleted_tab)
        self.deleted_layout.setContentsMargins(SPACING_MD, SPACING_MD, SPACING_MD, SPACING_MD)
        self.deleted_table = self._create_table(['类型', '名称', '删除时间', '操作', ''])
        self.deleted_layout.addWidget(self.deleted_table)
        self.tabs.addTab(self.deleted_tab, '已删除数据')

        layout.addWidget(self.tabs, stretch=1)

        # 底部按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.refresh_btn = create_button('刷新', bg_color=BG_CARD, font_size=13, height=36)
        self.refresh_btn.clicked.connect(self._load_all_data)
        btn_layout.addWidget(self.refresh_btn)

        self.empty_btn = create_button('清空回收站', bg_color=ERROR, font_size=13, height=36)
        self.empty_btn.clicked.connect(self._empty_recycle_bin)
        self.empty_btn.setVisible(False)
        btn_layout.addWidget(self.empty_btn)

        layout.addLayout(btn_layout)

    def _create_table(self, headers):
        """创建统一风格的表格"""
        table = QTableWidget()
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        table.horizontalHeader().setStretchLastSection(True)
        table.verticalHeader().setVisible(False)
        table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                gridline-color: {BORDER};
                font-size: 13px;
            }}
            QHeaderView::section {{
                background-color: {BG_CARD};
                color: {TEXT_PRIMARY};
                padding: 8px;
                border: 1px solid {BORDER};
                font-size: 13px;
                font-weight: bold;
            }}
            QTableWidget::item {{
                padding: 6px;
            }}
            QTableWidget::item:selected {{
                background-color: {ACCENT};
                color: {TEXT_PRIMARY};
            }}
        """)
        return table

    def _load_all_data(self):
        """加载所有数据"""
        self._load_all_data_tab()
        self._load_deleted_tab()

    def _load_all_data_tab(self):
        """加载全部数据标签页"""
        try:
            self.all_data_table.setRowCount(0)
            all_items = []

            # 考试
            exams = self.db.get_all_exams(is_developer=True)
            for e in exams:
                e['item_type'] = '考试'
                e['type_name'] = '考试'
                e['extra'] = f"日期: {e.get('date', '-')}, 年级: {e.get('grade', '-')}"
                e['status'] = '已删除' if e.get('deleted_at') else '正常'
                all_items.append(e)

            # 班级
            classes = self.db.get_all_classes(is_developer=True)
            for c in classes:
                c['item_type'] = '班级'
                c['type_name'] = '班级'
                c['extra'] = f"年级: {c.get('grade', '-')}"
                c['status'] = '已删除' if c.get('deleted_at') else '正常'
                all_items.append(c)

            # 学生
            students = self.db.get_all_students(is_developer=True)
            for s in students:
                s['item_type'] = '学生'
                s['type_name'] = '学生'
                s['extra'] = f"班级ID: {s.get('class_id', '-')}"
                s['status'] = '已删除' if s.get('deleted_at') else '正常'
                all_items.append(s)

            # 科目
            subjects = self.db.get_all_subjects(is_developer=True)
            for subj in subjects:
                subj['item_type'] = '科目'
                subj['type_name'] = '科目'
                subj['extra'] = f"满分: {subj.get('full_score', '-')}"
                subj['status'] = '已删除' if subj.get('deleted_at') else '正常'
                all_items.append(subj)

            if not all_items:
                self.hint_label.setText('暂无数据')
                return

            self.hint_label.setText(f'共 {len(all_items)} 条数据（包含已删除）')

            for row_idx, item in enumerate(all_items):
                self.all_data_table.insertRow(row_idx)
                self.all_data_table.setItem(row_idx, 0, QTableWidgetItem(str(item.get('type_name', '-'))))
                self.all_data_table.setItem(row_idx, 1, QTableWidgetItem(str(item.get('name', '-'))))
                self.all_data_table.setItem(row_idx, 2, QTableWidgetItem(str(item.get('extra', '-'))))

                status = item.get('status', '-')
                status_item = QTableWidgetItem(status)
                if status == '已删除':
                    status_item.setForeground(Qt.GlobalColor.red)
                else:
                    status_item.setForeground(Qt.GlobalColor.green)
                self.all_data_table.setItem(row_idx, 3, status_item)

        except Exception as e:
            self.logger.error(f"加载全部数据失败: {type(e).__name__}")
            QMessageBox.critical(self, '错误', f'加载全部数据失败: {str(e)}')

    def _load_deleted_tab(self):
        """加载已删除数据标签页"""
        try:
            raw_data = self.db.get_recycle_bin_data()
            self.deleted_table.setRowCount(0)

            is_developer = self.role_key == 'DEVELOPER'
            self.empty_btn.setVisible(is_developer)

            all_items = []
            type_map = {'classes': '班级', 'students': '学生', 'exams': '考试', 'subjects': '科目'}
            for table_key, type_name in type_map.items():
                items = raw_data.get(table_key, [])
                for item in items:
                    item['table'] = table_key
                    item['type_name'] = type_name
                    all_items.append(item)

            if not all_items:
                return

            for row_idx, item in enumerate(all_items):
                self.deleted_table.insertRow(row_idx)
                self.deleted_table.setItem(row_idx, 0, QTableWidgetItem(str(item.get('type_name', '未知'))))
                self.deleted_table.setItem(row_idx, 1, QTableWidgetItem(str(item.get('name', '未知'))))
                self.deleted_table.setItem(row_idx, 2, QTableWidgetItem(str(item.get('deleted_at', '未知'))))

                # 恢复按钮（仅开发者）
                if is_developer:
                    restore_btn = QPushButton('恢复')
                    restore_btn.setStyleSheet(f"""
                        QPushButton {{
                            background-color: {SUCCESS};
                            color: white;
                            border: none;
                            border-radius: 4px;
                            padding: 4px 12px;
                            font-size: 12px;
                        }}
                        QPushButton:hover {{
                            background-color: #7bed9f;
                        }}
                    """)
                    restore_btn.clicked.connect(lambda checked, r=item: self._restore(r))
                    self.deleted_table.setCellWidget(row_idx, 3, restore_btn)

                # 永久删除按钮
                delete_btn = QPushButton('永久删除')
                delete_btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {ERROR};
                        color: white;
                        border: none;
                        border-radius: 4px;
                        padding: 4px 12px;
                        font-size: 12px;
                    }}
                    QPushButton:hover {{
                        background-color: #ff6b6b;
                    }}
                """)
                delete_btn.clicked.connect(lambda checked, r=item: self._permanent_delete(r))
                self.deleted_table.setCellWidget(row_idx, 4, delete_btn)

        except Exception as e:
            self.logger.error(f"加载已删除数据失败: {type(e).__name__}")
            QMessageBox.critical(self, '错误', f'加载已删除数据失败: {str(e)}')

    def _restore(self, item):
        """恢复数据（仅开发者）"""
        try:
            self.db.restore_data(item['table'], item['id'])
            self.logger.info(f"恢复数据: {item['table']}/{item['name']}")
            self._load_all_data()
        except Exception as e:
            QMessageBox.critical(self, '恢复失败', str(e))

    def _permanent_delete(self, item):
        """永久删除"""
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要永久删除 "{item.get("name", "未知")}" 吗？\n此操作不可撤销。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.permanently_delete(item['table'], item['id'])
                self.logger.info(f"永久删除: {item['table']}/{item['name']}")
                self._load_all_data()
            except Exception as e:
                QMessageBox.critical(self, '删除失败', str(e))

    def _empty_recycle_bin(self):
        """清空回收站（仅开发者）"""
        reply = QMessageBox.warning(
            self, '确认清空',
            '确定要清空回收站吗？\n所有已删除数据将被永久删除，不可恢复。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.empty_recycle_bin(is_developer=True)
                self.logger.info("回收站已清空")
                self._load_all_data()
            except Exception as e:
                QMessageBox.critical(self, '清空失败', str(e))
