# -*- coding: utf-8 -*-
"""
了然 - 开发者工具包
独立的 PyQt6 GUI 应用，用于管理 GitCode 仓库 activation 分支上的激活码
"""

import sys
import os
import threading

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QDialog, QSpinBox, QTextEdit,
    QAbstractItemView, QFileDialog, QGroupBox, QFrame
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QAction, QIcon

# 尝试从主项目导入样式变量，失败则使用本地定义
try:
    _parent = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, _parent)
    from utils.font_helpers import (
        BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
        TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED,
        SUCCESS, WARNING, ERROR, BORDER,
        RADIUS_SM, RADIUS_MD, RADIUS_LG,
        SPACING_XS, SPACING_SM, SPACING_MD, SPACING_LG, SPACING_XL,
        DEFAULT_FONT, DARK_STYLESHEET,
        create_chinese_label, create_chinese_button,
        create_card, create_divider, create_status_badge,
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
    generate_codes, load_all_codes, get_code, set_active,
    delete_code, get_code_count, CODES_DIR
)
from git_sync import push_codes, pull_codes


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

        self._init_ui()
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

        # ---- 操作按钮区 ----
        ops_layout = QHBoxLayout()
        ops_layout.setSpacing(8)

        self._btn_generate = create_chinese_button(
            "批量生成", bg_color=ACCENT, font_size=13, height=38
        )
        self._btn_generate.clicked.connect(self._on_generate)
        ops_layout.addWidget(self._btn_generate)

        self._btn_refresh = create_chinese_button(
            "刷新列表", font_size=13, height=38
        )
        self._btn_refresh.clicked.connect(self._refresh_table)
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

        main_layout.addLayout(ops_layout)

        # ---- 搜索栏 ----
        search_layout = QHBoxLayout()
        search_layout.setSpacing(8)

        search_label = create_chinese_label(
            "搜索激活码:", size=13, color=TEXT_SECONDARY
        )
        search_layout.addWidget(search_label)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("输入激活码搜索...")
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

        self._btn_search_clear = create_chinese_button(
            "清除", font_size=12, height=34
        )
        self._btn_search_clear.clicked.connect(self._on_clear_search)
        search_layout.addWidget(self._btn_search_clear)

        main_layout.addLayout(search_layout)

        # ---- 表格区 ----
        self._table = QTableWidget()
        self._table.setColumnCount(6)
        self._table.setHorizontalHeaderLabels([
            "激活码", "状态", "是否已使用", "设备名",
            "激活时间", "创建时间"
        ])
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._table.setAlternatingRowColors(True)
        self._table.verticalHeader().setVisible(False)
        self._table.setShowGrid(False)

        # 列宽
        header = self._table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Interactive)
        self._table.setColumnWidth(0, 100)
        self._table.setColumnWidth(1, 80)
        self._table.setColumnWidth(2, 90)
        self._table.setColumnWidth(4, 160)
        self._table.setColumnWidth(5, 160)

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

        main_layout.addWidget(self._table, 1)

        # ---- 底部操作区 ----
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(8)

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

        main_layout.addLayout(bottom_layout)

    # ---- 数据操作 ----

    def _refresh_table(self, filter_text=None):
        """刷新表格数据"""
        self._current_codes = load_all_codes()

        if filter_text:
            filter_text = filter_text.strip().upper()
            if filter_text:
                self._current_codes = [
                    c for c in self._current_codes
                    if isinstance(c, dict)
                    and (
                        filter_text in (c.get('code') or '').upper()
                        or filter_text in (c.get('device_name') or '').upper()
                        or filter_text in (c.get('device_fingerprint') or '').upper()
                    )
                ]

        self._table.setRowCount(len(self._current_codes))

        for row, code_data in enumerate(self._current_codes):
            # 激活码
            item = QTableWidgetItem(code_data.get('code', ''))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            font = QFont(DEFAULT_FONT, 14)
            font.setBold(True)
            item.setFont(font)
            item.setForeground(QColor(TEXT_PRIMARY))
            self._table.setItem(row, 0, item)

            # 状态
            is_active = code_data.get('active', True)
            status_text = "启用" if is_active else "停用"
            status_color = SUCCESS if is_active else ERROR
            item = QTableWidgetItem(status_text)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(status_color))
            self._table.setItem(row, 1, item)

            # 是否已使用
            is_used = code_data.get('used', False)
            used_text = "是" if is_used else "否"
            used_color = WARNING if is_used else TEXT_MUTED
            item = QTableWidgetItem(used_text)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(used_color))
            self._table.setItem(row, 2, item)

            # 设备名
            device = code_data.get('device_name') or '-'
            item = QTableWidgetItem(str(device))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(TEXT_SECONDARY))
            self._table.setItem(row, 3, item)

            # 激活时间
            activated_at = code_data.get('activated_at') or '-'
            if activated_at and activated_at != '-':
                try:
                    # 截取到分钟
                    activated_at = activated_at[:16].replace('T', ' ')
                except Exception:
                    pass
            item = QTableWidgetItem(str(activated_at))
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item.setForeground(QColor(TEXT_SECONDARY))
            self._table.setItem(row, 4, item)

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
            self._table.setItem(row, 5, item)

        self._update_stats()

    def _update_stats(self):
        """更新统计信息"""
        stats = get_code_count()
        text = (
            f"总计: {stats['total']}  |  "
            f"启用: {stats['active']}  |  "
            f"停用: {stats['inactive']}  |  "
            f"已使用: {stats['used']}  |  "
            f"未使用: {stats['unused']}"
        )
        self._stats_label.setText(text)

    def _get_selected_code(self):
        """获取当前选中行的激活码字符串"""
        row = self._table.currentRow()
        if row < 0 or row >= len(self._current_codes):
            return None
        return self._current_codes[row].get('code')

    # ---- 事件处理 ----

    def _on_generate(self):
        """批量生成激活码"""
        dialog = GenerateDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            count = dialog.spin_count.value()
            try:
                new_codes = generate_codes(count)
                if new_codes:
                    self._refresh_table()
                    QMessageBox.information(
                        self, "生成成功",
                        f"成功生成 {len(new_codes)} 个激活码"
                    )
                else:
                    QMessageBox.warning(self, "生成失败", "未能生成任何激活码")
            except Exception as e:
                QMessageBox.critical(self, "生成失败", f"错误: {str(e)}")

    def _on_toggle_active(self):
        """启用/停用激活码"""
        code = self._get_selected_code()
        if not code:
            QMessageBox.warning(self, "提示", "请先选择一个激活码")
            return

        code_data = get_code(code)
        if not code_data:
            QMessageBox.warning(self, "错误", "未找到该激活码")
            return

        current_active = code_data.get('active', True)
        new_active = not current_active
        action = "启用" if new_active else "停用"

        reply = QMessageBox.question(
            self, "确认操作",
            f"确定要{action}激活码 [{code}] 吗？",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            if set_active(code, new_active):
                self._refresh_table(self._search_input.text())
                QMessageBox.information(self, "操作成功", f"已{action}激活码 [{code}]")
            else:
                QMessageBox.critical(self, "操作失败", "修改状态失败")

    def _on_delete(self):
        """删除激活码"""
        code = self._get_selected_code()
        if not code:
            QMessageBox.warning(self, "提示", "请先选择一个激活码")
            return

        reply = QMessageBox.question(
            self, "确认删除",
            f"确定要删除激活码 [{code}] 吗？\n此操作不可撤销！",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            if delete_code(code):
                self._refresh_table(self._search_input.text())
                QMessageBox.information(self, "删除成功", f"已删除激活码 [{code}]")
            else:
                QMessageBox.critical(self, "删除失败", "删除激活码失败")

    def _on_view_detail(self):
        """查看激活码详情"""
        code = self._get_selected_code()
        if not code:
            QMessageBox.warning(self, "提示", "请先选择一个激活码")
            return
        self._show_detail_dialog(code)

    def _on_row_double_clicked(self, row, col):
        """双击行查看详情"""
        if 0 <= row < len(self._current_codes):
            code = self._current_codes[row].get('code')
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

    def _on_push(self):
        """推送到 GitCode"""
        self._btn_push.setEnabled(False)
        self._btn_push.setText("推送中...")

        self._worker = WorkerThread(push_codes)
        self._worker.finished.connect(lambda ok, msg: self._on_sync_done(ok, msg, 'push'))
        self._worker.start()

    def _on_pull(self):
        """拉取远程激活码"""
        self._btn_pull.setEnabled(False)
        self._btn_pull.setText("拉取中...")

        self._worker = WorkerThread(pull_codes)
        self._worker.finished.connect(lambda ok, msg: self._on_sync_done(ok, msg, 'pull'))
        self._worker.start()

    def _on_sync_done(self, success, message, action):
        """同步完成回调"""
        if action == 'push':
            self._btn_push.setEnabled(True)
            self._btn_push.setText("推送到 GitCode")
        else:
            self._btn_pull.setEnabled(True)
            self._btn_pull.setText("拉取远程激活码")

        if success:
            QMessageBox.information(self, "操作成功", message)
            # 拉取后刷新列表
            if action == 'pull':
                self._refresh_table()
        else:
            QMessageBox.critical(self, "操作失败", message)

    def _on_search(self, text):
        """搜索过滤"""
        self._refresh_table(text)

    def _on_clear_search(self):
        """清除搜索"""
        self._search_input.clear()
        self._refresh_table()


# ============================================================
# 生成激活码对话框
# ============================================================
class GenerateDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("批量生成激活码")
        self.setFixedSize(400, 200)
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
