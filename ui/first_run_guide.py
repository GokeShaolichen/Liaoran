# -*- coding: utf-8 -*-
"""新手引导对话框"""

import json
import os

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QWidget, QStackedWidget,
)

from utils.font_helpers import (
    BG_CARD, ACCENT, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
    BORDER, RADIUS_MD,
)


def _get_settings_path():
    """获取设置文件路径"""
    try:
        import config
        base = config.APP_DATA_PATH
    except Exception:
        if os.name == 'nt':
            base = os.path.join(os.environ.get('APPDATA', ''), 'Liaoran')
        else:
            base = os.path.join(os.path.expanduser('~'), '.liaoran')
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, 'settings.json')


def is_first_run() -> bool:
    """检查是否是第一次使用（未看过引导）"""
    path = _get_settings_path()
    if not os.path.exists(path):
        return True
    try:
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return not data.get('guide_shown', False)
    except Exception:
        return True


def mark_guide_shown():
    """标记引导已显示"""
    path = _get_settings_path()
    data = {}
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception:
            pass
    data['guide_shown'] = True
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


class FirstRunGuideDialog(QDialog):
    """新手引导对话框"""

    PAGES = [
        {
            'title': '欢迎使用了然成绩分析系统',
            'subtitle': 'v3.1.0',
            'body': (
                '了然成绩分析系统是一款专为教育工作者设计的成绩分析工具。\n\n'
                '您可以通过"工作流"向导，轻松完成从数据导入到报告导出的全过程。'
            ),
            'icon': '📊',
        },
        {
            'title': '六步工作流',
            'subtitle': '导入 → 配置 → 分数线 → AI模式 → 生成 → 导出',
            'body': (
                '1. 导入学生成绩数据（支持 Excel）\n'
                '2. 配置考试基本信息\n'
                '3. 设置各科目分数线（A/B/C线）\n'
                '4. 选择AI评价模式（Ollama 或内置引擎）\n'
                '5. 生成分析报告和图表\n'
                '6. 导出报告为 PDF / Word / Excel'
            ),
            'icon': '🔄',
        },
        {
            'title': '数据管理',
            'subtitle': '导入、查询、回收站',
            'body': (
                '• 数据管理：查看和管理所有考试、班级、学生、成绩记录\n'
                '• 导入数据：批量导入或逐条录入学生成绩\n'
                '• 回收站：误删的数据可在30天内恢复\n'
                '• 数据安全：支持加密备份和自动同步'
            ),
            'icon': '🗂️',
        },
        {
            'title': 'AI 智能评价',
            'subtitle': 'Ollama 驱动的智能评语',
            'body': (
                '使用 Ollama 本地大模型为每位学生生成个性化的AI评语。\n\n'
                '• 自动分析学生的成绩趋势和特点\n'
                '• 生成有针对性的改进建议\n'
                '• 支持多种AI模型（Qwen、Phi4等）\n\n'
                '提示：AI模式默认关闭，可在工作流第4步手动开启。'
            ),
            'icon': '🤖',
        },
        {
            'title': '系统设置',
            'subtitle': '个性化配置',
            'body': (
                '• 图表标题：自定义报告和图表的标题\n'
                '• 配色方案：多种专业配色可选\n'
                '• 字体设置：自动检测系统字体\n'
                '• 开发者工具：激活码管理、日志仓库、版本控制（仅限管理员）'
            ),
            'icon': '⚙️',
        },
        {
            'title': '开始探索',
            'subtitle': '',
            'body': (
                '引导结束！您可以：\n\n'
                '• 点击左侧"工作流"开始分析\n'
                '• 点击"数据管理"查看历史数据\n'
                '• 点击"系统设置"个性化配置\n\n'
                '祝您使用愉快！'
            ),
            'icon': '🚀',
        },
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('新手引导')
        self.setFixedSize(520, 420)
        self.setWindowFlags(
            Qt.WindowType.Dialog | Qt.WindowType.WindowStaysOnTopHint
        )
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # 页面堆叠
        self.stack = QStackedWidget()
        for page_data in self.PAGES:
            page = self._create_page(page_data)
            self.stack.addWidget(page)
        layout.addWidget(self.stack, 1)

        # 底部按钮行
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.skip_btn = QPushButton('跳过')
        self.skip_btn.setStyleSheet(
            f'color: {TEXT_MUTED}; border: none; background: transparent; padding: 8px 16px;'
        )
        self.skip_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.skip_btn)

        btn_row.addStretch(1)

        self.prev_btn = QPushButton('上一步')
        self.prev_btn.setStyleSheet(
            f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; '
            f'border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 20px;'
        )
        self.prev_btn.clicked.connect(self._go_prev)
        btn_row.addWidget(self.prev_btn)

        self.next_btn = QPushButton('下一步')
        self.next_btn.setStyleSheet(
            f'background-color: {ACCENT}; color: white; '
            f'border: none; border-radius: {RADIUS_MD}px; padding: 8px 20px;'
        )
        self.next_btn.clicked.connect(self._go_next)
        btn_row.addWidget(self.next_btn)

        layout.addLayout(btn_row)

        self._update_buttons()

    def _create_page(self, data: dict) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        # 图标（大字）
        icon_label = QLabel(data['icon'])
        icon_label.setStyleSheet('font-size: 48px;')
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)

        # 标题
        title = QLabel(data['title'])
        title.setStyleSheet(f'font-size: 20px; font-weight: bold; color: {TEXT_PRIMARY};')
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # 副标题
        if data.get('subtitle'):
            subtitle = QLabel(data['subtitle'])
            subtitle.setStyleSheet(f'font-size: 12px; color: {TEXT_MUTED};')
            subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(subtitle)

        # 内容
        body = QLabel(data['body'])
        body.setStyleSheet(f'font-size: 14px; color: {TEXT_SECONDARY}; line-height: 1.6;')
        body.setWordWrap(True)
        body.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        layout.addWidget(body)

        layout.addStretch(1)
        return page

    def _go_next(self):
        idx = self.stack.currentIndex()
        if idx < self.stack.count() - 1:
            self.stack.setCurrentIndex(idx + 1)
            self._update_buttons()
        else:
            self.accept()

    def _go_prev(self):
        idx = self.stack.currentIndex()
        if idx > 0:
            self.stack.setCurrentIndex(idx - 1)
            self._update_buttons()

    def _update_buttons(self):
        idx = self.stack.currentIndex()
        total = self.stack.count()
        self.prev_btn.setVisible(idx > 0)
        if idx == total - 1:
            self.next_btn.setText('开始使用')
        else:
            self.next_btn.setText('下一步')
        self.skip_btn.setVisible(idx < total - 1)
