# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-

"""
WorkflowScreen - Main workflow page.
导入数据 -> 设置信息 -> 设置配置 -> AI模式选择 -> 一键生成 -> 导出
"""

import os
import sys

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QLabel
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from utils.font_helpers import (
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, SUCCESS, WARNING, ERROR, BORDER,
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    create_card, create_section_header,
    create_divider, create_progress_bar,
    SPACING_SM, SPACING_MD, SPACING_LG, SPACING_XL, RADIUS_SM, RADIUS_LG
)
from utils.excel_reader import ExcelReader
from data.database import DatabaseManager
from ai.ai_module import SmartAIModule
from utils.logger import Logger

from ui.workflow.shared import ImportWorker, GenerationWorker, StepIndicator, _OllamaDeployWorker
from ui.workflow.step1_import import Step1Mixin
from ui.workflow.step2_info import Step2Mixin
from ui.workflow.step3_scoreline import Step3Mixin
from ui.workflow.step4_ai_mode import Step4Mixin
from ui.workflow.step5_generate import Step5Mixin
from ui.workflow.step6_export import Step6Mixin


class WorkflowScreen(
    Step1Mixin, Step2Mixin, Step3Mixin, Step4Mixin, Step5Mixin, Step6Mixin,
    QWidget
):
    go_back = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.role_key = 'TEACHER'
        self.db = DatabaseManager()
        self.excel_reader = ExcelReader()
        self.logger = Logger()

        # 数据状态
        self.current_df = None
        self.current_structure = None
        self.current_file_path = None
        self.exam_id = None
        self.class_id = None
        self.subject_ids = {}
        self.generated_charts = []
        self.generated_reports = []
        self.generated_ai_feedbacks = []
        self.worker = None

        # 配置状态
        self.subject_max_scores = {}
        self.abc_lines = config.DEFAULT_ABC_LINES.copy()
        self.use_ollama = getattr(config, 'OLLAMA_ENABLED', True)
        self.selected_ollama_model = config.DEFAULT_AI_MODEL
        self.auto_role = ''  # 自动识别的角色

        # 步骤数据快照，用于步骤间回退/前进时恢复用户输入
        self._step_snapshots = {}

        # AI模块
        self.ai_module = SmartAIModule()

        self._setup_ui()
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
            QTableWidget {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                gridline-color: {BORDER};
            }}
            QTableWidget::item {{
                padding: 4px;
            }}
            QHeaderView::section {{
                background-color: {BG_CARD};
                color: {TEXT_PRIMARY};
                padding: 6px;
                border: 1px solid {BORDER};
            }}
            QLineEdit {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 8px 12px;
            }}
            QLineEdit:focus {{
                border: 1px solid {ACCENT};
            }}
            QDateEdit {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 6px 10px;
            }}
            QDateEdit::drop-down {{
                border: none;
            }}
            QTextBrowser {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 8px;
            }}
            QListWidget {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: 8px;
            }}
            QListWidget::item {{
                padding: 6px;
            }}
            QComboBox {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 6px 10px;
            }}
            QComboBox::drop-down {{
                border: none;
            }}
            QComboBox QAbstractItemView {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                selection-background-color: {ACCENT};
            }}
            QCheckBox {{
                color: {TEXT_PRIMARY};
            }}
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 1px solid {BORDER};
                background-color: {BG_CARD};
            }}
            QCheckBox::indicator:checked {{
                background-color: {ACCENT};
                border: 2px solid {ACCENT};
            }}
            QCheckBox::indicator:unchecked:hover {{
                border: 2px solid {ACCENT_LIGHT};
            }}
        """)

    def set_role(self, role_key):
        """设置当前角色（为空时使用自动识别结果或默认'教师'）"""
        if role_key:
            self.role_key = role_key
        elif self.auto_role:
            self.role_key = self.auto_role
        else:
            self.role_key = '教师'
        self.logger.info(f"WorkflowScreen 角色设置为: {self.role_key}")

    def _setup_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        main_layout.setSpacing(SPACING_LG)

        # 标题栏
        header_layout = QHBoxLayout()
        title = create_section_header('工作流')
        header_layout.addWidget(title)
        header_layout.addStretch()

        back_btn = create_button('返回主界面', bg_color=BG_CARD, font_size=13, height=36)
        back_btn.clicked.connect(self.go_back.emit)
        header_layout.addWidget(back_btn)
        main_layout.addLayout(header_layout)

        # 步骤指示器
        self.step_indicator = StepIndicator()
        main_layout.addWidget(self.step_indicator)

        main_layout.addWidget(create_divider())

        # 堆叠页面
        self.stack = QStackedWidget()
        self._setup_step1()
        self._setup_step2()
        self._setup_step3()
        self._setup_step4()
        self._setup_step5()
        self._setup_step6()
        main_layout.addWidget(self.stack)

    # =====================================================================
    # 步骤1 - 导入数据
    # =====================================================================

    def _goto_step(self, step_index):
        # 保存当前步骤的用户输入快照
        current_step = self.stack.currentIndex()
        if current_step == 1:
            self._save_step2_snapshot()
        elif current_step == 2:
            self._save_step3_snapshot()
        elif current_step == 3:
            self._save_step4_snapshot()
        elif current_step == 4:
            self._save_step5_snapshot()
        elif current_step == 5:
            self._save_step6_snapshot()

        self.step_indicator.set_current_step(step_index)
        self.stack.setCurrentIndex(step_index)

        if step_index == 1:
            self._prepare_step2()
        elif step_index == 2:
            self._prepare_step3()
        elif step_index == 3:
            self._prepare_step4()

        # 恢复目标步骤的用户输入快照
        if step_index == 1:
            self._restore_step2_snapshot()
        elif step_index == 2:
            self._restore_step3_snapshot()
        elif step_index == 3:
            self._restore_step4_snapshot()
        elif step_index == 4:
            self._restore_step5_snapshot()
        elif step_index == 5:
            self._restore_step6_snapshot()

    def closeEvent(self, event):
        """关闭时停止工作线程和Ollama进程"""
        if self.worker and self.worker.isRunning():
            self.worker.stop()
        # 停止Ollama后台进程（仅当由本程序启动时）
        try:
            from ai.ollama_manager import ollama_manager
            if hasattr(ollama_manager, '_self_started') and ollama_manager._self_started:
                if ollama_manager.is_running():
                    ollama_manager.stop_ollama()
        except Exception:
            pass
        event.accept()


# =============================================================================
# Ollama部署后台线程辅助类
# =============================================================================
