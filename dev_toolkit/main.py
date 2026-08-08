# -*- coding: utf-8 -*-
"""
了然 - 开发者工具包
独立的 PyQt6 GUI 应用，用于管理 GitCode 仓库 activation 分支上的激活码
"""

import sys
import os
import json
import tempfile
import shutil
import fnmatch
import logging

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QDialog, QSpinBox, QTextEdit,
    QAbstractItemView, QFileDialog, QComboBox, QFrame, QInputDialog,
    QTabWidget, QGroupBox, QFormLayout
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor, QIcon

# 尝试从主项目导入样式变量，失败则使用本地定义
try:
    _parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, _parent)
    import config
    from utils.font_helpers import (
        BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
        TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
        SUCCESS, WARNING, ERROR, BORDER,
        RADIUS_SM, RADIUS_MD, RADIUS_LG,
        SPACING_XS, SPACING_SM, SPACING_MD, SPACING_LG, SPACING_XL,
        DEFAULT_FONT, DARK_STYLESHEET,
        create_chinese_label, create_chinese_button,
    create_card, create_divider, create_status_badge,
    create_section_header,
)
except Exception:
    # 本地颜色常量兜底
    BG_PRIMARY = '#1a1a2e'
    BG_SECONDARY = '#16213e'
    BG_CARD = '#0f3460'
    ACCENT = '#e94560'
    ACCENT_LIGHT = '#ff6b81'
    TEXT_PRIMARY = '#ffffff'
    TEXT_SECONDARY = '#a0a0b0'
    TEXT_MUTED = '#606070'
    SUCCESS = '#2ed573'
    WARNING = '#ffa502'
    ERROR = '#ff4757'
    BORDER = '#2a2a4a'
    RADIUS_SM = 8
    RADIUS_MD = 12
    RADIUS_LG = 16
    SPACING_XS = 2
    SPACING_SM = 4
    SPACING_MD = 6
    SPACING_LG = 8
    SPACING_XL = 12
    DEFAULT_FONT = 'Microsoft YaHei'
    DARK_STYLESHEET = ""

    class _Config:
        VERSION = '0.0.0'
    config = _Config()

    def create_chinese_label(text, **kwargs):
        bold = kwargs.pop('bold', False)
        color = kwargs.pop('color', TEXT_PRIMARY)
        size = kwargs.pop('size', kwargs.pop('font_size', 14))
        halign = kwargs.pop('halign', 'left')
        valign = kwargs.pop('valign', 'middle')
        label = QLabel(str(text), **kwargs)
        font = QFont(DEFAULT_FONT, size)
        font.setBold(bold)
        label.setFont(font)
        label.setStyleSheet(f"color: {color}; background: transparent;")
        align_map_h = {
            'left': Qt.AlignmentFlag.AlignLeft,
            'center': Qt.AlignmentFlag.AlignHCenter,
            'right': Qt.AlignmentFlag.AlignRight
        }
        align_map_v = {
            'top': Qt.AlignmentFlag.AlignTop,
            'middle': Qt.AlignmentFlag.AlignVCenter,
            'bottom': Qt.AlignmentFlag.AlignBottom
        }
        label.setAlignment(
            align_map_h.get(halign, Qt.AlignmentFlag.AlignLeft) |
            align_map_v.get(valign, Qt.AlignmentFlag.AlignVCenter)
        )
        return label

    def create_chinese_button(text, **kwargs):
        bg_color = kwargs.pop('bg_color', BG_CARD)
        text_color = kwargs.pop('text_color', TEXT_PRIMARY)
        radius = kwargs.pop('radius', RADIUS_MD)
        font_size = kwargs.pop('font_size', 12)
        height = kwargs.pop('height', 32)
        btn = QPushButton(str(text), **kwargs)
        font = QFont(DEFAULT_FONT, font_size)
        btn.setFont(font)
        btn.setFixedHeight(height)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg_color};
                color: {text_color};
                border: none;
                border-radius: {radius}px;
                padding: 4px 16px;
            }}
            QPushButton:hover {{
                background-color: {ACCENT_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: {ACCENT};
            }}
        """)
        return btn

    def create_card(**kwargs):
        padding = kwargs.pop('padding', SPACING_MD)
        radius = kwargs.pop('radius', RADIUS_LG)
        bg_color = kwargs.pop('bg_color', BG_CARD)
        orientation = kwargs.pop('orientation', 'vertical')
        card = QFrame(**kwargs)
        card.setProperty("class", "card")
        if orientation == 'horizontal':
            layout = QHBoxLayout(card)
        else:
            layout = QVBoxLayout(card)
        layout.setContentsMargins(padding, padding, padding, padding)
        layout.setSpacing(SPACING_SM)
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {bg_color};
                border: 1px solid {BORDER};
                border-radius: {radius}px;
            }}
        """)
        return card

    def create_divider():
        divider = QFrame()
        divider.setFrameShape(QFrame.Shape.HLine)
        divider.setFrameShadow(QFrame.Shadow.Plain)
        divider.setFixedHeight(1)
        divider.setStyleSheet(f"""
            QFrame {{
                background-color: {BORDER};
                border: none;
                max-height: 1px;
            }}
        """)
        return divider

    def create_section_header(text):
        return create_chinese_label(
            text, size=22, bold=True, color=TEXT_PRIMARY, halign='left'
        )

    def create_status_badge(text, color=ACCENT, bg_color=None):
        if bg_color is not None:
            color = bg_color
        badge = QLabel(f'  {str(text)}  ')
        font = QFont(DEFAULT_FONT, 12)
        badge.setFont(font)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(f"""
            QLabel {{
                background-color: {color};
                color: {TEXT_PRIMARY};
                border: none;
                border-radius: {RADIUS_SM}px;
                padding: {SPACING_XS}px {SPACING_SM}px;
            }}
        """)
        return badge

from activation_manager import (
    generate_codes, generate_custom_code, load_all_codes, get_code, set_active,
    delete_code, CODES_DIR, assign_trial_code, get_available_trial_count,
    generate_trial_codes
)
from git_sync import push_codes, pull_codes, _git_run, _get_push_url, BRANCH_NAME


# ============================================================
# 后台任务线程
# ============================================================
class WorkerThread(QThread):
    """通用后台工作线程"""
    finished = pyqtSignal(bool, str)

    def __init__(self, func, *args, **kwargs):
        super().__init__()
        self.func = func
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            result = self.func(*self.args, **self.kwargs)
            if isinstance(result, tuple) and len(result) == 2:
                self.finished.emit(result[0], result[1])
            else:
                self.finished.emit(True, str(result))
        except Exception as e:
            self.finished.emit(False, str(e))


