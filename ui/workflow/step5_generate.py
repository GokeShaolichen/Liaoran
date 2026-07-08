# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-

"""
Step 5: One-click Generation - charts, reports, and AI feedback.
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

from ui.workflow.shared import GenerationWorker


class Step5Mixin:
    """Step 5: Generate charts, reports, and AI feedback."""

    def _setup_step5(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_MD)

        # 配置区域（紧凑单行）
        config_card = create_card()
        config_layout = QHBoxLayout()
        config_layout.setSpacing(SPACING_SM)

        grade_layout = QVBoxLayout()
        grade_layout.addWidget(create_label('年级', size=11))
        self.grade_combo = QComboBox()
        self.grade_combo.setMinimumHeight(28)
        self.grade_combo.setStyleSheet(f"""
            QComboBox {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_SM}px; padding: 2px 6px; font-size: 11px; }}
            QComboBox::drop-down {{ border: none; }}
            QComboBox QAbstractItemView {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; selection-background-color: {ACCENT}; }}
        """)
        grade_layout.addWidget(self.grade_combo)
        config_layout.addLayout(grade_layout)

        class_layout = QVBoxLayout()
        class_layout.addWidget(create_label('班级', size=11))
        self.class_combo = QComboBox()
        self.class_combo.setMinimumHeight(28)
        self.class_combo.setStyleSheet(f"""
            QComboBox {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_SM}px; padding: 2px 6px; font-size: 11px; }}
            QComboBox::drop-down {{ border: none; }}
            QComboBox QAbstractItemView {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; selection-background-color: {ACCENT}; }}
        """)
        class_layout.addWidget(self.class_combo)
        config_layout.addLayout(class_layout)

        history_layout = QHBoxLayout()
        history_layout.addWidget(create_label('对比考试', size=11))
        self.history_combos = []
        for i in range(5):
            history_layout.addWidget(create_label(f'{i+1}:', size=11))
            combo = QComboBox()
            combo.setMinimumHeight(28)
            combo.setMinimumWidth(120)
            combo.addItem('无')
            combo.setStyleSheet(f"""
                QComboBox {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_SM}px; padding: 4px 8px; font-size: 12px; }}
                QComboBox::drop-down {{ border: none; }}
                QComboBox QAbstractItemView {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; selection-background-color: {ACCENT}; border: 1px solid {BORDER}; }}
            """)
            history_layout.addWidget(combo)
            self.history_combos.append(combo)
        history_layout.addStretch()
        config_layout.addLayout(history_layout)

        refresh_btn = create_button('刷新', bg_color=BG_CARD, font_size=10, height=26)
        refresh_btn.clicked.connect(self._refresh_class_list)
        config_layout.addWidget(refresh_btn, alignment=Qt.AlignmentFlag.AlignBottom)
        config_layout.addStretch()

        config_card.layout().addLayout(config_layout)
        layout.addWidget(config_card)

        # 生成区域
        generate_card = create_card()
        gen_layout = QVBoxLayout()
        gen_layout.setSpacing(SPACING_SM)

        self.start_generate_btn = create_button(
            '开始生成', bg_color=ACCENT, font_size=14, height=40
        )
        self.start_generate_btn.clicked.connect(self._start_generation)
        gen_layout.addWidget(self.start_generate_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.generate_progress = create_progress_bar(100)
        self.generate_progress.setValue(0)
        self.generate_progress.setVisible(False)
        gen_layout.addWidget(self.generate_progress)

        self.progress_status_label = create_label('', color=TEXT_SECONDARY, size=10, halign='center')
        gen_layout.addWidget(self.progress_status_label)

        generate_card.layout().addLayout(gen_layout)
        layout.addWidget(generate_card)

        # 日志+结果（合并为一个紧凑区域）
        results_card = create_card()
        results_card.setMaximumHeight(400)
        results_layout = QVBoxLayout()
        results_layout.setSpacing(SPACING_SM)

        self.log_browser = QTextBrowser()
        self.log_browser.setMinimumHeight(80)
        self.log_browser.setMaximumHeight(150)
        results_layout.addWidget(self.log_browser)

        res_row = QHBoxLayout()
        self.charts_list = QListWidget()
        self.charts_list.setMinimumHeight(60)
        self.charts_list.setMaximumHeight(120)
        res_row.addWidget(self.charts_list)

        self.reports_list = QListWidget()
        self.reports_list.setMinimumHeight(60)
        self.reports_list.setMaximumHeight(120)
        res_row.addWidget(self.reports_list)

        self.ai_list = QListWidget()
        self.ai_list.setMinimumHeight(60)
        self.ai_list.setMaximumHeight(120)
        res_row.addWidget(self.ai_list)
        results_layout.addLayout(res_row)

        self.completion_label = create_label('', size=12, bold=True, color=SUCCESS, halign='center')
        results_layout.addWidget(self.completion_label)

        results_card.layout().addLayout(results_layout)
        layout.addWidget(results_card)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.step5_next_btn = create_button('下一步：导出', bg_color=ACCENT, font_size=12, height=36)
        self.step5_next_btn.setEnabled(False)
        self.step5_next_btn.clicked.connect(lambda: self._goto_step(5))
        btn_layout.addWidget(self.step5_next_btn)
        layout.addLayout(btn_layout)

        layout.addStretch()
        self.stack.addWidget(page)

    def _refresh_class_list(self):
        """从数据库刷新年级班级列表"""
        try:
            self.grade_combo.clear()
            self.class_combo.clear()
            for combo in self.history_combos:
                combo.clear()
                combo.addItem('无')

            # 获取所有年级（去重）
            classes = self.db.get_all_classes()
            grades = sorted(set([c.get('grade', '') for c in classes if c.get('grade')]))
            for grade in grades:
                self.grade_combo.addItem(grade, grade)

            # 获取所有班级
            for c in classes:
                display = f"{c.get('grade', '')} - {c.get('name', '')}"
                self.class_combo.addItem(display, c.get('id'))

            # 获取所有考试（作为历史对比选项）
            exams = self.db.get_all_exams()
            for combo in self.history_combos:
                for e in exams:
                    display = f"{e.get('name', '')} ({e.get('date', '')})"
                    combo.addItem(display, e.get('id'))

            # 如果有当前导入的数据，默认选中
            if self.class_id:
                for i in range(self.class_combo.count()):
                    if self.class_combo.itemData(i) == self.class_id:
                        self.class_combo.setCurrentIndex(i)
                        break

        except Exception as e:
            self.logger.error(f"刷新班级列表失败: {type(e).__name__}")

    def _start_generation(self):
        # 最终确认use_ollama状态（直接从checkbox读取，避免任何中间状态覆盖）
        checkbox_checked = self.use_ollama_checkbox.isChecked()
        self.use_ollama = checkbox_checked
        
        # 弹窗确认AI模式选择（仅当用户勾选了Ollama时才询问）
        if self.use_ollama:
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle('确认AI模式')
            msg_box.setText('您选择了使用 Ollama 驱动AI评价')
            msg_box.setInformativeText(
                '这将启动本地大语言模型来生成学生评价，可能需要较长时间下载模型。\n'
                '如果不需要AI评价，请点击"否"。\n\n'
                '是否继续使用Ollama模式生成？'
            )
            msg_box.setIcon(QMessageBox.Icon.Question)
            msg_box.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            msg_box.setDefaultButton(QMessageBox.StandardButton.No)
            msg_box.setWindowModality(Qt.WindowModality.ApplicationModal)
            reply = msg_box.exec()
            if reply == QMessageBox.StandardButton.No:
                self.use_ollama = False
                self.use_ollama_checkbox.setChecked(False)
                self._on_ollama_checkbox_changed(0)
                self._on_generation_log('[配置] 用户取消Ollama，切换到离线模式')
            else:
                self._on_generation_log('[配置] 用户确认使用Ollama')
        else:
            self._on_generation_log('[配置] 用户未选择Ollama，使用离线模式')
        
        # 获取用户选择的班级
        selected_class_id = self.class_combo.currentData()
        if selected_class_id:
            self.class_id = selected_class_id

        # 自动识别用户身份
        self.auto_role = self._auto_detect_role()
        self._on_generation_log(f'[身份] 自动识别角色: {self.auto_role}')

        if not self.exam_id or not self.class_id:
            QMessageBox.warning(self, '错误', '请先完成数据导入或选择班级')
            return

        subjects = list(self.subject_ids.keys())
        if not subjects:
            QMessageBox.warning(self, '错误', '没有检测到科目数据')
            return

        # 获取历史对比考试ID
        history_exam_id = None
        self.history_exam_ids = []
        for combo in self.history_combos:
            if combo.currentIndex() > 0:
                eid = combo.currentData()
                if eid and eid not in self.history_exam_ids:
                    self.history_exam_ids.append(eid)
        # 向后兼容：第一个作为 history_exam_id
        if self.history_exam_ids:
            history_exam_id = self.history_exam_ids[0]

        # 确保配置已收集
        self._collect_step3_config()

        # 禁用按钮
        self.start_generate_btn.setEnabled(False)
        self.start_generate_btn.setText('生成中...')

        # 显示进度条
        self.generate_progress.setVisible(True)
        self.generate_progress.setValue(0)

        # 清空列表
        self.charts_list.clear()
        self.reports_list.clear()
        self.ai_list.clear()
        self.generated_charts.clear()   # now stores (name, filepath) tuples
        self.generated_reports.clear()  # now stores (name, filepath) tuples
        self.generated_ai_feedbacks.clear()
        self.log_browser.clear()
        self.completion_label.setText('')

        # 停止并清理旧工作线程
        if hasattr(self, 'worker') and self.worker and self.worker.isRunning():
            self.worker.stop()
            self.worker.wait(3000)
            try:
                self.worker.progress.disconnect(self._on_generation_progress)
                self.worker.log_message.disconnect(self._on_generation_log)
                self.worker.chart_generated.disconnect(self._on_chart_generated)
                self.worker.report_generated.disconnect(self._on_report_generated)
                self.worker.ai_feedback_generated.disconnect(self._on_ai_feedback_generated)
                self.worker.finished_generation.disconnect(self._on_generation_finished)
            except Exception:
                pass
            self.worker.deleteLater()

        # 创建并启动工作线程
        self.worker = GenerationWorker(
            self.role_key, self.exam_id, self.class_id, subjects, self.db,
            abc_lines=self.abc_lines,
            subject_max_scores=self.subject_max_scores,
            use_ollama=self.use_ollama,
            ollama_model=self.selected_ollama_model,
            history_exam_id=history_exam_id,
            history_exam_ids=self.history_exam_ids,
            auto_role=self.auto_role,
            parent=self
        )
        self.worker.progress.connect(self._on_generation_progress)
        self.worker.log_message.connect(self._on_generation_log)
        self.worker.chart_generated.connect(self._on_chart_generated)
        self.worker.report_generated.connect(self._on_report_generated)
        self.worker.ai_feedback_generated.connect(self._on_ai_feedback_generated)
        self.worker.finished_generation.connect(self._on_generation_finished)
        self.worker.start()

    def _on_generation_progress(self, progress, message):
        self.generate_progress.setValue(progress)
        self.progress_status_label.setText(message)

    def _on_generation_log(self, message):
        self.log_browser.append(message)
        # 自动滚动到底部
        scrollbar = self.log_browser.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _on_chart_generated(self, name, filepath):
        self.generated_charts.append((name, filepath))  # (student_name_or '__class__', filepath)
        item = QListWidgetItem(f"  {name}")
        item.setForeground(Qt.GlobalColor.green)
        self.charts_list.addItem(item)

    def _on_report_generated(self, name, filepath):
        self.generated_reports.append((name, filepath))  # (student_name_or '__class__', filepath)
        item = QListWidgetItem(f"  {name}: {os.path.basename(filepath)}")
        item.setForeground(Qt.GlobalColor.cyan)
        self.reports_list.addItem(item)

    def _on_ai_feedback_generated(self, student_name, feedback):
        self.generated_ai_feedbacks.append((student_name, feedback))
        item = QListWidgetItem(f"  {student_name}")
        item.setForeground(Qt.GlobalColor.yellow)
        self.ai_list.addItem(item)

    def _on_generation_finished(self, success, message):
        self.start_generate_btn.setEnabled(True)
        self.start_generate_btn.setText('开始生成所有内容')

        if success:
            self.completion_label.setText(f'生成完成！{message}')
            self.step5_next_btn.setEnabled(True)
            QMessageBox.information(self, '生成完成', message)
        else:
            self.completion_label.setText(f'生成失败: {message}')
            self.completion_label.setStyleSheet(f"color: {ERROR};")
            QMessageBox.critical(self, '生成失败', message)

        # 生成完成后关闭Ollama进程（如果由本程序启动）
        self._stop_ollama_if_needed()

        self.worker = None

    def _stop_ollama_if_needed(self):
        """如果Ollama由本程序启动，关闭它"""
        try:
            from ai.ollama_manager import ollama_manager
            if hasattr(ollama_manager, '_self_started') and ollama_manager._self_started:
                if ollama_manager.is_running():
                    ollama_manager.stop_ollama()
                    self._on_generation_log('[系统] 生成完成，已关闭Ollama进程')
        except Exception:
            pass

    def _save_step5_snapshot(self):
        """保存步骤5的用户选择快照（使用 itemData 保证刷新后仍可恢复）"""
        self._step_snapshots['step5'] = {
            'grade_data': self.grade_combo.currentData(),
            'class_data': self.class_combo.currentData(),
            'history_data': [c.currentData() for c in self.history_combos],
        }

    def _restore_step5_snapshot(self):
        """恢复步骤5的用户选择快照"""
        snap = self._step_snapshots.get('step5')
        if not snap:
            return
        # 恢复年级
        grade_data = snap.get('grade_data')
        if grade_data is not None:
            for i in range(self.grade_combo.count()):
                if self.grade_combo.itemData(i) == grade_data:
                    self.grade_combo.setCurrentIndex(i)
                    break
        # 恢复班级
        class_data = snap.get('class_data')
        if class_data is not None:
            for i in range(self.class_combo.count()):
                if self.class_combo.itemData(i) == class_data:
                    self.class_combo.setCurrentIndex(i)
                    break
        # 恢复历史对比
        history_data = snap.get('history_data', [])
        for idx, combo in enumerate(self.history_combos):
            data = history_data[idx] if idx < len(history_data) else None
            if data is not None:
                for i in range(combo.count()):
                    if combo.itemData(i) == data:
                        combo.setCurrentIndex(i)
                        break

    def _auto_detect_role(self):
        """根据导入数据自动识别用户身份
        规则一：科目数量 -> 单科=任课老师/备课组长；多科=班主任/学生/家长/年级主任
        规则二：学生数量 -> 单学生=学生/家长；多学生=教师角色
        规则三：班级/学校数量 -> 无班级或单班=班主任/任课教师；多班单校=年级组/备课组长；多校=多层
        """
        if not self.exam_id:
            return '教师'

        try:
            # 获取科目数量
            subjects = list(self.subject_ids.keys())
            n_subjects = len(subjects)

            # 获取学生数量
            students = []
            if self.class_id:
                students = self.db.get_students_by_class(self.class_id)
            n_students = len(students) if students else 0

            # 获取班级数量
            classes = self.db.get_all_classes()
            n_classes = len(classes) if classes else 0

            # 获取学校数量（通过班级名前缀推断）
            schools = set()
            if classes:
                for cls in classes:
                    name = cls.get('name', '')
                    # 尝试提取学校名（格式如"XX中学-高三(1)班"）
                    parts = name.split('-')
                    if len(parts) > 1:
                        schools.add(parts[0])
            n_schools = len(schools) if schools else 1

            # 规则二：学生数量判断
            if n_students == 1:
                return '学生/家长'
            elif n_students == 0:
                return '教师'

            # 规则一：科目数量判断
            if n_subjects == 1:
                return '任课教师'
            else:
                # 规则三：班级/学校数量判断
                if n_classes <= 1:
                    return '班主任'
                elif n_schools == 1:
                    return '年级组长'
                else:
                    return '年级主任'

        except Exception as e:
            self.logger.error(f"自动识别角色失败: {type(e).__name__}")
            return '教师'

    # =====================================================================
    # 步骤6 - 导出
    # =====================================================================
