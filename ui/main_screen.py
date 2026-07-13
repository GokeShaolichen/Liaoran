# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
主界面 - PyQt6 现代化设计（侧边栏导航）
"""

import sys
import os
import re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QMessageBox,
    QFrame, QSizePolicy, QSpacerItem,
    QDialog, QTextBrowser
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCursor

import config
from utils.font_helpers import (
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    create_section_header, create_status_badge,
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, BORDER,
    RADIUS_SM, RADIUS_MD, RADIUS_LG,
    SPACING_XS, SPACING_SM, SPACING_MD, SPACING_LG
)


class NavButton(QFrame):
    """侧边栏导航按钮"""

    clicked = pyqtSignal()

    def __init__(self, icon='', label='', parent=None):
        super().__init__(parent)
        self._is_active = False
        self._icon = icon
        self._label_text = label

        self.setMinimumHeight(52)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._apply_default_style()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)

        # 图标
        self.icon_label = QLabel(icon)
        self.icon_label.setMinimumSize(28, 28)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setStyleSheet("background: transparent; border: none; font-size: 20px;")
        layout.addWidget(self.icon_label)

        # 文字
        self.text_label = QLabel(label)
        self.text_label.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 15px; "
            f"background: transparent; border: none;"
        )
        layout.addWidget(self.text_label)

    def _apply_default_style(self):
        self.setStyleSheet(
            f"NavButton {{"
            f"  background: transparent;"
            f"  border: none;"
            f"  border-radius: {RADIUS_SM}px;"
            f"}}"
        )

    def set_active(self, active):
        self._is_active = active
        if active:
            self.setStyleSheet(
                f"NavButton {{"
                f"  background-color: {ACCENT};"
                f"  border: none;"
                f"  border-radius: {RADIUS_SM}px;"
                f"}}"
            )
            self.text_label.setStyleSheet(
                f"color: {TEXT_PRIMARY}; font-size: 15px; "
                f"background: transparent; border: none; font-weight: bold;"
            )
        else:
            self._apply_default_style()
            self.text_label.setStyleSheet(
                f"color: {TEXT_SECONDARY}; font-size: 15px; "
                f"background: transparent; border: none;"
            )

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
        super().mousePressEvent(event)


class MainScreen(QWidget):
    """PyQt6 主界面（侧边栏 + 内容区）"""

    # 导航信号
    navigate_to_workflow = pyqtSignal()
    navigate_to_settings = pyqtSignal(str)
    navigate_to_developer = pyqtSignal(str)
    navigate_to_data_management = pyqtSignal()
    navigate_to_recycle_bin = pyqtSignal()
    navigate_to_account = pyqtSignal()
    logout = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.nav_buttons = {}
        self.current_role = ''
        self.current_nav = 'welcome'
        self._build_ui()

    def _build_ui(self):
        # 深色背景
        self.setStyleSheet(f"background-color: {BG_PRIMARY};")

        # 主垂直布局
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # ---- 顶部栏 ----
        self.top_bar = QFrame()
        self.top_bar.setMinimumHeight(36)
        self.top_bar.setStyleSheet(
            f"background-color: {BG_SECONDARY}; border-bottom: 1px solid {BORDER};"
        )
        top_layout = QHBoxLayout(self.top_bar)
        top_layout.setContentsMargins(12, 6, 12, 6)

        # 左侧：应用名 + 角色标签
        left_header = QHBoxLayout()
        left_header.setSpacing(12)

        app_label = create_label(
            config.APP_NAME,
            font_size=16,
            bold=True,
            color=TEXT_PRIMARY,
            halign='left',
        )
        left_header.addWidget(app_label)

        self.role_badge = QLabel('\u672a\u767b\u5f55')
        self.role_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.role_badge.setStyleSheet(
            f"background-color: {BG_CARD};"
            f"color: {TEXT_PRIMARY};"
            f"border-radius: {RADIUS_SM}px;"
            f"padding: 2px 8px;"
            f"font-size: 10px;"
        )
        left_header.addWidget(self.role_badge)

        top_layout.addLayout(left_header)
        top_layout.addStretch(1)

        # 右侧：版本号 + 退出按钮
        right_header = QHBoxLayout()
        right_header.setSpacing(12)

        version_label = create_label(
            f'v{config.VERSION}',
            font_size=12,
            color=TEXT_SECONDARY,
            halign='right',
        )
        right_header.addWidget(version_label)

        self.logout_btn = QPushButton('\u9000\u51fa')
        self.logout_btn.setMinimumSize(48, 26)
        self.logout_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.logout_btn.setStyleSheet(
            f"QPushButton {{"
            f"  background-color: {BG_CARD};"
            f"  color: {TEXT_SECONDARY};"
            f"  border: none;"
            f"  border-radius: {RADIUS_SM}px;"
            f"  font-size: 11px;"
            f"  padding: 2px 8px;"
            f"}}"
            f"QPushButton:hover {{"
            f"  color: {TEXT_PRIMARY};"
            f"  background-color: {BORDER};"
            f"}}"
        )
        self.logout_btn.clicked.connect(self._on_logout_clicked)
        self.logout_btn.setVisible(False)  # 隐藏退出登录按钮
        right_header.addWidget(self.logout_btn)

        top_layout.addLayout(right_header)
        root_layout.addWidget(self.top_bar)

        # ---- 主体区域（侧边栏 + 内容区）----
        body_layout = QHBoxLayout()
        body_layout.setSpacing(0)

        # 左侧侧边栏
        self.sidebar = QFrame()
        self.sidebar.setMinimumWidth(110)
        self.sidebar.setMaximumWidth(160)
        self.sidebar.setStyleSheet(
            f"background-color: {BG_SECONDARY}; border-right: 1px solid {BORDER};"
        )
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(8, 12, 8, 12)
        sidebar_layout.setSpacing(4)

        # 构建侧边栏导航按钮
        self._build_sidebar_nav(sidebar_layout)

        body_layout.addWidget(self.sidebar)

        # 右侧内容区
        self.content_area = QWidget()
        self.content_layout = QVBoxLayout(self.content_area)
        self.content_layout.setContentsMargins(24, 16, 24, 16)
        body_layout.addWidget(self.content_area, stretch=1)

        root_layout.addLayout(body_layout, stretch=1)

        # ---- 底部栏 ----
        self.bottom_bar = QFrame()
        self.bottom_bar.setMinimumHeight(22)
        self.bottom_bar.setStyleSheet(
            f"background-color: {BG_SECONDARY}; border-top: 1px solid {BORDER};"
        )
        bottom_layout = QHBoxLayout(self.bottom_bar)
        bottom_layout.setContentsMargins(12, 4, 12, 4)

        feedback_label = create_label(
            '\u53cd\u9988',
            font_size=10,
            color=TEXT_SECONDARY,
            halign='left',
        )
        bottom_layout.addWidget(feedback_label)
        bottom_layout.addStretch(1)

        # 激活码显示
        self._activation_label = create_label(
            '', font_size=10, color=TEXT_SECONDARY, halign='right',
        )
        bottom_layout.addWidget(self._activation_label)
        self._update_activation_display()

        # 设备指纹显示
        self._fingerprint_label = create_label(
            '', font_size=10, color=TEXT_MUTED, halign='right',
        )
        bottom_layout.addWidget(self._fingerprint_label)
        self._update_fingerprint_display()

        # 试用/激活状态显示
        self._trial_label = create_label(
            '', font_size=10, color=TEXT_SECONDARY, halign='right',
        )
        bottom_layout.addWidget(self._trial_label)
        self._update_trial_display()

        manual_btn = QPushButton('\u8bf4\u660e\u4e66')
        manual_btn.setMinimumSize(50, 20)
        manual_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        manual_btn.setStyleSheet(
            f"QPushButton {{"
            f"  background: transparent;"
            f"  color: {TEXT_SECONDARY};"
            f"  border: none;"
            f"  font-size: 11px;"
            f"}}"
            f"QPushButton:hover {{"
            f"  color: {TEXT_PRIMARY};"
            f"}}"
        )
        manual_btn.clicked.connect(self._show_user_manual)
        bottom_layout.addWidget(manual_btn)

        # 登录/注册按钮
        self._login_btn = QPushButton('\u767b\u5f55 / \u6ce8\u518c')
        self._login_btn.setFixedHeight(28)
        self._login_btn.setStyleSheet(
            f'color: {ACCENT}; border: 1px solid {ACCENT}; border-radius: {RADIUS_SM}px; '
            f'padding: 2px 12px; font-size: 12px;'
        )
        self._login_btn.clicked.connect(self._on_login_clicked)
        bottom_layout.addWidget(self._login_btn)

        root_layout.addWidget(self.bottom_bar)

        # 默认加载欢迎页面
        self._load_welcome()

    def _build_sidebar_nav(self, sidebar_layout):
        """构建侧边栏导航按钮"""
        nav_items = [
            ('workflow', '\U0001f680', '\u5de5\u4f5c\u6d41'),
            ('data_management', '\U0001f4c1', '\u6570\u636e\u7ba1\u7406'),
            ('settings', '\u2699\ufe0f', '\u7cfb\u7edf\u8bbe\u7f6e'),
        ]

        for nav_id, icon, label in nav_items:
            btn = NavButton(icon=icon, label=label)
            btn.clicked.connect(lambda checked=False, nid=nav_id: self._on_nav_clicked(nid))
            self.nav_buttons[nav_id] = btn
            sidebar_layout.addWidget(btn)

        # 开发者工具按钮（初始隐藏）
        self.dev_nav_btn = NavButton(icon='\U0001f527', label='\u5f00\u53d1\u8005\u5de5\u5177')
        self.dev_nav_btn.clicked.connect(lambda: self._on_nav_clicked('developer'))
        sidebar_layout.addWidget(self.dev_nav_btn)
        self.dev_nav_btn.setVisible(False)

        # 数据中心按钮（开发者专属，初始隐藏）
        self.data_center_btn = NavButton(icon='\U0001f4be', label='\u6570\u636e\u4e2d\u5fc3')
        self.data_center_btn.clicked.connect(lambda: self._on_nav_clicked('data_center'))
        sidebar_layout.addWidget(self.data_center_btn)
        self.data_center_btn.setVisible(False)

        # 弹性空间
        sidebar_layout.addStretch(1)

        # 底部退出登录按钮
        self.sidebar_logout_btn = NavButton(icon='\U0001f6aa', label='\u9000\u51fa\u767b\u5f55')
        self.sidebar_logout_btn.clicked.connect(self._on_logout_clicked)
        self.sidebar_logout_btn.setVisible(False)  # 隐藏退出登录按钮
        sidebar_layout.addWidget(self.sidebar_logout_btn)

    def _on_nav_clicked(self, nav_id):
        """导航按钮点击回调"""
        # 更新按钮高亮
        for nid, btn in self.nav_buttons.items():
            btn.set_active(nid == nav_id)
        if nav_id == 'developer':
            self.dev_nav_btn.set_active(True)
        else:
            self.dev_nav_btn.set_active(False)

        self.current_nav = nav_id

        # 发射对应信号
        if nav_id == 'workflow':
            self.navigate_to_workflow.emit()
        elif nav_id == 'data_management':
            self.navigate_to_data_management.emit()
        elif nav_id == 'settings':
            self.navigate_to_settings.emit(nav_id)
        elif nav_id == 'developer':
            self.navigate_to_developer.emit(nav_id)
        elif nav_id == 'data_center':
            self.navigate_to_recycle_bin.emit()

    def _clear_content(self):
        """清空内容区"""
        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def _clear_layout(self, layout):
        """递归清空布局"""
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def _load_welcome(self):
        """加载欢迎页面 - 4个功能卡片"""
        self._clear_content()

        # 欢迎标题
        welcome_label = create_section_header('\u6b22\u8fce')
        self.content_layout.addWidget(welcome_label)
        self.content_layout.addSpacing(8)

        # 功能卡片定义
        cards = [
            ('\u5de5\u4f5c\u6d41',
             '\u5bfc\u5165 \u2192 \u751f\u6210 \u2192 \u5bfc\u51fa',
             lambda: self._on_nav_clicked('workflow')),
            ('\u7cfb\u7edf\u8bbe\u7f6e',
             '\u56fe\u8868\u6807\u9898\u3001\u914d\u8272',
             lambda: self._on_nav_clicked('settings')),
        ]

        # 2x2 网格布局
        grid_widget = QWidget()
        grid_layout = QGridLayout(grid_widget)
        grid_layout.setSpacing(10)

        for i, (title, desc, callback) in enumerate(cards):
            card = self._create_welcome_card(title, desc, callback)
            grid_layout.addWidget(card, i // 2, i % 2)

        self.content_layout.addWidget(grid_widget)
        self.content_layout.addStretch(1)

    def _create_welcome_card(self, title, description, callback):
        """创建欢迎页功能卡片"""
        card = QFrame()
        card.setMinimumSize(180, 90)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        card.setStyleSheet(
            f"QFrame {{"
            f"  background-color: {BG_CARD};"
            f"  border: 1px solid {BORDER};"
            f"  border-radius: {RADIUS_MD}px;"
            f"}}"
        )

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(12, 10, 12, 10)
        card_layout.setSpacing(6)

        # 标题
        title_label = QLabel(title)
        title_label.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 13px; font-weight: bold; "
            f"background: transparent; border: none;"
        )
        card_layout.addWidget(title_label)

        # 描述
        desc_label = QLabel(description)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 10px; "
            f"background: transparent; border: none;"
        )
        card_layout.addWidget(desc_label)

        card_layout.addStretch(1)

        # 开始按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch(1)

        start_btn = QPushButton('\u5f00\u59cb')
        start_btn.setMinimumSize(50, 24)
        start_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        start_btn.setStyleSheet(
            f"QPushButton {{"
            f"  background-color: {ACCENT};"
            f"  color: {TEXT_PRIMARY};"
            f"  border: none;"
            f"  border-radius: {RADIUS_SM}px;"
            f"  font-size: 11px;"
            f"  font-weight: bold;"
            f"}}"
            f"QPushButton:hover {{"
            f"  background-color: #ff6b81;"
            f"}}"
        )
        start_btn.clicked.connect(callback)
        btn_row.addWidget(start_btn)

        card_layout.addLayout(btn_row)

        return card

    def set_role(self, role_key_or_name):
        """设置当前角色（接受role_key或直接角色名）"""
        self.current_role = role_key_or_name
        role_name = config.USER_ROLES.get(role_key_or_name, role_key_or_name)
        self.role_badge.setText(f'  {role_name}  ')
        self.role_badge.setStyleSheet(
            f"background-color: {ACCENT};"
            f"color: {TEXT_PRIMARY};"
            f"border-radius: {RADIUS_SM}px;"
            f"padding: 4px 12px;"
            f"font-size: 12px;"
            f"font-weight: bold;"
        )

        # 显示/隐藏开发者按钮
        if role_key_or_name == 'DEVELOPER' or config.role_has_permission(role_key_or_name, 'DEVELOPER'):
            self.dev_nav_btn.setVisible(True)
            self.data_center_btn.setVisible(True)
        else:
            self.dev_nav_btn.setVisible(False)
            self.data_center_btn.setVisible(False)

        self._update_activation_display()
        self._update_fingerprint_display()

    def on_enter(self):
        """进入界面时刷新权限"""
        if self.current_role:
            # 重新加载欢迎页面
            self._load_welcome()
        else:
            self.role_badge.setText(self.current_role or '教师')
            self.role_badge.setStyleSheet(
                f"background-color: {BG_CARD};"
                f"color: {TEXT_PRIMARY};"
                f"border-radius: {RADIUS_SM}px;"
                f"padding: 4px 12px;"
                f"font-size: 12px;"
            )
        # 更新试用/激活状态显示
        self._update_trial_display()

    def _on_login_clicked(self):
        """点击登录/注册按钮"""
        self.navigate_to_account.emit()

    def _on_logout_clicked(self):
        """退出登录（已禁用，按钮已隐藏）"""
        pass

    def _update_activation_display(self):
        """更新底部栏激活码显示"""
        try:
            from utils.activation import is_activated, get_activation_info
            if is_activated():
                info = get_activation_info()
                code = info.get('code', '?')
                desc = info.get('description', '')
                if code == 'DEVELOPER' or code == 'MANUAL':
                    self._activation_label.setText(f'已激活（开发者）')
                else:
                    self._activation_label.setText(f'激活码: {code}')
                self._activation_label.setStyleSheet(f"color: #a6e3a1; font-size: 10px;")
            else:
                self._activation_label.setText('未激活')
                self._activation_label.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 10px;")
        except Exception:
            self._activation_label.setText('')

    def _update_trial_display(self):
        """更新底部栏试用状态显示"""
        try:
            from utils.activation import get_remaining_days, is_activated
            remaining = get_remaining_days()
            if remaining >= 0:
                self._trial_label.setText(f'试用剩余 {remaining} 天')
                self._trial_label.setStyleSheet(f"color: {ACCENT}; font-size: 10px;")
            elif is_activated():
                self._trial_label.setText('已激活')
                self._trial_label.setStyleSheet(f"color: #a6e3a1; font-size: 10px;")
            else:
                self._trial_label.setText('未激活')
                self._trial_label.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 10px;")
        except Exception:
            self._trial_label.setText('')

    def _update_fingerprint_display(self):
        """更新底部栏设备指纹显示"""
        try:
            from utils.activation import _get_device_fingerprint
            fp = _get_device_fingerprint()
            self._fingerprint_label.setText(f'指纹: {fp[:16]}...')
            self._fingerprint_label.setStyleSheet(f"color: {TEXT_MUTED}; font-size: 10px;")
        except Exception:
            self._fingerprint_label.setText('')

    def _show_user_manual(self):
        """查看用户说明书 - 使用 QDialog + QTextBrowser 支持滚动和 Markdown 渲染"""
        try:
            docs_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'docs'
            )
            manual_path = os.path.join(docs_dir, 'user_manual.md')

            content_text = '未找到说明书文件'
            if os.path.exists(manual_path):
                try:
                    with open(manual_path, 'r', encoding='utf-8') as f:
                        content_text = f.read()
                except Exception as e:
                    content_text = f'读取说明书失败：{str(e)}'

            html_content = self._markdown_to_html(content_text)

            # 将相对图片路径转为绝对路径（file:/// 协议）
            import re as _re
            docs_dir_abs = os.path.abspath(docs_dir)
            def _abs_img(m):
                src = m.group(1)
                if not src.startswith(('http://', 'https://', 'file:///', '/')):
                    abs_path = os.path.join(docs_dir_abs, src).replace('\\', '/')
                    return f'src="file:///{abs_path}"'
                return m.group(0)
            html_content = _re.sub(r'src="([^"]+)"', _abs_img, html_content)

            # 替换不存在的图片为占位 SVG
            def _check_img(m):
                src = m.group(1)
                # 移除 file:/// 前缀获取实际路径
                actual_path = src.replace('file:///', '').replace('/', '\\')
                if not os.path.exists(actual_path):
                    # 用 data URI 的占位 SVG 替代
                    return f'src="data:image/svg+xml,<svg xmlns=\'http://www.w3.org/2000/svg\' width=\'300\' height=\'200\'><rect fill=\'%23f0f0f0\' width=\'300\' height=\'200\'/><text x=\'150\' y=\'100\' text-anchor=\'middle\' fill=\'%23999\' font-size=\'14\'>图片未捕获</text></svg>"'
                return m.group(0)
            html_content = re.sub(r'src="([^"]+)"', _check_img, html_content)

            dialog = QDialog(self)
            dialog.setWindowTitle('用户说明书')
            dialog.resize(700, 600)

            layout = QVBoxLayout(dialog)
            layout.setContentsMargins(12, 12, 12, 12)

            browser = QTextBrowser()
            browser.setOpenExternalLinks(False)
            browser.setHtml(html_content)
            browser.setStyleSheet(
                f"QTextBrowser {{ background-color: {BG_PRIMARY}; color: {TEXT_PRIMARY}; "
                f"border: 1px solid {BORDER}; border-radius: {RADIUS_SM}px; padding: 12px; "
                f"font-size: 13px; }}"
                f"QTextBrowser h1 {{ color: {TEXT_PRIMARY}; font-size: 22px; font-weight: bold; }}"
                f"QTextBrowser h2 {{ color: {TEXT_PRIMARY}; font-size: 18px; font-weight: bold; }}"
                f"QTextBrowser h3 {{ color: {TEXT_PRIMARY}; font-size: 15px; font-weight: bold; }}"
                f"QTextBrowser p {{ color: {TEXT_SECONDARY}; }}"
                f"QTextBrowser li {{ color: {TEXT_SECONDARY}; }}"
                f"QTextBrowser pre {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; "
                f"padding: 8px; border-radius: 4px; }}"
            )
            layout.addWidget(browser)

            close_btn = QPushButton('关闭')
            close_btn.setMinimumHeight(36)
            close_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            close_btn.setStyleSheet(
                f"QPushButton {{ background-color: {ACCENT}; color: {TEXT_PRIMARY}; "
                f"border: none; border-radius: {RADIUS_SM}px; font-size: 14px; padding: 4px 24px; }}"
                f"QPushButton:hover {{ background-color: #ff6b81; }}"
            )
            close_btn.clicked.connect(dialog.accept)
            layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignCenter)

            dialog.setStyleSheet(
                f"QDialog {{ background-color: {BG_PRIMARY}; }}"
            )
            dialog.exec()
        except Exception as e:
            QMessageBox.critical(self, '错误', f'无法打开说明书：{str(e)}')

    @staticmethod
    def _markdown_to_html(md_text):
        """简单的 Markdown -> HTML 转换（支持表格、代码块、列表等）"""
        import re
        lines = md_text.split('\n')
        html_lines = []
        in_code_block = False
        code_block_content = []
        in_table = False
        table_rows = []

        for line in lines:
            # 代码块处理
            if line.strip().startswith('```'):
                if in_code_block:
                    html_lines.append(f'<pre>{"".join(code_block_content)}</pre>')
                    code_block_content = []
                    in_code_block = False
                else:
                    in_code_block = True
                continue

            if in_code_block:
                code_block_content.append(line + '\n')
                continue

            # 表格处理
            stripped = line.strip()
            if stripped.startswith('|') and stripped.endswith('|'):
                # 分隔行（|---|---|），跳过
                if re.match(r'^\|[\s\-:|]+\|$', stripped):
                    continue
                # 解析表格行
                cells = [c.strip() for c in stripped.strip('|').split('|')]
                if not in_table:
                    in_table = True
                    table_rows = []
                table_rows.append(cells)
                continue
            elif in_table:
                # 表格结束，输出HTML
                if table_rows:
                    html_lines.append('<table style="border-collapse:collapse;width:100%;margin:8px 0;">')
                    for ri, row in enumerate(table_rows):
                        tag = 'th' if ri == 0 else 'td'
                        style = 'background-color:#0f3460;font-weight:bold;' if ri == 0 else ''
                        html_lines.append('<tr>')
                        for cell in row:
                            cell = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', cell)
                            html_lines.append(
                                f'<{tag} style="border:1px solid #2a2a4a;padding:6px 10px;{style}">{cell}</{tag}>'
                            )
                        html_lines.append('</tr>')
                    html_lines.append('</table>')
                in_table = False
                table_rows = []

            # 标题
            if stripped.startswith('### '):
                html_lines.append(f'<h3>{stripped[4:]}</h3>')
            elif stripped.startswith('## '):
                html_lines.append(f'<h2>{stripped[3:]}</h2>')
            elif stripped.startswith('# '):
                html_lines.append(f'<h1>{stripped[2:]}</h1>')
            # 有序列表
            elif re.match(r'^\d+\.\s', stripped):
                item_text = stripped[re.match(r'^\d+\.\s', stripped).end():]
                item_text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', item_text)
                html_lines.append(f'<li>{item_text}</li>')
            # 无序列表
            elif stripped.startswith('- ') or stripped.startswith('* '):
                item_text = stripped[2:]
                item_text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', item_text)
                html_lines.append(f'<li>{item_text}</li>')
            # 图片
            elif stripped.startswith('!['):
                img_match = re.match(r'!\[(.*?)\]\((.*?)\)', stripped)
                if img_match:
                    alt, src = img_match.groups()
                    html_lines.append(f'<img src="{src}" alt="{alt}" style="max-width:100%;border-radius:6px;margin:8px 0;" onerror="this.style.display=\'none\';"/>')
                    html_lines.append(f'<p style="color:#888;font-size:11px;text-align:center;margin:4px 0;">[图片: {alt}]</p>')
                else:
                    html_lines.append(f'<p>{stripped}</p>')
            # 空行
            elif stripped == '':
                html_lines.append('<br>')
            # 普通段落
            else:
                processed = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', line)
                html_lines.append(f'<p>{processed}</p>')

        # 处理文件末尾的表格
        if in_table and table_rows:
            html_lines.append('<table style="border-collapse:collapse;width:100%;margin:8px 0;">')
            for ri, row in enumerate(table_rows):
                tag = 'th' if ri == 0 else 'td'
                style = 'background-color:#0f3460;font-weight:bold;' if ri == 0 else ''
                html_lines.append('<tr>')
                for cell in row:
                    cell = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', cell)
                    html_lines.append(
                        f'<{tag} style="border:1px solid #2a2a4a;padding:6px 10px;{style}">{cell}</{tag}>'
                    )
                html_lines.append('</tr>')
            html_lines.append('</table>')

        return '\n'.join(html_lines)