# ============================================================
# 主窗口
# ============================================================
class DevToolkitWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("了然 - 开发者工具包")
        self.setWindowIcon(QIcon(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'icon.jpg')))
        self.setMinimumSize(960, 700)
        self.resize(1100, 780)

        self._current_codes = []  # 当前加载的激活码列表
        self._not_pushed = set()  # 本地新建、尚未推送到远程的激活码集合
        self._filter_type = "all"  # 当前筛选类型
        self._displayed_codes = []  # 当前表格中显示的激活码列表（过滤后）
        self._push_pulse_count = 0  # 推送按钮脉冲动画计数器
        self._operation_records = []  # 本地操作记录（不上云）

        self._init_ui()

        # 加载历史操作记录
        self._load_operation_records()
        # 将历史记录回放到日志区域
        for record in self._operation_records[-100:]:
            time_str = record.get('time', '')[:19].replace('T', ' ')[11:]
            action = record.get('action', '')
            detail = record.get('detail', '')
            if detail:
                self._account_log.append(f'[{time_str}] {action} | {detail}')
            else:
                self._account_log.append(f'[{time_str}] {action}')

        self._load_all_codes()
        self._refresh_table()

    # ---- UI 初始化 ----

    def _init_ui(self):
        """构建完整界面"""
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(12)

        # ---- 标题区 ----
        title_bar = QHBoxLayout()
        title_bar.setSpacing(12)

        title_label = create_chinese_label(
            "了然 - 开发者工具包",
            size=26, bold=True,
            color=TEXT_PRIMARY,
            halign='left', valign='middle'
        )
        title_bar.addWidget(title_label)

        title_bar.addStretch()

        # 统计信息
        self._stats_label = create_chinese_label(
            "", size=13, color=TEXT_SECONDARY,
            halign='right', valign='middle'
        )
        title_bar.addWidget(self._stats_label)

        main_layout.addLayout(title_bar)
        main_layout.addWidget(create_divider())

        # ---- Tab 区域 ----
        tabs = QTabWidget()
        tabs.setStyleSheet(f"""
            QTabWidget::pane {{
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                background-color: {BG_PRIMARY};
                padding: 12px;
            }}
            QTabBar::tab {{
                background-color: {BG_SECONDARY};
                color: {TEXT_SECONDARY};
                border: 1px solid {BORDER};
                border-bottom: none;
                border-top-left-radius: {RADIUS_SM}px;
                border-top-right-radius: {RADIUS_SM}px;
                padding: 10px 24px;
                font-size: 14px;
                font-weight: bold;
            }}
            QTabBar::tab:selected {{
                background-color: {BG_CARD};
                color: {TEXT_PRIMARY};
                border-bottom: 2px solid {ACCENT};
            }}
            QTabBar::tab:hover {{
                background-color: {BG_CARD};
                color: {TEXT_PRIMARY};
            }}
        """)

        # Tab 1: 激活码管理
        codes_tab = QWidget()
        codes_layout = QVBoxLayout(codes_tab)
        codes_layout.setContentsMargins(12, 12, 12, 12)
        codes_layout.setSpacing(12)

        # ---- 操作按钮区 ----
        ops_layout = QHBoxLayout()
        ops_layout.setSpacing(8)

        self._btn_generate = create_chinese_button(
            "批量生成", bg_color=ACCENT, font_size=13, height=38
        )
        self._btn_generate.clicked.connect(self._on_generate)
        ops_layout.addWidget(self._btn_generate)

        self._btn_generate_trial = create_chinese_button(
            "生成试用码", bg_color="#FF9800", font_size=13, height=38
        )
        self._btn_generate_trial.clicked.connect(self._on_generate_trial)
        ops_layout.addWidget(self._btn_generate_trial)

        self._btn_custom = create_chinese_button(
            "自定义生成", bg_color="#9C27B0", font_size=13, height=38
        )
        self._btn_custom.clicked.connect(self._on_generate_custom)
        ops_layout.addWidget(self._btn_custom)

        self._btn_refresh = create_chinese_button(
            "刷新列表", font_size=13, height=38
        )
        self._btn_refresh.clicked.connect(self._on_refresh)
        ops_layout.addWidget(self._btn_refresh)

        ops_layout.addStretch()

        # Git 同步按钮
        self._btn_push = create_chinese_button(
            "推送到 GitCode", bg_color=SUCCESS, font_size=13, height=38
        )
        self._btn_push.clicked.connect(self._on_push)
        ops_layout.addWidget(self._btn_push)

        self._btn_pull = create_chinese_button(
            "拉取远程激活码", bg_color=WARNING, font_size=13, height=38
        )
        self._btn_pull.clicked.connect(self._on_pull)
        ops_layout.addWidget(self._btn_pull)

        # 日志仓库管理按钮
        self._btn_logs = create_chinese_button(
            "日志仓库管理", bg_color=ACCENT_LIGHT, font_size=13, height=38
        )
        self._btn_logs.clicked.connect(self._on_log_repo)
        ops_layout.addWidget(self._btn_logs)

        codes_layout.addLayout(ops_layout)

        # ---- 同步状态标签 ----
        self._sync_status_label = create_chinese_label(
            "", size=12, color=TEXT_SECONDARY, halign='left'
        )
        self._sync_status_label.setVisible(False)
        codes_layout.addWidget(self._sync_status_label)

        # ---- 搜索栏 ----
        search_layout = QHBoxLayout()
        search_layout.setSpacing(8)

        search_label = create_chinese_label(
            "搜索激活码:", size=13, color=TEXT_SECONDARY
        )
        search_layout.addWidget(search_label)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("搜索(激活码/指纹/设备名), 支持 *? 通配符")
        self._search_input.setFixedHeight(36)
        self._search_input.textChanged.connect(self._on_search)
        self._search_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 6px 12px;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border: 1px solid {ACCENT};
            }}
        """)
        search_layout.addWidget(self._search_input, 1)

        # 筛选下拉框
        filter_label = create_chinese_label(
            "筛选:", size=13, color=TEXT_SECONDARY
        )
        search_layout.addWidget(filter_label)

        self._filter_combo = QComboBox()
        self._filter_combo.addItems(["全部", "可用", "已启用", "已禁用", "已使用", "未使用", "未推送", "试用码", "正式码"])
        self._filter_combo.setFixedHeight(36)
        self._filter_combo.setMinimumWidth(90)
        self._filter_combo.setStyleSheet(f"""
            QComboBox {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 4px 10px;
                font-size: 13px;
            }}
            QComboBox:hover {{
                border: 1px solid {ACCENT_LIGHT};
            }}
            QComboBox:focus {{
                border: 1px solid {ACCENT};
            }}
            QComboBox::drop-down {{
                subcontrol-origin: padding;
                subcontrol-position: top right;
                width: 24px;
                border-left: 1px solid {BORDER};
                border-top-right-radius: {RADIUS_MD}px;
                border-bottom-right-radius: {RADIUS_MD}px;
            }}
            QComboBox QAbstractItemView {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                selection-background-color: {ACCENT};
                selection-color: {TEXT_PRIMARY};
                outline: none;
            }}
        """)
        self._filter_combo.currentIndexChanged.connect(self._on_filter_changed)
        search_layout.addWidget(self._filter_combo)

        self._btn_search_clear = create_chinese_button(
            "清除", font_size=12, height=34
        )
        self._btn_search_clear.clicked.connect(self._on_clear_search)
        search_layout.addWidget(self._btn_search_clear)

        codes_layout.addLayout(search_layout)

        # ---- 表格区 ----
        self._table = QTableWidget()
        self._table.setColumnCount(10)
        self._table.setHorizontalHeaderLabels([
            "", "激活码", "类型", "状态", "是否已使用", "描述", "设备名",
            "激活时间", "过期时间", "创建时间"
        ])
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)

        # 列宽
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(8, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(9, QHeaderView.ResizeMode.Interactive)
        self._table.setColumnWidth(0, 36)
        self._table.setColumnWidth(1, 100)
        self._table.setColumnWidth(2, 70)
        self._table.setColumnWidth(3, 80)
        self._table.setColumnWidth(4, 90)
        self._table.setColumnWidth(6, 140)
        self._table.setColumnWidth(7, 160)
        self._table.setColumnWidth(8, 160)
        self._table.setColumnWidth(9, 160)

        # 表格样式
        self._table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_LG}px;
                gridline-color: transparent;
                font-size: 13px;
                padding: 4px;
            }}
            QTableWidget::item {{
                padding: 8px 6px;
                border-bottom: 1px solid {BORDER};
            }}
            QTableWidget::item:alternate {{
                background-color: {BG_SECONDARY};
            }}
            QTableWidget::item:selected {{
                background-color: {ACCENT};
                color: {TEXT_PRIMARY};
            }}
            QHeaderView::section {{
                background-color: {BG_CARD};
                color: {TEXT_SECONDARY};
                border: none;
                border-bottom: 2px solid {BORDER};
                padding: 10px 8px;
                font-size: 13px;
                font-weight: bold;
            }}
            QScrollBar:vertical {{
                background: {BG_PRIMARY};
                width: 8px;
                border: none;
            }}
            QScrollBar::handle:vertical {{
                background: {BORDER};
                border-radius: 4px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {ACCENT};
            }}
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)

        # 双击查看详情
        self._table.cellDoubleClicked.connect(self._on_row_double_clicked)

        codes_layout.addWidget(self._table, 1)

        # ---- 底部操作区 ----
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(8)

        # 全选/取消全选/反选
        self._btn_select_all = create_chinese_button(
            "全选", font_size=12, height=34
        )
        self._btn_select_all.clicked.connect(lambda: self._code_select_all(True))
        bottom_layout.addWidget(self._btn_select_all)

        self._btn_deselect_all = create_chinese_button(
            "取消全选", font_size=12, height=34
        )
        self._btn_deselect_all.clicked.connect(lambda: self._code_select_all(False))
        bottom_layout.addWidget(self._btn_deselect_all)

        self._btn_invert_select = create_chinese_button(
            "反选", font_size=12, height=34
        )
        self._btn_invert_select.clicked.connect(self._code_invert_selection)
        bottom_layout.addWidget(self._btn_invert_select)

        # 分隔
        sep = QLabel('  ')
        sep.setFixedWidth(8)
        bottom_layout.addWidget(sep)

        self._btn_toggle = create_chinese_button(
            "启用/停用", font_size=13, height=38
        )
        self._btn_toggle.clicked.connect(self._on_toggle_active)
        bottom_layout.addWidget(self._btn_toggle)

        self._btn_detail = create_chinese_button(
            "查看详情", font_size=13, height=38
        )
        self._btn_detail.clicked.connect(self._on_view_detail)
        bottom_layout.addWidget(self._btn_detail)

        self._btn_renew = create_chinese_button(
            "续期", bg_color="#FF9800", font_size=13, height=36
        )
        self._btn_renew.clicked.connect(self._on_renew)
        bottom_layout.addWidget(self._btn_renew)

        self._btn_deactivate_trial = create_chinese_button(
            "停用试用", bg_color=ERROR, font_size=13, height=36
        )
        self._btn_deactivate_trial.clicked.connect(self._on_deactivate_trial)
        bottom_layout.addWidget(self._btn_deactivate_trial)

        self._btn_convert = create_chinese_button(
            "转正式", bg_color="#4CAF50", font_size=13, height=36
        )
        self._btn_convert.clicked.connect(self._convert_to_formal)
        bottom_layout.addWidget(self._btn_convert)

        self._btn_delete = create_chinese_button(
            "删除激活码", bg_color=ERROR, font_size=13, height=38
        )
        self._btn_delete.clicked.connect(self._on_delete)
        bottom_layout.addWidget(self._btn_delete)

        bottom_layout.addStretch()

        # 路径显示
        path_label = create_chinese_label(
            f"codes 目录: {CODES_DIR}", size=11,
            color=TEXT_MUTED, halign='right'
        )
        bottom_layout.addWidget(path_label)

        codes_layout.addLayout(bottom_layout)

        tabs.addTab(codes_tab, '激活码管理')

        # Tab 2: 版本控制
        version_tab = self._create_version_control_tab()
        tabs.addTab(version_tab, '版本控制')

        # Tab 3: 账户与数据
        account_tab = self._create_account_tab()
        tabs.addTab(account_tab, '账户与数据')

        # Tab 4: 日志仓库
        log_tab = self._create_log_tab()
        tabs.addTab(log_tab, '日志仓库')

        main_layout.addWidget(tabs)

    # ---- 版本控制 Tab ----

    def _create_version_control_tab(self):
        from PyQt6.QtWidgets import (
            QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
            QPushButton, QTextEdit, QComboBox, QMessageBox, QFormLayout
        )
        from utils.font_helpers import (
            BG_CARD, ACCENT, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
            BORDER, RADIUS_MD, get_font,
            create_chinese_label as create_label, create_card,
        )
        import os
        import hashlib

        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 16, 24, 16)

        # 说明
        layout.addWidget(create_label(
            '版本控制：配置版本信息、打包上传更新包。',
            size=12, color=TEXT_MUTED
        ))

        # ---- 版本信息表单 ----
        version_container = QWidget()
        form = QFormLayout(version_container)
        form.setSpacing(8)
        form.setContentsMargins(0, 0, 0, 0)

        self._vc_version_input = QLineEdit(config.VERSION)
        form.addRow('版本号:', self._vc_version_input)

        self._vc_status_combo = QComboBox()
        self._vc_status_combo.addItems(['release', 'beta', 'deprecated', 'disabled'])
        form.addRow('状态:', self._vc_status_combo)

        download_row = QHBoxLayout()
        self._vc_download_url = QLineEdit()
        self._vc_download_url.setPlaceholderText('下载链接（或选择zip文件自动上传）')
        self._btn_select_zip = QPushButton('选择zip')
        self._btn_select_zip.setFixedWidth(80)
        self._btn_select_zip.clicked.connect(self._vc_select_zip)
        download_row.addWidget(self._vc_download_url)
        download_row.addWidget(self._btn_select_zip)
        form.addRow('下载链接:', download_row)

        self._vc_backup_url = QLineEdit()
        self._vc_backup_url.setPlaceholderText('备用下载链接')
        form.addRow('备用链接:', self._vc_backup_url)

        self._vc_release_notes = QTextEdit()
        self._vc_release_notes.setPlaceholderText('更新说明...')
        self._vc_release_notes.setMaximumHeight(80)
        form.addRow('更新说明:', self._vc_release_notes)

        self._vc_force_update = QComboBox()
        self._vc_force_update.addItems(['否', '是'])
        form.addRow('强制更新:', self._vc_force_update)

        self._vc_min_version = QLineEdit('0.0.0')
        form.addRow('最低版本:', self._vc_min_version)

        self._vc_hash_input = QLineEdit()
        self._vc_hash_input.setPlaceholderText('SHA-256（打包后自动生成）')
        form.addRow('SHA-256:', self._vc_hash_input)

        layout.addWidget(version_container)

        # ---- 操作按钮行 ----
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        load_btn = QPushButton('加载配置')
        load_btn.clicked.connect(self._vc_load_config)
        btn_row.addWidget(load_btn)

        save_btn = QPushButton('保存')
        save_btn.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        save_btn.clicked.connect(self._vc_save_and_publish)
        btn_row.addWidget(save_btn)

        push_btn = QPushButton('推送到远程')
        push_btn.setStyleSheet(f'background-color: {ACCENT}; color: white; border: none; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        push_btn.clicked.connect(self._vc_push_remote)
        btn_row.addWidget(push_btn)

        btn_row.addStretch()
        layout.addLayout(btn_row)

        # ---- 打包区域 ----
        pack_row = QHBoxLayout()
        pack_row.setSpacing(8)

        self._pack_source_path = QLineEdit()
        self._pack_source_path.setPlaceholderText('PyInstaller 打包输出目录（如 dist\\Liaoran）')
        pack_row.addWidget(self._pack_source_path)

        btn_browse = QPushButton('浏览')
        btn_browse.setFixedWidth(60)
        btn_browse.clicked.connect(self._pack_browse_folder)
        pack_row.addWidget(btn_browse)

        btn_pack = QPushButton('压缩')
        btn_pack.setStyleSheet(f'background-color: #fab387; color: #1e1e2e; border: none; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_pack.clicked.connect(self._pack_and_fill)
        pack_row.addWidget(btn_pack)

        btn_auto = QPushButton('启动 auto-py-to-exe')
        btn_auto.setStyleSheet(f'background-color: #FF6B6B; color: white; border: none; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_auto.clicked.connect(self._vc_launch_auto_py2exe)
        pack_row.addWidget(btn_auto)

        layout.addLayout(pack_row)

        # ---- 打包日志 ----
        self._pack_log = QTextEdit()
        self._pack_log.setReadOnly(True)
        self._pack_log.setMaximumHeight(80)
        layout.addWidget(self._pack_log)

        layout.addStretch()

        # 加载当前配置
        self._vc_load_config()

        return tab

    def _vc_load_config(self):
        """加载当前 version.json 配置"""
        try:
            updater_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'updater')
            version_path = os.path.join(updater_dir, 'version.json')
            if os.path.exists(version_path):
                with open(version_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                self._vc_version_input.setText(data.get('version', config.VERSION))
                status = data.get('status', 'release')
                status_map = {'release': 0, 'beta': 1, 'deprecated': 2, 'disabled': 3}
                self._vc_status_combo.setCurrentIndex(status_map.get(status, 0))
                self._vc_download_url.setText(data.get('download_url', ''))
                self._vc_backup_url.setText(data.get('download_url_backup', ''))
                self._vc_release_notes.setPlainText(data.get('release_notes', ''))
                self._vc_force_update.setCurrentIndex(1 if data.get('force_update', False) else 0)
                self._vc_min_version.setText(data.get('min_version', '0.0.0'))
                self._vc_hash_input.setText(data.get('package_hash', ''))
        except Exception as e:
            QMessageBox.warning(self, '加载失败', f'无法加载当前配置: {type(e).__name__}')

    def _vc_save_and_publish(self):
        """保存 version.json 到本地"""
        try:
            updater_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'updater')
            version_path = os.path.join(updater_dir, 'version.json')

            status_map = {0: 'release', 1: 'beta', 2: 'deprecated', 3: 'disabled'}
            data = {
                'version': self._vc_version_input.text().strip() or config.VERSION,
                'status': status_map.get(self._vc_status_combo.currentIndex(), 'release'),
                'download_url': self._vc_download_url.text().strip(),
                'download_url_backup': self._vc_backup_url.text().strip(),
                'package_hash': self._vc_hash_input.text().strip(),
                'package_size': 0,
                'release_notes': self._vc_release_notes.toPlainText().strip(),
                'force_update': self._vc_force_update.currentIndex() == 1,
                'min_version': self._vc_min_version.text().strip() or '0.0.0',
                'deprecated_versions': [],
            }

            os.makedirs(os.path.dirname(version_path), exist_ok=True)
            with open(version_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

            status_text = status_map.get(self._vc_status_combo.currentIndex(), 'release')
            QMessageBox.information(self, '发布成功',
                f'版本 {data["version"]} ({status_text}) 已保存到 version.json')
        except Exception as e:
            QMessageBox.critical(self, '保存失败', f'保存配置时出错: {type(e).__name__}')

    def _vc_push_remote(self):
        """将 version.json 推送到 GitCode updater 分支"""
        _started = False
        try:
            reply = QMessageBox.question(
                self, '确认推送',
                '确定要将 version.json 推送到 GitCode updater 分支吗？\n'
                '这将影响所有用户的自动更新检测。',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

            self._btn_push_vc.setEnabled(False)
            self._btn_push_vc.setText('推送中...')
            _started = True

            import tempfile
            import shutil
            import subprocess

            updater_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'updater')
            version_path = os.path.join(updater_dir, 'version.json')

            if not os.path.exists(version_path):
                QMessageBox.warning(self, '错误', 'version.json 不存在，请先保存')
                return

            # 使用临时目录推送
            temp_dir = tempfile.mkdtemp(prefix='liaoran_updater_')
            try:
                # 克隆 updater 分支
                try:
                    import remote_config as _rc
                    _push_url = getattr(_rc, 'REMOTE_SSH_URL', '') or getattr(_rc, 'REMOTE_URL', '')
                except Exception:
                    _push_url = ''
                if not _push_url:
                    QMessageBox.warning(self, '错误', '未配置远程仓库地址，请先配置 remote_config.py')
                    return

                result = subprocess.run(
                    ['git', 'clone', '--depth', '1', '--branch', 'updater', '--single-branch',
                     _push_url, temp_dir],
                    capture_output=True, text=True, timeout=30
                )

                if result.returncode != 0:
                    # updater 分支不存在，初始化
                    subprocess.run(['git', 'init'], cwd=temp_dir, capture_output=True)
                    subprocess.run(['git', 'remote', 'add', 'origin', _push_url],
                                   cwd=temp_dir, capture_output=True)

                # 复制 version.json
                shutil.copy2(version_path, os.path.join(temp_dir, 'version.json'))

                # 提交并推送
                subprocess.run(['git', 'config', 'user.name', 'Liaoran Bot'], cwd=temp_dir, capture_output=True)
                subprocess.run(['git', 'config', 'user.email', 'bot@liaoran.local'], cwd=temp_dir, capture_output=True)
                subprocess.run(['git', 'add', 'version.json'], cwd=temp_dir, capture_output=True)

                status = subprocess.run(['git', 'status', '--porcelain'], cwd=temp_dir, capture_output=True, text=True)
                if status.stdout.strip():
                    subprocess.run(['git', 'commit', '-m', 'release: update version.json'],
                        cwd=temp_dir, capture_output=True)
                    push_result = subprocess.run(
                        ['git', 'push', 'origin', 'HEAD:updater'],
                        cwd=temp_dir, capture_output=True, text=True, timeout=30
                    )
                    if push_result.returncode == 0:
                        QMessageBox.information(self, '推送成功', 'version.json 已推送到 updater 分支')
                    else:
                        QMessageBox.critical(self, '推送失败', push_result.stderr or '未知错误')
                else:
                    QMessageBox.information(self, '无变更', 'version.json 内容无变化')
            finally:
                shutil.rmtree(temp_dir, ignore_errors=True)
        except Exception as e:
            if _started:
                self._btn_push_vc.setEnabled(True)
                self._btn_push_vc.setText('推送到远程')
            QMessageBox.critical(self, '推送失败', f'推送时出错: {type(e).__name__}')
        finally:
            if _started:
                self._btn_push_vc.setEnabled(True)
                self._btn_push_vc.setText('推送到远程')

    # ---- zip上传 & auto-py-to-exe ----

    def _vc_select_zip(self):
        """选择zip包并上传到GitCode，自动生成下载链接"""
        from PyQt6.QtWidgets import QFileDialog
        import tempfile
        import shutil
        import subprocess
        import hashlib

        # 选择zip文件
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择更新包', '', 'ZIP文件 (*.zip)'
        )
        if not file_path:
            return

        # 确认上传
        reply = QMessageBox.question(
            self, '上传更新包',
            f'确定要将 {os.path.basename(file_path)} 上传到 GitCode updater 分支吗？\n'
            f'文件大小: {os.path.getsize(file_path) / 1024 / 1024:.1f} MB',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self._btn_select_zip.setEnabled(False)
        self._btn_select_zip.setText('上传中...')

        try:
            import remote_config as _rc
            push_url = getattr(_rc, 'REMOTE_SSH_URL', '') or getattr(_rc, 'REMOTE_URL', '')
            if not push_url:
                QMessageBox.warning(self, '错误', '未配置远程仓库地址')
                return

            temp_dir = tempfile.mkdtemp(prefix='liaoran_upload_')
            try:
                # 克隆或初始化 updater 分支
                result = subprocess.run(
                    ['git', 'clone', '--depth', '1', '--branch', 'updater', '--single-branch',
                     push_url, temp_dir],
                    capture_output=True, text=True, timeout=30
                )
                if result.returncode != 0:
                    subprocess.run(['git', 'init'], cwd=temp_dir, capture_output=True)
                    subprocess.run(['git', 'remote', 'add', 'origin', push_url],
                                   cwd=temp_dir, capture_output=True)

                # 创建 packages 目录
                packages_dir = os.path.join(temp_dir, 'packages')
                os.makedirs(packages_dir, exist_ok=True)

                # 检查文件大小，超过50MB自动分卷
                version = self._vc_version_input.text().strip() or config.VERSION
                zip_filename = f'Liaoran_v{version}.zip'
                dest_path = os.path.join(packages_dir, zip_filename)
                file_size = os.path.getsize(file_path)
                split_threshold = 50 * 1024 * 1024  # 50MB

                if file_size > split_threshold:
                    # 大文件自动分卷
                    from utils.split_pack import split_file
                    parts_info, _ = split_file(file_path, part_size=split_threshold, output_dir=packages_dir)
                    # 第一个分卷的文件名就是 zip_filename，已就位
                    # 后续分卷文件名如 zip_filename.part2, zip_filename.part3 ...
                    # 计算总文件SHA-256
                    sha256 = hashlib.sha256()
                    with open(file_path, 'rb') as f:
                        for chunk in iter(lambda: f.read(65536), b''):
                            sha256.update(chunk)
                    file_hash = sha256.hexdigest()
                    total_parts_count = len(parts_info)
                    self._btn_select_zip.setText(f'分卷上传中 ({total_parts_count}卷)...')
                else:
                    # 小文件直接复制
                    shutil.copy2(file_path, dest_path)
                    total_parts_count = 1
                    parts_info = None
                    # 计算文件大小和SHA-256
                    sha256 = hashlib.sha256()
                    with open(file_path, 'rb') as f:
                        for chunk in iter(lambda: f.read(65536), b''):
                            sha256.update(chunk)
                    file_hash = sha256.hexdigest()

                # 提交并推送
                subprocess.run(['git', 'config', 'user.name', 'Liaoran Bot'], cwd=temp_dir, capture_output=True)
                subprocess.run(['git', 'config', 'user.email', 'bot@liaoran.local'], cwd=temp_dir, capture_output=True)
                subprocess.run(['git', 'add', '.'], cwd=temp_dir, capture_output=True)

                status = subprocess.run(['git', 'status', '--porcelain'], cwd=temp_dir, capture_output=True, text=True)
                if status.stdout.strip():
                    subprocess.run(['git', 'commit', '-m', f'release: upload package v{version}'],
                        cwd=temp_dir, capture_output=True)
                    push_result = subprocess.run(
                        ['git', 'push', 'origin', 'HEAD:updater'],
                        cwd=temp_dir, capture_output=True, text=True, timeout=60
                    )
                    if push_result.returncode != 0:
                        QMessageBox.critical(self, '上传失败', push_result.stderr or '未知错误')
                        return

                # 生成下载链接
                download_url = f'https://gitcode.com/awic6688/Liaoran/raw/updater/packages/{zip_filename}'
                self._vc_download_url.setText(download_url)
                self._vc_hash_input.setText(file_hash)

                # 自动计算文件大小（MB）
                size_mb = file_size / 1024 / 1024

                QMessageBox.information(self, '上传成功',
                    f'更新包已上传\n\n'
                    f'下载链接: {download_url}\n'
                    f'文件大小: {size_mb:.1f} MB\n'
                    f'SHA-256: {file_hash[:16]}...\n'
                    f'分卷数: {total_parts_count}\n\n'
                    f'链接和哈希已自动填入，请保存并推送 version.json')
            finally:
                shutil.rmtree(temp_dir, ignore_errors=True)
        except Exception as e:
            QMessageBox.critical(self, '上传失败', f'上传时出错: {type(e).__name__}')
        finally:
            self._btn_select_zip.setEnabled(True)
            self._btn_select_zip.setText('选择文件')

    def _vc_launch_auto_py2exe(self):
        """启动 auto-py-to-exe 并读取 Packing_config.json"""
        import subprocess
        import sys

        try:
            # 检查是否已安装 auto-py-to-exe
            try:
                import auto_py_to_exe
            except ImportError:
                reply = QMessageBox.question(
                    self, '安装依赖',
                    'auto-py-to-exe 未安装，是否立即安装？',
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
                # 安装
                result = subprocess.run(
                    [sys.executable, '-m', 'pip', 'install', 'auto-py-to-exe'],
                    capture_output=True, text=True, timeout=120
                )
                if result.returncode != 0:
                    QMessageBox.critical(self, '安装失败', f'安装 auto-py-to-exe 失败:\n{result.stderr}')
                    return

            # 检查 Packing_config.json
            work_dir = os.getcwd()
            config_path = os.path.join(work_dir, 'Packing_config.json')
            config_args = []
            if os.path.exists(config_path):
                try:
                    with open(config_path, 'r', encoding='utf-8') as f:
                        pack_config = json.load(f)
                    # 从配置中提取常用参数
                    if 'path' in pack_config:
                        config_args = ['--', pack_config.get('path', '')]
                    QMessageBox.information(self, '配置已加载',
                        f'已读取 Packing_config.json\n\n'
                        f'配置内容: {json.dumps(pack_config, ensure_ascii=False, indent=2)[:200]}...')
                except Exception as e:
                    QMessageBox.warning(self, '配置读取失败',
                        f'读取 Packing_config.json 失败: {type(e).__name__}\n'
                        f'将使用默认配置启动。')
            else:
                reply = QMessageBox.question(
                    self, '未找到配置文件',
                    f'工作目录 {work_dir} 中未找到 Packing_config.json\n'
                    f'是否使用默认配置启动？',
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return

            # 启动 auto-py-to-exe
            if sys.platform == 'win32':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                subprocess.Popen(
                    [sys.executable, '-m', 'auto_py_to_exe'] + config_args,
                    startupinfo=startupinfo,
                    creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )
            else:
                subprocess.Popen(
                    [sys.executable, '-m', 'auto_py_to_exe'] + config_args,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )

            QMessageBox.information(self, '启动成功',
                'auto-py-to-exe 已启动\n\n'
                '提示：打包完成后，请将生成的 zip 包通过"选择文件"上传到 GitCode。')
        except Exception as e:
            QMessageBox.critical(self, '启动失败', f'启动 auto-py-to-exe 失败: {type(e).__name__}')

    def _pack_browse_folder(self):
        """浏览选择文件夹"""
        from PyQt6.QtWidgets import QFileDialog
        path = QFileDialog.getExistingDirectory(self, '选择项目根目录')
        if path:
            self._pack_source_path.setText(path)

    def _pack_detect_structure(self):
        """检测 PyInstaller 打包产物结构"""
        import os
        source = self._pack_source_path.text().strip()
        if not source or not os.path.isdir(source):
            self._pack_log.append('[错误] 请输入有效的文件夹路径')
            return

        # 检测 PyInstaller 打包产物特征
        exe_files = []
        dll_files = []
        resource_dirs = []
        py_files = []  # 可能有 .py 数据文件

        for fname in os.listdir(source):
            fpath = os.path.join(source, fname)
            lower = fname.lower()
            if lower.endswith('.exe'):
                exe_files.append(fname)
            elif lower.endswith('.dll') or lower.endswith('.so') or lower.endswith('.dylib'):
                dll_files.append(fname)
            elif lower.endswith('.pyd') or lower.endswith('.py'):
                py_files.append(fname)
            elif os.path.isdir(fpath):
                # 检测常见资源/依赖目录
                if fname in ('_internal', 'assets', 'resources', 'icons', 'data',
                             'templates', 'config', 'crypto', 'utils', 'ui', 'ai',
                             'charts', 'updater'):
                    resource_dirs.append(fname)
                else:
                    # 统计子文件数
                    sub_count = sum(1 for _ in os.listdir(fpath) if os.path.isfile(os.path.join(fpath, _)))
                    if sub_count > 0:
                        resource_dirs.append(f'{fname}/ ({sub_count}个文件)')

        msg_parts = []
        if exe_files:
            exe_info = ', '.join(exe_files[:3])
            if len(exe_files) > 3:
                exe_info += f' 等{len(exe_files)}个'
            msg_parts.append(f'可执行文件: {exe_info}')
        if dll_files:
            msg_parts.append(f'动态库: {len(dll_files)}个')
        if py_files:
            msg_parts.append(f'Python模块: {len(py_files)}个')
        if resource_dirs:
            shown = resource_dirs[:5]
            msg_parts.append(f'资源目录: {", ".join(shown)}{"..." if len(resource_dirs) > 5 else ""}')

        # 估算大小
        total_size = sum(
            os.path.getsize(os.path.join(dp, f))
            for dp, dn, fn in os.walk(source)
            for f in fn
        )
        msg_parts.append(f'预估大小: {total_size / 1024 / 1024:.1f} MB')

        self._pack_log.append('; '.join(msg_parts) if msg_parts else '未检测到打包产物')

    def _pack_and_fill(self):
        """压缩 PyInstaller 打包输出目录并填入版本控制"""
        import os
        import zipfile
        import hashlib
        from PyQt6.QtWidgets import QFileDialog, QMessageBox

        source = self._pack_source_path.text().strip()
        if not source or not os.path.isdir(source):
            QMessageBox.warning(self, '错误', '请输入有效的打包输出目录路径')
            return

        root_name = getattr(self, '_pack_root_name', None)
        if root_name is not None:
            root_name = root_name.text().strip() or 'Liaoran'
        else:
            root_name = 'Liaoran'
        self._pack_log.append(f'[{self._now()}] 开始压缩 PyInstaller 打包结果...')
        self._pack_log.append(f'打包输出目录: {source}')
        self._pack_log.append(f'压缩根目录名: {root_name}')

        # 排除列表（PyInstaller 打包产物不需要排除 .git 等源码目录）
        excludes = {'.git', '__pycache__', '.venv', 'venv', '.idea', '.vscode',
                     'node_modules', '.DS_Store', 'Thumbs.db',
                     # PyInstaller 调试产物
                     'build', 'spec', '__pycache__'}

        # 选择保存位置
        save_path, _ = QFileDialog.getSaveFileName(
            self, '保存压缩包',
            os.path.join(os.path.dirname(source), f'{root_name}.zip'),
            'ZIP文件 (*.zip)'
        )
        if not save_path:
            self._pack_log.append(f'[{self._now()}] 已取消')
            return

        # 压缩整个打包输出目录
        sha256 = hashlib.sha256()
        total_size = 0
        file_count = 0
        try:
            with zipfile.ZipFile(save_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                for dirpath, dirnames, filenames in os.walk(source):
                    # 过滤排除目录
                    dirnames[:] = [d for d in dirnames if d not in excludes and not d.startswith('.')]
                    for fname in filenames:
                        if fname.endswith('.pyc') or fname.startswith('.'):
                            continue
                        full_path = os.path.join(dirpath, fname)
                        if not os.path.isfile(full_path):
                            continue
                        # 相对路径：从 source 的父目录开始，使得压缩包内为 Liaoran/...
                        rel_path = os.path.relpath(full_path, os.path.dirname(source))
                        arc_name = os.path.join(root_name, rel_path)
                        zf.write(full_path, arc_name)
                        file_count += 1
                        fsize = os.path.getsize(full_path)
                        total_size += fsize
                        # 更新哈希
                        with open(full_path, 'rb') as f:
                            for chunk in iter(lambda: f.read(65536), b''):
                                sha256.update(chunk)

            file_hash = sha256.hexdigest()
            size_mb = total_size / 1024 / 1024

            self._pack_log.append(f'[{self._now()}] 压缩完成')
            self._pack_log.append(f'文件数量: {file_count} 个')
            self._pack_log.append(f'文件大小: {size_mb:.1f} MB')
            self._pack_log.append(f'SHA-256: {file_hash[:32]}...')
            self._pack_log.append(f'保存路径: {save_path}')

            # 填入版本控制的哈希
            if hasattr(self, '_vc_hash_input') and self._vc_hash_input:
                self._vc_hash_input.setText(file_hash)
                self._pack_log.append(f'[{self._now()}] 已自动填入版本控制哈希')

            # 检查是否需要分卷
            if size_mb > 50:
                self._pack_log.append(f'[{self._now()}] ⚠ 文件超过 50MB，建议使用分卷上传')

            QMessageBox.information(self, '压缩完成',
                f'压缩包已保存\n\n'
                f'文件数量: {file_count} 个\n'
                f'文件大小: {size_mb:.1f} MB\n'
                f'SHA-256: {file_hash[:16]}...\n\n'
                f'请通过版本控制的"选择文件"上传到 GitCode。')

        except Exception as e:
            self._pack_log.append(f'[{self._now()}] 压缩失败: {e}')
            QMessageBox.critical(self, '压缩失败', str(e))

    def _now(self):
        """返回当前时间字符串"""
        from datetime import datetime
        return datetime.now().strftime('%H:%M:%S')

    # ---- 账户与数据 Tab ----

    def _create_account_tab(self):
        """账户与数据管理 tab"""
        from PyQt6.QtWidgets import (
            QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
            QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox,
            QTextEdit, QFileDialog, QDialog, QFormLayout, QLineEdit,
            QComboBox, QAbstractItemView
        )
        from utils.font_helpers import (
            BG_CARD, ACCENT, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
            ERROR, BORDER, RADIUS_MD,
            create_chinese_label as create_label,
            create_card, create_section_header,
            SPACING_MD, SPACING_LG,
        )

        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(SPACING_LG)

        # 操作按钮行
        btn_row = QHBoxLayout()

        # 全选/取消全选/反选
        btn_select_all = QPushButton('全选')
        btn_select_all.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 12px; font-size: 12px;')
        btn_select_all.clicked.connect(lambda: self._user_select_all(True))
        btn_row.addWidget(btn_select_all)

        btn_deselect_all = QPushButton('取消全选')
        btn_deselect_all.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 12px; font-size: 12px;')
        btn_deselect_all.clicked.connect(lambda: self._user_select_all(False))
        btn_row.addWidget(btn_deselect_all)

        btn_invert = QPushButton('反选')
        btn_invert.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 12px; font-size: 12px;')
        btn_invert.clicked.connect(self._user_invert_selection)
        btn_row.addWidget(btn_invert)

        # 分隔
        sep = QLabel('  ')
        sep.setFixedWidth(6)
        btn_row.addWidget(sep)

        btn_refresh = QPushButton('刷新用户列表')
        btn_refresh.setStyleSheet(f'background-color: {ACCENT}; color: white; border: none; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_refresh.clicked.connect(self._account_refresh)
        btn_row.addWidget(btn_refresh)

        btn_password = QPushButton('密码重置')
        btn_password.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_password.clicked.connect(self._account_reset_password)
        btn_row.addWidget(btn_password)

        btn_freeze = QPushButton('冻结/解冻')
        btn_freeze.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_freeze.clicked.connect(self._account_toggle_freeze)
        btn_row.addWidget(btn_freeze)

        btn_deactivate = QPushButton('取消激活')
        btn_deactivate.setStyleSheet(f'background-color: #f38ba8; color: #1e1e2e; border: none; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_deactivate.clicked.connect(self._account_deactivate)
        btn_row.addWidget(btn_deactivate)

        btn_mark = QPushButton('标记')
        btn_mark.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_mark.clicked.connect(self._account_mark_user)
        btn_row.addWidget(btn_mark)

        btn_download = QPushButton('下载数据')
        btn_download.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_download.clicked.connect(self._account_download_data)
        btn_row.addWidget(btn_download)

        btn_authinfo = QPushButton('下载认证信息')
        btn_authinfo.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_authinfo.clicked.connect(self._account_download_auth)
        btn_row.addWidget(btn_authinfo)

        btn_send_msg = QPushButton('批量发送消息')
        btn_send_msg.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_send_msg.clicked.connect(self._account_send_message)
        btn_row.addWidget(btn_send_msg)

        layout.addLayout(btn_row)

        # 日志区域
        self._account_log = QTextEdit()
        self._account_log.setReadOnly(True)
        self._account_log.setMaximumHeight(120)
        layout.addWidget(self._account_log)

        # 用户表格
        self._account_table = QTableWidget(0, 9)
        self._account_table.setHorizontalHeaderLabels(
            ['', '用户名', '显示名', '状态', '激活码', '设备数', '标记', '注册时间', '未读消息']
        )
        self._account_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._account_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._account_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._account_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._account_table.verticalHeader().setVisible(False)
        layout.addWidget(self._account_table)

        # 数据读取器按钮
        reader_row = QHBoxLayout()
        btn_reader = QPushButton('数据读取器')
        btn_reader.setStyleSheet(f'background-color: #fab387; color: #1e1e2e; border: none; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_reader.clicked.connect(self._account_data_reader)
        reader_row.addWidget(btn_reader)
        reader_row.addStretch()
        layout.addLayout(reader_row)

        # 自动同步开关
        sync_row = QHBoxLayout()
        sync_row.addWidget(create_label('开机自动拉取:', size=12, color=TEXT_MUTED))
        self._auto_sync_check = QPushButton('后台自动同步（启动时）')
        self._auto_sync_check.setCheckable(True)
        self._auto_sync_check.setChecked(False)
        sync_row.addWidget(self._auto_sync_check)
        sync_row.addStretch()
        layout.addLayout(sync_row)

        layout.addStretch()
        return tab

    def _get_selected_username(self):
        """获取当前选中行对应的用户名（列1）"""
        row = self._account_table.currentRow()
        if row < 0:
            return None
        item = self._account_table.item(row, 1)
        return item.text() if item else None

    def _get_checked_usernames(self):
        """获取所有勾选的用户名列表"""
        usernames = []
        for row in range(self._account_table.rowCount()):
            item = self._account_table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                name_item = self._account_table.item(row, 1)
                if name_item:
                    usernames.append(name_item.text())
        return usernames

    def _user_select_all(self, checked):
        """用户表格全选/取消全选"""
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for row in range(self._account_table.rowCount()):
            item = self._account_table.item(row, 0)
            if item:
                item.setCheckState(state)

    def _user_invert_selection(self):
        """用户表格反选"""
        for row in range(self._account_table.rowCount()):
            item = self._account_table.item(row, 0)
            if item:
                new_state = (
                    Qt.CheckState.Unchecked
                    if item.checkState() == Qt.CheckState.Checked
                    else Qt.CheckState.Checked
                )
                item.setCheckState(new_state)

    def _account_refresh(self):
        """刷新用户列表"""
        from utils.sync_manager import sync_pull_all_files

        self._account_log.append(f'[{self._now()}] 正在拉取用户列表...')

        success, files_dict, source = sync_pull_all_files('users', repo_type='log')
        if not success:
            self._account_log.append(f'[{self._now()}] 拉取失败')
            return

        self._account_table.setRowCount(0)
        for fname, content in files_dict.items():
            if not fname.endswith('.json'):
                continue
            try:
                user = json.loads(content)
                row = self._account_table.rowCount()
                self._account_table.insertRow(row)

                # 复选框
                check_item = QTableWidgetItem()
                check_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
                check_item.setCheckState(Qt.CheckState.Unchecked)
                self._account_table.setItem(row, 0, check_item)

                self._account_table.setItem(row, 1, QTableWidgetItem(user.get('username', '')))
                self._account_table.setItem(row, 2, QTableWidgetItem(user.get('display_name', '')))
                self._account_table.setItem(row, 3, QTableWidgetItem(user.get('status', 'active')))
                self._account_table.setItem(row, 4, QTableWidgetItem(user.get('activation_code', '')))
                self._account_table.setItem(row, 5, QTableWidgetItem(str(len(user.get('devices', [])))))
                self._account_table.setItem(row, 6, QTableWidgetItem('是' if user.get('marked', False) else ''))
                self._account_table.setItem(row, 7, QTableWidgetItem(
                    user.get('created_at', '')[:10] if user.get('created_at') else ''
                ))
                msgs = user.get('messages', [])
                unread = sum(1 for m in msgs if not m.get('read', False))
                total = len(msgs)
                self._account_table.setItem(row, 8, QTableWidgetItem(f'{unread}/{total}'))
            except Exception:
                pass

        self._account_log.append(f'[{self._now()}] 已加载 {self._account_table.rowCount()} 个用户（来源: {source}）')

    def _account_update_user(self, username, updates):
        """更新远程用户数据"""
        from utils.sync_manager import sync_pull_from_remote, sync_push_to_remote

        # 先拉取最新数据
        ok, content, source = sync_pull_from_remote('users', f'{username}.json', repo_type='log')
        if not ok or not content:
            return False, '用户不存在'

        try:
            user = json.loads(content)
        except (json.JSONDecodeError, TypeError, ValueError):
            QMessageBox.warning(self, '错误', '数据格式损坏，无法解析')
            return False, '数据格式损坏，无法解析'
        user.update(updates)
        user['updated_at'] = self._now_iso()

        # 推送
        files = {f'{username}.json': json.dumps(user, ensure_ascii=False, indent=2)}
        success, pushed, errors = sync_push_to_remote('users', files,
            f'admin: update user {username}', repo_type='log')

        if not success:
            return False, f'推送失败: {errors}'
        return True, '更新成功'

    def _account_reset_password(self):
        """重置用户密码"""
        username = self._get_selected_username()
        if not username:
            QMessageBox.warning(self, '提示', '请先选择一个用户')
            return

        from PyQt6.QtWidgets import QInputDialog
        pwd, ok = QInputDialog.getText(self, '密码重置',
            f'为用户 {username} 设置新密码:')
        if not ok or not pwd:
            return

        from utils.user_manager import UserManager
        from utils.sync_manager import sync_pull_from_remote, sync_push_to_remote

        ok_r, content, _ = sync_pull_from_remote('users', f'{username}.json', repo_type='log')
        if not ok_r:
            QMessageBox.warning(self, '错误', '无法拉取用户数据')
            return

        try:
            user = json.loads(content)
        except (json.JSONDecodeError, TypeError, ValueError):
            QMessageBox.warning(self, '错误', '数据格式损坏，无法解析')
            return
        user['password_hash'] = UserManager._hash_password(pwd)
        user['updated_at'] = self._now_iso()

        files = {f'{username}.json': json.dumps(user, ensure_ascii=False, indent=2)}
        success, _, errors = sync_push_to_remote('users', files, f'admin: reset password {username}', repo_type='log')

        if success:
            self._account_log.append(f'[{self._now()}] 已重置 {username} 的密码')
            QMessageBox.information(self, '成功', '密码已重置')
        else:
            QMessageBox.warning(self, '失败', f'推送失败: {errors}')

    def _account_toggle_freeze(self):
        """冻结/解冻账号"""
        username = self._get_selected_username()
        if not username:
            QMessageBox.warning(self, '提示', '请先选择一个用户')
            return

        from utils.sync_manager import sync_pull_from_remote, sync_push_to_remote

        ok, content, _ = sync_pull_from_remote('users', f'{username}.json', repo_type='log')
        if not ok:
            QMessageBox.warning(self, '错误', '无法拉取用户数据')
            return

        user = json.loads(content)
        current = user.get('status', 'active')
        new_status = 'frozen' if current == 'active' else 'active'
        user['status'] = new_status
        user['updated_at'] = self._now_iso()

        files = {f'{username}.json': json.dumps(user, ensure_ascii=False, indent=2)}
        success, _, errors = sync_push_to_remote('users', files, f'admin: {new_status} {username}', repo_type='log')

        if success:
            self._account_log.append(f'[{self._now()}] {username} 已{"冻结" if new_status == "frozen" else "解冻"}')
            self._account_refresh()
        else:
            QMessageBox.warning(self, '失败', f'推送失败: {errors}')

    def _account_deactivate(self):
        """取消激活码"""
        username = self._get_selected_username()
        if not username:
            QMessageBox.warning(self, '提示', '请先选择一个用户')
            return

        from utils.sync_manager import sync_pull_from_remote, sync_push_to_remote

        ok, content, _ = sync_pull_from_remote('users', f'{username}.json', repo_type='log')
        if not ok:
            QMessageBox.warning(self, '错误', '无法拉取用户数据')
            return

        try:
            user = json.loads(content)
        except (json.JSONDecodeError, TypeError, ValueError):
            QMessageBox.warning(self, '错误', '数据格式损坏，无法解析')
            return
        code = user.get('activation_code', '')
        if not code:
            QMessageBox.warning(self, '错误', '该用户无激活码')
            return

        reply = QMessageBox.question(self, '确认',
            f'确定要取消用户 {username} 的激活码 {code} 吗？\n'
            f'用户将无法继续使用正式版功能。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply != QMessageBox.StandardButton.Yes:
            return

        # 停用激活码
        ok_c, code_content, _ = sync_pull_from_remote('activation', f'{code}.json')
        if ok_c and code_content:
            try:
                code_data = json.loads(code_content)
            except (json.JSONDecodeError, TypeError, ValueError):
                QMessageBox.warning(self, '错误', '数据格式损坏，无法解析')
                return
            code_data['active'] = False
            code_files = {f'{code}.json': json.dumps(code_data, ensure_ascii=False, indent=2)}
            sync_push_to_remote('activation', code_files, f'admin: deactivate {code}')

        self._account_log.append(f'[{self._now()}] 已停用 {username} 的激活码 {code}')
        QMessageBox.information(self, '成功', f'激活码 {code} 已停用')

    def _account_mark_user(self):
        """标记用户"""
        username = self._get_selected_username()
        if not username:
            QMessageBox.warning(self, '提示', '请先选择一个用户')
            return

        from PyQt6.QtWidgets import QInputDialog
        reason, ok = QInputDialog.getText(self, '标记用户',
            f'输入标记原因（留空取消标记）:')
        if not ok:
            return

        from utils.sync_manager import sync_pull_from_remote, sync_push_to_remote

        ok_r, content, _ = sync_pull_from_remote('users', f'{username}.json', repo_type='log')
        if not ok_r:
            QMessageBox.warning(self, '错误', '无法拉取用户数据')
            return

        try:
            user = json.loads(content)
        except (json.JSONDecodeError, TypeError, ValueError):
            QMessageBox.warning(self, '错误', '数据格式损坏，无法解析')
            return
        if reason.strip():
            user['marked'] = True
            user['mark_reason'] = reason.strip()
        else:
            user['marked'] = False
            user['mark_reason'] = ''
        user['updated_at'] = self._now_iso()

        files = {f'{username}.json': json.dumps(user, ensure_ascii=False, indent=2)}
        success, _, errors = sync_push_to_remote('users', files, f'admin: mark {username}', repo_type='log')

        if success:
            self._account_log.append(f'[{self._now()}] 已标记 {username}')
            self._account_refresh()
        else:
            QMessageBox.warning(self, '失败', f'推送失败: {errors}')

    def _account_download_data(self):
        """下载并解密用户数据"""
        username = self._get_selected_username()
        if not username:
            QMessageBox.warning(self, '提示', '请先选择一个用户')
            return

        from utils.sync_manager import sync_pull_from_remote
        from PyQt6.QtWidgets import QFileDialog

        ok, content, _ = sync_pull_from_remote('users', f'{username}.json', repo_type='log')
        if not ok:
            QMessageBox.warning(self, '错误', '无法拉取用户数据')
            return

        # 选择保存位置
        path, _ = QFileDialog.getSaveFileName(
            self, '保存用户数据',
            f'{username}_data.json',
            'JSON文件 (*.json)'
        )
        if path:
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
            except (IOError, PermissionError) as e:
                QMessageBox.warning(self, '错误', f'保存失败: {e}')
                return
            self._account_log.append(f'[{self._now()}] 已下载 {username} 的数据到 {path}')

    def _account_download_auth(self):
        """下载认证信息"""
        username = self._get_selected_username()
        if not username:
            QMessageBox.warning(self, '提示', '请先选择一个用户')
            return

        from utils.sync_manager import sync_pull_from_remote
        from PyQt6.QtWidgets import QFileDialog

        ok, content, _ = sync_pull_from_remote('users', f'{username}.json', repo_type='log')
        if not ok:
            QMessageBox.warning(self, '错误', '无法拉取用户数据')
            return

        try:
            user = json.loads(content)
        except (json.JSONDecodeError, TypeError, ValueError):
            QMessageBox.warning(self, '错误', '数据格式损坏，无法解析')
            return
        auth_info = {
            'username': user.get('username'),
            'display_name': user.get('display_name'),
            'activation_code': user.get('activation_code'),
            'status': user.get('status'),
            'marked': user.get('marked'),
            'mark_reason': user.get('mark_reason'),
            'devices': user.get('devices', []),
            'security_question': {
                'question': user.get('security_question', {}).get('question', ''),
                'created_at': user.get('security_question', {}).get('created_at', ''),
            },
            'created_at': user.get('created_at'),
            'updated_at': user.get('updated_at'),
        }

        path, _ = QFileDialog.getSaveFileName(
            self, '保存认证信息',
            f'{username}_auth.json',
            'JSON文件 (*.json)'
        )
        if path:
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(auth_info, f, ensure_ascii=False, indent=2)
            except (IOError, PermissionError) as e:
                QMessageBox.warning(self, '错误', f'保存失败: {e}')
                return
            self._account_log.append(f'[{self._now()}] 已下载 {username} 的认证信息')

    def _account_data_reader(self):
        """数据读取器 - 打开JSON文件查看"""
        from PyQt6.QtWidgets import QFileDialog, QDialog, QTextBrowser, QVBoxLayout

        path, _ = QFileDialog.getOpenFileName(self, '选择数据文件', '', 'JSON文件 (*.json)')
        if not path:
            return

        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            dialog = QDialog(self)
            dialog.setWindowTitle(f'数据读取器 - {os.path.basename(path)}')
            dialog.resize(700, 500)

            layout = QVBoxLayout(dialog)
            browser = QTextBrowser()
            browser.setPlainText(json.dumps(data, ensure_ascii=False, indent=2))
            layout.addWidget(browser)

            dialog.exec()
        except Exception as e:
            QMessageBox.warning(self, '错误', f'读取失败: {e}')

    def _account_send_message(self):
        """向用户/设备/试用设备发送消息（支持批量）"""
        from PyQt6.QtWidgets import (
            QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
            QTextEdit, QPushButton, QComboBox, QCheckBox, QFileDialog,
            QListWidget, QListWidgetItem, QAbstractItemView,
        )
        from utils.font_helpers import ACCENT, BG_CARD, BORDER, RADIUS_MD, create_chinese_label as create_label
        import base64

        # 收集目标用户：勾选的 + 如果没勾选就用当前选中行
        target_users = self._get_checked_usernames()
        if not target_users:
            username = self._get_selected_username()
            if not username:
                QMessageBox.warning(self, '提示', '请先选择或勾选用户')
                return
            target_users = [username]

        is_batch = len(target_users) > 1

        dialog = QDialog(self)
        dialog.setWindowTitle(f'批量发送消息 ({len(target_users)} 个用户)' if is_batch else '发送消息')
        dialog.setFixedSize(520, 560)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        if is_batch:
            names_display = ', '.join(target_users[:5])
            if len(target_users) > 5:
                names_display += f' 等 {len(target_users)} 人'
            layout.addWidget(create_label(f'向 {names_display} 发送消息', size=14, bold=True))
        else:
            layout.addWidget(create_label(f'向 {target_users[0]} 发送消息', size=14, bold=True))
        
        # 消息类型
        type_row = QHBoxLayout()
        type_row.addWidget(create_label('消息类型:', size=12))
        type_combo = QComboBox()
        type_combo.addItems(['信息', '通知 - 普通', '通知 - 强制'])
        type_row.addWidget(type_combo)
        type_row.addStretch()
        layout.addLayout(type_row)
        
        # 目标类型
        target_row = QHBoxLayout()
        target_row.addWidget(create_label('发送给:', size=12))
        target_combo = QComboBox()
        target_combo.addItems(['用户（所有设备）', '指定设备', '试用设备'])
        target_row.addWidget(target_combo)
        target_row.addStretch()
        layout.addLayout(target_row)
        
        # 消息内容
        layout.addWidget(create_label('消息内容:', size=12))
        msg_input = QTextEdit()
        msg_input.setPlaceholderText('输入消息内容...')
        msg_input.setMinimumHeight(180)
        layout.addWidget(msg_input)
        
        # 图片列表
        layout.addWidget(create_label('插入图片（可选）:', size=12))
        image_list = QListWidget()
        image_list.setFixedHeight(80)
        image_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(image_list)
        
        # 图片操作按钮
        img_btn_row = QHBoxLayout()
        add_img_btn = QPushButton('添加图片')
        img_btn_row.addWidget(add_img_btn)
        remove_img_btn = QPushButton('移除选中')
        img_btn_row.addWidget(remove_img_btn)
        img_btn_row.addStretch()
        layout.addLayout(img_btn_row)
        
        # 存储图片数据
        image_data_list = []  # list of (filename, base64_data)
        
        def add_image():
            paths, _ = QFileDialog.getOpenFileNames(
                dialog, '选择图片', '', '图片文件 (*.png *.jpg *.jpeg *.gif *.bmp)'
            )
            for path in paths:
                try:
                    with open(path, 'rb') as f:
                        data = f.read()
                    if len(data) > 2 * 1024 * 1024:  # 单张图片最大 2MB
                        QMessageBox.warning(dialog, '提示', f'{os.path.basename(path)} 超过2MB，已跳过')
                        continue
                    fname = os.path.basename(path)
                    b64 = base64.b64encode(data).decode('ascii')
                    image_data_list.append((fname, b64))
                    QListWidgetItem(fname, image_list)
                except Exception as e:
                    QMessageBox.warning(dialog, '错误', f'{path} 读取失败: {e}')
        
        def remove_image():
            row = image_list.currentRow()
            if row >= 0 and row < len(image_data_list):
                image_list.takeItem(row)
                del image_data_list[row]
        
        add_img_btn.clicked.connect(add_image)
        remove_img_btn.clicked.connect(remove_image)
        
        # 按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel = QPushButton('取消')
        cancel.clicked.connect(dialog.reject)
        btn_row.addWidget(cancel)
        send = QPushButton('发送')
        send.setStyleSheet(f'background-color: {ACCENT}; color: white; border: none; border-radius: {RADIUS_MD}px; padding: 8px 20px;')
        send.clicked.connect(dialog.accept)
        btn_row.addWidget(send)
        layout.addLayout(btn_row)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            text = msg_input.toPlainText().strip()
            if not text:
                QMessageBox.warning(self, '提示', '消息内容不能为空')
                return

            # 解析消息类型
            type_text = type_combo.currentText()
            if type_text == '信息':
                msg_type = 'info'
                msg_subtype = ''
            elif type_text == '通知 - 普通':
                msg_type = 'notification'
                msg_subtype = 'regular'
            else:  # 通知 - 强制
                msg_type = 'notification'
                msg_subtype = 'mandatory'

            import json
            from utils.sync_manager import sync_pull_from_remote, sync_push_to_remote

            # 构建图片列表
            images = []
            for fname, b64 in image_data_list:
                images.append({
                    'filename': fname,
                    'data': b64,
                })

            success_count = 0
            fail_list = []
            now_str = self._now_iso()

            for username in target_users:
                try:
                    ok, content, _ = sync_pull_from_remote('users', f'{username}.json', repo_type='log')
                    if not ok:
                        fail_list.append(f'{username}(拉取失败)')
                        continue

                    try:
                        user = json.loads(content)
                    except (json.JSONDecodeError, TypeError, ValueError):
                        fail_list.append(f'{username}(数据格式损坏)')
                        continue

                    msg_entry = {
                        'text': text,
                        'sent_at': now_str,
                        'from': 'developer',
                        'target': target_combo.currentText(),
                        'type': msg_type,
                        'subtype': msg_subtype,
                        'read': False,
                        'images': images,
                    }

                    user.setdefault('messages', []).append(msg_entry)
                    user['updated_at'] = now_str

                    files = {f'{username}.json': json.dumps(user, ensure_ascii=False, indent=2)}
                    success, _, errors = sync_push_to_remote('users', files, f'msg: to {username}', repo_type='log')

                    if success:
                        success_count += 1
                    else:
                        fail_list.append(f'{username}(推送失败)')
                except Exception as e:
                    fail_list.append(f'{username}({e})')

            # 记录操作
            self._add_operation_record(
                f'批量发送{type_text}消息 {success_count}/{len(target_users)}',
                ', '.join(target_users)
            )

            if fail_list:
                result_text = f'成功发送 {success_count}/{len(target_users)} 个用户\n\n失败列表:\n' + '\n'.join(fail_list)
                QMessageBox.warning(self, '发送完成（部分失败）', result_text)
            else:
                QMessageBox.information(self, '发送成功',
                    f'已向 {success_count} 个用户发送{type_text}消息')

    def _now_iso(self):
        """返回ISO格式当前时间"""
        from datetime import datetime
        return datetime.now().isoformat()

    def _now(self):
        """返回当前时间字符串 HH:MM:SS"""
        from datetime import datetime
        return datetime.now().strftime('%H:%M:%S')

    def _add_operation_record(self, action, detail=''):
        """记录操作到操作记录列表和日志区域
        
        Args:
            action: 操作描述
            detail: 操作详情（可选）
        """
        record = {
            'time': self._now_iso(),
            'action': action,
            'detail': detail,
        }
        self._operation_records.append(record)
        # 同时写入日志区域
        if detail:
            self._account_log.append(f'[{self._now()}] {action} | {detail}')
        else:
            self._account_log.append(f'[{self._now()}] {action}')
        # 自动保存到本地文件
        self._save_operation_records()

    def _save_operation_records(self):
        """保存操作记录到本地文件（不上云）"""
        try:
            import appdirs
            data_dir = os.path.join(appdirs.user_data_dir('Liaoran'), 'dev_toolkit')
            os.makedirs(data_dir, exist_ok=True)
            record_file = os.path.join(data_dir, 'operation_records.json')
            with open(record_file, 'w', encoding='utf-8') as f:
                json.dump(self._operation_records[-500:], f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def _load_operation_records(self):
        """加载本地操作记录"""
        try:
            import appdirs
            data_dir = os.path.join(appdirs.user_data_dir('Liaoran'), 'dev_toolkit')
            record_file = os.path.join(data_dir, 'operation_records.json')
            if os.path.exists(record_file):
                with open(record_file, 'r', encoding='utf-8') as f:
                    self._operation_records = json.load(f)
        except Exception:
            self._operation_records = []

    # ---- 日志仓库 Tab ----

    def _create_log_tab(self):
        """日志仓库管理 tab"""
        from PyQt6.QtWidgets import (
            QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
            QTextEdit, QTableWidget, QTableWidgetItem, QHeaderView,
            QMessageBox, QDialog, QFileDialog
        )
        from utils.font_helpers import (
            BG_CARD, ACCENT, TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
            ERROR, BORDER, RADIUS_MD,
            create_chinese_label as create_label,
            create_card,
            SPACING_MD, SPACING_LG,
        )

        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(SPACING_LG)

        # 说明卡片
        info_card = create_card()
        info_layout = info_card.layout()
        info_layout.addWidget(create_label(
            '日志仓库管理：查看和拉取用户上传的日志文件。'
            '日志存储在独立仓库中。',
            size=12, color=TEXT_SECONDARY
        ))
        layout.addWidget(info_card)

        # 操作按钮行
        btn_row = QHBoxLayout()

        btn_pull_logs = QPushButton('拉取日志列表')
        btn_pull_logs.setStyleSheet(f'background-color: {ACCENT}; color: white; border: none; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_pull_logs.clicked.connect(self._log_pull_list)
        btn_row.addWidget(btn_pull_logs)

        btn_pull_feedback = QPushButton('拉取反馈列表')
        btn_pull_feedback.setStyleSheet(f'background-color: {BG_CARD}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_MD}px; padding: 8px 16px;')
        btn_pull_feedback.clicked.connect(self._log_pull_feedback)
        btn_row.addWidget(btn_pull_feedback)

        layout.addLayout(btn_row)

        # 日志区域
        self._log_repo_log = QTextEdit()
        self._log_repo_log.setReadOnly(True)
        self._log_repo_log.setMaximumHeight(120)
        layout.addWidget(self._log_repo_log)

        # 表格
        self._log_table = QTableWidget(0, 3)
        self._log_table.setHorizontalHeaderLabels(['文件名', '来源', '内容预览'])
        self._log_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self._log_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._log_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._log_table.verticalHeader().setVisible(False)
        layout.addWidget(self._log_table)

        layout.addStretch()
        return tab

    def _log_pull_list(self):
        """拉取日志文件列表（从日志仓库）"""
        from utils.sync_manager import sync_pull_log_repo
        import json

        self._log_repo_log.append(f'[{self._now()}] 正在连接日志仓库...')
        self._log_table.setRowCount(0)

        success, files_dict, source, empty_branches = sync_pull_log_repo()

        if not success:
            self._log_repo_log.append(f'[{self._now()}] 拉取失败：无法连接日志仓库或仓库未配置')
            return

        if not files_dict:
            if empty_branches:
                self._log_repo_log.append(f"[{self._now()}] 日志仓库存在但分支为空：{', '.join(empty_branches[:3])}")
            else:
                self._log_repo_log.append(f'[{self._now()}] 日志仓库为空（无设备分支）')
            return

        for key, content in files_dict.items():
            row = self._log_table.rowCount()
            self._log_table.insertRow(row)
            parts = key.split('/', 1)
            branch = parts[0] if parts else ''
            fname = parts[1] if len(parts) > 1 else key
            self._log_table.setItem(row, 0, QTableWidgetItem(fname))
            self._log_table.setItem(row, 1, QTableWidgetItem(f'{source}/{branch}'))
            preview = content[:200] if content else ''
            self._log_table.setItem(row, 2, QTableWidgetItem(preview))

        self._log_repo_log.append(f'[{self._now()}] 已加载 {self._log_table.rowCount()} 个日志文件（来源: {source}）')

    def _log_pull_feedback(self):
        """拉取反馈列表（从主仓库 feedback 分支）"""
        from utils.sync_manager import sync_pull_all_files
        import json

        self._log_repo_log.append(f'[{self._now()}] 正在连接反馈仓库...')
        self._log_table.setRowCount(0)

        success, files_dict, source = sync_pull_all_files('feedback')

        if not success:
            self._log_repo_log.append(f'[{self._now()}] 拉取失败：无法连接反馈分支或分支未创建')
            return

        if not files_dict:
            self._log_repo_log.append(f'[{self._now()}] feedback 分支存在但为空')
            return

        for fname, content in files_dict.items():
            row = self._log_table.rowCount()
            self._log_table.insertRow(row)

            try:
                data = json.loads(content)
                self._log_table.setItem(row, 0, QTableWidgetItem(fname))
                self._log_table.setItem(row, 1, QTableWidgetItem(
                    data.get('username', '') + ' (' + data.get('status', '') + ')'))
                self._log_table.setItem(row, 2, QTableWidgetItem(
                    data.get('text', '')[:200]))
            except Exception:
                self._log_table.setItem(row, 0, QTableWidgetItem(fname))
                self._log_table.setItem(row, 2, QTableWidgetItem(content[:200]))

        self._log_repo_log.append(f'[{self._now()}] 已加载 {self._log_table.rowCount()} 条反馈')

    # ---- 数据操作 ----

    def _load_all_codes(self):
        """加载所有本地激活码，并与远程对比标记未推送的激活码"""
        self._current_codes = load_all_codes()
        self._not_pushed = set()

        # 尝试获取远程激活码列表，对比出本地新建的
        _remote_url = _get_push_url()
        if not _remote_url:
            return

        try:
            tmp_dir = tempfile.mkdtemp(prefix='liaoran_sync_check_')
            try:
                ok, out, err = _git_run([
                    'clone', '--depth=1', '--branch', BRANCH_NAME,
                    '--single-branch', _remote_url, tmp_dir
                ], timeout=15)
                if ok:
                    remote_codes_dir = os.path.join(tmp_dir, 'dev_toolkit', 'codes')
                    if os.path.isdir(remote_codes_dir):
                        remote_codes = {
                            f[:-5] for f in os.listdir(remote_codes_dir)
                            if f.endswith('.json')
                        }
                        local_codes = {
                            c['code'] for c in self._current_codes
                            if isinstance(c, dict) and c.get('code')
                        }
                        self._not_pushed = local_codes - remote_codes
            finally:
                shutil.rmtree(tmp_dir, ignore_errors=True)
        except Exception as e:
            logging.getLogger(config.APP_NAME).warning(f"同步检查失败（不影响本地使用）: {e}")

    def _refresh_table(self, filter_text=None, filter_type=None):
        """刷新表格数据"""
        if filter_type is None:
            filter_type = self._filter_type

        # 根据筛选类型过滤
        if filter_type == "all":
            filtered = list(self._current_codes)
        elif filter_type == "available":
            # 可用：线上（非本地新建）、启用、未使用
            filtered = [
                c for c in self._current_codes
                if isinstance(c, dict)
                and c.get('active', True) is True
                and c.get('used', False) is False
                and c.get('code', '') not in self._not_pushed
            ]
        elif filter_type == "enabled":
            filtered = [
                c for c in self._current_codes
                if isinstance(c, dict) and c.get('active', True) is True
            ]
        elif filter_type == "disabled":
            filtered = [
                c for c in self._current_codes
                if isinstance(c, dict) and c.get('active', True) is False
            ]
        elif filter_type == "used":
            filtered = [
                c for c in self._current_codes
                if isinstance(c, dict) and c.get('used', False) is True
            ]
        elif filter_type == "unused":
            filtered = [
                c for c in self._current_codes
                if isinstance(c, dict) and c.get('used', False) is False
            ]
        elif filter_type == "not_pushed":
            filtered = [
                c for c in self._current_codes
                if isinstance(c, dict) and c.get('code', '') in self._not_pushed
            ]
        elif filter_type == "trial":
            filtered = [
                c for c in self._current_codes
                if isinstance(c, dict) and c.get('type') == 'trial'
            ]
        elif filter_type == "formal":
            filtered = [
                c for c in self._current_codes
                if isinstance(c, dict) and c.get('type') != 'trial'
            ]
        else:
            filtered = list(self._current_codes)

        # 文本搜索过滤（支持通配符: * 表示多字符，? 表示单字符）
        if filter_text:
            filter_text = filter_text.strip().upper()
            if filter_text:
                # 有通配符用 fnmatch，否则用子串匹配（兼容原有行为）
                if '*' in filter_text or '?' in filter_text:
                    filtered = [
                        c for c in filtered
                        if isinstance(c, dict)
                        and (
                            fnmatch.fnmatch((c.get('code') or '').upper(), filter_text)
                            or fnmatch.fnmatch((c.get('device_name') or '').upper(), filter_text)
                            or fnmatch.fnmatch((c.get('device_fingerprint') or '').upper(), filter_text)
                        )
                    ]
                else:
                    filtered = [
                        c for c in filtered
                        if isinstance(c, dict)
                        and (
                            filter_text in (c.get('code') or '').upper()
                            or filter_text in (c.get('device_name') or '').upper()
                            or filter_text in (c.get('device_fingerprint') or '').upper()
                        )
                    ]

        self._table.setRowCount(len(filtered))
        self._displayed_codes = filtered

        for row, code_data in enumerate(filtered):
            # 复选框
            check_item = QTableWidgetItem()
            check_item.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            check_item.setCheckState(Qt.CheckState.Unchecked)
            self._table.setItem(row, 0, check_item)

            # 激活码
            item = QTableWidgetItem(code_data.get('code', ''))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            font = QFont(DEFAULT_FONT, 14)
            font.setBold(True)
            item.setFont(font)
            item.setForeground(QColor(TEXT_PRIMARY))
            self._table.setItem(row, 1, item)

            # 类型
            code_type = code_data.get('type')
            if code_type == 'trial':
                type_text = "试用"
                type_color = "#FF9800"
            else:
                type_text = "正式"
                type_color = TEXT_MUTED
            item = QTableWidgetItem(type_text)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(type_color))
            self._table.setItem(row, 2, item)

            # 状态
            is_active = code_data.get('active', True)
            status_text = "启用" if is_active else "停用"
            status_color = SUCCESS if is_active else ERROR
            item = QTableWidgetItem(status_text)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(status_color))
            self._table.setItem(row, 3, item)

            # 是否已使用
            is_used = code_data.get('used', False)
            used_text = "是" if is_used else "否"
            used_color = WARNING if is_used else TEXT_MUTED
            item = QTableWidgetItem(used_text)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(used_color))
            self._table.setItem(row, 4, item)

            # 描述
            desc = code_data.get('description') or '-'
            item = QTableWidgetItem(str(desc))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(TEXT_MUTED))
            self._table.setItem(row, 5, item)

            # 设备名
            device = code_data.get('device_name') or '-'
            item = QTableWidgetItem(str(device))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(TEXT_SECONDARY))
            self._table.setItem(row, 6, item)

            # 激活时间
            activated_at = code_data.get('activated_at') or '-'
            if activated_at and activated_at != '-':
                try:
                    activated_at = activated_at[:16].replace('T', ' ')
                except Exception:
                    pass
            item = QTableWidgetItem(str(activated_at))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(TEXT_SECONDARY))
            self._table.setItem(row, 7, item)

            # 过期时间
            expires_at = code_data.get('expires_at') or '-'
            if expires_at and expires_at != '-':
                try:
                    expires_at = expires_at[:16].replace('T', ' ')
                except Exception:
                    pass
            item = QTableWidgetItem(str(expires_at))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(TEXT_SECONDARY))
            self._table.setItem(row, 8, item)

            # 创建时间
            created = code_data.get('created') or '-'
            if created and created != '-':
                try:
                    created = created[:16].replace('T', ' ')
                except Exception:
                    pass
            item = QTableWidgetItem(str(created))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(TEXT_SECONDARY))
            self._table.setItem(row, 9, item)

        self._update_stats()

    def _update_stats(self):
        """更新统计信息"""
        total = len(self._current_codes)
        active = sum(1 for c in self._current_codes if isinstance(c, dict) and c.get('active', True))
        inactive = total - active
        used = sum(1 for c in self._current_codes if isinstance(c, dict) and c.get('used', False))
        unused = total - used
        not_pushed = len(self._not_pushed)
        trial = sum(1 for c in self._current_codes if isinstance(c, dict) and c.get('type') == 'trial')
        formal = total - trial
        text = (
            f"总计: {total}  |  "
            f"启用: {active}  |  "
            f"停用: {inactive}  |  "
            f"已使用: {used}  |  "
            f"未使用: {unused}  |  "
            f"试用: {trial}  |  "
            f"正式: {formal}  |  "
            f"未推送: {not_pushed}"
        )
        self._stats_label.setText(text)

    def _get_selected_code(self):
        """获取当前选中行的激活码字符串（向后兼容，返回第一个选中项）"""
        row = self._table.currentRow()
        if row < 0 or row >= len(self._displayed_codes):
            return None
        return self._displayed_codes[row].get('code')

    def _get_checked_codes(self):
        """获取所有勾选的激活码列表"""
        codes = []
        for row in range(self._table.rowCount()):
            item = self._table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                if row < len(self._displayed_codes):
                    codes.append(self._displayed_codes[row].get('code'))
        return codes

    def _code_select_all(self, checked):
        """全选/取消全选"""
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for row in range(self._table.rowCount()):
            item = self._table.item(row, 0)
            if item:
                item.setCheckState(state)

    def _code_invert_selection(self):
        """反选"""
        for row in range(self._table.rowCount()):
            item = self._table.item(row, 0)
            if item:
                new_state = (
                    Qt.CheckState.Unchecked
                    if item.checkState() == Qt.CheckState.Checked
                    else Qt.CheckState.Checked
                )
                item.setCheckState(new_state)

    # ---- 事件处理 ----

    def closeEvent(self, event):
        """窗口关闭事件：等待后台 worker 线程完成，防止 QThread Destroyed 警告"""
        if hasattr(self, '_worker') and self._worker is not None and self._worker.isRunning():
            self._sync_status_label.setText("等待后台任务完成...")
            self._sync_status_label.setVisible(True)
            self._worker.wait(5000)  # 最多等待5秒
        event.accept()

    def _on_refresh(self):
        """刷新列表 - 重新从磁盘加载数据"""
        self._load_all_codes()
        self._refresh_table(filter_type=self._filter_type)

    def _on_generate(self):
        """批量生成激活码"""
        dialog = GenerateDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            count = dialog.spin_count.value()
            description = dialog._desc_input.text().strip()
            try:
                new_codes = generate_codes(count, description=description)
                if new_codes:
                    self._not_pushed.update(new_codes)
                    # 重新从磁盘加载以包含新生成的激活码
                    self._current_codes = load_all_codes()
                    self._refresh_table(filter_type=self._filter_type)
                    QMessageBox.information(
                        self, "生成成功",
                        f"成功生成 {len(new_codes)} 个激活码"
                    )
                else:
                    QMessageBox.warning(self, "生成失败", "未能生成任何激活码")
            except Exception as e:
                QMessageBox.critical(self, "生成失败", f"错误: {str(e)}")

    def _on_generate_custom(self):
        """自定义生成指定激活码"""
        dialog = CustomCodeDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            code = dialog._code_input.text().strip().upper()
            description = dialog._desc_input.text().strip()
            if len(code) != 5:
                QMessageBox.warning(self, "格式错误", "激活码必须为5位大写字母+数字")
                return
            try:
                if generate_custom_code(code, description=description):
                    self._not_pushed.add(code)
                    self._current_codes = load_all_codes()
                    self._refresh_table(filter_type=self._filter_type)
                    QMessageBox.information(
                        self, "生成成功",
                        f"成功生成激活码 {code}"
                    )
                else:
                    QMessageBox.warning(self, "已存在", f"激活码 {code} 已存在，请换一个")
            except Exception as e:
                QMessageBox.critical(self, "生成失败", f"错误: {str(e)}")

    def _on_toggle_active(self):
        """启用/停用激活码（支持批量）"""
        checked_codes = self._get_checked_codes()
        if not checked_codes:
            code = self._get_selected_code()
            if not code:
                QMessageBox.warning(self, "提示", "请先选择或勾选激活码")
                return
            checked_codes = [code]

        # 判断操作：以第一个的状态为准
        first_code_data = get_code(checked_codes[0])
        if not first_code_data:
            QMessageBox.warning(self, "错误", f"未找到激活码 {checked_codes[0]}")
            return
        new_active = not first_code_data.get('active', True)
        action = "启用" if new_active else "停用"

        reply = QMessageBox.question(
            self, "确认操作",
            f"确定要{action} {len(checked_codes)} 个激活码吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            success_count = 0
            for code in checked_codes:
                if set_active(code, new_active):
                    success_count += 1
                else:
                    self._account_log.append(f'[{self._now()}] {action}失败: {code}')
            self._current_codes = load_all_codes()
            self._refresh_table(self._search_input.text(), self._filter_type)
            self._add_operation_record(
                f'批量{action} {success_count}/{len(checked_codes)} 个激活码',
                ', '.join(checked_codes)
            )
            QMessageBox.information(self, "操作完成",
                f"成功{action} {success_count}/{len(checked_codes)} 个激活码")

    def _on_delete(self):
        """删除激活码（支持批量）"""
        checked_codes = self._get_checked_codes()
        if not checked_codes:
            code = self._get_selected_code()
            if not code:
                QMessageBox.warning(self, "提示", "请先选择或勾选激活码")
                return
            checked_codes = [code]

        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除 {len(checked_codes)} 个激活码吗？\n此操作不可撤销！",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            success_count = 0
            for code in checked_codes:
                if delete_code(code):
                    self._not_pushed.discard(code)
                    success_count += 1
            self._current_codes = load_all_codes()
            self._refresh_table(self._search_input.text(), self._filter_type)
            self._add_operation_record(
                f'批量删除 {success_count}/{len(checked_codes)} 个激活码',
                ', '.join(checked_codes)
            )
            QMessageBox.information(self, "删除完成",
                f"成功删除 {success_count}/{len(checked_codes)} 个激活码")

    def _on_view_detail(self):
        """查看激活码详情"""
        code = self._get_selected_code()
        if not code:
            QMessageBox.warning(self, "提示", "请先选择一个激活码")
            return
        self._show_detail_dialog(code)

    def _on_row_double_clicked(self, row, col):
        """双击行查看详情"""
        if 0 <= row < len(self._displayed_codes):
            code = self._displayed_codes[row].get('code')
            if code:
                self._show_detail_dialog(code)

    def _show_detail_dialog(self, code):
        """显示激活码详情对话框"""
        code_data = get_code(code)
        if not code_data:
            QMessageBox.warning(self, "错误", "未找到该激活码")
            return

        dialog = DetailDialog(self, code_data)
        dialog.exec()

    def _start_sync_animation(self, action):
        """启动同步动画和按钮状态"""
        self._sync_action = action
        self._push_pulse_count = 0

        if action == 'push':
            self._btn_push.setEnabled(False)
            self._btn_pull.setEnabled(False)
        else:
            self._btn_pull.setEnabled(False)
            self._btn_push.setEnabled(False)

        self._sync_status_label.setText(f"{'推送' if action == 'push' else '拉取'}中，请稍候...")
        self._sync_status_label.setVisible(True)

        def _pulse():
            if getattr(self, '_sync_action', None) != action:
                return
            self._push_pulse_count += 1
            dots = '.' * (self._push_pulse_count % 4)
            if action == 'push':
                self._btn_push.setText(f'推送中{dots}')
            else:
                self._btn_pull.setText(f'拉取中{dots}')
            if self._push_pulse_count < 120:  # 最多60秒
                QTimer.singleShot(500, _pulse)

        QTimer.singleShot(500, _pulse)

    def _stop_sync_animation(self):
        """停止同步动画并恢复按钮状态"""
        self._sync_action = None
        self._btn_push.setEnabled(True)
        self._btn_push.setText("推送到 GitCode")
        self._btn_pull.setEnabled(True)
        self._btn_pull.setText("拉取远程激活码")
        self._sync_status_label.setVisible(False)

    def _on_push(self):
        """推送到 GitCode"""
        # 断开旧 worker 的信号连接，防止多次点击时旧信号干扰按钮状态
        if hasattr(self, '_worker') and self._worker is not None:
            try:
                self._worker.finished.disconnect()
            except (TypeError, RuntimeError):
                pass

        self._start_sync_animation('push')
        self._worker = WorkerThread(push_codes)
        self._worker.finished.connect(lambda ok, msg: self._on_sync_done(ok, msg, 'push'))
        self._worker.start()

    def _on_pull(self):
        """拉取远程激活码"""
        if hasattr(self, '_worker') and self._worker is not None:
            try:
                self._worker.finished.disconnect()
            except (TypeError, RuntimeError):
                pass

        self._start_sync_animation('pull')
        self._worker = WorkerThread(pull_codes)
        self._worker.finished.connect(lambda ok, msg: self._on_sync_done(ok, msg, 'pull'))
        self._worker.start()

    def _on_sync_done(self, success, message, action):
        """同步完成回调"""
        self._stop_sync_animation()

        # 清理 worker 引用，延迟断开信号防止崩溃
        if hasattr(self, '_worker') and self._worker is not None:
            try:
                self._worker.finished.disconnect()
            except (TypeError, RuntimeError):
                pass
            # 不立即设为 None，让 QThread 自己完成生命周期
            self._worker = None

        if success:
            self._not_pushed.clear()
            QMessageBox.information(self, "操作成功", message)
            # 拉取后重新加载并刷新列表
            if action == 'pull':
                self._load_all_codes()
            self._refresh_table(filter_type=self._filter_type)
        else:
            QMessageBox.critical(self, "操作失败", message)

    def _on_search(self, text):
        """搜索过滤"""
        self._refresh_table(text, self._filter_type)

    def _on_clear_search(self):
        """清除搜索"""
        self._search_input.clear()
        self._refresh_table(self._search_input.text(), self._filter_type)

    def _on_filter_changed(self, index):
        """筛选条件变更"""
        filter_map = {
            0: "all", 1: "available", 2: "enabled",
            3: "disabled", 4: "used", 5: "unused", 6: "not_pushed",
            7: "trial", 8: "formal"
        }
        self._filter_type = filter_map.get(index, "all")
        self._refresh_table(self._search_input.text(), self._filter_type)

    def _on_log_repo(self):
        """打开日志仓库管理对话框"""
        dialog = LogRepoDialog(self)
        dialog.exec()

    def _on_generate_trial(self):
        """生成试用激活码"""
        dialog = GenerateTrialDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            count = dialog.spin_count.value()
            description = dialog._desc_input.text().strip() or "30天试用"
            try:
                new_codes = generate_trial_codes(count, description=description)
                if new_codes:
                    for code in new_codes:
                        self._not_pushed.add(code)
                    self._load_all_codes()
                    self._refresh_table()
                    QMessageBox.information(self, "生成成功", f"成功生成 {len(new_codes)} 个试用激活码")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"生成试用码失败: {e}")

    def _on_renew(self):
        """续期试用激活码"""
        code = self._get_selected_code()
        if not code:
            QMessageBox.information(self, "提示", "请先选择一个试用激活码")
            return

        if not code.startswith('#'):
            QMessageBox.information(self, "提示", "仅试用激活码支持续期")
            return

        dialog = RenewDialog(self, code)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            days = dialog.spin_days.value()
            try:
                from dev_toolkit.activation_manager import renew_trial_code
                if renew_trial_code(code, days):
                    self._load_all_codes()
                    self._refresh_table()
                    QMessageBox.information(self, "续期成功", f'试用码 {code} 已续期 {days} 天')
                else:
                    QMessageBox.warning(self, "失败", "续期失败，请检查激活码")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"续期失败: {e}")

    def _on_deactivate_trial(self):
        """停用试用激活码"""
        code = self._get_selected_code()
        if not code:
            QMessageBox.information(self, "提示", "请先选择一个试用激活码")
            return

        if not code.startswith('#'):
            QMessageBox.information(self, "提示", "仅试用激活码支持停用操作")
            return

        reply = QMessageBox.question(
            self, "确认停用",
            f'确定要停用试用码 {code} 吗？\n停用后该码将立即失效。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                if set_active(code, False):
                    self._load_all_codes()
                    self._refresh_table()
                    QMessageBox.information(self, "停用成功", f'试用码 {code} 已停用')
                else:
                    QMessageBox.warning(self, "失败", "停用失败")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"停用失败: {e}")

    def _convert_to_formal(self):
        """将选中的试用码转为正式激活码"""
        row = self._table.currentRow()
        if row < 0:
            QMessageBox.information(self, "提示", "请先选择一个试用激活码")
            return

        item = self._table.item(row, 0)
        if not item:
            QMessageBox.information(self, "提示", "请先选择一个试用激活码")
            return
        code = item.text()
        if not code.startswith('#'):
            QMessageBox.information(self, "提示", "仅试用激活码支持转正式操作")
            return

        # 输入正式激活码
        formal_code, ok = QInputDialog.getText(
            self, '转正式激活',
            f'请输入要分配给试用码 {code} 的正式激活码：',
            text=''
        )
        if not ok or not formal_code:
            return

        formal_code = formal_code.strip().upper()
        if len(formal_code) != 5:
            QMessageBox.warning(self, '格式错误', '正式激活码应为5位')
            return

        reply = QMessageBox.question(
            self, '确认转正式',
            f'确定要将试用码 {code} 升级为正式码 {formal_code} 吗？\n'
            f'该设备的用户下次启动时将自动升级为正式版。',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        try:
            from utils.activation import convert_trial_to_formal
            success, msg = convert_trial_to_formal(code, formal_code)
            if success:
                self._refresh_table(filter_type=self._filter_type)
                QMessageBox.information(self, "转正式成功", f'试用码 {code} 已升级为正式码 {formal_code}')
            else:
                QMessageBox.critical(self, "转正式失败", msg)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"转正式操作失败: {type(e).__name__}")


# ============================================================
# 生成激活码对话框
# ============================================================
class GenerateDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("批量生成激活码")
        self.setFixedSize(450, 320)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = create_chinese_label(
            "批量生成激活码", size=20, bold=True,
            halign='center', valign='middle'
        )
        layout.addWidget(title)

        # 数量输入
        count_layout = QHBoxLayout()
        count_layout.setSpacing(12)
        count_label = create_chinese_label(
            "生成数量:", size=14, color=TEXT_SECONDARY
        )
        count_layout.addWidget(count_label)

        self.spin_count = QSpinBox()
        self.spin_count.setRange(1, 1000)
        self.spin_count.setValue(10)
        self.spin_count.setFixedHeight(36)
        self.spin_count.setStyleSheet(f"""
            QSpinBox {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 4px 8px;
                font-size: 14px;
                min-width: 120px;
            }}
            QSpinBox:focus {{
                border: 1px solid {ACCENT};
            }}
            QSpinBox::up-button, QSpinBox::down-button {{
                background-color: {BG_CARD};
                border: none;
                width: 24px;
            }}
        """)
        count_layout.addWidget(self.spin_count)
        count_layout.addStretch()
        layout.addLayout(count_layout)

        # 描述文本
        desc_layout = QHBoxLayout()
        desc_layout.setSpacing(12)
        desc_label = create_chinese_label(
            "描述:", size=14, color=TEXT_SECONDARY
        )
        desc_layout.addWidget(desc_label)

        self._desc_input = QLineEdit()
        self._desc_input.setPlaceholderText("激活码用途说明（可选）")
        self._desc_input.setFixedHeight(36)
        self._desc_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 6px 12px;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border: 1px solid {ACCENT};
            }}
        """)
        desc_layout.addWidget(self._desc_input, 1)
        layout.addLayout(desc_layout)

        # 说明
        hint = create_chinese_label(
            "格式: 5位大写字母+数字 (如 A3K9Z)",
            size=12, color=TEXT_MUTED, halign='center'
        )
        layout.addWidget(hint)

        layout.addStretch()

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        btn_cancel = create_chinese_button("取消", font_size=13, height=38)
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        btn_layout.addStretch()

        btn_ok = create_chinese_button(
            "生成", bg_color=ACCENT, font_size=13, height=38
        )
        btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(btn_ok)

        layout.addLayout(btn_layout)


