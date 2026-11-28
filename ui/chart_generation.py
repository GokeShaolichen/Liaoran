# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
图表生成界面 - PyQt6 现代化设计系统
角色分区展示 + 卡片式布局 + 参数选择对话框
"""

import sys
import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel,
    QPushButton, QComboBox, QLineEdit, QDialog,
    QMessageBox, QFrame, QScrollArea,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from data.database import DatabaseManager
from charts.chart_generator import ChartGenerator
from utils.logger import Logger
from utils.font_helpers import (
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, SUCCESS, WARNING, ERROR,
    BORDER, RADIUS_SM, RADIUS_MD, RADIUS_LG, SPACING_XS, SPACING_SM, SPACING_MD, SPACING_LG,
)


# 角色分类 -> 中文名映射
ROLE_CATEGORY_MAP = {
    'TEACHER': '任课教师',
    'CLASS_TEACHER': '班主任',
    'GRADE_LEADER_SB': '学科备课组长',
    'GRADE_LEADER_NJ': '级部领导',
    'PARENT': '家长',
    'STUDENT': '学生',
}

# 角色分类 -> 图标映射
ROLE_CATEGORY_ICONS = {
    'TEACHER': '\U0001f4da',
    'CLASS_TEACHER': '\U0001f3eb',
    'GRADE_LEADER_SB': '\U0001f4bc',
    'GRADE_LEADER_NJ': '\U0001f3c6',
    'PARENT': '\U0001f468\u200d\u0001f469\u200d\u0001f467',
    'STUDENT': '\U0001f393',
}

# 图表生成器角色键映射（与 chart_generator.py 一致）
CHART_ROLE_KEY_MAP = {
    'STUDENT': '学生',
    'PARENT': '家长',
    'TEACHER': '任课教师',
    'CLASS_TEACHER': '班主任',
    'GRADE_LEADER_SB': '班主任',
    'GRADE_LEADER_NJ': '级部领导',
    'DEVELOPER': '任课教师',
}

# main_screen 传入的图表分类按钮文本 -> category_role 映射
CHART_TYPE_TO_ROLE = {
    '家长/学生图表': 'PARENT',
    '任课教师图表': 'TEACHER',
    '班主任图表': 'CLASS_TEACHER',
    '级部领导图表': 'GRADE_LEADER_NJ',
}

# QSS 样式表
DARK_STYLESHEET = f"""
    QWidget {{
        background-color: {BG_PRIMARY};
        color: {TEXT_PRIMARY};
        font-family: "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", sans-serif;
    }}
    QScrollArea {{
        border: none;
        background: transparent;
    }}
    QScrollArea > QWidget > QWidget {{
        background: transparent;
    }}
    QScrollBar:vertical {{
        background: {BG_SECONDARY};
        width: 8px;
        border-radius: 4px;
        margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {BORDER};
        border-radius: 4px;
        min-height: 30px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {ACCENT};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: none;
    }}
    QComboBox {{
        background-color: {BG_CARD};
        color: {TEXT_PRIMARY};
        border: 1px solid {BORDER};
        border-radius: {RADIUS_SM}px;
        padding: {SPACING_SM}px {SPACING_MD}px;
        font-size: 14px;
        min-height: 36px;
    }}
    QComboBox::drop-down {{
        border: none;
        width: 30px;
    }}
    QComboBox::down-arrow {{
        image: none;
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-top: 6px solid {TEXT_SECONDARY};
        margin-right: 10px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {BG_CARD};
        color: {TEXT_PRIMARY};
        border: 1px solid {BORDER};
        border-radius: {RADIUS_SM}px;
        selection-background-color: {ACCENT};
        selection-color: {TEXT_PRIMARY};
        outline: none;
    }}
    QLineEdit {{
        background-color: {BG_CARD};
        color: {TEXT_PRIMARY};
        border: 1px solid {BORDER};
        border-radius: {RADIUS_SM}px;
        padding: {SPACING_SM}px {SPACING_MD}px;
        font-size: 14px;
    }}
    QLineEdit::placeholder {{
        color: {TEXT_MUTED};
    }}
    QLineEdit:focus {{
        border-color: {ACCENT};
    }}
    QDialog {{
        background-color: {BG_PRIMARY};
        border-radius: {RADIUS_LG}px;
    }}
    QMessageBox {{
        background-color: {BG_PRIMARY};
    }}
    QMessageBox QLabel {{
        color: {TEXT_PRIMARY};
        font-size: 14px;
    }}
    QMessageBox QPushButton {{
        background-color: {ACCENT};
        color: {TEXT_PRIMARY};
        border: none;
        border-radius: {RADIUS_SM}px;
        padding: {SPACING_SM}px {SPACING_LG}px;
        font-size: 14px;
        min-width: 80px;
        min-height: 36px;
    }}
    QMessageBox QPushButton:hover {{
        background-color: {ACCENT_LIGHT};
    }}
