# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-

"""
Step 4: AI Mode Selection - Ollama configuration.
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

from PyQt6.QtCore import QThread
from ai.ai_module import SmartAIModule
from ai.ollama_manager import ollama_manager
from ui.workflow.shared import _OllamaDeployWorker


class Step4Mixin:
    """Step 4: AI mode selection and Ollama deployment."""

    def _setup_step4(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_LG)

        # 标题
        title_card = create_card()
        title_layout = QVBoxLayout()
        title = create_label('AI 智能评价配置', size=18, bold=True)
        title_layout.addWidget(title)
        desc = create_label(
            '选择AI评价生成方式。使用Ollama可获得更智能的评价，不勾选则使用内置规则引擎。',
            color=TEXT_SECONDARY
        )
        desc.setWordWrap(True)
        title_layout.addWidget(desc)
        title_card.layout().addLayout(title_layout)
        layout.addWidget(title_card)

        # AI免责声明
        disclaimer_card = create_card()
        disclaimer_layout = QVBoxLayout()
        disclaimer_title = create_label('⚠️ 免责声明', size=14, bold=True, color=WARNING)
        disclaimer_layout.addWidget(disclaimer_title)
        disclaimer_text = create_label(
            '本软件使用的AI大模型由第三方（如阿里、Google等）训练并提供。'
            'AI生成的评价内容仅供参考，其准确性、客观性由模型训练方负责，与本软件开发者无关。'
            '若AI生成内容存在偏差或不当之处，请向相应模型厂家反馈。',
            size=12, color=TEXT_SECONDARY
        )
        disclaimer_text.setWordWrap(True)
        disclaimer_layout.addWidget(disclaimer_text)
        disclaimer_card.layout().addLayout(disclaimer_layout)
        layout.addWidget(disclaimer_card)

        # AI模式选择
        mode_card = create_card()
        mode_layout = QVBoxLayout()
        mode_layout.setSpacing(SPACING_MD)

        self.use_ollama_checkbox = QCheckBox('使用 Ollama 驱动AI评价')
        # 默认关闭 AI 模式：AI 评价依赖本地 Ollama 服务，
        # 避免首次打开工作流时因未安装/未启动 Ollama 而产生报错或等待。
        self.use_ollama_checkbox.setChecked(False)
        self.use_ollama_checkbox.stateChanged.connect(self._on_ollama_checkbox_changed)
        mode_layout.addWidget(self.use_ollama_checkbox)

        # Ollama配置区域
        self.ollama_config_widget = QWidget()
        ollama_layout = QVBoxLayout(self.ollama_config_widget)
        ollama_layout.setContentsMargins(0, 0, 0, 0)
        ollama_layout.setSpacing(SPACING_MD)

        # 状态显示
        self.ollama_status_label = create_label('正在检测Ollama状态...', color=TEXT_MUTED)
        ollama_layout.addWidget(self.ollama_status_label)

        # 模型选择
        model_layout = QHBoxLayout()
        model_layout.addWidget(create_label('选择模型:', size=14))
        self.model_combo = QComboBox()
        # 从 config.AVAILABLE_AI_MODELS 动态填充（过滤已禁用的）
        for m in config.AVAILABLE_AI_MODELS:
            if not config.is_model_disabled(m['id']):
                self.model_combo.addItem(
                    f"[{m['tier']}] {m['name']} ({m['size']}) - {m['desc']}", m['id']
                )
        # 默认选中推荐模型
        recommended = config.recommend_ai_model()
        for i in range(self.model_combo.count()):
            if self.model_combo.itemData(i) == recommended:
                self.model_combo.setCurrentIndex(i)
                break
        model_layout.addWidget(self.model_combo)
        model_layout.addStretch()
        ollama_layout.addLayout(model_layout)

        # 系统内存及推荐提示
        try:
            import psutil
            ram_gb = psutil.virtual_memory().total / (1024**3)
            ram_info = f"您的系统内存: {ram_gb:.1f}GB，推荐: "
            recommended_model = next((m for m in config.AVAILABLE_AI_MODELS if m['id'] == recommended), None)
            if recommended_model:
                ram_info += recommended_model['name']
            self.ram_hint_label = create_label(ram_info, color=TEXT_MUTED, size=12)
        except Exception:
            self.ram_hint_label = create_label(f'推荐模型: {recommended}', color=TEXT_MUTED, size=12)
        self.ram_hint_label.setWordWrap(True)
        ollama_layout.addWidget(self.ram_hint_label)

        mode_layout.addWidget(self.ollama_config_widget)

        # 离线模式提示
        self.offline_hint_label = create_label(
            '将使用内置规则引擎生成评价（无需联网）',
            color=SUCCESS
        )
        self.offline_hint_label.setVisible(False)
        mode_layout.addWidget(self.offline_hint_label)

        # 部署Ollama按钮
        deploy_btn_layout = QHBoxLayout()
        self.deploy_ollama_btn = create_button('自动部署 Ollama', bg_color=ACCENT_LIGHT, font_size=13, height=36)
        self.deploy_ollama_btn.clicked.connect(self._deploy_ollama)
        deploy_btn_layout.addWidget(self.deploy_ollama_btn)

        self.ai_cancel_btn = create_button('不使用 Ollama', bg_color=ERROR, font_size=12, height=32)
        self.ai_cancel_btn.clicked.connect(self._on_cancel_ollama)
        deploy_btn_layout.addWidget(self.ai_cancel_btn)

        deploy_btn_layout.addStretch()
        mode_layout.addLayout(deploy_btn_layout)

        # 部署进度条（初始隐藏）
        self.deploy_progress_bar = create_progress_bar(100)
        self.deploy_progress_bar.setValue(0)
        self.deploy_progress_bar.setVisible(False)
        mode_layout.addWidget(self.deploy_progress_bar)

        # 部署进度文字
        self.deploy_progress_label = create_label('', color=TEXT_MUTED, size=11)
        self.deploy_progress_label.setWordWrap(True)
        mode_layout.addWidget(self.deploy_progress_label)

        # 试用版禁用 Ollama
        try:
            from utils import activation
            if activation.is_trial_active():
                self.use_ollama_checkbox.setChecked(False)
                self.use_ollama_checkbox.setVisible(False)
                self.ollama_config_widget.setVisible(False)
                self.offline_hint_label.setVisible(True)
                self.deploy_ollama_btn.setVisible(False)
                self.ai_cancel_btn.setVisible(False)
                self.deploy_progress_bar.setVisible(False)
                self.deploy_progress_label.setVisible(False)
                trial_hint = create_label(
                    '试用版暂不支持 Ollama AI 引擎，将使用内置规则引擎生成评价',
                    color=ACCENT, size=11
                )
                trial_hint.setWordWrap(True)
                mode_layout.addWidget(trial_hint)
                self.use_ollama = False
        except Exception:
            pass

        mode_card.layout().addLayout(mode_layout)
        layout.addWidget(mode_card)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        back_btn = create_button('上一步', bg_color=BG_CARD, font_size=14, height=40)
        back_btn.clicked.connect(lambda: self._goto_step(2))
        btn_layout.addWidget(back_btn)

        self.step4_next_btn = create_button('下一步', bg_color=ACCENT, font_size=16, height=48)
        self.step4_next_btn.clicked.connect(self._goto_step4_next)
        btn_layout.addWidget(self.step4_next_btn)

        layout.addLayout(btn_layout)
        layout.addStretch()
        self.stack.addWidget(page)

    def _prepare_step4(self):
        """准备步骤4：检测Ollama状态"""
        try:
            from utils import activation
            if activation.is_trial_active():
                return  # 试用版跳过 Ollama 检测
        except Exception:
            pass
        self._check_ollama_status()

    def _check_ollama_status(self):
        """检查Ollama运行状态"""
        try:
            is_running = ollama_manager.is_running()
            if is_running:
                model_ok = ollama_manager.check_model(self.model_combo.currentData())
                if model_ok:
                    self.ollama_status_label.setText(
                        f'Ollama运行中，模型 {self.model_combo.currentData()} 已就绪'
                    )
                    self.ollama_status_label.setStyleSheet(f"color: {SUCCESS};")
                else:
                    self.ollama_status_label.setText(
                        f'Ollama运行中，模型 {self.model_combo.currentData()} 未下载'
                    )
                    self.ollama_status_label.setStyleSheet(f"color: {WARNING};")
            else:
                self.ollama_status_label.setText('Ollama未运行，请点击"自动部署 Ollama"')
                self.ollama_status_label.setStyleSheet(f"color: {ERROR};")
        except Exception as e:
            self.ollama_status_label.setText(f'检测状态失败: {str(e)}')
            self.ollama_status_label.setStyleSheet(f"color: {ERROR};")

    def _on_ollama_checkbox_changed(self, state):
        """Ollama复选框状态变化"""
        use_ollama = bool(state)  # state是int: 2=选中, 0=未选中
        self.use_ollama = use_ollama
        self.ollama_config_widget.setVisible(use_ollama)
        self.offline_hint_label.setVisible(not use_ollama)

    def _on_cancel_ollama(self):
        """取消使用 Ollama"""
        self.use_ollama = False
        self.use_ollama_checkbox.setChecked(False)
        self.ollama_status_label.setText('已跳过 Ollama，将使用模板评价代替AI评价')
        self.ollama_status_label.setStyleSheet(f"color: {TEXT_MUTED};")
        self.ai_cancel_btn.setEnabled(False)
        self.ai_cancel_btn.setText('已跳过')

    def _deploy_ollama(self):
        """在步骤4中手动部署Ollama"""
        self.deploy_ollama_btn.setEnabled(False)
        self.deploy_ollama_btn.setText('部署中...')
        self.deploy_progress_bar.setVisible(True)
        self.deploy_progress_bar.setValue(0)
        self.deploy_progress_label.setText('正在检测镜像源...')
        self.deploy_progress_label.setStyleSheet(f"color: {WARNING};")

        def do_deploy():
            try:
                def callback(status, prog, msg):
                    self.deploy_progress_bar.setValue(prog)
                    self.deploy_progress_label.setText(msg)
                    self.deploy_progress_label.setStyleSheet(f"color: {TEXT_SECONDARY};")

                success = self.ai_module.ensure_online_available(progress_callback=callback)
                if success:
                    self.deploy_progress_bar.setValue(100)
                    self.deploy_progress_label.setText('Ollama 部署完成！')
                    self.deploy_progress_label.setStyleSheet(f"color: {SUCCESS};")
                    self._check_ollama_status()
                else:
                    self.deploy_progress_bar.setValue(0)
                    self.deploy_progress_label.setText('Ollama 部署失败，请检查网络或手动安装')
                    self.deploy_progress_label.setStyleSheet(f"color: {ERROR};")
            except Exception as e:
                self.deploy_progress_bar.setValue(0)
                self.deploy_progress_label.setText(f'部署出错: {str(e)}')
                self.deploy_progress_label.setStyleSheet(f"color: {ERROR};")
            finally:
                self.deploy_ollama_btn.setEnabled(True)
                self.deploy_ollama_btn.setText('自动部署 Ollama')

        # 使用QThread替代threading.Thread以符合PyQt线程规范
        self.deploy_thread = QThread(self)
        self.deploy_worker = _OllamaDeployWorker(do_deploy)
        self.deploy_worker.moveToThread(self.deploy_thread)
        self.deploy_thread.started.connect(self.deploy_worker.run)
        self.deploy_worker.finished.connect(self.deploy_thread.quit)
        self.deploy_worker.finished.connect(self.deploy_worker.deleteLater)
        self.deploy_thread.finished.connect(self.deploy_thread.deleteLater)
        self.deploy_thread.start()

    def _goto_step4_next(self):
        """从步骤4进入步骤5"""
        self.use_ollama = self.use_ollama_checkbox.isChecked()
        self.selected_ollama_model = self.model_combo.currentData()

        # 如果选择了Ollama但未就绪，提示用户
        if self.use_ollama:
            try:
                if not ollama_manager.is_running():
                    reply = QMessageBox.question(
                        self, 'Ollama 未运行',
                        'Ollama 当前未运行。是否继续？\n\n'
                        '点击"是"：生成时自动尝试部署\n'
                        '点击"否"：返回上一步部署Ollama',
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                    )
                    if reply == QMessageBox.StandardButton.No:
                        return
            except Exception:
                pass

        self._refresh_class_list()
        self._goto_step(4)

    def _save_step4_snapshot(self):
        """保存步骤4的用户输入快照"""
        self._step_snapshots['step4'] = {
            'use_ollama': self.use_ollama_checkbox.isChecked(),
            'model': self.model_combo.currentData(),
        }

    def _restore_step4_snapshot(self):
        """恢复步骤4的用户输入快照"""
        snap = self._step_snapshots.get('step4')
        if not snap:
            return
        self.use_ollama_checkbox.setChecked(snap.get('use_ollama', True))
        model = snap.get('model')
        if model is not None:
            for i in range(self.model_combo.count()):
                if self.model_combo.itemData(i) == model:
                    self.model_combo.setCurrentIndex(i)
                    break

    # =====================================================================
    # 步骤5 - 一键生成
    # =====================================================================
