# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""数据管理页面 - 普通用户可查看和软删除数据"""
import os
import sys
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QMessageBox, QPushButton, QTabWidget, QSizePolicy,
    QApplication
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


class DataManagementScreen(QWidget):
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

        # 顶部栏：返回按钮 + 标题
        header = QHBoxLayout()
        back_btn = create_button('返回', bg_color=BG_CARD, font_size=13, height=36)
        back_btn.clicked.connect(self.go_back.emit)
        header.addWidget(back_btn)
        header.addSpacing(SPACING_MD)
        header.addWidget(create_section_header('数据管理'))
        header.addStretch()
        layout.addLayout(header)
        layout.addWidget(create_divider())

        # 提示
        self.hint_label = create_label('查看已导入的考试、班级和学生数据', color=TEXT_SECONDARY)
        self.hint_label.setWordWrap(True)
        layout.addWidget(self.hint_label)

        # QTabWidget 包含 3 个标签页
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

        # 考试数据标签页
        self.exam_tab = QWidget()
        self.exam_layout = QVBoxLayout(self.exam_tab)
        self.exam_layout.setContentsMargins(SPACING_MD, SPACING_MD, SPACING_MD, SPACING_MD)
        self.exam_table = self._create_table(['名称', '日期', '年级', '班级数', '学生数', '操作'])
        self.exam_layout.addWidget(self.exam_table)
        self.tabs.addTab(self.exam_tab, '考试数据')

        # 班级数据标签页
        self.class_tab = QWidget()
        self.class_layout = QVBoxLayout(self.class_tab)
        self.class_layout.setContentsMargins(SPACING_MD, SPACING_MD, SPACING_MD, SPACING_MD)
        self.class_table = self._create_table(['名称', '年级', '学生数', '考试数', '操作'])
        self.class_layout.addWidget(self.class_table)
        self.tabs.addTab(self.class_tab, '班级数据')

        # 学生数据标签页
        self.student_tab = QWidget()
        self.student_layout = QVBoxLayout(self.student_tab)
        self.student_layout.setContentsMargins(SPACING_MD, SPACING_MD, SPACING_MD, SPACING_MD)
        self.student_table = self._create_table(['姓名', '班级', '各科成绩', '操作'])
        self.student_layout.addWidget(self.student_table)
        self.tabs.addTab(self.student_tab, '学生数据')

        layout.addWidget(self.tabs, stretch=1)

        # 底部返回按钮
        bottom_layout = QHBoxLayout()
        bottom_layout.addStretch()
        self.back_bottom_btn = create_button('返回主界面', bg_color=BG_CARD, font_size=13, height=40)
        self.back_bottom_btn.clicked.connect(self.go_back.emit)
        bottom_layout.addWidget(self.back_bottom_btn)
        layout.addLayout(bottom_layout)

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
        """加载所有数据。注意：QTimer.singleShot(0) 可让等待光标先显示，但实际加载仍阻塞UI主线程"""
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        QTimer.singleShot(0, self._do_load_all_data)

    def _do_load_all_data(self):
        """实际执行数据加载"""
        try:
            self._load_exam_data()
            self._load_class_data()
            self._load_student_data()
        finally:
            QApplication.restoreOverrideCursor()

    def _load_exam_data(self):
        """加载考试数据"""
        try:
            exams = self.db.get_all_exams(is_developer=False)
            self.exam_table.setRowCount(0)

            if not exams:
                self.hint_label.setText('暂无考试数据')
                return

            # 批量提前获取每个考试的班级数和学生数，减少循环内查询
            class_counts = {}
            student_counts = {}
            for exam in exams:
                exam_id = exam.get('id')
                # 班级数
                try:
                    classes = self.db.get_classes_by_exam(exam_id)
                    class_counts[exam_id] = len(classes) if classes else 0
                except Exception:
                    class_counts[exam_id] = 0
                # 学生数
                try:
                    scores = self.db.get_scores_by_exam(exam_id)
                    student_ids = set(s.get('student_id') for s in scores) if scores else set()
                    student_counts[exam_id] = len(student_ids)
                except Exception:
                    student_counts[exam_id] = 0

            self.exam_table.setRowCount(len(exams))
            for row_idx, exam in enumerate(exams):
                exam_id = exam.get('id')

                # 名称
                self.exam_table.setItem(row_idx, 0, QTableWidgetItem(str(exam.get('name', '-'))))
                # 日期
                self.exam_table.setItem(row_idx, 1, QTableWidgetItem(str(exam.get('date', '-'))))
                # 年级
                self.exam_table.setItem(row_idx, 2, QTableWidgetItem(str(exam.get('grade', '-'))))

                # 班级数（预计算）
                class_count = class_counts.get(exam_id, 0)
                self.exam_table.setItem(row_idx, 3, QTableWidgetItem(str(class_count)))

                # 学生数（预计算）
                student_count = student_counts.get(exam_id, 0)
                self.exam_table.setItem(row_idx, 4, QTableWidgetItem(str(student_count)))

                # 删除按钮（红色）
                delete_btn = QPushButton('删除')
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
                delete_btn.clicked.connect(lambda checked, eid=exam_id, ename=exam.get('name', '未知'): self._delete_exam(eid, ename))
                self.exam_table.setCellWidget(row_idx, 5, delete_btn)

        except Exception as e:
            self.logger.error(f"加载考试数据失败: {type(e).__name__}")
            QMessageBox.critical(self, '错误', f'加载考试数据失败: {str(e)}')

    def _load_class_data(self):
        """加载班级数据"""
        try:
            classes = self.db.get_all_classes(is_developer=False)
            self.class_table.setRowCount(0)

            if not classes:
                return

            for row_idx, cls in enumerate(classes):
                self.class_table.insertRow(row_idx)
                class_id = cls.get('id')

                # 名称
                self.class_table.setItem(row_idx, 0, QTableWidgetItem(str(cls.get('name', '-'))))
                # 年级
                self.class_table.setItem(row_idx, 1, QTableWidgetItem(str(cls.get('grade', '-'))))

                # 学生数
                try:
                    students = self.db.get_students_by_class(class_id)
                    student_count = len(students) if students else 0
                except Exception:
                    student_count = 0
                self.class_table.setItem(row_idx, 2, QTableWidgetItem(str(student_count)))

                # 考试数
                try:
                    exams = self.db.get_exams_by_class(class_id)
                    exam_count = len(exams) if exams else 0
                except Exception:
                    exam_count = 0
                self.class_table.setItem(row_idx, 3, QTableWidgetItem(str(exam_count)))

                # 删除按钮（红色）
                delete_btn = QPushButton('删除')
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
                delete_btn.clicked.connect(lambda checked, cid=class_id, cname=cls.get('name', '未知'): self._delete_class(cid, cname))
                self.class_table.setCellWidget(row_idx, 4, delete_btn)

        except Exception as e:
            self.logger.error(f"加载班级数据失败: {type(e).__name__}")
            QMessageBox.critical(self, '错误', f'加载班级数据失败: {str(e)}')

    def _load_student_data(self):
        """加载学生数据"""
        try:
            students = self.db.get_all_students(is_developer=False)
            self.student_table.setRowCount(0)

            if not students:
                return

            # 获取班级名称映射
            try:
                classes = self.db.get_all_classes(is_developer=False)
                class_map = {c['id']: c['name'] for c in classes}
            except Exception:
                class_map = {}

            for row_idx, student in enumerate(students):
                self.student_table.insertRow(row_idx)
                student_id = student.get('id')

                # 姓名
                self.student_table.setItem(row_idx, 0, QTableWidgetItem(str(student.get('name', '-'))))
                # 班级
                class_name = class_map.get(student.get('class_id'), '-')
                self.student_table.setItem(row_idx, 1, QTableWidgetItem(str(class_name)))

                # 各科成绩
                try:
                    scores = self.db.get_scores_by_student(student_id)
                    if scores:
                        score_parts = []
                        for sc in scores:
                            subj = sc.get('subject_name', '未知')
                            score = sc.get('score', '-')
                            score_parts.append(f"{subj}: {score}")
                        score_text = ', '.join(score_parts)
                    else:
                        score_text = '暂无成绩'
                except Exception:
                    score_text = '暂无成绩'
                score_item = QTableWidgetItem(score_text)
                score_item.setToolTip(score_text)
                self.student_table.setItem(row_idx, 2, score_item)

                # 删除按钮（红色）
                delete_btn = QPushButton('删除')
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
                delete_btn.clicked.connect(lambda checked, sid=student_id, sname=student.get('name', '未知'): self._delete_student(sid, sname))
                self.student_table.setCellWidget(row_idx, 3, delete_btn)

        except Exception as e:
            self.logger.error(f"加载学生数据失败: {type(e).__name__}")
            QMessageBox.critical(self, '错误', f'加载学生数据失败: {str(e)}')

    def _delete_exam(self, exam_id, exam_name):
        """软删除考试"""
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除考试 "{exam_name}" 吗？\n删除后可在数据中心恢复。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete_exam(exam_id, is_developer=False)
                self.logger.info(f"软删除考试: {exam_name}")
                self._load_exam_data()
            except Exception as e:
                QMessageBox.critical(self, '删除失败', str(e))

    def _delete_class(self, class_id, class_name):
        """软删除班级"""
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除班级 "{class_name}" 吗？\n删除后可在数据中心恢复。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete_class(class_id, is_developer=False)
                self.logger.info(f"软删除班级: {class_name}")
                self._load_class_data()
            except Exception as e:
                QMessageBox.critical(self, '删除失败', str(e))

    def _delete_student(self, student_id, student_name):
        """软删除学生"""
        reply = QMessageBox.question(
            self, '确认删除',
            f'确定要删除学生 "{student_name}" 吗？\n删除后可在数据中心恢复。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.db.delete_student(student_id, is_developer=False)
                self.logger.info(f"软删除学生: {student_name}")
                self._load_student_data()
            except Exception as e:
                QMessageBox.critical(self, '删除失败', str(e))