"""


class ChartGenerationScreen(QWidget):
    """图表生成界面 - PyQt6 版本"""

    go_back = pyqtSignal()

    def __init__(self, initial_category=None, parent=None):
        super().__init__(parent)
        self.db = DatabaseManager()
        self.chart_gen = ChartGenerator()
        self.logger = Logger()
        self._initial_category = initial_category
        self._category_widgets = {}  # category_role -> card widget
        self._scroll_area = None
        self._scroll_content = None
        self._current_role = 'TEACHER'
        self._role_badge = None
        self.setStyleSheet(DARK_STYLESHEET)
        self._build_ui()

    def _build_ui(self):
        """构建主界面"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)
        main_layout.setSpacing(SPACING_MD)

        # ===== 顶部栏：返回按钮 + 标题 + 角色标签 =====
        top_bar = QHBoxLayout()
        top_bar.setSpacing(SPACING_MD)

        back_btn = self._create_button('\u2190 返回', bg_color=BG_SECONDARY,
                                       radius=RADIUS_SM, height=40, font_size=14)
        back_btn.clicked.connect(lambda: self.go_back.emit())
        top_bar.addWidget(back_btn)

        title_label = self._create_label('图表生成', font_size=22, bold=True)
        top_bar.addWidget(title_label)

        # 当前角色标签
        role = self._current_role
        role_name = config.USER_ROLES.get(role, '未知')
        self._role_badge = self._create_status_badge(role_name, ACCENT)
        top_bar.addWidget(self._role_badge)

        top_bar.addStretch()

        main_layout.addLayout(top_bar)
        main_layout.addWidget(self._create_divider())

        # ===== 主体：QScrollArea 包含角色分区卡片 =====
        self._scroll_area = QScrollArea()
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll_area.setFrameShape(QFrame.Shape.NoFrame)

        self._scroll_content = QWidget()
        self._content_layout = QVBoxLayout(self._scroll_content)
        self._content_layout.setSpacing(SPACING_MD)
        self._content_layout.setContentsMargins(0, 0, 0, 0)

        # 根据角色层级获取可见的角色分类
        visible_categories = self._get_visible_categories(role)

        if not visible_categories:
            empty_label = self._create_label('当前角色没有可用的图表', font_size=16,
                                             color=TEXT_MUTED, alignment=Qt.AlignmentFlag.AlignCenter)
            self._content_layout.addWidget(empty_label)
        else:
            for category_role in visible_categories:
                card = self._build_category_card(category_role)
                if card:
                    self._category_widgets[category_role] = card
                    self._content_layout.addWidget(card)

        self._content_layout.addStretch()
        self._scroll_area.setWidget(self._scroll_content)
        main_layout.addWidget(self._scroll_area, 1)

        # ===== 底部：返回主界面按钮 =====
        main_layout.addWidget(self._create_divider())

        bottom_bar = QHBoxLayout()
        home_btn = self._create_button('\U0001f3e0 返回主界面', bg_color=BG_SECONDARY,
                                       radius=RADIUS_MD, height=44, font_size=14)
        home_btn.clicked.connect(lambda: self.go_back.emit())
        bottom_bar.addWidget(home_btn)
        main_layout.addLayout(bottom_bar)

        # 延迟滚动到初始分类
        if self._initial_category:
            QTimer.singleShot(300, lambda: self.scroll_to_category(self._initial_category))

    # ------------------------------------------------------------------
    # 公开方法
    # ------------------------------------------------------------------

    def set_role(self, role_key):
        """设置当前角色，刷新可见分类"""
        self._current_role = role_key

        # 更新角色标签
        role_name = config.USER_ROLES.get(role_key, '未知')
        if self._role_badge:
            self._role_badge.setText(f'  {role_name}  ')
            self._role_badge.adjustSize()

        # 清空并重建分类卡片
        self._category_widgets.clear()
        # 移除旧卡片和 stretch
        while self._content_layout.count():
            item = self._content_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        visible_categories = self._get_visible_categories(role_key)
        if not visible_categories:
            empty_label = self._create_label('当前角色没有可用的图表', font_size=16,
                                             color=TEXT_MUTED, alignment=Qt.AlignmentFlag.AlignCenter)
            self._content_layout.addWidget(empty_label)
        else:
            for category_role in visible_categories:
                card = self._build_category_card(category_role)
                if card:
                    self._category_widgets[category_role] = card
                    self._content_layout.addWidget(card)

        self._content_layout.addStretch()

    def scroll_to_category(self, chart_type):
        """滚动到指定的分类区域"""
        category_role = CHART_TYPE_TO_ROLE.get(chart_type)
        if not category_role:
            return
        widget = self._category_widgets.get(category_role)
        if widget and self._scroll_area:
            # 确保 widget 可见
            self._scroll_area.ensureWidgetVisible(widget, 20, 20)

    # ------------------------------------------------------------------
    # 内部方法 - UI 构建
    # ------------------------------------------------------------------

    def _get_visible_categories(self, current_role):
        """根据当前角色和 ROLE_HIERARCHY 获取应显示的角色分类列表"""
        inherited_roles = config.ROLE_HIERARCHY.get(current_role, [current_role])
        priority_order = [
            'GRADE_LEADER_NJ', 'GRADE_LEADER_SB', 'CLASS_TEACHER',
            'TEACHER', 'PARENT', 'STUDENT'
        ]
        visible = []
        for r in priority_order:
            if r in inherited_roles:
                visible.append(r)
        return visible

    def _build_category_card(self, category_role):
        """构建一个角色分类的卡片，内含2列网格图表按钮"""
        role_cn = ROLE_CATEGORY_MAP.get(category_role, category_role)
        icon = ROLE_CATEGORY_ICONS.get(category_role, '\U0001f4ca')
        chart_role_key = CHART_ROLE_KEY_MAP.get(category_role, '学生')

        # 获取该分类下的图表列表
        chart_names = self._get_charts_for_category(chart_role_key)
        if not chart_names:
            return None

        # 卡片容器
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {BG_CARD};
                border-radius: {RADIUS_LG}px;
                padding: {SPACING_MD}px;
            }}
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(SPACING_SM)
        card_layout.setContentsMargins(SPACING_MD, SPACING_MD, SPACING_MD, SPACING_MD)

        # 卡片标题行
        header = QHBoxLayout()
        header_title = self._create_label(f'{icon} {role_cn}图表', font_size=18, bold=True)
        header.addWidget(header_title)
        header.addStretch()
        count_label = self._create_label(f'{len(chart_names)}个图表', font_size=12, color=TEXT_MUTED)
        header.addWidget(count_label)
        card_layout.addLayout(header)
        card_layout.addWidget(self._create_divider())

        # 2列网格布局
        grid_widget = QWidget()
        grid_layout = QGridLayout(grid_widget)
        grid_layout.setSpacing(SPACING_SM)
        grid_layout.setContentsMargins(0, 0, 0, 0)

        col_count = 0
        row_count = 0
        for chart_name in chart_names:
            btn = self._create_button(
                f'\U0001f4c8 {chart_name}',
                bg_color=BG_SECONDARY,
                radius=RADIUS_SM,
                height=44,
                font_size=13,
            )
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, cn=chart_name, cr=category_role: self._on_chart_clicked(cn, cr))
            grid_layout.addWidget(btn, row_count, col_count)
            col_count += 1
            if col_count >= 2:
                col_count = 0
                row_count += 1

        card_layout.addWidget(grid_widget)
        return card

    def _get_charts_for_category(self, chart_role_key):
        """获取某个角色分类下的图表名称列表（从 chart_gen 动态获取）"""
        charts_by_category = self.chart_gen.get_charts_by_category()
        return charts_by_category.get(chart_role_key, [])

    def _on_chart_clicked(self, chart_name, category_role):
        """点击图表按钮 -> 弹出参数选择对话框"""
        self._show_chart_params_dialog(chart_name, category_role)

    def _show_chart_params_dialog(self, chart_name, category_role):
        """参数选择对话框 - 现代化卡片式设计"""
        exams = self.db.get_all_exams()
        if not exams:
            QMessageBox.information(self, '提示', '暂无考试数据，请先导入数据')
            return

        exam_names = [exam['name'] for exam in exams]

        dialog = QDialog(self)
        dialog.setWindowTitle(f'\U0001f4ca {chart_name}')
        dialog.setStyleSheet(DARK_STYLESHEET)
        dialog.setFixedSize(480, 420)
        dialog.setWindowFlags(dialog.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        dialog_layout = QVBoxLayout(dialog)
        dialog_layout.setSpacing(SPACING_MD)
        dialog_layout.setContentsMargins(SPACING_LG, SPACING_LG, SPACING_LG, SPACING_LG)

        # 标题
        title_label = self._create_label(f'\U0001f4ca {chart_name}', font_size=18, bold=True,
                                         alignment=Qt.AlignmentFlag.AlignCenter)
        dialog_layout.addWidget(title_label)
        dialog_layout.addWidget(self._create_divider())

        # 参数卡片区域
        params_card = QFrame()
        params_card.setStyleSheet(f"""
            QFrame {{
                background-color: {BG_SECONDARY};
                border-radius: {RADIUS_MD}px;
                padding: {SPACING_MD}px;
            }}
        """)
        params_inner = QVBoxLayout(params_card)
        params_inner.setSpacing(SPACING_MD)
        params_inner.setContentsMargins(SPACING_MD, SPACING_MD, SPACING_MD, SPACING_MD)

        # 考试选择
        exam_label = self._create_label('选择考试', font_size=14, color=TEXT_SECONDARY)
        params_inner.addWidget(exam_label)
        exam_combo = QComboBox()
        exam_combo.addItem('选择考试')
        exam_combo.addItems(exam_names)
        params_inner.addWidget(exam_combo)

        # 根据角色分类决定额外参数
        subject_combo = None
        if category_role in ('TEACHER', 'CLASS_TEACHER', 'GRADE_LEADER_SB'):
            subj_label = self._create_label('选择科目', font_size=14, color=TEXT_SECONDARY)
            params_inner.addWidget(subj_label)
            subjects = config.COMMON_SUBJECTS[:-1]  # 去掉"总分"
            subject_combo = QComboBox()
            subject_combo.addItem('选择科目')
            subject_combo.addItems(subjects)
            params_inner.addWidget(subject_combo)

        # 自定义标题输入
        title_input_label = self._create_label('自定义标题（可选）', font_size=14, color=TEXT_SECONDARY)
        params_inner.addWidget(title_input_label)
        title_input = QLineEdit()
        title_input.setPlaceholderText('使用占位符如 {班级}、{科目}、{考试}')
        params_inner.addWidget(title_input)

        dialog_layout.addWidget(params_card)

        # 进度提示标签（初始隐藏）
        progress_label = self._create_label('', font_size=14, color=WARNING,
                                            alignment=Qt.AlignmentFlag.AlignCenter)
        progress_label.setVisible(False)
        dialog_layout.addWidget(progress_label)

        # 按钮行
        btn_row = QHBoxLayout()
        btn_row.setSpacing(SPACING_MD)

        cancel_btn = self._create_button('取消', bg_color=BG_SECONDARY, radius=RADIUS_SM,
                                         height=44, font_size=14)
        btn_row.addWidget(cancel_btn)

        generate_btn = self._create_button('生成图表', bg_color=ACCENT, radius=RADIUS_SM,
                                          height=44, font_size=14, text_color=TEXT_PRIMARY)
        btn_row.addWidget(generate_btn)

        dialog_layout.addLayout(btn_row)

        # 信号连接
        cancel_btn.clicked.connect(dialog.reject)

        def on_generate():
            # 显示进度提示
            progress_label.setText('\u23f3 正在生成图表，请稍候...')
            progress_label.setVisible(True)
            dialog.update()
            # 执行生成
            self._do_generate_chart(
                chart_name, category_role,
                exam_combo.currentText(),
                subject_combo.currentText() if subject_combo else '',
                title_input.text(),
                dialog, progress_label
            )

        generate_btn.clicked.connect(on_generate)
        dialog.exec()

    def _do_generate_chart(self, chart_name, category_role, exam_name, subject, custom_title,
                           dialog, progress_label):
        """执行图表生成 - 使用 chart_gen 的现有方法"""
        if not exam_name or exam_name == '选择考试':
            QMessageBox.information(dialog, '提示', '请选择考试')
            return

        params = {
            '班级': '高三(1)班',
            '科目': subject if subject and subject != '选择科目' else '数学',
            '考试': exam_name,
            '日期': '2024-01-01',
            '年级': '高三',
        }
        if custom_title:
            params['标题'] = custom_title

        try:
            # 根据分类角色调用对应的生成方法
            filepath = self._call_chart_generator(chart_name, category_role, params)
            if filepath:
                self.logger.info(f'生成图表：{chart_name} - {filepath}')
                dialog.accept()
                QMessageBox.information(self, '生成成功', f'图表已生成\n保存位置：{filepath}')
            else:
                self.logger.warning(f'图表生成返回空路径：{chart_name}')
                dialog.accept()
                QMessageBox.information(self, '提示', f'图表 "{chart_name}" 生成结果为空，请检查数据')
        except Exception as e:
            self.logger.error(f'生成图表失败：{chart_name} - {type(e).__name__}')
            dialog.accept()
            QMessageBox.critical(self, '生成失败', f'{chart_name}\n错误：{str(e)}')

    def _call_chart_generator(self, chart_name, category_role, params):
        """根据图表名称和角色分类调用 chart_gen 的对应方法

        使用完整映射表覆盖所有图表名称，未匹配的图表使用智能回退
        基于图表名称后缀自动推断图表类型并生成演示数据。
        """
        cg = self.chart_gen
        subjects = ['语文', '数学', '英语', '物理', '化学', '生物']
        exams = ['第一次月考', '期中考试', '第二次月考', '期末考试']
        students = ['张三', '李四', '王五', '赵六', '钱七', '孙八']
        classes = ['1班', '2班', '3班', '4班', '5班']
        scores_demo = [85, 92, 78, 88, 70, 65, 90, 82, 75, 88, 95, 60, 72, 80, 85]
        class_name = params.get('班级', '高三(1)班')
        grade_name = params.get('年级', '高三')
        subject = params.get('科目', '数学')
        student_name = '张三'

        # ================================================================
        # 完整图表名称 -> 生成方法映射
        # key: (category_role, chart_name) -> lambda 调用
        # ================================================================
        _CHART_MAP = {
            # ==================== 任课教师 (TEACHER) ====================
            ('TEACHER', '成绩排名条形图'): lambda: cg.generate_teacher_rank_bar(
                students[:6], [85, 92, 78, 88, 70, 65], params),
            ('TEACHER', '学生个人成绩图'): lambda: cg.generate_teacher_student_bar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('TEACHER', 'ABC线分布饼图'): lambda: cg.generate_teacher_abc_pie(
                10, 20, 15, 5, params),
            ('TEACHER', '学生成绩趋势'): lambda: cg.generate_teacher_student_trend(
                student_name, exams[:3], [85, 88, 92], params),
            ('TEACHER', '班级成绩趋势'): lambda: cg.generate_teacher_class_trend(
                exams[:3], [82, 85, 88], params),
            ('TEACHER', 'ABC线人数变化'): lambda: cg.generate_teacher_line_counts(
                exams[:3], [8, 10, 12], [15, 18, 20], [12, 10, 8], params),
            ('TEACHER', '成绩散点图'): lambda: cg.generate_teacher_scatter(
                students[:6], [85, 92, 78, 88, 70, 65], params),
            ('TEACHER', '成绩箱线图'): lambda: cg.generate_teacher_boxplot(
                [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95]], params),
            ('TEACHER', '横向排名条形图'): lambda: cg.generate_teacher_bar_h(
                students[:6], [85, 92, 78, 88, 70, 65], params),
            ('TEACHER', '班级均分仪表盘'): lambda: cg.generate_teacher_gauge(78, params),
            ('TEACHER', '成绩热力图'): lambda: cg.generate_teacher_heatmap(
                [[85, 88, 82], [78, 80, 85], [92, 90, 88]],
                subjects[:3], exams[:3], params),
            ('TEACHER', '累计成绩堆叠图'): lambda: cg.generate_teacher_bar_stack(
                subjects, [[78, 82, 75, 70, 68, 72], [80, 85, 78, 72, 70, 75]],
                ['第一次', '第二次'], params),
            ('TEACHER', '带标注趋势图'): lambda: cg.generate_teacher_line_mark(
                exams[:3], [82, 85, 88], params),
            ('TEACHER', '玫瑰图'): lambda: cg.generate_teacher_pie_rose(
                [('A等', 10), ('B等', 20), ('C等', 15), ('D等', 5)], params),
            ('TEACHER', '多维度雷达图'): lambda: cg.generate_teacher_radar_multi(
                subjects, [[78, 82, 75, 70, 68, 72], [85, 90, 80, 75, 72, 78]],
                [class_name, '年级平均'], params),
            ('TEACHER', '分组条形图'): lambda: cg.generate_teacher_bar_group(
                subjects[:3], [[78, 82, 75], [80, 85, 78], [75, 80, 72]],
                ['第一次', '第二次', '第三次'], params),
            ('TEACHER', '面积趋势图'): lambda: cg.generate_teacher_line_area(
                exams[:3], [82, 85, 88], params),
            ('TEACHER', '涟漪散点图'): lambda: cg.generate_teacher_scatter_effect(
                students[:6], [85, 92, 78, 88, 70, 65], params),
            ('TEACHER', '漏斗图'): lambda: cg.generate_teacher_funnel(
                [('优秀', 10), ('良好', 20), ('及格', 15), ('不及格', 5)], params),
            ('TEACHER', '半圆饼图'): lambda: cg.generate_teacher_pie_half(
                [('A等', 10), ('B等', 20), ('C等', 15), ('D等', 5)], params),
            ('TEACHER', '极坐标条形图'): lambda: cg.generate_teacher_bar_polar(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('TEACHER', '平滑曲线图'): lambda: cg.generate_teacher_line_smooth(
                exams[:3], [82, 85, 88], params),
            ('TEACHER', '重叠条形图'): lambda: cg.generate_teacher_bar_overlap(
                students[:4], [85, 92, 78, 88], [80, 88, 75, 85], params),
            ('TEACHER', '标签饼图'): lambda: cg.generate_teacher_pie_label(
                [('A等', 10), ('B等', 20), ('C等', 15), ('D等', 5)], params),
            ('TEACHER', '填充雷达图'): lambda: cg.generate_teacher_radar_fill(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('TEACHER', 'K线风格图'): lambda: cg.generate_teacher_kline(
                ['周一', '周二', '周三', '周四', '周五'],
                [[80, 85, 78, 82], [82, 88, 80, 85], [85, 90, 82, 88]], params),
            ('TEACHER', '关键词云'): lambda: cg.generate_teacher_wordcloud(
                ['优秀', '进步', '稳定', '波动', '下滑', '突出'],
                [100, 80, 60, 40, 20, 50], params),
            ('TEACHER', '平行坐标系'): lambda: cg.generate_teacher_parallel(
                [[85, 92, 78, 88, 80, 76], [78, 85, 80, 82, 75, 70]],
                params),
            ('TEACHER', '矩形树图'): lambda: cg.generate_teacher_treemap(
                [('语文', 78), ('数学', 82), ('英语', 75), ('物理', 70)], params),
            ('TEACHER', '多线趋势图'): lambda: cg.generate_teacher_line_graph(
                exams[:3], [[82, 85, 88], [78, 80, 85], [85, 88, 90]],
                [class_name, '年级平均', '最高分'], params),
            ('TEACHER', '班级进步图'): lambda: cg.generate_teacher_progress_bar(
                students[:4], [78, 82, 75, 80], [85, 88, 82, 86], params),
            ('TEACHER', '科目对比图'): lambda: cg.generate_teacher_subject_compare(
                classes[:3], subjects[:3],
                {'1班': [78, 82, 75], '2班': [80, 78, 80], '3班': [75, 85, 72]}, params),
            ('TEACHER', '分数段柱状图'): lambda: cg.generate_teacher_score_range_bar(
                ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('TEACHER', '排名变化图'): lambda: cg.generate_teacher_rank_change(
                exams[:3], [15, 12, 8], params),
            ('TEACHER', '均分对比图'): lambda: cg.generate_teacher_avg_compare(
                classes[:3], [78, 82, 75], 80, params),
            ('TEACHER', '成绩分布图'): lambda: cg.generate_teacher_score_dist(
                scores_demo, params),
            ('TEACHER', '趋势预测图'): lambda: cg.generate_teacher_trend_predict(
                exams[:3], [82, 85, 88], [88, 90, 92], params),
            ('TEACHER', '目标追踪图'): lambda: cg.generate_teacher_target_track(
                exams[:3], [82, 85, 88], [85, 85, 85], params),
            ('TEACHER', '学霸分布图'): lambda: cg.generate_teacher_top_dist(
                ['90-100', '80-89', '70-79', '60-69', '0-59'],
                [5, 12, 18, 10, 5], params),
            ('TEACHER', '黑马分析图'): lambda: cg.generate_teacher_dark_horse(
                students[:4], [30, 25, 20, 15], [15, 12, 10, 8], params),

            # ==================== 班主任 (CLASS_TEACHER) ====================
            ('CLASS_TEACHER', '班级成绩雷达图'): lambda: cg.generate_head_radar(
                class_name, subjects, [78, 82, 75, 70, 68, 72], params),
            ('CLASS_TEACHER', '各科成绩对比'): lambda: cg.generate_head_subjects_bar(
                class_name, subjects, [78, 82, 75, 70, 68, 72], params),
            ('CLASS_TEACHER', '学生个人成绩'): lambda: cg.generate_head_student_subjects_bar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('CLASS_TEACHER', '班级排名趋势'): lambda: cg.generate_head_class_rank_trend(
                class_name, exams[:3], [3, 2, 1], params),
            ('CLASS_TEACHER', '学生排名趋势'): lambda: cg.generate_head_student_rank_trend(
                student_name, exams[:3], [15, 12, 8], params),
            ('CLASS_TEACHER', '分数段分布'): lambda: cg.generate_head_score_distribution(
                scores_demo, 5, params),
            ('CLASS_TEACHER', '学生对比图'): lambda: cg.generate_head_students_compare(
                students[:3], subjects[:3],
                [[85, 92, 78], [80, 85, 82], [75, 78, 80]], params),
            ('CLASS_TEACHER', '各科成绩趋势'): lambda: cg.generate_head_class_subjects_trend(
                exams[:3], {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params),
            ('CLASS_TEACHER', '多班级对比'): lambda: cg.generate_head_class_compare_bar(
                classes[:3], subjects[:3],
                [[78, 82, 75], [80, 78, 80], [75, 85, 72]], params),
            ('CLASS_TEACHER', '科目堆叠趋势图'): lambda: cg.generate_head_bar_stack_subject(
                exams[:3], {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params),
            ('CLASS_TEACHER', '班级进步图'): lambda: cg.generate_head_progress_bar(
                students[:4], [5, 8, -2, 10], params),
            ('CLASS_TEACHER', '科目进步图'): lambda: cg.generate_head_subject_progress(
                subjects, [5, -2, 8, 3, -1, 6], params),
            ('CLASS_TEACHER', 'ABC线趋势图'): lambda: cg.generate_head_abc_trend(
                exams[:3], [8, 10, 12], [15, 18, 20], [12, 10, 8], params),
            ('CLASS_TEACHER', '分数段趋势图'): lambda: cg.generate_head_score_range_trend(
                exams[:3], {'90-100': [10, 12, 15], '75-89': [20, 18, 22]}, params),
            ('CLASS_TEACHER', '学生分布图'): lambda: cg.generate_head_student_dist(
                students[:4], [380, 395, 410, 425], [15, 10, 5, 2], params),
            ('CLASS_TEACHER', '科目雷达图'): lambda: cg.generate_head_subject_radar(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('CLASS_TEACHER', '班级箱线图'): lambda: cg.generate_head_class_boxplot(
                subjects, [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95]], params),
            ('CLASS_TEACHER', '学生热力图'): lambda: cg.generate_head_student_heatmap(
                students[:4], subjects[:3],
                [[85, 92, 78], [80, 85, 82], [75, 78, 80], [88, 90, 85]], params),
            ('CLASS_TEACHER', '排名热力图'): lambda: cg.generate_head_rank_heatmap(
                students[:4], exams[:3],
                [[15, 12, 8], [10, 11, 9], [20, 18, 15], [5, 3, 2]], params),
            ('CLASS_TEACHER', '科目对比雷达图'): lambda: cg.generate_head_subject_radar_compare(
                subjects, [78, 82, 75, 70, 68, 72], [80, 85, 78, 72, 70, 75],
                class_name, classes[1], params),
            ('CLASS_TEACHER', '多人趋势图'): lambda: cg.generate_head_multi_trend(
                exams[:3], {'张三': [85, 88, 92], '李四': [78, 80, 85]}, params),
            ('CLASS_TEACHER', '班级对比柱状图'): lambda: cg.generate_head_class_compare_bar(
                classes[:3], subjects[:3],
                [[78, 82, 75], [80, 78, 80], [75, 85, 72]], params),
            ('CLASS_TEACHER', '学生个人雷达图'): lambda: cg.generate_head_student_radar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('CLASS_TEACHER', '科目堆叠图'): lambda: cg.generate_head_subject_stack(
                subjects, {'90-100': [10, 8, 12], '75-89': [20, 22, 18]}, params),
            ('CLASS_TEACHER', '分数段玫瑰图'): lambda: cg.generate_head_score_range_rose(
                ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('CLASS_TEACHER', '进步幅度图'): lambda: cg.generate_head_progress_mag(
                students[:4], [15, 10, -5, 20], params),
            ('CLASS_TEACHER', '稳定度分析图'): lambda: cg.generate_head_stability(
                students[:4], [80, 82, 78, 85], [5, 3, 8, 2], params),
            ('CLASS_TEACHER', '班级扇形图'): lambda: cg.generate_head_class_pie(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('CLASS_TEACHER', '科目面积图'): lambda: cg.generate_head_subject_area(
                exams[:3], {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params),
            ('CLASS_TEACHER', '排名面积图'): lambda: cg.generate_head_rank_area(
                exams[:3], [15, 12, 8], params),
            ('CLASS_TEACHER', '学生散点图'): lambda: cg.generate_head_student_scatter(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('CLASS_TEACHER', '班级散点图'): lambda: cg.generate_head_class_scatter(
                classes[:3], [78, 82, 75], [8, 6, 10], params),
            ('CLASS_TEACHER', '科目仪表盘'): lambda: cg.generate_head_subject_gauge(
                subject, 78, params),
            ('CLASS_TEACHER', '班级仪表盘'): lambda: cg.generate_head_class_gauge(
                class_name, 78, params),
            ('CLASS_TEACHER', '科目漏斗图'): lambda: cg.generate_head_subject_funnel(
                subject, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('CLASS_TEACHER', '分数段漏斗图'): lambda: cg.generate_head_score_range_funnel(
                ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('CLASS_TEACHER', '科目K线图'): lambda: cg.generate_head_subject_kline(
                exams[:3], [[80, 85, 78, 82], [82, 88, 80, 85]], params),
            ('CLASS_TEACHER', '学生关键词云'): lambda: cg.generate_head_wordcloud(
                students[:6], [85, 92, 78, 88, 70, 65], params),
            ('CLASS_TEACHER', '多人平行坐标图'): lambda: cg.generate_head_parallel(
                students[:3], subjects[:3],
                [[85, 92, 78], [80, 85, 82], [75, 78, 80]], params),
            ('CLASS_TEACHER', '班级树图'): lambda: cg.generate_head_treemap_class(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('CLASS_TEACHER', '科目树图'): lambda: cg.generate_head_treemap_subject(
                subject, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('CLASS_TEACHER', '多人雷达对比图'): lambda: cg.generate_head_radar_multi_compare(
                students[:3], subjects,
                [[85, 92, 78, 88, 80, 76], [80, 85, 82, 78, 75, 70], [75, 78, 80, 82, 85, 88]], params),
            ('CLASS_TEACHER', '科目饼图'): lambda: cg.generate_head_subject_pie(
                subject, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('CLASS_TEACHER', '班级饼图'): lambda: cg.generate_head_class_pie_full(
                subjects, [470, 490, 450, 420, 410, 430], params),
            ('CLASS_TEACHER', '科目半圆图'): lambda: cg.generate_head_subject_half_pie(
                subject, ['A等', 'B等', 'C等', 'D等'], [10, 20, 15, 5], params),
            ('CLASS_TEACHER', '班级半圆图'): lambda: cg.generate_head_class_half_pie(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('CLASS_TEACHER', '科目极坐标图'): lambda: cg.generate_head_subject_polar(
                subject, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('CLASS_TEACHER', '班级极坐标图'): lambda: cg.generate_head_class_polar(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('CLASS_TEACHER', '科目重叠图'): lambda: cg.generate_head_subject_overlap(
                subjects, [78, 82, 75, 70, 68, 72], [80, 85, 78, 72, 70, 75],
                '期中', '期末', params),
            ('CLASS_TEACHER', '班级重叠图'): lambda: cg.generate_head_class_overlap(
                classes[:3], [78, 82, 75], [80, 85, 78], '期中', '期末', params),
            ('CLASS_TEACHER', '科目平滑图'): lambda: cg.generate_head_class_subjects_trend(
                exams[:3], {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params),
            ('CLASS_TEACHER', '班级平滑图'): lambda: cg.generate_head_class_rank_trend(
                class_name, exams[:3], [3, 2, 1], params),

            # ==================== 学科备课组长 (GRADE_LEADER_SB) ====================
            ('GRADE_LEADER_SB', '班级成绩雷达图'): lambda: cg.generate_head_radar(
                class_name, subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_SB', '各科成绩对比'): lambda: cg.generate_head_subjects_bar(
                class_name, subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_SB', '学生个人成绩'): lambda: cg.generate_head_student_subjects_bar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('GRADE_LEADER_SB', '班级排名趋势'): lambda: cg.generate_head_class_rank_trend(
                class_name, exams[:3], [3, 2, 1], params),
            ('GRADE_LEADER_SB', '学生排名趋势'): lambda: cg.generate_head_student_rank_trend(
                student_name, exams[:3], [15, 12, 8], params),
            ('GRADE_LEADER_SB', '分数段分布'): lambda: cg.generate_head_score_distribution(
                scores_demo, 5, params),
            ('GRADE_LEADER_SB', '学生对比图'): lambda: cg.generate_head_students_compare(
                students[:3], subjects[:3],
                [[85, 92, 78], [80, 85, 82], [75, 78, 80]], params),
            ('GRADE_LEADER_SB', '各科成绩趋势'): lambda: cg.generate_head_class_subjects_trend(
                exams[:3], {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params),
            ('GRADE_LEADER_SB', '多班级对比'): lambda: cg.generate_head_class_compare_bar(
                classes[:3], subjects[:3],
                [[78, 82, 75], [80, 78, 80], [75, 85, 72]], params),
            ('GRADE_LEADER_SB', '科目堆叠趋势图'): lambda: cg.generate_head_bar_stack_subject(
                exams[:3], {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params),
            ('GRADE_LEADER_SB', '班级进步图'): lambda: cg.generate_head_progress_bar(
                students[:4], [5, 8, -2, 10], params),
            ('GRADE_LEADER_SB', '科目进步图'): lambda: cg.generate_head_subject_progress(
                subjects, [5, -2, 8, 3, -1, 6], params),
            ('GRADE_LEADER_SB', 'ABC线趋势图'): lambda: cg.generate_head_abc_trend(
                exams[:3], [8, 10, 12], [15, 18, 20], [12, 10, 8], params),
            ('GRADE_LEADER_SB', '分数段趋势图'): lambda: cg.generate_head_score_range_trend(
                exams[:3], {'90-100': [10, 12, 15], '75-89': [20, 18, 22]}, params),
            ('GRADE_LEADER_SB', '学生分布图'): lambda: cg.generate_head_student_dist(
                students[:4], [380, 395, 410, 425], [15, 10, 5, 2], params),
            ('GRADE_LEADER_SB', '科目雷达图'): lambda: cg.generate_head_subject_radar(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_SB', '班级箱线图'): lambda: cg.generate_head_class_boxplot(
                subjects, [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95]], params),
            ('GRADE_LEADER_SB', '学生热力图'): lambda: cg.generate_head_student_heatmap(
                students[:4], subjects[:3],
                [[85, 92, 78], [80, 85, 82], [75, 78, 80], [88, 90, 85]], params),
            ('GRADE_LEADER_SB', '排名热力图'): lambda: cg.generate_head_rank_heatmap(
                students[:4], exams[:3],
                [[15, 12, 8], [10, 11, 9], [20, 18, 15], [5, 3, 2]], params),
            ('GRADE_LEADER_SB', '科目对比雷达图'): lambda: cg.generate_head_subject_radar_compare(
                subjects, [78, 82, 75, 70, 68, 72], [80, 85, 78, 72, 70, 75],
                class_name, classes[1], params),
            ('GRADE_LEADER_SB', '多人趋势图'): lambda: cg.generate_head_multi_trend(
                exams[:3], {'张三': [85, 88, 92], '李四': [78, 80, 85]}, params),
            ('GRADE_LEADER_SB', '班级对比柱状图'): lambda: cg.generate_head_class_compare_bar(
                classes[:3], subjects[:3],
                [[78, 82, 75], [80, 78, 80], [75, 85, 72]], params),
            ('GRADE_LEADER_SB', '学生个人雷达图'): lambda: cg.generate_head_student_radar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('GRADE_LEADER_SB', '科目堆叠图'): lambda: cg.generate_head_subject_stack(
                subjects, {'90-100': [10, 8, 12], '75-89': [20, 22, 18]}, params),
            ('GRADE_LEADER_SB', '分数段玫瑰图'): lambda: cg.generate_head_score_range_rose(
                ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('GRADE_LEADER_SB', '进步幅度图'): lambda: cg.generate_head_progress_mag(
                students[:4], [15, 10, -5, 20], params),
            ('GRADE_LEADER_SB', '稳定度分析图'): lambda: cg.generate_head_stability(
                students[:4], [80, 82, 78, 85], [5, 3, 8, 2], params),
            ('GRADE_LEADER_SB', '班级扇形图'): lambda: cg.generate_head_class_pie(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_SB', '科目面积图'): lambda: cg.generate_head_subject_area(
                exams[:3], {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params),
            ('GRADE_LEADER_SB', '排名面积图'): lambda: cg.generate_head_rank_area(
                exams[:3], [15, 12, 8], params),
            ('GRADE_LEADER_SB', '学生散点图'): lambda: cg.generate_head_student_scatter(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('GRADE_LEADER_SB', '班级散点图'): lambda: cg.generate_head_class_scatter(
                classes[:3], [78, 82, 75], [8, 6, 10], params),
            ('GRADE_LEADER_SB', '科目仪表盘'): lambda: cg.generate_head_subject_gauge(
                subject, 78, params),
            ('GRADE_LEADER_SB', '班级仪表盘'): lambda: cg.generate_head_class_gauge(
                class_name, 78, params),
            ('GRADE_LEADER_SB', '科目漏斗图'): lambda: cg.generate_head_subject_funnel(
                subject, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('GRADE_LEADER_SB', '分数段漏斗图'): lambda: cg.generate_head_score_range_funnel(
                ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('GRADE_LEADER_SB', '科目K线图'): lambda: cg.generate_head_subject_kline(
                exams[:3], [[80, 85, 78, 82], [82, 88, 80, 85]], params),
            ('GRADE_LEADER_SB', '学生关键词云'): lambda: cg.generate_head_wordcloud(
                students[:6], [85, 92, 78, 88, 70, 65], params),
            ('GRADE_LEADER_SB', '多人平行坐标图'): lambda: cg.generate_head_parallel(
                students[:3], subjects[:3],
                [[85, 92, 78], [80, 85, 82], [75, 78, 80]], params),
            ('GRADE_LEADER_SB', '班级树图'): lambda: cg.generate_head_treemap_class(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_SB', '科目树图'): lambda: cg.generate_head_treemap_subject(
                subject, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('GRADE_LEADER_SB', '多人雷达对比图'): lambda: cg.generate_head_radar_multi_compare(
                students[:3], subjects,
                [[85, 92, 78, 88, 80, 76], [80, 85, 82, 78, 75, 70], [75, 78, 80, 82, 85, 88]], params),
            ('GRADE_LEADER_SB', '科目饼图'): lambda: cg.generate_head_subject_pie(
                subject, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('GRADE_LEADER_SB', '班级饼图'): lambda: cg.generate_head_class_pie_full(
                subjects, [470, 490, 450, 420, 410, 430], params),
            ('GRADE_LEADER_SB', '科目半圆图'): lambda: cg.generate_head_subject_half_pie(
                subject, ['A等', 'B等', 'C等', 'D等'], [10, 20, 15, 5], params),
            ('GRADE_LEADER_SB', '班级半圆图'): lambda: cg.generate_head_class_half_pie(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_SB', '科目极坐标图'): lambda: cg.generate_head_subject_polar(
                subject, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('GRADE_LEADER_SB', '班级极坐标图'): lambda: cg.generate_head_class_polar(
                subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_SB', '科目重叠图'): lambda: cg.generate_head_subject_overlap(
                subjects, [78, 82, 75, 70, 68, 72], [80, 85, 78, 72, 70, 75],
                '期中', '期末', params),
            ('GRADE_LEADER_SB', '班级重叠图'): lambda: cg.generate_head_class_overlap(
                classes[:3], [78, 82, 75], [80, 85, 78], '期中', '期末', params),
            ('GRADE_LEADER_SB', '科目平滑图'): lambda: cg.generate_head_class_subjects_trend(
                exams[:3], {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params),
            ('GRADE_LEADER_SB', '班级平滑图'): lambda: cg.generate_head_class_rank_trend(
                class_name, exams[:3], [3, 2, 1], params),

            # ==================== 家长 (PARENT) ====================
            ('PARENT', '各科成绩对比'): lambda: cg.generate_parent_subjects_bar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('PARENT', '成绩变化趋势'): lambda: cg.generate_parent_trend_line(
                student_name, exams[:3], [75, 80, 85], params),
            ('PARENT', '排名变化趋势'): lambda: cg.generate_parent_rank_trend(
                student_name, exams[:3], [20, 15, 10], params),
            ('PARENT', '班级分布'): lambda: cg.generate_parent_abc_pie(
                12, 18, 10, 5, params),
            ('PARENT', '单科成绩趋势'): lambda: cg.generate_parent_subject_trend(
                student_name, subject, exams[:3], [75, 80, 85], params),
            ('PARENT', '科目进步图'): lambda: cg.generate_parent_progress(
                student_name, subjects, [5, -2, 8, 3, -1, 6], params),
            ('PARENT', '成绩雷达图'): lambda: cg.generate_parent_radar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('PARENT', '科目对比图'): lambda: cg.generate_parent_subject_compare(
                student_name, subjects, [85, 92, 78, 88, 80, 76],
                [78, 82, 75, 70, 68, 72], params),
            ('PARENT', '分数段分布图'): lambda: cg.generate_parent_score_range(
                student_name, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('PARENT', '班级排名图'): lambda: cg.generate_parent_class_rank(
                student_name, exams[:3], [20, 15, 10], params),
            ('PARENT', '进步趋势图'): lambda: cg.generate_parent_progress_trend(
                student_name, exams[:3], [5, 8, 12], params),
            ('PARENT', '稳定度分析图'): lambda: cg.generate_parent_stability(
                student_name, exams[:3], [85, 88, 92], [82, 85, 88], params),
            ('PARENT', '科目仪表盘'): lambda: cg.generate_parent_gauge(
                student_name, subject, 78, params),
            ('PARENT', '成绩面积图'): lambda: cg.generate_parent_area(
                student_name, exams[:3], [75, 80, 85], params),
            ('PARENT', '排名面积图'): lambda: cg.generate_parent_rank_area(
                student_name, exams[:3], [20, 15, 10], params),
            ('PARENT', '科目散点图'): lambda: cg.generate_parent_scatter(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('PARENT', '科目饼图'): lambda: cg.generate_parent_pie(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('PARENT', '科目玫瑰图'): lambda: cg.generate_parent_rose(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('PARENT', '科目雷达图'): lambda: cg.generate_parent_radar_full(
                student_name, subjects, [85, 92, 78, 88, 80, 76],
                [78, 82, 75, 70, 68, 72], params),
            ('PARENT', '成绩热力图'): lambda: cg.generate_parent_heatmap(
                student_name, exams[:3], subjects[:3],
                [[85, 92, 78], [88, 90, 82], [90, 85, 80]], params),
            ('PARENT', '科目箱线图'): lambda: cg.generate_parent_boxplot(
                student_name, subjects,
                [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95]], params),
            ('PARENT', '科目漏斗图'): lambda: cg.generate_parent_funnel(
                student_name, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('PARENT', '科目半圆图'): lambda: cg.generate_parent_half_pie(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('PARENT', '科目极坐标图'): lambda: cg.generate_parent_polar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('PARENT', '科目重叠图'): lambda: cg.generate_parent_overlap(
                student_name, subjects, [85, 92, 78, 88, 80, 76],
                [80, 88, 75, 85, 78, 82], params),
            ('PARENT', '科目平滑图'): lambda: cg.generate_parent_smooth(
                student_name, exams[:3], [75, 80, 85], params),
            ('PARENT', '科目标注图'): lambda: cg.generate_parent_mark_line(
                student_name, exams[:3], [75, 80, 85], 95, 60, 78, params),
            ('PARENT', '科目面积图'): lambda: cg.generate_parent_area_full(
                student_name, subjects, exams[:3],
                [[85, 88, 90], [92, 90, 88], [78, 80, 82]], params),
            ('PARENT', '科目条形图'): lambda: cg.generate_parent_bar_h(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('PARENT', '科目横向图'): lambda: cg.generate_parent_bar_h_full(
                student_name, subjects, [85, 92, 78, 88, 80, 76],
                [78, 82, 75, 70, 68, 72], params),

            # ==================== 学生 (STUDENT) ====================
            ('STUDENT', '各科成绩对比'): lambda: cg.generate_parent_subjects_bar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('STUDENT', '成绩变化趋势'): lambda: cg.generate_parent_trend_line(
                student_name, exams[:3], [75, 80, 85], params),
            ('STUDENT', '排名变化趋势'): lambda: cg.generate_parent_rank_trend(
                student_name, exams[:3], [20, 15, 10], params),
            ('STUDENT', '班级分布'): lambda: cg.generate_parent_abc_pie(
                12, 18, 10, 5, params),
            ('STUDENT', '单科成绩趋势'): lambda: cg.generate_parent_subject_trend(
                student_name, subject, exams[:3], [75, 80, 85], params),
            ('STUDENT', '我的进步图'): lambda: cg.generate_parent_progress(
                student_name, subjects, [5, -2, 8, 3, -1, 6], params),
            ('STUDENT', '优势科目雷达'): lambda: cg.generate_parent_radar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('STUDENT', '薄弱科目雷达'): lambda: cg.generate_parent_radar(
                student_name, subjects, [65, 72, 68, 70, 75, 80], params),
            ('STUDENT', '分数段分析图'): lambda: cg.generate_parent_score_range(
                student_name, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('STUDENT', '班级对比图'): lambda: cg.generate_parent_subject_compare(
                student_name, subjects, [85, 92, 78, 88, 80, 76],
                [78, 82, 75, 70, 68, 72], params),
            ('STUDENT', '目标追踪图'): lambda: cg.generate_teacher_target_track(
                exams[:3], [82, 85, 88], [85, 85, 85], params),
            ('STUDENT', '成绩仪表盘'): lambda: cg.generate_parent_gauge(
                student_name, subject, 78, params),
            ('STUDENT', '科目面积图'): lambda: cg.generate_parent_area(
                student_name, exams[:3], [75, 80, 85], params),
            ('STUDENT', '科目散点图'): lambda: cg.generate_parent_scatter(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('STUDENT', '科目饼图'): lambda: cg.generate_parent_pie(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('STUDENT', '科目雷达图'): lambda: cg.generate_parent_radar_full(
                student_name, subjects, [85, 92, 78, 88, 80, 76],
                [78, 82, 75, 70, 68, 72], params),
            ('STUDENT', '成绩热力图'): lambda: cg.generate_parent_heatmap(
                student_name, exams[:3], subjects[:3],
                [[85, 92, 78], [88, 90, 82], [90, 85, 80]], params),
            ('STUDENT', '科目箱线图'): lambda: cg.generate_parent_boxplot(
                student_name, subjects,
                [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95]], params),
            ('STUDENT', '科目漏斗图'): lambda: cg.generate_parent_funnel(
                student_name, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params),
            ('STUDENT', '科目半圆图'): lambda: cg.generate_parent_half_pie(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('STUDENT', '科目极坐标图'): lambda: cg.generate_parent_polar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('STUDENT', '科目重叠图'): lambda: cg.generate_parent_overlap(
                student_name, subjects, [85, 92, 78, 88, 80, 76],
                [80, 88, 75, 85, 78, 82], params),
            ('STUDENT', '科目平滑图'): lambda: cg.generate_parent_smooth(
                student_name, exams[:3], [75, 80, 85], params),
            ('STUDENT', '科目标注图'): lambda: cg.generate_parent_mark_line(
                student_name, exams[:3], [75, 80, 85], 95, 60, 78, params),
            ('STUDENT', '科目条形图'): lambda: cg.generate_parent_bar_h(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('STUDENT', '科目横向图'): lambda: cg.generate_parent_bar_h_full(
                student_name, subjects, [85, 92, 78, 88, 80, 76],
                [78, 82, 75, 70, 68, 72], params),
            ('STUDENT', '科目标签图'): lambda: cg.generate_parent_pie(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('STUDENT', '科目填充图'): lambda: cg.generate_parent_radar(
                student_name, subjects, [85, 92, 78, 88, 80, 76], params),
            ('STUDENT', '科目趋势图'): lambda: cg.generate_parent_trend_line(
                student_name, exams[:3], [75, 80, 85], params),
            ('STUDENT', '我的排名变化'): lambda: cg.generate_parent_rank_trend(
                student_name, exams[:3], [20, 15, 10], params),

            # ==================== 级部领导 (GRADE_LEADER_NJ) ====================
            ('GRADE_LEADER_NJ', '班级平均分对比'): lambda: cg.generate_dept_classes_bar(
                grade_name, classes[:4], [78, 82, 75, 80], params),
            ('GRADE_LEADER_NJ', '年级成绩雷达图'): lambda: cg.generate_dept_subjects_radar(
                grade_name, subjects, [78, 82, 75, 70], params),
            ('GRADE_LEADER_NJ', '班级排名趋势'): lambda: cg.generate_dept_rank_trend(
                grade_name, classes[:4], exams[:3],
                {'1班': [3, 2, 1], '2班': [1, 3, 2], '3班': [2, 1, 3], '4班': [4, 4, 4]}, params),
            ('GRADE_LEADER_NJ', '各科班级对比'): lambda: cg.generate_dept_subjects_bar(
                grade_name, subjects[:3], classes[:3],
                {'1班': [78, 82, 75], '2班': [80, 78, 80], '3班': [75, 85, 72]}, params),
            ('GRADE_LEADER_NJ', '年级分布'): lambda: cg.generate_dept_distribution(
                grade_name, scores_demo, params),
            ('GRADE_LEADER_NJ', '班级雷达对比'): lambda: cg.generate_dept_class_radar_compare(
                grade_name, subjects, classes[:3],
                {'1班': [78, 82, 75, 70, 68, 72], '2班': [80, 78, 80, 72, 70, 75],
                 '3班': [75, 85, 72, 78, 74, 80]}, params),
            ('GRADE_LEADER_NJ', '科目雷达对比'): lambda: cg.generate_dept_subject_radar_compare(
                grade_name, subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '分数段对比图'): lambda: cg.generate_dept_score_range_compare(
                grade_name, ['90-100', '75-89', '60-74', '0-59'], classes[:3],
                {'90-100': [10, 12, 8], '75-89': [20, 18, 22], '60-74': [15, 14, 16], '0-59': [5, 6, 4]}, params),
            ('GRADE_LEADER_NJ', '班级进步排名'): lambda: cg.generate_dept_class_progress(
                grade_name, classes[:4], [5, -2, 8, 3], params),
            ('GRADE_LEADER_NJ', '科目进步排名'): lambda: cg.generate_dept_subject_progress(
                grade_name, subjects, [5, -2, 8, 3, -1, 6], params),
            ('GRADE_LEADER_NJ', 'ABC线对比图'): lambda: cg.generate_dept_abc_compare(
                grade_name, classes[:3],
                [10, 12, 8], [20, 18, 22], [15, 14, 16], params),
            ('GRADE_LEADER_NJ', '班级箱线图'): lambda: cg.generate_dept_class_boxplot(
                grade_name, classes[:3],
                [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95], [60, 68, 75, 82, 90]], params),
            ('GRADE_LEADER_NJ', '年级箱线图'): lambda: cg.generate_dept_grade_boxplot(
                grade_name, subjects,
                [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95]], params),
            ('GRADE_LEADER_NJ', '班级热力图'): lambda: cg.generate_dept_class_heatmap(
                grade_name, classes[:3], subjects[:3],
                [[78, 82, 75], [80, 78, 80], [75, 85, 72]], params),
            ('GRADE_LEADER_NJ', '年级热力图'): lambda: cg.generate_dept_grade_heatmap(
                grade_name, exams[:3], subjects[:3],
                [[78, 82, 75], [80, 85, 78], [82, 88, 80]], params),
            ('GRADE_LEADER_NJ', '分数段热力图'): lambda: cg.generate_dept_score_range_heatmap(
                grade_name, classes[:3], ['90-100', '75-89', '60-74', '0-59'],
                [[10, 12, 8], [20, 18, 22], [15, 14, 16]], params),
            ('GRADE_LEADER_NJ', '排名热力图'): lambda: cg.generate_dept_rank_heatmap(
                grade_name, classes[:3], exams[:3],
                [[3, 2, 1], [1, 3, 2], [2, 1, 3]], params),
            ('GRADE_LEADER_NJ', '班级散点图'): lambda: cg.generate_dept_class_scatter(
                grade_name, classes[:3], [78, 82, 75], [8, 6, 10], params),
            ('GRADE_LEADER_NJ', '年级散点图'): lambda: cg.generate_dept_grade_scatter(
                grade_name, subjects, [78, 82, 75, 70, 68, 72], [8, 6, 10, 12, 7, 9], params),
            ('GRADE_LEADER_NJ', '科目班级雷达'): lambda: cg.generate_dept_class_subject_radar(
                grade_name, subject, classes[:3],
                [[78, 82, 75], [80, 78, 80], [75, 85, 72]], params),
            ('GRADE_LEADER_NJ', '多人班级雷达'): lambda: cg.generate_dept_multi_class_radar(
                grade_name, subjects, classes[:3],
                {'1班': [78, 82, 75, 70, 68, 72], '2班': [80, 78, 80, 72, 70, 75],
                 '3班': [75, 85, 72, 78, 74, 80]}, params),
            ('GRADE_LEADER_NJ', '科目班级面积图'): lambda: cg.generate_dept_class_area(
                grade_name, exams[:3], classes[:3],
                {'1班': [78, 82, 75], '2班': [80, 78, 80], '3班': [75, 85, 72]}, params),
            ('GRADE_LEADER_NJ', '班级仪表盘'): lambda: cg.generate_dept_class_gauge(
                grade_name, '1班', 78, params),
            ('GRADE_LEADER_NJ', '年级仪表盘'): lambda: cg.generate_dept_grade_gauge(
                grade_name, 80, params),
            ('GRADE_LEADER_NJ', '班级饼图'): lambda: cg.generate_dept_class_pie(
                grade_name, '1班', subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '年级饼图'): lambda: cg.generate_dept_grade_pie(
                grade_name, subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '科目班级饼图'): lambda: cg.generate_dept_class_subject_pie(
                grade_name, subject, classes[:3], [78, 82, 75], params),
            ('GRADE_LEADER_NJ', '班级玫瑰图'): lambda: cg.generate_dept_class_rose(
                grade_name, '1班', subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '年级玫瑰图'): lambda: cg.generate_dept_grade_rose(
                grade_name, subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '科目班级玫瑰图'): lambda: cg.generate_dept_class_subject_rose(
                grade_name, subject, classes[:3], [78, 82, 75], params),
            ('GRADE_LEADER_NJ', '班级半圆图'): lambda: cg.generate_dept_class_half_pie(
                grade_name, '1班', subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '年级半圆图'): lambda: cg.generate_dept_grade_half_pie(
                grade_name, subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '科目班级半圆图'): lambda: cg.generate_dept_class_subject_half_pie(
                grade_name, subject, classes[:3], [78, 82, 75], params),
            ('GRADE_LEADER_NJ', '班级极坐标图'): lambda: cg.generate_dept_class_polar(
                grade_name, '1班', subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '年级极坐标图'): lambda: cg.generate_dept_grade_polar(
                grade_name, subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '科目班级极坐标图'): lambda: cg.generate_dept_class_subject_polar(
                grade_name, subject, classes[:3], [78, 82, 75], params),
            ('GRADE_LEADER_NJ', '班级重叠图'): lambda: cg.generate_dept_class_overlap_bar(
                grade_name, '1班', subjects, [78, 82, 75, 70, 68, 72],
                [80, 85, 78, 72, 70, 75], params),
            ('GRADE_LEADER_NJ', '年级重叠图'): lambda: cg.generate_dept_grade_overlap_bar(
                grade_name, subjects, [78, 82, 75, 70, 68, 72],
                [80, 85, 78, 72, 70, 75], params),
            ('GRADE_LEADER_NJ', '科目班级重叠图'): lambda: cg.generate_dept_class_subject_overlap_bar(
                grade_name, subject, exams[:3], [78, 82, 75], [80, 85, 78], params),
            ('GRADE_LEADER_NJ', '班级平滑图'): lambda: cg.generate_dept_class_smooth_line(
                grade_name, '1班', exams[:3], [78, 82, 75], params),
            ('GRADE_LEADER_NJ', '年级平滑图'): lambda: cg.generate_dept_grade_smooth_line(
                grade_name, exams[:3], [78, 82, 75], params),
            ('GRADE_LEADER_NJ', '科目班级平滑图'): lambda: cg.generate_dept_class_subject_smooth_line(
                grade_name, subject, classes[:3], exams[:3],
                {'1班': [78, 82, 75], '2班': [80, 78, 80], '3班': [75, 85, 72]}, params),
            ('GRADE_LEADER_NJ', '班级K线图'): lambda: cg.generate_dept_class_kline(
                grade_name, '1班', exams[:3],
                [[80, 85, 78, 82], [82, 88, 80, 85]], params),
            ('GRADE_LEADER_NJ', '年级K线图'): lambda: cg.generate_dept_grade_kline(
                grade_name, exams[:3],
                [[80, 85, 78, 82], [82, 88, 80, 85]], params),
            ('GRADE_LEADER_NJ', '科目班级K线图'): lambda: cg.generate_dept_class_subject_kline(
                grade_name, subject, exams[:3],
                [[80, 85, 78, 82], [82, 88, 80, 85]], params),
            ('GRADE_LEADER_NJ', '班级树图'): lambda: cg.generate_dept_class_treemap(
                grade_name, '1班', subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '年级树图'): lambda: cg.generate_dept_grade_treemap(
                grade_name, subjects, [78, 82, 75, 70, 68, 72], params),
            ('GRADE_LEADER_NJ', '科目班级树图'): lambda: cg.generate_dept_class_subject_treemap(
                grade_name, subject, classes[:3], [78, 82, 75], params),
            ('GRADE_LEADER_NJ', '班级平行坐标'): lambda: cg.generate_dept_class_parallel(
                grade_name, '1班',
                [[85, 92, 78, 88, 80, 76], [80, 85, 82, 78, 75, 70]], subjects, params),
            ('GRADE_LEADER_NJ', '年级平行坐标'): lambda: cg.generate_dept_grade_parallel(
                grade_name,
                [[78, 82, 75, 70, 68, 72], [80, 85, 78, 72, 70, 75]], subjects, params),
            ('GRADE_LEADER_NJ', '科目班级平行坐标'): lambda: cg.generate_dept_class_subject_parallel(
                grade_name, subject,
                [[85, 92, 78], [80, 85, 82]], exams[:3], params),
            ('GRADE_LEADER_NJ', '班级关键词云'): lambda: cg.generate_dept_class_wordcloud(
                grade_name, '1班',
                ['优秀', '进步', '稳定', '波动', '下滑', '突出'],
                [100, 80, 60, 40, 20, 50], params),
            ('GRADE_LEADER_NJ', '年级关键词云'): lambda: cg.generate_dept_grade_wordcloud(
                grade_name,
                ['优秀', '进步', '稳定', '波动', '下滑', '突出'],
                [100, 80, 60, 40, 20, 50], params),
            ('GRADE_LEADER_NJ', '科目班级关键词云'): lambda: cg.generate_dept_class_subject_wordcloud(
                grade_name, subject,
                ['优秀', '进步', '稳定', '波动', '下滑', '突出'],
                [100, 80, 60, 40, 20, 50], params),
            ('GRADE_LEADER_NJ', '班级堆叠图'): lambda: cg.generate_dept_class_stack_bar(
                grade_name, '1班', exams[:3],
                {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params),
            ('GRADE_LEADER_NJ', '年级堆叠图'): lambda: cg.generate_dept_grade_stack_bar(
                grade_name, exams[:3],
                {'1班': [78, 82, 75], '2班': [80, 78, 80], '3班': [75, 85, 72]}, params),
        }

        # 查找精确匹配
        key = (category_role, chart_name)
        method = _CHART_MAP.get(key)
        if method:
            return method()

        # GRADE_LEADER_SB 回退到 CLASS_TEACHER 映射
        if category_role == 'GRADE_LEADER_SB':
            method = _CHART_MAP.get(('CLASS_TEACHER', chart_name))
            if method:
                return method()

        # 智能回退：根据图表名称后缀推断类型并生成演示数据
        return self._generate_chart_fallback(chart_name, category_role, params)

    def _generate_chart_fallback(self, chart_name, category_role, params):
        """智能回退：根据图表名称后缀推断图表类型，生成演示数据"""
        cg = self.chart_gen
        subjects = ['语文', '数学', '英语', '物理', '化学', '生物']
        exams = ['第一次月考', '期中考试', '第二次月考', '期末考试']
        students = ['张三', '李四', '王五', '赵六', '钱七', '孙八']
        classes = ['1班', '2班', '3班', '4班']
        student_name = '张三'
        class_name = params.get('班级', '高三(1)班')
        grade_name = params.get('年级', '高三')
        subject = params.get('科目', '数学')

        # 根据名称后缀推断图表类型
        if any(chart_name.endswith(s) for s in ('条形图', '柱状图', '排名图', '对比图')):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_subjects_bar(
                    student_name, subjects, [85, 92, 78, 88, 80, 76], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_subjects_bar(
                    class_name, subjects, [78, 82, 75, 70, 68, 72], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_classes_bar(
                    grade_name, classes, [78, 82, 75, 80], params)
            else:
                return cg.generate_teacher_rank_bar(
                    students[:6], [85, 92, 78, 88, 70, 65], params)

        elif any(chart_name.endswith(s) for s in ('趋势', '曲线图', '变化趋势')):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_trend_line(
                    student_name, exams[:3], [75, 80, 85], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_class_rank_trend(
                    class_name, exams[:3], [3, 2, 1], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_rank_trend(
                    grade_name, classes[:3], exams[:3],
                    {'1班': [3, 2, 1], '2班': [1, 3, 2], '3班': [2, 1, 3]}, params)
            else:
                return cg.generate_teacher_class_trend(
                    exams[:3], [82, 85, 88], params)

        elif any(chart_name.endswith(s) for s in ('饼图', '玫瑰图', '扇形图', '分布图')):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_abc_pie(
                    12, 18, 10, 5, params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_score_distribution(
                    [85, 92, 78, 88, 70, 65, 90, 82, 75, 88, 95, 60, 72, 80, 85], 5, params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_distribution(
                    grade_name, [85, 92, 78, 88, 70, 65, 90, 82, 75, 88, 95, 60, 72, 80, 85], params)
            else:
                return cg.generate_teacher_abc_pie(
                    10, 20, 15, 5, params)

        elif any(chart_name.endswith(s) for s in ('雷达图',)):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_radar(
                    student_name, subjects, [85, 92, 78, 88, 80, 76], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_radar(
                    class_name, subjects, [78, 82, 75, 70, 68, 72], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_subjects_radar(
                    grade_name, subjects, [78, 82, 75, 70], params)
            else:
                return cg.generate_teacher_radar_fill(
                    subjects, [78, 82, 75, 70, 68, 72], params)

        elif any(chart_name.endswith(s) for s in ('散点图',)):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_scatter(
                    student_name, subjects, [85, 92, 78, 88, 80, 76], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_class_scatter(
                    classes[:3], [78, 82, 75], [8, 6, 10], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_scatter(
                    grade_name, classes[:3], [78, 82, 75], [8, 6, 10], params)
            else:
                return cg.generate_teacher_scatter(
                    students[:6], [85, 92, 78, 88, 70, 65], params)

        elif any(chart_name.endswith(s) for s in ('箱线图',)):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_boxplot(
                    student_name, subjects,
                    [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95]], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_class_boxplot(
                    subjects, [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95]], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_boxplot(
                    grade_name, classes[:3],
                    [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95], [60, 68, 75, 82, 90]], params)
            else:
                return cg.generate_teacher_boxplot(
                    [[65, 72, 78, 85, 92], [70, 75, 80, 88, 95]], params)

        elif any(chart_name.endswith(s) for s in ('热力图',)):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_heatmap(
                    student_name, exams[:3], subjects[:3],
                    [[85, 92, 78], [88, 90, 82], [90, 85, 80]], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_student_heatmap(
                    students[:4], subjects[:3],
                    [[85, 92, 78], [80, 85, 82], [75, 78, 80], [88, 90, 85]], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_heatmap(
                    grade_name, classes[:3], subjects[:3],
                    [[78, 82, 75], [80, 78, 80], [75, 85, 72]], params)
            else:
                return cg.generate_teacher_heatmap(
                    [[85, 88, 82], [78, 80, 85], [92, 90, 88]],
                    subjects[:3], exams[:3], params)

        elif any(chart_name.endswith(s) for s in ('仪表盘',)):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_gauge(
                    student_name, subject, 78, params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_class_gauge(
                    class_name, 78, params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_grade_gauge(
                    grade_name, 80, params)
            else:
                return cg.generate_teacher_gauge(78, params)

        elif any(chart_name.endswith(s) for s in ('漏斗图',)):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_funnel(
                    student_name, ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_score_range_funnel(
                    ['90-100', '75-89', '60-74', '0-59'], [10, 20, 15, 5], params)
            else:
                return cg.generate_teacher_funnel(
                    [('优秀', 10), ('良好', 20), ('及格', 15), ('不及格', 5)], params)

        elif any(chart_name.endswith(s) for s in ('树图',)):
            if category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_treemap_class(
                    subjects, [78, 82, 75, 70, 68, 72], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_treemap(
                    grade_name, '1班', subjects, [78, 82, 75, 70, 68, 72], params)
            else:
                return cg.generate_teacher_treemap(
                    [('语文', 78), ('数学', 82), ('英语', 75), ('物理', 70)], params)

        elif any(chart_name.endswith(s) for s in ('关键词云',)):
            if category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_wordcloud(
                    students[:6], [85, 92, 78, 88, 70, 65], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_wordcloud(
                    grade_name, '1班',
                    ['优秀', '进步', '稳定', '波动', '下滑', '突出'],
                    [100, 80, 60, 40, 20, 50], params)
            else:
                return cg.generate_teacher_wordcloud(
                    ['优秀', '进步', '稳定', '波动', '下滑', '突出'],
                    [100, 80, 60, 40, 20, 50], params)

        elif any(chart_name.endswith(s) for s in ('平行坐标', '平行坐标系')):
            if category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_parallel(
                    students[:3], subjects[:3],
                    [[85, 92, 78], [80, 85, 82], [75, 78, 80]], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_parallel(
                    grade_name, '1班',
                    [[85, 92, 78, 88, 80, 76], [80, 85, 82, 78, 75, 70]], subjects, params)
            else:
                return cg.generate_teacher_parallel(
                    [[85, 92, 78, 88, 80, 76], [78, 85, 80, 82, 75, 70]], params)

        elif any(chart_name.endswith(s) for s in ('K线图', 'K线风格图')):
            if category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_subject_kline(
                    exams[:3], [[80, 85, 78, 82], [82, 88, 80, 85]], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_kline(
                    grade_name, '1班', exams[:3],
                    [[80, 85, 78, 82], [82, 88, 80, 85]], params)
            else:
                return cg.generate_teacher_kline(
                    ['周一', '周二', '周三', '周四', '周五'],
                    [[80, 85, 78, 82], [82, 88, 80, 85]], params)

        elif any(chart_name.endswith(s) for s in ('极坐标图', '极坐标条形图')):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_polar(
                    student_name, subjects, [85, 92, 78, 88, 80, 76], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_class_polar(
                    subjects, [78, 82, 75, 70, 68, 72], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_polar(
                    grade_name, '1班', subjects, [78, 82, 75, 70, 68, 72], params)
            else:
                return cg.generate_teacher_bar_polar(
                    subjects, [78, 82, 75, 70, 68, 72], params)

        elif any(chart_name.endswith(s) for s in ('面积图', '面积趋势图')):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_area(
                    student_name, exams[:3], [75, 80, 85], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_subject_area(
                    exams[:3], {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_area(
                    grade_name, exams[:3], classes[:3],
                    {'1班': [78, 82, 75], '2班': [80, 78, 80], '3班': [75, 85, 72]}, params)
            else:
                return cg.generate_teacher_line_area(
                    exams[:3], [82, 85, 88], params)

        elif any(chart_name.endswith(s) for s in ('半圆图', '半圆饼图')):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_half_pie(
                    student_name, subjects, [85, 92, 78, 88, 80, 76], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_class_half_pie(
                    subjects, [78, 82, 75, 70, 68, 72], params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_half_pie(
                    grade_name, '1班', subjects, [78, 82, 75, 70, 68, 72], params)
            else:
                return cg.generate_teacher_pie_half(
                    [('A等', 10), ('B等', 20), ('C等', 15), ('D等', 5)], params)

        elif any(chart_name.endswith(s) for s in ('重叠图', '重叠条形图')):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_overlap(
                    student_name, subjects, [85, 92, 78, 88, 80, 76],
                    [80, 88, 75, 85, 78, 82], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_class_overlap(
                    classes[:3], [78, 82, 75], [80, 85, 78], '期中', '期末', params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_overlap_bar(
                    grade_name, '1班', subjects, [78, 82, 75, 70, 68, 72],
                    [80, 85, 78, 72, 70, 75], params)
            else:
                return cg.generate_teacher_bar_overlap(
                    students[:4], [85, 92, 78, 88], [80, 88, 75, 85], params)

        elif any(chart_name.endswith(s) for s in ('平滑图', '平滑曲线图')):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_smooth(
                    student_name, exams[:3], [75, 80, 85], params)
            elif category_role in ('CLASS_TEACHER', 'GRADE_LEADER_SB'):
                return cg.generate_head_class_subjects_trend(
                    exams[:3], {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params)
            elif category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_smooth_line(
                    grade_name, '1班', exams[:3], [78, 82, 75], params)
            else:
                return cg.generate_teacher_line_smooth(
                    exams[:3], [82, 85, 88], params)

        elif any(chart_name.endswith(s) for s in ('堆叠图',)):
            if category_role == 'GRADE_LEADER_NJ':
                return cg.generate_dept_class_stack_bar(
                    grade_name, '1班', exams[:3],
                    {'语文': [75, 78, 80], '数学': [80, 82, 85]}, params)
            else:
                return cg.generate_teacher_bar_stack(
                    subjects, [[78, 82, 75, 70, 68, 72], [80, 85, 78, 72, 70, 75]],
                    ['第一次', '第二次'], params)

        elif any(chart_name.endswith(s) for s in ('标注图',)):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_mark_line(
                    student_name, exams[:3], [75, 80, 85], 95, 60, 78, params)
            else:
                return cg.generate_teacher_line_mark(
                    exams[:3], [82, 85, 88], params)

        elif any(chart_name.endswith(s) for s in ('标签图',)):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_pie(
                    student_name, subjects, [85, 92, 78, 88, 80, 76], params)
            else:
                return cg.generate_teacher_pie_label(
                    [('A等', 10), ('B等', 20), ('C等', 15), ('D等', 5)], params)

        elif any(chart_name.endswith(s) for s in ('填充图',)):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_radar(
                    student_name, subjects, [85, 92, 78, 88, 80, 76], params)
            else:
                return cg.generate_teacher_radar_fill(
                    subjects, [78, 82, 75, 70, 68, 72], params)

        elif any(chart_name.endswith(s) for s in ('横向图',)):
            if category_role in ('PARENT', 'STUDENT'):
                return cg.generate_parent_bar_h(
                    student_name, subjects, [85, 92, 78, 88, 80, 76], params)
            else:
                return cg.generate_teacher_bar_h(
                    students[:6], [85, 92, 78, 88, 70, 65], params)

        # 最终回退：使用默认条形图
        self.logger.warning(f'未找到图表 "{chart_name}" 的精确映射，使用智能回退生成')
        return cg.generate_teacher_rank_bar(
            students[:6], [85, 92, 78, 88, 70, 65], params)

    # ------------------------------------------------------------------
    # UI 工厂方法
    # ------------------------------------------------------------------

    def _create_label(self, text, font_size=14, bold=False, color=None,
                      alignment=None):
        """创建标签"""
        label = QLabel(str(text))
        font = QFont()
        font.setPointSize(font_size)
        font.setBold(bold)
        label.setFont(font)
        if color:
            label.setStyleSheet(f'color: {color};')
        if alignment is not None:
            label.setAlignment(alignment)
        return label

    def _create_button(self, text, bg_color=None, text_color=None,
                       radius=RADIUS_MD, height=48, font_size=14):
        """创建按钮"""
        bg = bg_color or BG_CARD
        tc = text_color or TEXT_PRIMARY
        btn = QPushButton(str(text))
        btn.setFixedHeight(height)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg};
                color: {tc};
                border: none;
                border-radius: {radius}px;
                padding: 0 {SPACING_MD}px;
                font-size: {font_size}px;
            }}
            QPushButton:hover {{
                background-color: {ACCENT_LIGHT};
            }}
            QPushButton:pressed {{
                background-color: {ACCENT};
            }}
        """)
        return btn

    def _create_status_badge(self, text, color=None):
        """创建状态标签"""
        bg = color or ACCENT
        badge = QLabel(f'  {str(text)}  ')
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(f"""
            QLabel {{
                background-color: {bg};
                color: {TEXT_PRIMARY};
                border-radius: {RADIUS_SM}px;
                padding: {SPACING_XS}px {SPACING_SM}px;
                font-size: 12px;
            }}
        """)
        badge.adjustSize()
        return badge

    def _create_divider(self):
        """创建分割线"""
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(f"""
            QFrame {{
                color: {BORDER};
                max-height: 1px;
            }}
        """)
        line.setFixedHeight(1)
        return line