# ============================================================
# 生成试用激活码对话框
# ============================================================
class GenerateTrialDialog(QDialog):
    """生成试用激活码对话框"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle('生成试用激活码')
        self.setMinimumWidth(420)
        self.setStyleSheet(f"""
            QDialog {{ background-color: {BG_CARD}; }}
        """)
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        # 标题
        title = create_chinese_label('生成试用激活码', size=16, bold=True)
        layout.addWidget(title)

        # 说明
        info = create_chinese_label(
            '格式: #0000（井号+4位数字）\n'
            '有效期30天，过期后无法使用',
            size=11
        )
        info.setStyleSheet(f"color: {TEXT_SECONDARY};")
        layout.addWidget(info)

        # 数量
        count_layout = QHBoxLayout()
        count_layout.addWidget(create_chinese_label('数量', size=12))
        self.spin_count = QSpinBox()
        self.spin_count.setRange(1, 100)
        self.spin_count.setValue(5)
        self.spin_count.setStyleSheet(f"""
            QSpinBox {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 4px 8px;
                font-size: 14px;
                min-width: 120px;
            }}
            QSpinBox:focus {{
                border: 1px solid {ACCENT};
            }}
            QSpinBox::up-button, QSpinBox::down-button {{
                background-color: {BG_CARD};
                border: none;
                width: 24px;
            }}
        """)
        count_layout.addWidget(self.spin_count)
        count_layout.addStretch()
        layout.addLayout(count_layout)

        # 描述
        desc_layout = QHBoxLayout()
        desc_layout.addWidget(create_chinese_label('描述', size=12))
        self._desc_input = QLineEdit()
        self._desc_input.setPlaceholderText('30天试用')
        self._desc_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 6px 12px;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border: 1px solid {ACCENT};
            }}
        """)
        desc_layout.addWidget(self._desc_input)
        layout.addLayout(desc_layout)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        ok_btn = create_chinese_button('确定', bg_color=ACCENT, font_size=12, height=32)
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)
        cancel_btn = create_chinese_button('取消', bg_color=BG_CARD, font_size=12, height=32)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)


