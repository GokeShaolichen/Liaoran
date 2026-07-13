# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
了然 - 开屏界面
显示3秒，展示软件名、责任划分、协议和说明书链接
"""
import os
import sys
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QUrl
from PyQt6.QtGui import QPixmap, QFont, QDesktopServices
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QApplication, QGraphicsDropShadowEffect
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.font_helpers import (
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, BORDER,
    SPACING_MD, SPACING_LG, RADIUS_LG
)
import config


class SplashScreen(QWidget):
    """开屏界面，显示3秒后自动关闭，也支持外部调用 finish() 提前关闭"""
    finished = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._min_duration = 3000  # 最少显示3秒
        self._start_time = 0
        self._finished = False
        self._auto_close_timer = None  # 保存引用以便取消
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._setup_ui()
        self._center_on_screen()

        # 记录启动时间
        self._start_time = __import__('time').time()

        # 最少显示3秒后自动关闭（如果外部没提前调用 finish）
        self._auto_close_timer = QTimer(self)
        self._auto_close_timer.setSingleShot(True)
        self._auto_close_timer.timeout.connect(self._on_finished)
        self._auto_close_timer.start(self._min_duration)

    def _setup_ui(self):
        """构建开屏界面"""
        # 主容器（带圆角和阴影）
        container = QWidget(self)
        container.setStyleSheet(f"""
            QWidget {{
                background-color: {BG_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_LG}px;
            }}
        """)

        # 阴影效果
        shadow = QGraphicsDropShadowEffect()
        shadow.setBlurRadius(30)
        shadow.setColor(Qt.GlobalColor.black)
        shadow.setOffset(0, 10)
        container.setGraphicsEffect(shadow)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(SPACING_LG * 2, SPACING_LG * 2, SPACING_LG * 2, SPACING_LG * 2)
        layout.setSpacing(SPACING_LG)

        # 图标（优先使用高清版本）
        icon_label = QLabel()
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        icon_hd_path = os.path.join(base_dir, 'assets', 'icon_splash.jpg')
        icon_ico_path = os.path.join(base_dir, 'assets', 'icon.ico')
        icon_path = icon_hd_path if os.path.exists(icon_hd_path) else icon_ico_path
        if os.path.exists(icon_path):
            pixmap = QPixmap(icon_path).scaled(120, 120, Qt.AspectRatioMode.KeepAspectRatio,
                                                Qt.TransformationMode.SmoothTransformation)
            icon_label.setPixmap(pixmap)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)

        # 软件名
        app_name = QLabel('了然')
        app_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        app_name.setStyleSheet(f'color: {TEXT_PRIMARY}; font-size: 36px; font-weight: bold;')
        app_name.setFont(QFont('Microsoft YaHei', 36, QFont.Weight.Bold))
        layout.addWidget(app_name)

        # 副标题
        subtitle = QLabel(f'成绩分析系统 v{config.VERSION}')
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(f'color: {ACCENT}; font-size: 16px;')
        layout.addWidget(subtitle)

        # 分隔线
        line = QLabel()
        line.setFixedHeight(1)
        line.setStyleSheet(f'background-color: {BORDER};')
        layout.addWidget(line)

        # 责任划分
        disclaimer = QLabel(
            '本软件仅供教育教学辅助使用，成绩数据由用户自行导入和管理。\n'
            '开发者不对数据准确性、完整性或使用后果承担法律责任。\n'
            'AI 评价结果仅供参考，不构成正式教育评价。'
        )
        disclaimer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        disclaimer.setWordWrap(True)
        disclaimer.setStyleSheet(f'color: {TEXT_SECONDARY}; font-size: 12px; line-height: 1.5;')
        layout.addWidget(disclaimer)

        # 链接区域
        links_layout = QHBoxLayout()
        links_layout.setSpacing(SPACING_MD)
        links_layout.addStretch()

        # 用户说明书链接
        manual_btn = QPushButton('用户说明书')
        manual_btn.setStyleSheet(f"""
            QPushButton {{
                color: {ACCENT};
                background: transparent;
                border: none;
                font-size: 13px;
                text-decoration: underline;
            }}
            QPushButton:hover {{ color: {ACCENT_LIGHT}; }}
        """)
        manual_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        manual_btn.clicked.connect(self._open_manual)
        links_layout.addWidget(manual_btn)

        # 开源协议链接
        license_btn = QPushButton('开源协议')
        license_btn.setStyleSheet(f"""
            QPushButton {{
                color: {ACCENT};
                background: transparent;
                border: none;
                font-size: 13px;
                text-decoration: underline;
            }}
            QPushButton:hover {{ color: {ACCENT_LIGHT}; }}
        """)
        license_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        license_btn.clicked.connect(self._open_license)
        links_layout.addWidget(license_btn)

        # 用户许可协议链接
        user_license_btn = QPushButton('用户许可协议')
        user_license_btn.setStyleSheet(f"""
            QPushButton {{
                color: {ACCENT};
                background: transparent;
                border: none;
                font-size: 13px;
                text-decoration: underline;
            }}
            QPushButton:hover {{ color: {ACCENT_LIGHT}; }}
        """)
        user_license_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        user_license_btn.clicked.connect(self._open_user_license)
        links_layout.addWidget(user_license_btn)

        links_layout.addStretch()
        layout.addLayout(links_layout)

        # 跳过按钮
        skip_layout = QHBoxLayout()
        skip_layout.addStretch()
        skip_btn = QPushButton('跳过 (3)')
        skip_btn.setStyleSheet(f"""
            QPushButton {{
                color: {TEXT_MUTED};
                background: transparent;
                border: 1px solid {BORDER};
                border-radius: 4px;
                padding: 4px 12px;
                font-size: 12px;
            }}
            QPushButton:hover {{ color: {TEXT_SECONDARY}; border-color: {TEXT_SECONDARY}; }}
        """)
        skip_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        skip_btn.clicked.connect(self._on_finished)
        skip_layout.addWidget(skip_btn)
        layout.addLayout(skip_layout)

        self.skip_btn = skip_btn
        self.container = container

        # 倒计时更新
        self._countdown = 3
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_countdown)
        self._timer.start(1000)

    def _update_countdown(self):
        self._countdown -= 1
        if self._countdown > 0:
            self.skip_btn.setText(f'跳过 ({self._countdown})')
        else:
            self._timer.stop()
            self._on_finished()

    def _center_on_screen(self):
        """窗口居中"""
        screen = QApplication.primaryScreen().geometry()
        self.setFixedSize(500, 420)
        self.move(
            screen.x() + (screen.width() - 500) // 2,
            screen.y() + (screen.height() - 420) // 2
        )

    def resizeEvent(self, event):
        """调整容器大小"""
        super().resizeEvent(event)
        if hasattr(self, 'container'):
            self.container.setGeometry(10, 10, self.width() - 20, self.height() - 20)

    def _open_manual(self):
        """打开用户说明书"""
        docs_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'docs'
        )
        manual_path = os.path.join(docs_dir, 'user_manual.md')
        if os.path.exists(manual_path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(manual_path))

    def _open_license(self):
        """打开开源协议"""
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        license_path = os.path.join(base_dir, 'LICENSE')
        if os.path.exists(license_path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(license_path))

    def _open_user_license(self):
        """打开用户许可协议"""
        docs_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'docs'
        )
        user_license_path = os.path.join(docs_dir, 'LICENSE.rtf')
        if os.path.exists(user_license_path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(user_license_path))

    def finish(self):
        """外部调用：初始化完成后关闭开屏界面（保证至少显示3秒）"""
        elapsed = (__import__('time').time() - self._start_time) * 1000
        remaining = self._min_duration - elapsed
        if remaining > 0:
            # 还没到3秒，停止自动关闭timer，用新的延迟
            if self._auto_close_timer:
                self._auto_close_timer.stop()
            self._auto_close_timer = QTimer(self)
            self._auto_close_timer.setSingleShot(True)
            self._auto_close_timer.timeout.connect(self._on_finished)
            self._auto_close_timer.start(int(remaining))
        else:
            # 已超过3秒，立即关闭
            self._on_finished()

    def _on_finished(self):
        """开屏结束"""
        if self._finished:
            return
        self._finished = True
        self._timer.stop()
        if self._auto_close_timer:
            self._auto_close_timer.stop()
        self.finished.emit()
        self.close()
