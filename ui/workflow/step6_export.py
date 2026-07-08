# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-

"""
Step 6: Export - package and compress generated content.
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

import shutil
from datetime import datetime
import zipfile


class Step6Mixin:
    """Step 6: Export generated content."""

    def _setup_step6(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_LG)

        export_card = create_card()
        export_layout = QVBoxLayout()
        export_layout.setSpacing(SPACING_MD)

        title = create_label('导出内容', size=18, bold=True)
        export_layout.addWidget(title)

        desc = create_label('选择要导出的内容和格式', color=TEXT_SECONDARY)
        export_layout.addWidget(desc)
        export_layout.addWidget(create_divider())

        # 导出格式选择
        format_layout = QVBoxLayout()
        format_layout.setSpacing(SPACING_MD)

        self.export_html_checkbox = QCheckBox('HTML图表包（所有生成的图表）')
        self.export_html_checkbox.setChecked(True)
        format_layout.addWidget(self.export_html_checkbox)

        self.export_txt_checkbox = QCheckBox('文字报告（TXT格式）')
        self.export_txt_checkbox.setChecked(True)
        format_layout.addWidget(self.export_txt_checkbox)

        self.export_full_checkbox = QCheckBox('完整报告包（图表 + 报告 + AI评价）')
        self.export_full_checkbox.setChecked(True)
        format_layout.addWidget(self.export_full_checkbox)

        export_layout.addLayout(format_layout)
        export_layout.addWidget(create_divider())

        # 压缩输出和密码保护
        compress_layout = QVBoxLayout()
        compress_layout.setSpacing(SPACING_MD)

        self.export_compress_checkbox = QCheckBox('压缩输出')
        self.export_compress_checkbox.setChecked(config.EXPORT_COMPRESS)
        compress_layout.addWidget(self.export_compress_checkbox)

        export_layout.addLayout(compress_layout)
        export_layout.addWidget(create_divider())

        # 导出按钮
        self.export_btn = create_button('选择导出目录并导出', bg_color=ACCENT, font_size=16, height=48)
        self.export_btn.clicked.connect(self._export_files)
        export_layout.addWidget(self.export_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        # 导出进度
        self.export_progress = create_progress_bar(100)
        self.export_progress.setValue(0)
        export_layout.addWidget(self.export_progress)

        self.export_status_label = create_label('', color=TEXT_SECONDARY, halign='center')
        export_layout.addWidget(self.export_status_label)

        export_card.layout().addLayout(export_layout)
        layout.addWidget(export_card)

        # 导出结果
        result_card = create_card()
        result_layout = QVBoxLayout()
        result_layout.setSpacing(SPACING_MD)

        result_title = create_label('导出结果', size=16, bold=True)
        result_layout.addWidget(result_title)

        self.export_result_label = create_label('尚未导出', color=TEXT_MUTED)
        self.export_result_label.setWordWrap(True)
        result_layout.addWidget(self.export_result_label)

        result_card.layout().addLayout(result_layout)
        layout.addWidget(result_card)

        # 底部按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        back_btn = create_button('上一步', bg_color=BG_CARD, font_size=14, height=40)
        back_btn.clicked.connect(lambda: self._goto_step(3))
        btn_layout.addWidget(back_btn)

        finish_btn = create_button('返回主界面', bg_color=ACCENT, font_size=16, height=48)
        finish_btn.clicked.connect(self.go_back.emit)
        btn_layout.addWidget(finish_btn)

        layout.addLayout(btn_layout)
        layout.addStretch()
        self.stack.addWidget(page)

    def _save_step6_snapshot(self):
        """保存步骤6的用户选择快照"""
        self._step_snapshots['step6'] = {
            'export_html': self.export_html_checkbox.isChecked(),
            'export_txt': self.export_txt_checkbox.isChecked(),
            'export_full': self.export_full_checkbox.isChecked(),
            'compress': self.export_compress_checkbox.isChecked(),
        }

    def _restore_step6_snapshot(self):
        """恢复步骤6的用户选择快照"""
        snap = self._step_snapshots.get('step6')
        if not snap:
            return
        self.export_html_checkbox.setChecked(snap.get('export_html', True))
        self.export_txt_checkbox.setChecked(snap.get('export_txt', True))
        self.export_full_checkbox.setChecked(snap.get('export_full', True))
        self.export_compress_checkbox.setChecked(snap.get('compress', config.EXPORT_COMPRESS))

    def _export_files(self):
        if not self.generated_charts and not self.generated_reports:
            QMessageBox.warning(self, '无内容', '没有可导出的内容，请先生成')
            return

        # 默认导出目录改为项目根目录下的"输出"文件夹
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        default_output_dir = os.path.join(base_dir, '输出')
        os.makedirs(default_output_dir, exist_ok=True)

        export_dir = QFileDialog.getExistingDirectory(self, '选择导出目录', default_output_dir)
        if not export_dir:
            return

        try:
            self.export_progress.setValue(0)
            self.export_status_label.setText('正在导出...')

            timestamp = datetime.now().strftime('%Y年%m月%d日_%H%M%S')
            export_folder = os.path.join(export_dir, f'了然导出_{timestamp}')
            os.makedirs(export_folder, exist_ok=True)

            self.export_progress.setValue(10)
            self.export_status_label.setText('正在读取数据...')

            all_files = []

            # 分离学生级和班级级文件
            student_charts = {}   # {student_name: [filepath, ...]}
            class_charts = []     # [filepath, ...]
            student_reports = {}  # {student_name: [filepath, ...]}
            class_reports = []    # [filepath, ...]
            student_ai = {}       # {student_name: feedback_str}
            class_ai = ''         # class feedback string

            # 分类图表
            for name, filepath in self.generated_charts:
                if not os.path.exists(filepath):
                    continue
                if name == '__class__':
                    class_charts.append(filepath)
                else:
                    if name not in student_charts:
                        student_charts[name] = []
                    student_charts[name].append(filepath)

            # 分类报告
            for name, filepath in self.generated_reports:
                if not os.path.exists(filepath):
                    continue
                if name == '__class__':
                    class_reports.append(filepath)
                else:
                    if name not in student_reports:
                        student_reports[name] = []
                    student_reports[name].append(filepath)

            # 分类AI评价
            for name, feedback in self.generated_ai_feedbacks:
                if name == '__class__':
                    class_ai = feedback
                else:
                    student_ai[name] = feedback

            # === 创建目录结构 ===
            # 导出报告/
            #   ├── 班级报告/          (班级图表 + 班级文字报告 + 班级AI分析)
            #   └── 学生报告/
            #       ├── 张三/
            #       │   ├── (图表HTML)
            #       │   ├── (文字报告)
            #       │   └── AI评价.txt
            #       └── 李四/
            #           └── ...

            # 班级报告文件夹
            self.export_progress.setValue(40)
            self.export_status_label.setText('正在生成班级报告...')
            class_report_dir = os.path.join(export_folder, '班级报告')
            os.makedirs(class_report_dir, exist_ok=True)
            for filepath in class_charts:
                shutil.copy2(filepath, class_report_dir)
                all_files.append(os.path.join('班级报告', os.path.basename(filepath)))
            for filepath in class_reports:
                shutil.copy2(filepath, class_report_dir)
                all_files.append(os.path.join('班级报告', os.path.basename(filepath)))
            if class_ai:
                class_ai_file = os.path.join(class_report_dir, '班级AI分析.txt')
                with open(class_ai_file, 'w', encoding='utf-8') as f:
                    f.write("【班级AI分析】\n")
                    f.write("=" * 50 + "\n\n")
                    f.write(class_ai)
                all_files.append(os.path.join('班级报告', '班级AI分析.txt'))

            # 学生报告文件夹
            self.export_progress.setValue(60)
            self.export_status_label.setText('正在生成学生报告...')
            student_report_dir = os.path.join(export_folder, '学生报告')
            os.makedirs(student_report_dir, exist_ok=True)
            all_student_names = set(list(student_charts.keys()) + list(student_reports.keys()) + list(student_ai.keys()))
            for sname in all_student_names:
                safe_name = "".join(c for c in sname if c.isalnum() or c in '_- \u4e00-\u9fff')
                if not safe_name.strip():
                    safe_name = sname
                student_dir = os.path.join(student_report_dir, safe_name)
                os.makedirs(student_dir, exist_ok=True)

                # 复制该学生的图表
                for filepath in student_charts.get(sname, []):
                    shutil.copy2(filepath, student_dir)
                    all_files.append(os.path.join('学生报告', safe_name, os.path.basename(filepath)))

                # 复制该学生的报告
                for filepath in student_reports.get(sname, []):
                    shutil.copy2(filepath, student_dir)
                    all_files.append(os.path.join('学生报告', safe_name, os.path.basename(filepath)))

                # 写入AI评价
                if sname in student_ai:
                    ai_file = os.path.join(student_dir, 'AI评价.txt')
                    with open(ai_file, 'w', encoding='utf-8') as f:
                        f.write(f"【{sname}的AI评价】\n")
                        f.write("=" * 50 + "\n\n")
                        f.write(student_ai[sname])
                    all_files.append(os.path.join('学生报告', safe_name, 'AI评价.txt'))

            self.export_progress.setValue(80)

            # 压缩输出
            if self.export_compress_checkbox.isChecked():
                import zipfile
                zip_password = None

                zip_filename = f"了然导出_{timestamp}.zip"
                zip_path = os.path.join(export_dir, zip_filename)

                with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    for root, dirs, files in os.walk(export_folder):
                        for file in files:
                            file_path = os.path.join(root, file)
                            arcname = os.path.relpath(file_path, export_dir)
                            zipf.write(file_path, arcname)

                # 删除原文件夹，只保留zip
                shutil.rmtree(export_folder)
                export_folder = zip_path
                all_files = [zip_filename]
                self.export_progress.setValue(100)
                self.export_status_label.setText('导出并压缩完成！')
            else:
                self.export_progress.setValue(100)
                self.export_status_label.setText('导出完成！')

            result_text = f"导出目录: {export_folder}\n\n共导出 {len(all_files)} 个文件:"
            for f in all_files[:10]:
                result_text += f"\n  - {f}"
            if len(all_files) > 10:
                result_text += f"\n  ... 等共 {len(all_files)} 个文件"

            self.export_result_label.setText(result_text)
            self.export_result_label.setStyleSheet(f"color: {SUCCESS};")

            QMessageBox.information(self, '导出成功',
                                    f'文件已导出到:\n{export_folder}\n\n共 {len(all_files)} 个文件')

            self.logger.info(f"导出完成: {export_folder}, {len(all_files)} 个文件")

        except Exception as e:
            self.export_progress.setValue(0)
            self.export_status_label.setText('导出失败')
            self.logger.error(f"导出失败: {type(e).__name__}")
            QMessageBox.critical(self, '导出失败', f'导出过程中出错:\n{str(e)}')