# ============================================================
# 续期对话框
# ============================================================

class CustomCodeDialog(QDialog):
    """自定义生成激活码对话框（幸运码）"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("自定义生成激活码")
        self.setFixedSize(420, 340)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = create_chinese_label(
            "自定义生成激活码", size=20, bold=True,
            halign='center', valign='middle'
        )
        layout.addWidget(title)

        # 提示说明
        hint = create_chinese_label(
            "输入你想要的激活码文本（如 88888、AAAAA、ABCDE）\n"
            "格式: 5位大写字母+数字，不支持已存在的码",
            size=12, color=TEXT_MUTED, halign='center'
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        # 激活码输入
        code_layout = QHBoxLayout()
        code_layout.setSpacing(12)
        code_label = create_chinese_label(
            "激活码:", size=14, color=TEXT_SECONDARY
        )
        code_layout.addWidget(code_label)

        self._code_input = QLineEdit()
        self._code_input.setPlaceholderText("输入想要的激活码（如 88888）")
        self._code_input.setMaxLength(5)
        self._code_input.setFixedHeight(40)
        self._code_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 2px solid {ACCENT};
                border-radius: {RADIUS_MD}px;
                padding: 6px 12px;
                font-size: 16px;
                font-weight: bold;
                text-transform: uppercase;
                letter-spacing: 4px;
            }}
            QLineEdit:focus {{
                border: 2px solid #9C27B0;
            }}
        """)
        code_layout.addWidget(self._code_input, 1)
        layout.addLayout(code_layout)

        # 描述文本
        desc_layout = QHBoxLayout()
        desc_layout.setSpacing(12)
        desc_label = create_chinese_label(
            "描述:", size=14, color=TEXT_SECONDARY
        )
        desc_layout.addWidget(desc_label)

        self._desc_input = QLineEdit()
        self._desc_input.setPlaceholderText("用途说明（可选）")
        self._desc_input.setFixedHeight(36)
        self._desc_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 6px 12px;
                font-size: 13px;
            }}
            QLineEdit:focus {{
                border: 1px solid {ACCENT};
            }}
        """)
        desc_layout.addWidget(self._desc_input, 1)
        layout.addLayout(desc_layout)

        layout.addStretch()

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        btn_cancel = create_chinese_button("取消", font_size=13, height=38)
        btn_cancel.clicked.connect(self.reject)
        btn_layout.addWidget(btn_cancel)

        btn_ok = create_chinese_button(
            "生成", bg_color="#9C27B0", font_size=13, height=38
        )
        btn_ok.clicked.connect(self.accept)
        btn_layout.addWidget(btn_ok)

        layout.addLayout(btn_layout)


class RenewDialog(QDialog):
    """续期对话框"""
    def __init__(self, parent=None, code=""):
        super().__init__(parent)
        self.setWindowTitle(f'续期试用码 {code}')
        self.setMinimumWidth(350)
        self.setStyleSheet(f"""
            QDialog {{ background-color: {BG_CARD}; }}
        """)
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        title = create_chinese_label(f'续期试用码 {code}', size=16, bold=True)
        layout.addWidget(title)

        info = create_chinese_label('每次续期增加指定天数', size=11)
        info.setStyleSheet(f"color: {TEXT_SECONDARY};")
        layout.addWidget(info)

        days_layout = QHBoxLayout()
        days_layout.addWidget(create_chinese_label('续期天数', size=12))
        self.spin_days = QSpinBox()
        self.spin_days.setRange(1, 365)
        self.spin_days.setValue(30)
        self.spin_days.setStyleSheet(f"""
            QSpinBox {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 4px 8px;
                font-size: 14px;
                min-width: 120px;
            }}
            QSpinBox:focus {{
                border: 1px solid {ACCENT};
            }}
            QSpinBox::up-button, QSpinBox::down-button {{
                background-color: {BG_CARD};
                border: none;
                width: 24px;
            }}
        """)
        days_layout.addWidget(self.spin_days)
        days_layout.addStretch()
        layout.addLayout(days_layout)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        ok_btn = create_chinese_button('确定', bg_color="#FF9800", font_size=12, height=32)
        ok_btn.clicked.connect(self.accept)
        btn_layout.addWidget(ok_btn)
        cancel_btn = create_chinese_button('取消', bg_color=BG_CARD, font_size=12, height=32)
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)


# ============================================================
# 激活码详情对话框
# ============================================================
class DetailDialog(QDialog):
    def __init__(self, parent=None, code_data=None):
        super().__init__(parent)
        self.code_data = code_data or {}
        self.setWindowTitle(f"激活码详情 - {self.code_data.get('code', '')}")
        self.setFixedSize(520, 480)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        # 标题
        code = self.code_data.get('code', 'N/A')
        title = create_chinese_label(
            f"激活码: {code}", size=22, bold=True,
            halign='center', valign='middle'
        )
        layout.addWidget(title)

        layout.addWidget(create_divider())

        # 详情信息区
        fields = [
            ("描述", self.code_data.get('description') or '(无)'),
            ("状态", "启用" if self.code_data.get('active', True) else "停用"),
            ("是否已使用", "是" if self.code_data.get('used', False) else "否"),
            ("设备指纹", self.code_data.get('device_fingerprint') or '(无)'),
            ("设备名称", self.code_data.get('device_name') or '(无)'),
            ("使用时间", self.code_data.get('used_at') or '(无)'),
            ("激活时间", self.code_data.get('activated_at') or '(无)'),
            ("剩余时长", self.code_data.get('expires_at') or '(永久)'),
            ("创建时间", self.code_data.get('created') or '(无)'),
        ]

        info_card = QWidget()
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(16, 16, 16, 16)
        info_layout.setSpacing(8)
        info_card.setStyleSheet(f"""
            QWidget {{
                background-color: {BG_SECONDARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_LG}px;
            }}
        """)

        for label_text, value_text in fields:
            row = QHBoxLayout()
            row.setSpacing(12)

            lbl = create_chinese_label(
                label_text + ":", size=13,
                color=TEXT_MUTED, halign='left'
            )
            lbl.setFixedWidth(100)
            row.addWidget(lbl)

            val = create_chinese_label(
                str(value_text), size=13,
                color=TEXT_PRIMARY, halign='left'
            )
            # 对状态字段着色
            if label_text == "状态":
                if "启用" in str(value_text):
                    val.setStyleSheet(f"color: {SUCCESS}; background: transparent;")
                else:
                    val.setStyleSheet(f"color: {ERROR}; background: transparent;")
            elif label_text == "是否已使用":
                if "是" in str(value_text):
                    val.setStyleSheet(f"color: {WARNING}; background: transparent;")
            elif label_text == "剩余时长":
                if "永久" in str(value_text):
                    val.setStyleSheet(f"color: {SUCCESS}; background: transparent;")
                else:
                    val.setStyleSheet(f"color: {ERROR}; background: transparent;")

            row.addWidget(val, 1)
            info_layout.addLayout(row)

        layout.addWidget(info_card)

        layout.addStretch()

        # 关闭按钮
        btn_close = create_chinese_button(
            "关闭", bg_color=BG_CARD, font_size=13, height=38
        )
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignmentFlag.AlignHCenter)


# ============================================================
# 日志仓库管理对话框
# ============================================================
class LogRepoDialog(QDialog):
    """日志仓库管理：查看各设备分支的日志"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("日志仓库管理")
        self.setMinimumSize(800, 600)
        self.resize(900, 700)
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
            }}
        """)
        self._branches = []
        self._init_ui()
        self._load_branches()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)

        # 标题
        title = create_chinese_label(
            "日志仓库管理", size=22, bold=True, color=TEXT_PRIMARY
        )
        layout.addWidget(title)

        # 仓库信息
        repo_url = "https://gitcode.com/awic6688/Liaoran_logs"
        info = create_chinese_label(
            f"仓库: {repo_url}", size=12, color=TEXT_MUTED
        )
        layout.addWidget(info)
        layout.addWidget(create_divider())

        # 操作按钮
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self._btn_refresh = create_chinese_button(
            "刷新分支列表", bg_color=ACCENT, font_size=13, height=36
        )
        self._btn_refresh.clicked.connect(self._load_branches)
        btn_layout.addWidget(self._btn_refresh)

        self._btn_view = create_chinese_button(
            "查看日志", font_size=13, height=36
        )
        self._btn_view.clicked.connect(self._view_logs)
        btn_layout.addWidget(self._btn_view)

        self._btn_delete = create_chinese_button(
            "删除分支", bg_color=ERROR, font_size=13, height=36
        )
        self._btn_delete.clicked.connect(self._delete_branch)
        btn_layout.addWidget(self._btn_delete)

        self._btn_download = create_chinese_button(
            "下载日志", bg_color=ACCENT_LIGHT, font_size=13, height=36
        )
        self._btn_download.clicked.connect(self._download_logs)
        btn_layout.addWidget(self._btn_download)

        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # 分支列表表格
        self._branch_table = QTableWidget()
        self._branch_table.setColumnCount(4)
        self._branch_table.setHorizontalHeaderLabels(["分支名", "类型", "关联信息", "日志文件数"])
        self._branch_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._branch_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._branch_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._branch_table.verticalHeader().setVisible(False)
        self._branch_table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {BG_PRIMARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_LG}px;
                font-size: 13px;
            }}
            QTableWidget::item {{
                padding: 8px 6px;
                border-bottom: 1px solid {BORDER};
            }}
            QTableWidget::item:selected {{
                background-color: {ACCENT};
            }}
            QHeaderView::section {{
                background-color: {BG_CARD};
                color: {TEXT_SECONDARY};
                border: none;
                border-bottom: 2px solid {BORDER};
                padding: 10px 8px;
                font-weight: bold;
            }}
        """)
        header = self._branch_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        layout.addWidget(self._branch_table, 1)

        # 日志内容预览
        preview_label = create_chinese_label("日志预览:", size=13, color=TEXT_SECONDARY)
        layout.addWidget(preview_label)

        self._log_preview = QTextEdit()
        self._log_preview.setReadOnly(True)
        self._log_preview.setStyleSheet(f"""
            QTextEdit {{
                background-color: {BG_SECONDARY};
                color: {TEXT_PRIMARY};
                border: 1px solid {BORDER};
                border-radius: {RADIUS_MD}px;
                padding: 8px;
                font-family: Consolas, monospace;
                font-size: 12px;
            }}
        """)
        self._log_preview.setMaximumHeight(200)
        layout.addWidget(self._log_preview)

        # 关闭按钮
        btn_close = create_chinese_button("关闭", font_size=13, height=38)
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close, 0, Qt.AlignmentFlag.AlignHCenter)

    def _load_branches(self):
        """从远程日志仓库获取所有分支（使用 git ls-remote，无需克隆）"""
        self._btn_refresh.setEnabled(False)
        self._btn_refresh.setText("加载中...")
        try:
            import subprocess

            # 获取日志仓库 URL
            log_url = ""
            try:
                import remote_config
                log_url = getattr(remote_config, 'LOG_SSH_URL', '') or getattr(remote_config, 'LOG_REPO_URL', '')
            except Exception:
                pass

            if not log_url:
                QMessageBox.warning(self, "错误", "未配置日志仓库地址")
                return

            # 使用 git ls-remote 获取所有分支（<1秒，无需克隆）
            result = subprocess.run(
                ['git', 'ls-remote', '--heads', log_url],
                capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=10,
            )
            if result.returncode != 0:
                QMessageBox.critical(self, "错误", f"获取分支列表失败: {result.stderr}")
                return

            self._branches = []
            for line in result.stdout.strip().split('\n'):
                if not line.strip():
                    continue
                parts = line.split()
                if len(parts) >= 2:
                    sha = parts[0][:8]
                    ref = parts[1]
                    if ref.startswith('refs/heads/'):
                        branch_name = ref.replace('refs/heads/', '')
                        self._branches.append({
                            'name': branch_name,
                            'sha': sha,
                            'log_count': '-',  # 需要查看时才统计
                        })

            # 更新表格
            self._branch_table.setRowCount(len(self._branches))
            for row, branch in enumerate(self._branches):
                name = branch['name']
                item = QTableWidgetItem(name)
                item.setForeground(QColor(TEXT_PRIMARY))
                self._branch_table.setItem(row, 0, item)

                # 类型列
                if name.startswith('code_'):
                    type_text = "激活码"
                    type_color = SUCCESS
                    info = name[5:]  # 去掉 code_ 前缀
                elif name.startswith('device_'):
                    type_text = "设备"
                    type_color = WARNING
                    info = name[7:]  # 去掉 device_ 前缀
                else:
                    type_text = "其他"
                    type_color = TEXT_MUTED
                    info = name

                item = QTableWidgetItem(type_text)
                item.setForeground(QColor(type_color))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self._branch_table.setItem(row, 1, item)

                item = QTableWidgetItem(info)
                item.setForeground(QColor(TEXT_PRIMARY))
                self._branch_table.setItem(row, 2, item)

                item = QTableWidgetItem(str(branch['log_count']))
                item.setForeground(QColor(TEXT_SECONDARY))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self._branch_table.setItem(row, 3, item)

            if not self._branches:
                self._log_preview.setPlainText("暂无分支数据")
            else:
                self._log_preview.setPlainText(f"共 {len(self._branches)} 个分支")

        except Exception as e:
            QMessageBox.critical(self, "加载失败", f"获取分支列表失败: {e}")
        finally:
            self._btn_refresh.setEnabled(True)
            self._btn_refresh.setText("刷新分支列表")

    def _view_logs(self):
        """查看选中分支的日志"""
        selected = self._branch_table.selectedItems()
        if not selected:
            QMessageBox.information(self, "提示", "请先选择一个分支")
            return
        row = selected[0].row()
        if row >= len(self._branches):
            return
        branch_name = self._branches[row]['name']

        try:
            import subprocess
            import tempfile
            import shutil

            log_url = ""
            try:
                import remote_config
                log_url = getattr(remote_config, 'LOG_SSH_URL', '') or getattr(remote_config, 'LOG_REPO_URL', '')
            except Exception:
                pass

            if not log_url:
                return

            # 浅克隆特定分支
            tmp_dir = tempfile.mkdtemp(prefix='liaoran_logs_view_')
            try:
                result = subprocess.run(
                    ['git', 'clone', '--depth=1', '--branch', branch_name,
                     '--single-branch', log_url, tmp_dir],
                    capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=15,
                )
                if result.returncode != 0:
                    self._log_preview.setPlainText(f"克隆分支失败: {result.stderr}")
                    return

                logs_dir = os.path.join(tmp_dir, '_logs')
                if not os.path.isdir(logs_dir):
                    self._log_preview.setPlainText("该分支暂无日志文件")
                    return

                log_files = sorted([f for f in os.listdir(logs_dir) if f.endswith('.log')])
                if not log_files:
                    self._log_preview.setPlainText("该分支暂无日志文件")
                    return

                preview = []
                for log_file in log_files[-3:]:
                    filepath = os.path.join(logs_dir, log_file)
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            content = f.read()
                        preview.append(f"=== {log_file} ===")
                        lines = content.split('\n')[:50]
                        preview.append('\n'.join(lines))
                        if len(content.split('\n')) > 50:
                            preview.append("... (省略剩余内容)")
                        preview.append("")
                    except Exception:
                        preview.append(f"无法读取 {log_file}")

                self._log_preview.setPlainText('\n'.join(preview))
            finally:
                shutil.rmtree(tmp_dir, ignore_errors=True)

        except Exception as e:
            QMessageBox.critical(self, "查看失败", f"读取日志失败: {e}")

    def _delete_branch(self):
        """删除选中的分支（标记为请求，实际通过 Git 操作删除）"""
        selected = self._branch_table.selectedItems()
        if not selected:
            QMessageBox.information(self, "提示", "请先选择一个分支")
            return
        row = selected[0].row()
        if row >= len(self._branches):
            return
        branch_name = self._branches[row]['name']

        reply = QMessageBox.question(
            self, "确认删除",
            f'确定要删除分支 "{branch_name}" 吗？\n该操作不可恢复！',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        QMessageBox.information(
            self, "提示",
            f'分支删除功能需要通过 Git 命令行手动执行:\n'
            f'git push origin --delete {branch_name}'
        )

    def _download_logs(self):
        """下载选中分支的所有日志文件到本地"""
        selected = self._branch_table.selectedItems()
        if not selected:
            QMessageBox.information(self, "提示", "请先选择一个分支")
            return
        row = selected[0].row()
        if row >= len(self._branches):
            return
        branch_name = self._branches[row]['name']

        # 选择保存目录
        dest_dir = QFileDialog.getExistingDirectory(
            self, f'选择保存 "{branch_name}" 日志的目录'
        )
        if not dest_dir:
            return

        self._btn_download.setEnabled(False)
        self._btn_download.setText("下载中...")
        try:
            import subprocess
            import tempfile
            import shutil

            log_url = ""
            try:
                import remote_config
                log_url = getattr(remote_config, 'LOG_SSH_URL', '') or getattr(remote_config, 'LOG_REPO_URL', '')
            except Exception:
                pass

            if not log_url:
                QMessageBox.warning(self, "错误", "未配置日志仓库地址")
                return

            # 浅克隆特定分支
            tmp_dir = tempfile.mkdtemp(prefix='liaoran_logs_dl_')
            try:
                result = subprocess.run(
                    ['git', 'clone', '--depth=1', '--branch', branch_name,
                     '--single-branch', log_url, tmp_dir],
                    capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=30,
                )
                if result.returncode != 0:
                    QMessageBox.critical(self, "下载失败", f"克隆分支失败: {result.stderr}")
                    return

                src_dir = os.path.join(tmp_dir, '_logs')
                if not os.path.isdir(src_dir):
                    QMessageBox.information(self, "提示", "该分支暂无日志文件")
                    return

                # 复制日志到目标目录（按分支名创建子目录）
                target_dir = os.path.join(dest_dir, f'logs_{branch_name}')
                os.makedirs(target_dir, exist_ok=True)
                copied = 0
                for filename in os.listdir(src_dir):
                    if filename.endswith('.log'):
                        shutil.copy2(os.path.join(src_dir, filename),
                                     os.path.join(target_dir, filename))
                        copied += 1

                QMessageBox.information(
                    self, "下载完成",
                    f'已下载 {copied} 个日志文件到:\n{target_dir}'
                )
            finally:
                shutil.rmtree(tmp_dir, ignore_errors=True)

        except Exception as e:
            QMessageBox.critical(self, "下载失败", f"下载日志失败: {e}")
        finally:
            self._btn_download.setEnabled(True)
            self._btn_download.setText("下载日志")


# ============================================================
# 入口
# ============================================================
def run():
    """启动开发者工具包 GUI"""
    app = QApplication(sys.argv)
    app.setStyle('Fusion')

    # 应用深色主题样式表
    if DARK_STYLESHEET:
        try:
            app.setStyleSheet(DARK_STYLESHEET)
        except Exception:
            pass

    window = DevToolkitWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == '__main__':
    run()
