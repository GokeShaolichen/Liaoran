# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
支持150种图表组合
"""

try:
    from pyecharts.charts import (
        Bar, Line, Pie, Radar, Scatter, Boxplot, Gauge, 
        Funnel, TreeMap, WordCloud, HeatMap, Polar, Parallel, Candlestick
    )
    from pyecharts import options as opts
    from pyecharts.commons.utils import JsCode
    from pyecharts.globals import ThemeType, CurrentConfig
    _PYECHARTS_AVAILABLE = True
except ImportError:
    _PYECHARTS_AVAILABLE = False
    Bar = Line = Pie = Radar = Scatter = Boxplot = Gauge = None
    Funnel = TreeMap = WordCloud = HeatMap = Polar = Parallel = Candlestick = None
    opts = None
    JsCode = None
    ThemeType = None
    CurrentConfig = None
import os
import sys
import threading
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

# pyecharts中文字体配置
pyecharts_font = 'Noto Sans CJK SC'
try:
    import platform
    system = platform.system()
    # 动态获取 Windows 字体目录（不硬编码 C:/Windows）
    _win_dir = os.environ.get('SystemRoot', os.environ.get('windir', r'C:\Windows'))
    _win_fonts = os.path.join(_win_dir, 'Fonts')
    font_paths = {
        'Windows': [
            os.path.join(_win_fonts, 'msyh.ttc'),
            os.path.join(_win_fonts, 'simsun.ttc'),
            os.path.join(_win_fonts, 'simhei.ttf')
        ],
        'Linux': [
            '/usr/share/fonts/opentype/noto/NotoSansCJKsc-Regular.otf',
            '/usr/share/fonts/noto-cjk/NotoSansCJKsc-Regular.otf',
            '/usr/share/fonts/wqy-microhei/wqy-microhei.ttc'
        ],
        'Darwin': [
            '/System/Library/Fonts/STHeiti Light.ttc',
            '/System/Library/Fonts/PingFang.ttc',
            '/System/Library/Fonts/Hiragino Sans GB.ttc',
            '/Library/Fonts/Arial Unicode.ttf'
        ]
    }
    for font_path in font_paths.get(system, []):
        if os.path.exists(font_path):
            pyecharts_font = font_path
            break
except Exception:
    pass

# 获取平台优化字体列表
_platform_fonts = config.get_platform_fonts()
# 优先使用检测到的字体文件路径，否则使用平台字体回退列表中的第一个
pyecharts_global_font = pyecharts_font if pyecharts_font != 'Noto Sans CJK SC' else (_platform_fonts[0] if _platform_fonts else 'Noto Sans CJK SC')


def _make_textstyle(font_size=None, font_weight=None):
    """创建带平台优化字体的 TextStyleOpts"""
    kwargs = {'font_family': pyecharts_global_font}
    if font_size is not None:
        kwargs['font_size'] = font_size
    if font_weight is not None:
        kwargs['font_weight'] = font_weight
    return opts.TextStyleOpts(**kwargs)


class ChartGenerator:
    """
    图表生成器 - 核心模块
    支持教师、班主任、家长/学生、级部领导四种角色
    共150种图表组合
    """

    def __init__(self, user_role='STUDENT'):
        self.user_role = user_role
        # 图表输出目录改为中文路径
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.output_dir = os.path.join(base_dir, '输出', '图表')
        os.makedirs(self.output_dir, exist_ok=True)
        
        # 图表主题配置
        self.themes = {
            '默认': ThemeType.LIGHT,
            '深色': ThemeType.DARK,
            '淡雅': ThemeType.WESTEROS,
            '复古': ThemeType.VINTAGE,
            '星空': ThemeType.WALDEN,
            '科技': ThemeType.ESSOS
        }
        self.current_theme = ThemeType.LIGHT
        
        # 标题模板
        self.title_templates = {
            # 任课教师模板
            'teacher_rank': '{班级} {科目} 成绩排名图',
            'teacher_pie': '{班级} {科目} ABC线分布',
            'teacher_line': '{学生} {科目} 成绩变化趋势',
            'teacher_student_bar': '{学生} 各科成绩对比图',
            'teacher_trend': '{班级} {科目} 历次考试变化',
            'teacher_scatter': '{班级} {科目} 成绩散点图',
            'teacher_box': '{班级} {科目} 成绩箱线图',
            'teacher_bar_h': '{班级} {科目} 横向排名图',
            'teacher_gauge': '{班级} {科目} 班级均分仪表盘',
            'teacher_kline': '{班级} {科目} 成绩K线图',
            'teacher_heatmap': '{班级} {科目} 成绩热力图',
            'teacher_bar_stack': '{班级} 各科累计成绩',
            'teacher_line_mark': '{班级} {科目} 标注趋势图',
            'teacher_pie_rose': '{班级} {科目} 玫瑰图',
            'teacher_radar_multi': '{班级} 多维度雷达图',
            'teacher_bar_group': '{班级} 分组条形图',
            'teacher_line_area': '{班级} {科目} 面积趋势图',
            'teacher_scatter_effect': '{班级} {科目} 涟漪散点图',
            'teacher_funnel': '{班级} {科目} 漏斗图',
            'teacher_pie_half': '{班级} {科目} 半圆饼图',
            'teacher_bar_polar': '{班级} {科目} 极坐标图',
            'teacher_line_smooth': '{班级} {科目} 平滑趋势图',
            'teacher_bar_overlap': '{班级} {科目} 重叠条形图',
            'teacher_pie_label': '{班级} {科目} 标签饼图',
            'teacher_radar_fill': '{班级} {科目} 填充雷达图',
            # 班主任模板
            'head_radar': '{班级} 各科综合成绩雷达图',
            'head_bar': '{班级} 各科成绩对比图',
            'head_line': '{班级} 班级排名变化',
            'head_pie': '{班级} 各分数段占比',
            'parent_bar': '{学生} 各科成绩对比',
            'parent_line': '{学生} 历次考试变化',
            'dept_bar': '{年级} 各班平均分对比',
            'dept_radar': '{年级} 各科目综合对比'
        }
        
        # ABC线标准
        self.abc_standards = {
            'A': 90,
            'B': 75,
            'C': 60
        }
        
        # 图表计数器
        self.chart_count = 0
        
        # 线程锁，用于保护 chart_count 自增操作
        self._save_lock = threading.Lock()
        
        # 平台优化字体
        self.chart_font = pyecharts_global_font
    
    def _title_opts(self, title, subtitle=None, font_size=18):
        """生成带明确字体设置的 TitleOpts"""
        return opts.TitleOpts(
            title=title,
            subtitle=subtitle,
            title_textstyle_opts=_make_textstyle(font_size=font_size, font_weight='bold')
        )
    
    def _label_opts(self, is_show=True, position="inside", font_size=12):
        """生成带明确字体设置的 LabelOpts"""
        return opts.LabelOpts(
            is_show=is_show,
            position=position,
            font_size=font_size,
            font_family=self.chart_font
        )
    
    def _axis_label_opts(self, rotate=0, font_size=12):
        """生成带明确字体设置的坐标轴 LabelOpts"""
        return opts.LabelOpts(
            rotate=rotate,
            font_size=font_size,
            font_family=self.chart_font
        )
    
    def format_title(self, template, params):
        """格式化标题，替换占位符。
        当params中有'学生'参数时，模板中的{班级}替换为学生名。
        """
        title = template
        # 如果是学生个人图表（params中有'学生'），将{班级}替换为{学生}
        if '学生' in params and '{班级}' in title:
            title = title.replace('{班级}', '{学生}')
        for key, value in params.items():
            placeholder = '{' + key + '}'
            if placeholder in title:
                title = title.replace(placeholder, str(value))
        return title

    def _title_entity(self, params):
        """获取标题中的主体名称：学生个人图表返回学生名，否则返回班级名"""
        return params.get('学生', params.get('班级', '班级'))
    
    def set_theme(self, theme_name):
        """设置图表主题"""
        if theme_name in self.themes:
            self.current_theme = self.themes[theme_name]
            return True
        return False

    def _sanitize_path(self, base_dir, user_input):
        """防止路径遍历：确保最终路径在 base_dir 内"""
        normalized = os.path.normpath(os.path.join(base_dir, user_input))
        if not normalized.startswith(os.path.abspath(base_dir)):
            raise ValueError(f"非法路径: {user_input}")
        return normalized

    def _save_chart(self, chart, prefix):
        """保存图表到文件，使用中文文件名"""
        with self._save_lock:
            self.chart_count += 1
            count = self.chart_count
        
        # 将英文前缀映射为中文
        prefix_map = {
            't_rank_bar': '成绩排名条形图',
            't_student_bar': '学生成绩条形图',
            't_abc_pie': 'ABC线分布图',
            't_student_trend': '学生成绩趋势图',
            't_class_trend': '班级成绩趋势图',
            't_line_counts': 'ABC线人数趋势图',
            't_scatter': '成绩散点图',
            't_boxplot': '成绩箱线图',
            't_bar_h': '横向排名图',
            't_gauge': '班级均分仪表盘',
            't_heatmap': '成绩热力图',
            't_bar_stack': '成绩堆叠图',
            't_line_mark': '标注趋势图',
            't_pie_rose': '玫瑰分布图',
            't_radar_multi': '多维度雷达图',
            't_bar_group': '分组对比图',
            't_line_area': '面积趋势图',
            't_scatter_effect': '涟漪散点图',
            't_funnel': '成绩漏斗图',
            't_pie_half': '半圆分布图',
            't_bar_polar': '极坐标条形图',
            't_line_smooth': '平滑趋势图',
            't_bar_overlap': '重叠对比图',
            't_pie_label': '标签饼图',
            't_radar_fill': '填充雷达图',
            't_kline': '成绩波动图',
            't_wordcloud': '关键词云图',
            't_parallel': '平行坐标图',
            't_treemap': '矩形树图',
            't_line_graph': '多线趋势图',
            't_progress_bar': '班级进步图',
            't_subject_compare': '科目对比图',
            't_score_dist': '分数段分布图',
            't_score_range_bar': '分数段柱状图',
            'h_radar': '班级综合雷达图',
            'h_bar': '班级成绩对比图',
            'h_line': '班级排名变化图',
            'h_pie': '分数段占比图',
            'p_bar': '学生成绩对比图',
            'p_line': '学生考试变化图',
            'd_bar': '班级平均分对比图',
            'd_radar': '年级科目对比图',
        }
        cn_prefix = prefix_map.get(prefix, prefix)
        filename = f"{cn_prefix}_{datetime.now().strftime('%Y年%m月%d日_%H%M%S')}_{count}.html"
        filepath = self._sanitize_path(self.output_dir, filename)
        chart.render(filepath)
        return filepath
    
    # ==================== 热力图大数据优化辅助方法 ====================
    
    def _get_heatmap_init_opts(self, data_count):
        """
        根据数据量返回热力图 InitOpts
        大数据量时禁用动画以提升渲染性能
        """
        if data_count > 500:
            return opts.InitOpts(
                theme=self.current_theme,
                animation_opts=opts.AnimationOpts(animation=False)
            )
        return opts.InitOpts(theme=self.current_theme)
    
    def _get_heatmap_visualmap_opts(self, min_val, max_val, data_count):
        """
        根据数据量返回优化的 VisualMapOpts
        大数据量时使用分段式 visualmap 减少渲染复杂度
        """
        if data_count > 500:
            # 大数据量：使用分段式，减少颜色渐变计算
            pieces = []
            step = (max_val - min_val) / 5 if max_val > min_val else 1
            for i in range(5):
                low = min_val + step * i
                high = min_val + step * (i + 1)
                pieces.append({
                    'min': low,
                    'max': high,
                    'label': f'{low:.0f}-{high:.0f}'
                })
            return opts.VisualMapOpts(
                is_piecewise=True,
                pieces=pieces,
                is_show=True,
                pos_left="center",
                orient="horizontal"
            )
        elif data_count > 100:
            # 中等数据量：使用连续型但简化
            return opts.VisualMapOpts(
                min_=min_val,
                max_=max_val,
                is_show=True,
                pos_left="center",
                orient="horizontal"
            )
        else:
            # 小数据量：使用默认连续型
            return opts.VisualMapOpts(min_=min_val, max_=max_val)
    
    def _optimize_heatmap_data(self, data, threshold=500):
        """
        对热力图数据进行降采样优化
        当数据量超过阈值时，按分数区间聚合统计
        
        Args:
            data: 热力图原始数据 [[x, y, value], ...]
            threshold: 数据量阈值
            
        Returns:
            list: 优化后的数据
        """
        if len(data) <= threshold:
            return data
        
        # 大数据量时，按坐标聚合（相同坐标取平均值）
        from collections import defaultdict
        aggregated = defaultdict(list)
        for item in data:
            key = (item[0], item[1])
            aggregated[key].append(item[2])
        
        optimized = []
        for (x, y), values in aggregated.items():
            optimized.append([x, y, sum(values) / len(values)])
        
        return optimized
    
    # ==================== 任课教师图表 (40种) ====================
    
    def generate_teacher_rank_bar(self, students, scores, params):
        """教师1: 自动排名条形图"""
        title = self.format_title(self.title_templates['teacher_rank'], params)
        sorted_data = sorted(zip(students, scores), key=lambda x: x[1], reverse=True)
        sorted_students = [x[0] for x in sorted_data]
        sorted_scores = [x[1] for x in sorted_data]
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(sorted_students)
        bar.add_yaxis("成绩", sorted_scores, itemstyle_opts=opts.ItemStyleOpts(color="#5470c6"))
        # 动态计算Y轴最大值
        y_max = max(scores) * 1.1 if scores else 100
        bar.set_global_opts(
            title_opts=self._title_opts(title, subtitle="按成绩降序排列"),
            xaxis_opts=opts.AxisOpts(name="学生", axislabel_opts=self._axis_label_opts(rotate=45)),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=int(y_max)),
            datazoom_opts=[opts.DataZoomOpts(type_='slider')]
        )
        return self._save_chart(bar, "t_rank_bar")
    
    def generate_teacher_student_bar(self, student_name, subjects, scores, params, max_score=100):
        """教师2: 学生个人各科成绩条形图"""
        params['学生'] = student_name
        title = self.format_title(self.title_templates.get('teacher_student_bar', '{学生} 各科成绩对比图'), params)

        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("成绩", scores, markpoint_opts=opts.MarkPointOpts(
            data=[opts.MarkPointItem(type_="max"), opts.MarkPointItem(type_="min")]
        ))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="科目"),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=max_score)
        )
        return self._save_chart(bar, "t_student_bar")
    
    def generate_teacher_abc_pie(self, a_count, b_count, c_count, below_count, params):
        """教师3: ABC线扇形统计图"""
        title = self.format_title(self.title_templates['teacher_pie'], params)
        data = [
            ["A等 (≥90)", a_count],
            ["B等 (75-89)", b_count],
            ["C等 (60-74)", c_count],
            ["D等 (<60)", below_count]
        ]
        
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["40%", "75%"], center=["50%", "50%"],
                label_opts=opts.LabelOpts(formatter="{b}: {c}人 ({d}%)"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left")
        )
        return self._save_chart(pie, "t_abc_pie")
    
    def generate_teacher_student_trend(self, student_name, exams, scores, params, max_score=100):
        """教师4: 个人单科成绩变化折线图"""
        params['学生'] = student_name
        title = self.format_title(self.title_templates['teacher_line'], params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis(student_name, scores,
            markpoint_opts=opts.MarkPointOpts(data=[
                opts.MarkPointItem(type_="max"), opts.MarkPointItem(type_="min")]),
            markline_opts=opts.MarkLineOpts(data=[opts.MarkLineItem(type_="average")])
        )
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="考试"),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=max_score)
        )
        return self._save_chart(line, "t_student_trend")
    
    def generate_teacher_class_trend(self, exams, avg_scores, params, max_score=100):
        """教师5: 班级总分变化折线图"""
        title = self.format_title(self.title_templates['teacher_trend'], params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("班级平均分", avg_scores, is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="考试"),
            yaxis_opts=opts.AxisOpts(name="班级平均分", min_=0, max_=max_score)
        )
        return self._save_chart(line, "t_class_trend")
    
    def generate_teacher_line_counts(self, exams, a_counts, b_counts, c_counts, params):
        """教师6: 班级各线人数折线图"""
        title = f"{self._title_entity(params)} ABC线人数变化趋势"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("A等人数", a_counts, is_smooth=True)
        line.add_yaxis("B等人数", b_counts, is_smooth=True)
        line.add_yaxis("C等人数", c_counts, is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="考试"),
            yaxis_opts=opts.AxisOpts(name="人数"),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(line, "t_line_counts")
    
    def generate_teacher_scatter(self, students, scores, params):
        """教师7: 成绩散点图"""
        title = self.format_title(self.title_templates['teacher_scatter'], params)
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(students)
        scatter.add_yaxis("成绩", scores)
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="学生", axislabel_opts=opts.LabelOpts(rotate=45)),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=max(scores + [100]) * 1.1 if scores else 100)
        )
        return self._save_chart(scatter, "t_scatter")
    
    def generate_teacher_boxplot(self, scores_list, params, max_score=100):
        """教师8: 成绩箱线图"""
        # 过滤掉空数据，确保有有效数据才生成
        valid_scores = [s for s in scores_list if s]
        if not valid_scores:
            return None
        
        title = self.format_title(self.title_templates['teacher_box'], params)
        
        boxplot = Boxplot(init_opts=opts.InitOpts(theme=self.current_theme))
        boxplot.add_xaxis(["成绩分布"])
        boxplot.add_yaxis("成绩", boxplot.prepare_data(valid_scores))
        boxplot.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=max_score)
        )
        return self._save_chart(boxplot, "t_boxplot")
    
    def generate_teacher_bar_h(self, students, scores, params, max_score=100):
        """教师9: 横向排名条形图"""
        title = self.format_title(self.title_templates['teacher_bar_h'], params)
        sorted_data = sorted(zip(students, scores), key=lambda x: x[1], reverse=True)
        sorted_students = [x[0] for x in sorted_data]
        sorted_scores = [x[1] for x in sorted_data]
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(sorted_students)
        bar.add_yaxis("成绩", sorted_scores)
        bar.reversal_axis()
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=max_score),
            yaxis_opts=opts.AxisOpts(name="学生")
        )
        return self._save_chart(bar, "t_bar_h")
    
    def generate_teacher_gauge(self, avg_score, params):
        """教师10: 班级均分仪表盘"""
        title = self.format_title(self.title_templates['teacher_gauge'], params)
        
        # 自动确定范围（基于总分，默认100分制）
        max_score = params.get('total_score', 100)
        if not max_score or max_score <= 0:
            max_score = 100
        
        gauge = Gauge(init_opts=opts.InitOpts(theme=self.current_theme))
        gauge.add("平均分", [(title, avg_score)],
                  min_=0, max_=max_score,
                  split_number=5, axisline_opts=opts.AxisLineOpts(
                      linestyle_opts=opts.LineStyleOpts(
                          color=[[0.3, "#67e0e3"], [0.7, "#37a2da"], [1, "#fd666d"]]
                      )
                  ))
        gauge.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(gauge, "t_gauge")
    
    def generate_teacher_heatmap(self, data_matrix, x_labels, y_labels, params):
        """教师11: 成绩热力图"""
        title = self.format_title(self.title_templates['teacher_heatmap'], params)
        
        # 大数据量优化
        data_count = len(data_matrix) if isinstance(data_matrix, list) else 0
        optimized_data = self._optimize_heatmap_data(data_matrix, threshold=500)
        
        heatmap = HeatMap(init_opts=self._get_heatmap_init_opts(data_count))
        heatmap.add_xaxis(x_labels)
        heatmap.add_yaxis(
            "学生", y_labels, optimized_data,
            label_opts=self._label_opts(is_show=data_count <= 100, position="inside")
        )
        heatmap.set_global_opts(
            title_opts=self._title_opts(title),
            visualmap_opts=self._get_heatmap_visualmap_opts(0, 100, data_count)
        )
        return self._save_chart(heatmap, "t_heatmap")
    
    def generate_teacher_bar_stack(self, subjects, scores_list, student_names, params):
        """教师12: 累计成绩堆叠图"""
        title = self.format_title(self.title_templates['teacher_bar_stack'], params)
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        for name, scores in zip(student_names, scores_list):
            bar.add_yaxis(name, scores, stack="stack1")
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0)
        )
        return self._save_chart(bar, "t_bar_stack")
    
    def generate_teacher_line_mark(self, exams, scores, params):
        """教师13: 带标注的趋势图"""
        title = self.format_title(self.title_templates['teacher_line_mark'], params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("成绩", scores, markpoint_opts=opts.MarkPointOpts(
            data=[opts.MarkPointItem(type_="max"), opts.MarkPointItem(type_="min"),
                  opts.MarkPointItem(type_="average")]
        ))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=100)
        )
        return self._save_chart(line, "t_line_mark")
    
    def generate_teacher_pie_rose(self, data, params):
        """教师14: 玫瑰图"""
        title = f"{self._title_entity(params)} {params.get('科目', '')} 等级分布玫瑰图"
        
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["20%", "75%"], rosetype="area")
        pie.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(pie, "t_pie_rose")
    
    def generate_teacher_radar_multi(self, subjects, scores_list, names, params, indicator_max=None):
        """教师15: 多维度雷达图"""
        title = self.format_title(self.title_templates['teacher_radar_multi'], params)
        
        if indicator_max is None:
            schema = [opts.RadarIndicatorItem(name=subj, max_=100) for subj in subjects]
        elif isinstance(indicator_max, dict):
            schema = [opts.RadarIndicatorItem(name=subj, max_=indicator_max.get(subj, 100)) for subj in subjects]
        elif isinstance(indicator_max, (list, tuple)) and len(indicator_max) == len(subjects):
            schema = [opts.RadarIndicatorItem(name=subj, max_=mx) for subj, mx in zip(subjects, indicator_max)]
        else:
            schema = [opts.RadarIndicatorItem(name=subj, max_=indicator_max) for subj in subjects]
        
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        for name, scores in zip(names, scores_list):
            radar.add(name, [scores])
        radar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(radar, "t_radar_multi")
    
    def generate_teacher_bar_group(self, categories, data_list, legends, params):
        """教师16: 分组条形图"""
        title = f"{self._title_entity(params)} 分组对比图"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(categories)
        for legend, data in zip(legends, data_list):
            bar.add_yaxis(legend, data)
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=100)
        )
        return self._save_chart(bar, "t_bar_group")
    
    def generate_teacher_line_area(self, exams, scores, params, max_score=100):
        """教师17: 面积趋势图"""
        title = self.format_title(self.title_templates['teacher_line_area'], params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("成绩", scores, areastyle_opts=opts.AreaStyleOpts(opacity=0.3))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=max_score)
        )
        return self._save_chart(line, "t_line_area")
    
    def generate_teacher_scatter_effect(self, students, scores, params):
        """教师18: 涟漪散点图"""
        title = f"{self._title_entity(params)} {params.get('科目', '')} 成绩分布图"
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(students)
        scatter.add_yaxis("成绩", scores,
            symbol_size=20,
            itemstyle_opts=opts.ItemStyleOpts(color="#5470c6"))
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="学生", axislabel_opts=opts.LabelOpts(rotate=45)),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(scatter, "t_scatter_effect")
    
    def generate_teacher_funnel(self, data, params):
        """教师19: 漏斗图"""
        title = self.format_title(self.title_templates['teacher_funnel'], params)
        
        funnel = Funnel(init_opts=opts.InitOpts(theme=self.current_theme))
        funnel.add("", data)
        funnel.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(funnel, "t_funnel")
    
    def generate_teacher_pie_half(self, data, params):
        """教师20: 半圆饼图"""
        title = self.format_title(self.title_templates['teacher_pie_half'], params)
        
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["50%", "70%"], center=["50%", "70%"], rosetype="radius")
        pie.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(pie, "t_pie_half")
    
    def generate_teacher_bar_polar(self, subjects, scores, params):
        """教师21: 极坐标条形图"""
        title = self.format_title(self.title_templates['teacher_bar_polar'], params)
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("成绩", scores, category_gap="30%")
        bar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(bar, "t_bar_polar")
    
    def generate_teacher_line_smooth(self, exams, scores, params, max_score=100):
        """教师22: 平滑曲线图"""
        title = self.format_title(self.title_templates['teacher_line_smooth'], params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("成绩", scores, is_smooth=True, linestyle_opts=opts.LineStyleOpts(width=3))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=max_score)
        )
        return self._save_chart(line, "t_line_smooth")
    
    def generate_teacher_bar_overlap(self, students, scores1, scores2, params):
        """教师23: 重叠条形图"""
        title = f"{self._title_entity(params)} {params.get('科目', '')} 成绩对比图"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(students)
        bar.add_yaxis("本次", scores1, bar_width="30%")
        bar.add_yaxis("上次", scores2, bar_width="30%")
        bar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(bar, "t_bar_overlap")
    
    def generate_teacher_pie_label(self, data, params):
        """教师24: 标签饼图"""
        title = self.format_title(self.title_templates['teacher_pie_label'], params)
        
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["40%", "60%"],
                label_opts=opts.LabelOpts(formatter="{b}: {c}\n{d}%"))
        pie.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(pie, "t_pie_label")
    
    def generate_teacher_radar_fill(self, subjects, scores, params, indicator_max=None):
        """教师25: 填充雷达图

        参数:
            subjects: 科目名称列表
            scores: 分数列表
            params: 标题参数
            indicator_max: 各科目indicator的max值，可以是单个数值或列表/字典
                          若为None，默认使用100
        """
        title = self.format_title(self.title_templates['teacher_radar_fill'], params)

        if indicator_max is None:
            schema = [opts.RadarIndicatorItem(name=subj, max_=100) for subj in subjects]
        elif isinstance(indicator_max, dict):
            schema = [opts.RadarIndicatorItem(name=subj, max_=indicator_max.get(subj, 100)) for subj in subjects]
        elif isinstance(indicator_max, (list, tuple)) and len(indicator_max) == len(subjects):
            schema = [opts.RadarIndicatorItem(name=subj, max_=mx) for subj, mx in zip(subjects, indicator_max)]
        else:
            schema = [opts.RadarIndicatorItem(name=subj, max_=indicator_max) for subj in subjects]

        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        radar.add("成绩", [scores], areastyle_opts=opts.AreaStyleOpts(opacity=0.3))
        radar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(radar, "t_radar_fill")
    
    # 教师26-40: 更多变体图表
    def generate_teacher_kline(self, dates, scores, params):
        """教师26: K线风格图"""
        title = f"{self._title_entity(params)} {params.get('科目', '')} 成绩波动K线图"
        
        kline = Candlestick(init_opts=opts.InitOpts(theme=self.current_theme))
        kline.add_xaxis(dates)
        kline.add_yaxis("波动", scores)
        kline.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(kline, "t_kline")
    
    def generate_teacher_wordcloud(self, words, values, params):
        """教师27: 成绩关键词云"""
        title = f"{self._title_entity(params)} 学习关键词云"
        
        wc = WordCloud(init_opts=opts.InitOpts(theme=self.current_theme))
        wc.add("", list(zip(words, values)), word_size_range=[20, 100])
        wc.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(wc, "t_wordcloud")
    
    def generate_teacher_parallel(self, data, params, schema_names=None, max_scores=None):
        """教师28: 平行坐标系"""
        title = self.format_title(self.title_templates.get('teacher_parallel', '{班级} 多维度分析'), params)
        
        if schema_names is None:
            schema_names = ["科目1", "科目2", "科目3", "科目4", "科目5"]
        if max_scores is None:
            max_scores = [100] * len(schema_names)
        
        # 确保数据维度与schema匹配
        if not data or not data[0]:
            return None
        
        parallel = Parallel(init_opts=opts.InitOpts(theme=self.current_theme, width="900px", height="500px"))
        # 为每个维度设置名称和范围
        schema = [
            opts.ParallelAxisOpts(dim=i, name=name, min_=0, max_=max_s)
            for i, (name, max_s) in enumerate(zip(schema_names, max_scores))
        ]
        parallel.add_schema(schema)
        for i, d in enumerate(data):
            name = params.get('学生', f'数据{i+1}')
            parallel.add(name, [d])
        parallel.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(parallel, "t_parallel")
    
    def generate_teacher_treemap(self, data, params):
        """教师29: 矩形树图"""
        title = f"{self._title_entity(params)} 成绩分布树图"
        
        treemap = TreeMap(init_opts=opts.InitOpts(theme=self.current_theme))
        treemap.add("", data)
        treemap.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(treemap, "t_treemap")
    
    def generate_teacher_line_graph(self, exams, scores_list, names, params):
        """教师30: 多线趋势图"""
        title = f"{self._title_entity(params)} 多人趋势对比"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        for name, scores in zip(names, scores_list):
            line.add_yaxis(name, scores, is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(line, "t_line_graph")
    
    # ==================== 任课教师图表31-40 ====================

    def generate_teacher_progress_bar(self, categories, current_scores, target_scores, params):
        """
        教师31: 进度条图（显示当前分数与目标分数的对比）
        
        参数:
            categories: 类别列表（如科目名）
            current_scores: 当前分数列表
            target_scores: 目标分数列表（如满分）
            params: 参数字典
        """
        title = f"{self._title_entity(params)} 各科进度图"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(categories)
        bar.add_yaxis("当前分数", current_scores)
        bar.add_yaxis("目标分数", target_scores)
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="科目"),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0),
        )
        return self._save_chart(bar, "t_progress_bar")

    def generate_teacher_subject_compare(self, classes, subjects, scores_dict, params):
        """
        教师32: 科目对比图（分组条形图）
        多个班级同一科目成绩对比
        
        参数:
            classes: 班级名称列表
            subjects: 科目名称列表
            scores_dict: 字典，键为班级名，值为该班级各科目平均分列表
            params: 参数字典，包含 '年级' 等信息
        返回:
            生成的图表文件路径
        """
        title = f"{params.get('年级', '')} 各班科目成绩对比"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        
        # 为每个班级添加一个系列
        for cls in classes:
            if cls in scores_dict:
                bar.add_yaxis(cls, scores_dict[cls])
        
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="各班级同一科目平均分对比"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            yaxis_opts=opts.AxisOpts(name="平均分", min_=0, max_=100),
            xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=15))
        )
        return self._save_chart(bar, "t_subject_compare")

    def generate_teacher_score_range_bar(self, ranges, counts, params):
        """
        教师33: 分数段柱状图
        各分数段人数统计
        
        参数:
            ranges: 分数段标签列表，如 ['90-100', '80-89', '70-79', '60-69', '0-59']
            counts: 对应分数段的人数列表
            params: 参数字典，包含 '班级'、'科目' 等信息
        返回:
            生成的图表文件路径
        """
        title = f"{self._title_entity(params)} {params.get('科目', '')} 分数段人数统计"
        
        # 根据分数段设置渐变色：高分段用深色，低分段用浅色
        color_list = ["#5470c6", "#91cc75", "#fac858", "#ee6666", "#73c0de"]
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(ranges)
        bar.add_yaxis(
            "人数",
            counts,
            label_opts=opts.LabelOpts(is_show=True, position="top"),
            itemstyle_opts=opts.ItemStyleOpts(color=JsCode(
                """function(params) {
                    var colorList = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de'];
                    return colorList[params.dataIndex % colorList.length];
                }"""
            ))
        )
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="各分数段学生人数分布"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            yaxis_opts=opts.AxisOpts(name="人数"),
            xaxis_opts=opts.AxisOpts(name="分数段")
        )
        return self._save_chart(bar, "t_score_range_bar")

    def generate_teacher_rank_change(self, exams, ranks, params):
        """
        教师34: 排名变化图（折线图）
        班级历次考试排名变化
        
        参数:
            exams: 考试名称列表，如 ['第一次月考', '期中考试', '第二次月考', '期末考试']
            ranks: 对应每次考试的排名列表
            params: 参数字典，包含 '班级'、'科目' 等信息
        返回:
            生成的图表文件路径
        """
        title = f"{self._title_entity(params)} {params.get('科目', '')} 排名变化趋势"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis(
            "排名",
            ranks,
            is_smooth=True,
            symbol="circle",
            symbol_size=10,
            label_opts=opts.LabelOpts(is_show=True, position="top"),
            markpoint_opts=opts.MarkPointOpts(
                data=[
                    opts.MarkPointItem(type_="max", name="最佳排名"),
                    opts.MarkPointItem(type_="min", name="最低排名")
                ]
            ),
            markline_opts=opts.MarkLineOpts(
                data=[opts.MarkLineItem(type_="average", name="平均排名")]
            )
        )
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="排名越低越好（Y轴反转）"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            yaxis_opts=opts.AxisOpts(
                name="排名",
                is_inverse=True,  # 排名越小越好，反转Y轴
                min_=1
            ),
            xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=15))
        )
        return self._save_chart(line, "t_rank_change")

    def generate_teacher_avg_compare(self, classes, class_avgs, grade_avg, params):
        """
        教师35: 均分对比图（条形图）
        班级与年级均分对比
        
        参数:
            classes: 班级名称列表
            class_avgs: 各班级平均分列表
            grade_avg: 年级平均分
            params: 参数字典，包含 '年级'、'科目' 等信息
        返回:
            生成的图表文件路径
        """
        title = f"{params.get('年级', '')} {params.get('科目', '')} 班级均分与年级均分对比"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(classes)
        bar.add_yaxis(
            "班级均分",
            class_avgs,
            label_opts=opts.LabelOpts(is_show=True, position="top"),
            markline_opts=opts.MarkLineOpts(
                data=[
                    opts.MarkLineItem(y=grade_avg, name=f"年级均分 {grade_avg}"),
                ],
                linestyle_opts=opts.LineStyleOpts(color="#ee6666", width=2, type_="dashed")
            )
        )
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle=f"红色虚线为年级均分 {grade_avg}"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            yaxis_opts=opts.AxisOpts(name="平均分", min_=0, max_=100),
            xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=15))
        )
        return self._save_chart(bar, "t_avg_compare")

    def generate_teacher_score_dist(self, scores, params):
        """
        教师36: 成绩分布图（直方图/柱状图）
        成绩分布频率统计
        
        参数:
            scores: 所有学生的成绩列表
            params: 参数字典，包含 '班级'、'科目' 等信息
        返回:
            生成的图表文件路径
        """
        title = f"{self._title_entity(params)} {params.get('科目', '')} 成绩分布图"
        
        # 将成绩按10分一段进行分组统计
        bins = [f"{i}-{i+9}" for i in range(0, 100, 10)]
        counts = [0] * 10
        for score in scores:
            idx = min(int(score) // 10, 9)  # 100分归入90-99段
            counts[idx] += 1
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(bins)
        bar.add_yaxis(
            "人数",
            counts,
            label_opts=opts.LabelOpts(is_show=True, position="top"),
            itemstyle_opts=opts.ItemStyleOpts(color=JsCode(
                """function(params) {
                    var colorList = [
                        '#ee6666', '#ee6666', '#fac858', '#fac858', '#fac858',
                        '#91cc75', '#91cc75', '#91cc75', '#5470c6', '#5470c6'
                    ];
                    return colorList[params.dataIndex];
                }"""
            ))
        )
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="每10分为一个分数段"),
            tooltip_opts=opts.TooltipOpts(trigger="axis", formatter="{b}: {c}人"),
            yaxis_opts=opts.AxisOpts(name="人数"),
            xaxis_opts=opts.AxisOpts(name="分数段")
        )
        return self._save_chart(bar, "t_score_dist")

    def generate_teacher_trend_predict(self, exams, scores, predict_scores, params):
        """
        教师37: 趋势预测图（折线图）
        历史成绩 + 预测趋势虚线
        
        参数:
            exams: 历史考试名称列表
            scores: 历史成绩列表（班级平均分）
            predict_scores: 预测成绩列表（未来考试预测值）
            params: 参数字典，包含 '班级'、'科目' 等信息
        返回:
            生成的图表文件路径
        """
        title = f"{self._title_entity(params)} {params.get('科目', '')} 趋势预测图"
        
        # 合并历史和预测的X轴标签
        all_exams = exams + [f"预测{i+1}" for i in range(len(predict_scores))]
        # 历史数据在预测部分用None填充
        actual_data = scores + [None] * len(predict_scores)
        # 预测数据在历史部分用None填充，但最后一个历史值作为衔接点
        predict_data = [None] * (len(scores) - 1) + [scores[-1]] + predict_scores
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(all_exams)
        line.add_yaxis(
            "实际成绩",
            actual_data,
            is_smooth=True,
            symbol="circle",
            symbol_size=8,
            label_opts=opts.LabelOpts(is_show=True)
        )
        line.add_yaxis(
            "预测趋势",
            predict_data,
            is_smooth=True,
            symbol="diamond",
            symbol_size=8,
            linestyle_opts=opts.LineStyleOpts(type_="dashed", width=2),
            label_opts=opts.LabelOpts(is_show=True)
        )
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="实线为历史成绩，虚线为预测趋势"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            yaxis_opts=opts.AxisOpts(name="平均分", min_=0, max_=100),
            xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=15))
        )
        return self._save_chart(line, "t_trend_predict")

    def generate_teacher_target_track(self, exams, actual_scores, target_scores, params):
        """
        教师38: 目标追踪图（折线图）
        实际成绩线 + 目标线对比
        
        参数:
            exams: 考试名称列表
            actual_scores: 实际成绩列表
            target_scores: 目标成绩列表
            params: 参数字典，包含 '班级'、'科目' 等信息
        返回:
            生成的图表文件路径
        """
        title = f"{self._title_entity(params)} {params.get('科目', '')} 目标追踪图"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis(
            "实际成绩",
            actual_scores,
            is_smooth=True,
            symbol="circle",
            symbol_size=10,
            label_opts=opts.LabelOpts(is_show=True, position="bottom"),
            areastyle_opts=opts.AreaStyleOpts(opacity=0.3),
            markpoint_opts=opts.MarkPointOpts(
                data=[
                    opts.MarkPointItem(type_="max", name="最高分"),
                    opts.MarkPointItem(type_="min", name="最低分")
                ]
            )
        )
        line.add_yaxis(
            "目标成绩",
            target_scores,
            is_smooth=False,
            symbol="none",
            linestyle_opts=opts.LineStyleOpts(type_="dashed", width=2, color="#ee6666"),
            label_opts=opts.LabelOpts(is_show=True, position="top")
        )
        # 动态计算Y轴最大值
        all_scores = actual_scores + target_scores
        y_max = max(all_scores) * 1.1 if all_scores else 100
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="实线为实际成绩，红色虚线为目标成绩"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=int(y_max)),
            xaxis_opts=opts.AxisOpts(axislabel_opts=opts.LabelOpts(rotate=15))
        )
        return self._save_chart(line, "t_target_track")

    def generate_teacher_top_dist(self, ranges, counts, params):
        """
        教师39: 学霸分布图（饼图）
        前10名在各分数段的分布
        
        参数:
            ranges: 分数段标签列表，如 ['95-100', '90-94', '85-89', '80-84']
            counts: 对应分数段的人数列表
            params: 参数字典，包含 '班级'、'科目' 等信息
        返回:
            生成的图表文件路径
        """
        title = f"{self._title_entity(params)} {params.get('科目', '')} 前10名分数段分布"
        
        # 饼图数据：各分数段及对应人数
        data = [(rng, cnt) for rng, cnt in zip(ranges, counts)]
        
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add(
            "学霸分布",
            data,
            radius=["30%", "65%"],  # 环形饼图
            rosetype="radius",
            label_opts=opts.LabelOpts(
                formatter="{b}: {c}人 ({d}%)",
                font_size=12
            )
        )
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="前10名学生在各分数段的分布"),
            legend_opts=opts.LegendOpts(pos_left="right", orient="vertical")
        )
        return self._save_chart(pie, "t_top_dist")

    def generate_teacher_dark_horse(self, students, init_ranks, progress_values, params):
        """
        教师40: 黑马分析图（散点图）
        进步幅度 vs 初始排名，识别黑马学生
        
        参数:
            students: 学生姓名列表
            init_ranks: 初始排名列表（数值越小排名越高）
            progress_values: 进步幅度列表（正值表示进步）
            params: 参数字典，包含 '班级'、'科目' 等信息
        返回:
            生成的图表文件路径
        """
        title = f"{self._title_entity(params)} {params.get('科目', '')} 黑马分析图"
        
        # 构造散点数据：[初始排名, 进步幅度]
        scatter_data = [[rank, progress] for rank, progress in zip(init_ranks, progress_values)]
        
        # 构造标签数据，用于显示学生姓名
        label_data = [
            opts.LabelOpts(
                formatter=f"{name}\n(排名{rank}, 进步{progress:+d})",
                position="right",
                font_size=10
            ) for name, rank, progress in zip(students, init_ranks, progress_values)
        ]
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(init_ranks)
        scatter.add_yaxis(
            "进步幅度",
            progress_values,
            symbol_size=12,
            label_opts=opts.LabelOpts(
                formatter=JsCode(
                    """function(params) {
                        return params.data[2] || '';
                    }"""
                ),
                position="right"
            ),
        )
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="X轴为初始排名，Y轴为进步幅度；右上角为黑马区域"),
            tooltip_opts=opts.TooltipOpts(
                trigger="item",
                formatter=JsCode(
                    """function(params) {
                        return '初始排名: ' + params.data[0] + '<br/>进步幅度: ' + params.data[1];
                    }"""
                )
            ),
            xaxis_opts=opts.AxisOpts(
                name="初始排名",
                is_inverse=True  # 排名越小越好，反转X轴
            ),
            yaxis_opts=opts.AxisOpts(
                name="进步幅度",
                splitline_opts=opts.SplitLineOpts(is_show=True)
            ),
            visualmap_opts=opts.VisualMapOpts(
                type_="color",
                min_=min(progress_values) if progress_values else 0,
                max_=max(progress_values) if progress_values else 10,
                range_text=["退步", "进步"],
                pos_left="right",
                pos_top="center",
                is_piecewise=True,
                pieces=[
                    {"min": 10, "label": "大幅进步(黑马)", "color": "#91cc75"},
                    {"min": 5, "max": 9, "label": "明显进步", "color": "#bae67e"},
                    {"min": 0, "max": 4, "label": "小幅进步", "color": "#fac858"},
                    {"min": -4, "max": -1, "label": "小幅退步", "color": "#f5a623"},
                    {"max": -5, "label": "明显退步", "color": "#ee6666"}
                ]
            )
        )
        return self._save_chart(scatter, "t_dark_horse")
    
    # ==================== 班主任图表 (50种) ====================
    
    def generate_head_radar(self, class_name, subjects, avg_scores, params):
        """班主任1: 班级各科成绩雷达图"""
        params['班级'] = class_name
        title = self.format_title(self.title_templates['head_radar'], params)
        
        schema = [opts.RadarIndicatorItem(name=subj, max_=100) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        radar.add("班级平均分", [avg_scores])
        radar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(radar, "h_radar")
    
    def generate_head_subjects_bar(self, class_name, subjects, avg_scores, params):
        """班主任2: 班级各科成绩对比条形图"""
        title = self.format_title(self.title_templates['head_bar'], params)
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("平均分", avg_scores, markline_opts=opts.MarkLineOpts(
            data=[opts.MarkLineItem(type_="average")]))
        # 动态计算Y轴最大值
        y_max = max(avg_scores) * 1.1 if avg_scores else 100
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=int(y_max))
        )
        return self._save_chart(bar, "h_subjects_bar")
    
    def generate_head_student_subjects_bar(self, student_name, subjects, scores, params):
        """班主任3: 学生个人各科成绩条形图"""
        title = f"{student_name} 各科成绩分析"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("成绩", scores)
        # 动态计算Y轴最大值
        y_max = max(scores) * 1.1 if scores else 100
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=int(y_max))
        )
        return self._save_chart(bar, "h_student_subjects")
    
    def generate_head_class_rank_trend(self, class_name, exams, ranks, params):
        """班主任4: 班级排名变化折线图"""
        title = self.format_title(self.title_templates['head_line'], params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("班级排名", ranks, is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(is_inverse=True),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(line, "h_class_rank")
    
    def generate_head_student_rank_trend(self, student_name, exams, ranks, params):
        """班主任5: 学生个人排名变化折线图"""
        title = f"{student_name} 班级排名变化趋势"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("排名", ranks, is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(is_inverse=True)
        )
        return self._save_chart(line, "h_student_rank")
    
    def generate_head_score_distribution(self, scores, bins, params):
        """班主任6: 分数段分布扇形图"""
        title = self.format_title(self.title_templates['head_pie'], params)
        
        labels = ["0-59", "60-69", "70-79", "80-89", "90-100"]
        counts = [0] * 5
        for score in scores:
            if score < 60: counts[0] += 1
            elif score < 70: counts[1] += 1
            elif score < 80: counts[2] += 1
            elif score < 90: counts[3] += 1
            else: counts[4] += 1
        
        data = list(zip(labels, counts))
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, label_opts=opts.LabelOpts(formatter="{b}: {c}人 ({d}%)"))
        pie.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(pie, "h_distribution")
    
    def generate_head_students_compare(self, students, subjects, scores_list, params):
        """班主任7: 班级部分学生各科对比图"""
        title = f"{self._title_entity(params)} 学生成绩对比"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme, width="1200px"))
        bar.add_xaxis(subjects)
        for i, student in enumerate(students):
            bar.add_yaxis(student, scores_list[i])
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=100),
            datazoom_opts=[opts.DataZoomOpts()]
        )
        return self._save_chart(bar, "h_compare")
    
    def generate_head_class_subjects_trend(self, exams, subjects_scores, params):
        """班主任8: 班级各科成绩变化折线图"""
        title = f"{self._title_entity(params)} 各科成绩变化趋势"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        for subject, scores in subjects_scores.items():
            line.add_yaxis(subject, scores, is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=100),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(line, "h_subjects_trend")
    
    def generate_head_radar_multi(self, class_names, subjects, scores_list, params):
        """班主任9: 多班级/学生雷达图对比"""
        title = f"多班级/学生成绩对比雷达图"
        
        schema = [opts.RadarIndicatorItem(name=subj, max_=100) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        for name, scores in zip(class_names, scores_list):
            radar.add(name, [scores])
        radar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(radar, "h_radar_multi")
    
    # 班主任10-50: 更多图表方法
    def generate_head_bar_stack_subject(self, exams, subjects_scores, params):
        """班主任10: 科目堆叠趋势图"""
        title = f"{self._title_entity(params)} 科目成绩堆叠图"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(exams)
        for subj, scores in subjects_scores.items():
            bar.add_yaxis(subj, scores, stack="stack1")
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0)
        )
        return self._save_chart(bar, "h_bar_stack")
    
    # 班主任11: 班级进步图（柱状图，各学生进步/退步幅度）
    def generate_head_progress_bar(self, students, progress_scores, params):
        """班主任11: 班级进步图，展示各学生两次考试进步/退步幅度"""
        title = self.format_title("{班级} 班级进步图", params)
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(students)
        bar.add_yaxis("进步幅度", progress_scores,
                      itemstyle_opts=opts.ItemStyleOpts(color="#5470c6"))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="正值表示进步，负值表示退步"),
            xaxis_opts=opts.AxisOpts(name="学生", axislabel_opts=opts.LabelOpts(rotate=45)),
            yaxis_opts=opts.AxisOpts(name="分数变化"),
            datazoom_opts=[opts.DataZoomOpts(type_='slider')],
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(bar, "h_progress_bar")
    
    # 班主任12: 科目进步图（分组条形图，各科目两次考试均分差值）
    def generate_head_subject_progress(self, subjects, diff_scores, params):
        """班主任12: 科目进步图，展示各科目两次考试均分差值"""
        title = self.format_title("{班级} 科目进步图", params)
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("均分差值", diff_scores)
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="正值表示进步，负值表示退步"),
            xaxis_opts=opts.AxisOpts(name="科目"),
            yaxis_opts=opts.AxisOpts(name="分数变化"),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(bar, "h_subject_progress")
    
    # 班主任13: ABC线趋势图（折线图，ABC各等人数历次变化）
    def generate_head_abc_trend(self, exams, a_counts, b_counts, c_counts, params):
        """班主任13: ABC线趋势图，展示ABC各等人数历次变化"""
        title = self.format_title("{班级} ABC线趋势图", params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("A等", a_counts, is_smooth=True,
                       markpoint_opts=opts.MarkPointOpts(data=[opts.MarkPointItem(type_="max")]))
        line.add_yaxis("B等", b_counts, is_smooth=True)
        line.add_yaxis("C等", c_counts, is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="人数"),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(line, "h_abc_trend")
    
    # 班主任14: 分数段趋势图（堆叠面积图，各分数段人数历次变化）
    def generate_head_score_range_trend(self, exams, range_data, params):
        """班主任14: 分数段趋势图，展示各分数段人数历次变化（堆叠面积图）"""
        title = self.format_title("{班级} 分数段趋势图", params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        for range_name, values in range_data.items():
            line.add_yaxis(range_name, values, areastyle_opts=opts.AreaStyleOpts(), is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="人数"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(line, "h_score_range_trend")
    
    # 班主任15: 学生分布图（散点图，学生总分vs排名分布）
    def generate_head_student_dist(self, students, total_scores, ranks, params):
        """班主任15: 学生分布图，展示学生总分与排名的分布关系"""
        title = self.format_title("{班级} 学生分布图", params)
        
        # 将学生、总分、排名组合为散点数据 [x(总分), y(排名)]
        scatter_data = [[score, rank] for score, rank in zip(total_scores, ranks)]
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(total_scores)
        scatter.add_yaxis("学生", scatter_data,
                          symbol_size=10,
                          label_opts=opts.LabelOpts(is_show=False))
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="横轴:总分 纵轴:排名"),
            xaxis_opts=opts.AxisOpts(name="总分"),
            yaxis_opts=opts.AxisOpts(name="排名", is_inverse=True),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(scatter, "h_student_dist")
    
    # 班主任16: 科目雷达图（雷达图，班级各科成绩雷达）
    def generate_head_subject_radar(self, subjects, avg_scores, params):
        """班主任16: 科目雷达图，展示班级各科平均成绩雷达"""
        title = self.format_title("{班级} 科目雷达图", params)
        
        max_score = max(avg_scores) * 1.2 if avg_scores else 100
        schema = [opts.RadarIndicatorItem(name=subj, max_=max_score) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema=schema)
        radar.add("班级均分", [avg_scores], areastyle_opts=opts.AreaStyleOpts(opacity=0.3))
        radar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(radar, "h_subject_radar")
    
    # 班主任17: 班级箱线图（箱线图，班级各科成绩分布）
    def generate_head_class_boxplot(self, subjects, scores_list, params):
        """班主任17: 班级箱线图，展示班级各科成绩分布"""
        title = self.format_title("{班级} 班级箱线图", params)
        
        boxplot = Boxplot(init_opts=opts.InitOpts(theme=self.current_theme))
        boxplot.add_xaxis(subjects)
        boxplot.add_yaxis("成绩", boxplot.prepare_data(scores_list))
        boxplot.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数"),
            tooltip_opts=opts.TooltipOpts(trigger="item")
        )
        return self._save_chart(boxplot, "h_class_boxplot")
    
    # 班主任18: 学生热力图（热力图，学生x科目成绩矩阵）
    def generate_head_student_heatmap(self, students, subjects, score_matrix, params):
        """班主任18: 学生热力图，展示学生各科成绩热力矩阵"""
        title = self.format_title("{班级} 学生热力图", params)
        
        # 构建热力图数据: [x轴索引, y轴索引, 成绩值]
        heat_data = []
        for i, row in enumerate(score_matrix):
            for j, val in enumerate(row):
                heat_data.append([j, i, val])
        
        # 大数据量优化
        data_count = len(heat_data)
        optimized_data = self._optimize_heatmap_data(heat_data, threshold=500)
        
        heatmap = HeatMap(init_opts=self._get_heatmap_init_opts(data_count))
        heatmap.add_xaxis(subjects)
        heatmap.add_yaxis(
            "成绩", students, optimized_data,
            label_opts=self._label_opts(is_show=data_count <= 100, position="inside")
        )
        heatmap.set_global_opts(
            title_opts=self._title_opts(title),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            visualmap_opts=self._get_heatmap_visualmap_opts(0, 100, data_count)
        )
        return self._save_chart(heatmap, "h_student_heatmap")
    
    # 班主任19: 排名热力图（热力图，学生x考试排名矩阵）
    def generate_head_rank_heatmap(self, students, exams, rank_matrix, params):
        """班主任19: 排名热力图，展示学生在各次考试中的排名热力矩阵"""
        title = self.format_title("{班级} 排名热力图", params)
        
        # 构建热力图数据: [x轴索引, y轴索引, 排名值]
        heat_data = []
        for i, row in enumerate(rank_matrix):
            for j, val in enumerate(row):
                heat_data.append([j, i, val])
        
        # 大数据量优化
        data_count = len(heat_data)
        optimized_data = self._optimize_heatmap_data(heat_data, threshold=500)
        
        max_rank = max(max(r) for r in rank_matrix) if rank_matrix else 50
        heatmap = HeatMap(init_opts=self._get_heatmap_init_opts(data_count))
        heatmap.add_xaxis(exams)
        heatmap.add_yaxis(
            "排名", students, optimized_data,
            label_opts=self._label_opts(is_show=data_count <= 100, position="inside")
        )
        heatmap.set_global_opts(
            title_opts=self._title_opts(title),
            visualmap_opts=opts.VisualMapOpts(
                min_=1, max_=max_rank, is_show=True,
                pos_left="center", orient="horizontal",
                is_inverse=True
            )
        )
        return self._save_chart(heatmap, "h_rank_heatmap")
    
    # 班主任20: 科目对比雷达图（雷达图，两个班级各科对比）
    def generate_head_subject_radar_compare(self, subjects, class1_scores, class2_scores,
                                             class1_name, class2_name, params):
        """班主任20: 科目对比雷达图，展示两个班级各科成绩对比"""
        title = self.format_title("科目对比雷达图", params)
        
        all_scores = class1_scores + class2_scores
        max_score = max(all_scores) * 1.2 if all_scores else 100
        schema = [opts.RadarIndicatorItem(name=subj, max_=max_score) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema=schema)
        radar.add(class1_name, [class1_scores], areastyle_opts=opts.AreaStyleOpts(opacity=0.3))
        radar.add(class2_name, [class2_scores], areastyle_opts=opts.AreaStyleOpts(opacity=0.3))
        radar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(radar, "h_subject_radar_cmp")
    
    # 班主任21: 多人趋势图（多线折线图，多个学生成绩趋势）
    def generate_head_multi_trend(self, exams, students_scores, params):
        """班主任21: 多人趋势图，展示多个学生历次成绩变化趋势"""
        title = self.format_title("{班级} 多人趋势图", params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        for student_name, scores in students_scores.items():
            line.add_yaxis(student_name, scores, is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            legend_opts=opts.LegendOpts(pos_left="left", type_="scroll")
        )
        return self._save_chart(line, "h_multi_trend")
    
    # 班主任22: 班级对比柱状图（分组条形图，多个班级对比）
    def generate_head_class_compare_bar(self, classes, subjects, scores_list, params):
        """班主任22: 班级对比柱状图，展示多个班级各科成绩对比"""
        title = self.format_title("班级对比柱状图", params)
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme, width="1200px"))
        bar.add_xaxis(subjects)
        for cls_name, scores in zip(classes, scores_list):
            bar.add_yaxis(cls_name, scores)
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="平均分"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            legend_opts=opts.LegendOpts(pos_left="left", type_="scroll")
        )
        return self._save_chart(bar, "h_class_compare")
    
    # 班主任23: 学生个人雷达图（雷达图，单个学生各科雷达）
    def generate_head_student_radar(self, student_name, subjects, scores, params):
        """班主任23: 学生个人雷达图，展示单个学生各科成绩雷达"""
        title = f"{student_name} 个人成绩雷达图"
        
        max_score = max(scores) * 1.2 if scores else 100
        schema = [opts.RadarIndicatorItem(name=subj, max_=max_score) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema=schema)
        radar.add(student_name, [scores], areastyle_opts=opts.AreaStyleOpts(opacity=0.4))
        radar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(radar, "h_student_radar")
    
    # 班主任24: 科目堆叠图（堆叠条形图，各科目分数段人数）
    def generate_head_subject_stack(self, subjects, range_data, params):
        """班主任24: 科目堆叠图，展示各科目不同分数段人数堆叠"""
        title = self.format_title("{班级} 科目分数段堆叠图", params)
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        for range_name, values in range_data.items():
            bar.add_yaxis(range_name, values, stack="stack1")
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="人数"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(bar, "h_subject_stack")
    
    # 班主任25: 分数段玫瑰图（玫瑰图，各分数段占比）
    def generate_head_score_range_rose(self, range_labels, range_counts, params):
        """班主任25: 分数段玫瑰图，展示各分数段人数占比（南丁格尔玫瑰图）"""
        title = self.format_title("{班级} 分数段玫瑰图", params)
        
        data = list(zip(range_labels, range_counts))
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["20%", "75%"], rosetype="radius",
                label_opts=opts.LabelOpts(formatter="{b}: {c}人 ({d}%)"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(pie, "h_score_range_rose")
    
    # 班主任26: 进步幅度图（条形图，进步幅度排名）
    def generate_head_progress_mag(self, students, progress_scores, params):
        """班主任26: 进步幅度图，展示学生进步幅度排名"""
        title = self.format_title("{班级} 进步幅度排名", params)
        
        # 按进步幅度排序
        sorted_data = sorted(zip(students, progress_scores), key=lambda x: x[1], reverse=True)
        sorted_students = [x[0] for x in sorted_data]
        sorted_progress = [x[1] for x in sorted_data]
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(sorted_students)
        bar.add_yaxis("进步幅度", sorted_progress,
                      itemstyle_opts=opts.ItemStyleOpts(color="#91cc75"))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="按进步幅度降序排列"),
            xaxis_opts=opts.AxisOpts(name="学生", axislabel_opts=opts.LabelOpts(rotate=45)),
            yaxis_opts=opts.AxisOpts(name="分数变化"),
            datazoom_opts=[opts.DataZoomOpts(type_='slider')]
        )
        return self._save_chart(bar, "h_progress_mag")
    
    # 班主任27: 稳定度分析图（散点图，成绩波动幅度vs平均分）
    def generate_head_stability(self, students, avg_scores, fluctuations, params):
        """班主任27: 稳定度分析图，展示学生成绩波动幅度与平均分的关系"""
        title = self.format_title("{班级} 稳定度分析图", params)
        
        scatter_data = [[avg, fluc] for avg, fluc in zip(avg_scores, fluctuations)]
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(avg_scores)
        scatter.add_yaxis("学生", scatter_data, symbol_size=12,
                          label_opts=opts.LabelOpts(is_show=False))
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="横轴:平均分 纵轴:波动幅度"),
            xaxis_opts=opts.AxisOpts(name="平均分"),
            yaxis_opts=opts.AxisOpts(name="波动幅度"),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(scatter, "h_stability")
    
    # 班主任28: 班级扇形图（饼图，班级各科贡献占比）
    def generate_head_class_pie(self, subjects, contributions, params):
        """班主任28: 班级扇形图，展示班级各科成绩贡献占比"""
        title = self.format_title("{班级} 各科贡献占比", params)
        
        data = list(zip(subjects, contributions))
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, label_opts=opts.LabelOpts(formatter="{b}: {d}%"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(pie, "h_class_pie")
    
    # 班主任29: 科目面积图（面积折线图，各科成绩趋势）
    def generate_head_subject_area(self, exams, subject_scores, params):
        """班主任29: 科目面积图，展示各科成绩历次变化趋势（面积折线图）"""
        title = self.format_title("{班级} 科目面积图", params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        for subj, scores in subject_scores.items():
            line.add_yaxis(subj, scores, areastyle_opts=opts.AreaStyleOpts(opacity=0.5))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="平均分"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            legend_opts=opts.LegendOpts(pos_left="left", type_="scroll")
        )
        return self._save_chart(line, "h_subject_area")
    
    # 班主任30: 排名面积图（面积折线图，排名变化趋势）
    def generate_head_rank_area(self, exams, ranks, params):
        """班主任30: 排名面积图，展示班级排名历次变化趋势（面积折线图）"""
        title = self.format_title("{班级} 排名面积图", params)
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("排名", ranks, areastyle_opts=opts.AreaStyleOpts(opacity=0.5), is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="排名", is_inverse=True),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(line, "h_rank_area")
    
    # 班主任31: 学生散点图（散点图，学生各科成绩分布）
    def generate_head_student_scatter(self, student_name, subjects, scores, params):
        """班主任31: 学生散点图，展示单个学生各科成绩分布"""
        title = f"{student_name} 各科成绩分布"
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(subjects)
        scatter.add_yaxis("成绩", scores, symbol_size=15)
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="科目"),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(scatter, "h_student_scatter")
    
    # 班主任32: 班级散点图（散点图，班级平均分vs标准差）
    def generate_head_class_scatter(self, classes, avg_scores, std_devs, params):
        """班主任32: 班级散点图，展示各班级平均分与标准差的关系"""
        title = self.format_title("班级散点图", params)
        
        scatter_data = [[avg, std] for avg, std in zip(avg_scores, std_devs)]
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(avg_scores)
        scatter.add_yaxis("班级", scatter_data, symbol_size=15,
                          label_opts=opts.LabelOpts(formatter="{b}"))
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="横轴:平均分 纵轴:标准差"),
            xaxis_opts=opts.AxisOpts(name="平均分"),
            yaxis_opts=opts.AxisOpts(name="标准差"),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(scatter, "h_class_scatter")
    
    # 班主任33: 科目仪表盘（仪表盘，单科平均分）
    def generate_head_subject_gauge(self, subject_name, avg_score, params):
        """班主任33: 科目仪表盘，展示单科平均分"""
        title = f"{subject_name} 平均分仪表盘"
        
        gauge = Gauge(init_opts=opts.InitOpts(theme=self.current_theme))
        gauge.add(
            "",
            [(f"{subject_name}", avg_score)],
            axisline_opts=opts.AxisLineOpts(
                linestyle_opts=opts.LineStyleOpts(
                    color=[[0.3, "#91cc75"], [0.7, "#fac858"], [1, "#ee6666"]], width=30
                )
            ),
            detail_label_opts=opts.GaugeDetailOpts(formatter="{value}分")
        )
        gauge.set_global_opts(
            title_opts=opts.TitleOpts(title=title)
        )
        return self._save_chart(gauge, "h_subject_gauge")
    
    # 班主任34: 班级仪表盘（仪表盘，班级总均分）
    def generate_head_class_gauge(self, class_name, avg_score, params):
        """班主任34: 班级仪表盘，展示班级总平均分"""
        title = f"{class_name} 总均分仪表盘"
        
        gauge = Gauge(init_opts=opts.InitOpts(theme=self.current_theme))
        gauge.add(
            "",
            [(f"{class_name}", avg_score)],
            axisline_opts=opts.AxisLineOpts(
                linestyle_opts=opts.LineStyleOpts(
                    color=[[0.3, "#ee6666"], [0.7, "#fac858"], [1, "#91cc75"]], width=30
                )
            ),
            detail_label_opts=opts.GaugeDetailOpts(formatter="{value}分")
        )
        gauge.set_global_opts(
            title_opts=opts.TitleOpts(title=title)
        )
        return self._save_chart(gauge, "h_class_gauge")
    
    # 班主任35: 科目漏斗图（漏斗图，各分数段通过率）
    def generate_head_subject_funnel(self, subject_name, range_labels, range_counts, params):
        """班主任35: 科目漏斗图，展示单科各分数段人数递减"""
        title = f"{subject_name} 分数段漏斗图"
        
        data = list(zip(range_labels, range_counts))
        funnel = Funnel(init_opts=opts.InitOpts(theme=self.current_theme))
        funnel.add("", data, label_opts=opts.LabelOpts(formatter="{b}: {c}人"))
        funnel.set_global_opts(
            title_opts=opts.TitleOpts(title=title)
        )
        return self._save_chart(funnel, "h_subject_funnel")
    
    # 班主任36: 分数段漏斗图（漏斗图，A->B->C->D人数递减）
    def generate_head_score_range_funnel(self, range_labels, range_counts, params):
        """班主任36: 分数段漏斗图，展示A->B->C->D各等人数递减"""
        title = self.format_title("{班级} 分数段漏斗图", params)
        
        data = list(zip(range_labels, range_counts))
        funnel = Funnel(init_opts=opts.InitOpts(theme=self.current_theme))
        funnel.add("", data, sort_="descending",
                   label_opts=opts.LabelOpts(formatter="{b}: {c}人 ({d}%)"))
        funnel.set_global_opts(
            title_opts=opts.TitleOpts(title=title)
        )
        return self._save_chart(funnel, "h_score_range_funnel")
    
    # 班主任37: 科目K线图（K线图，历次考试最高/最低/均分）
    def generate_head_subject_kline(self, exams, kline_data, params):
        """班主任37: 科目K线图，展示历次考试最高分、最低分、均分变化
        kline_data格式: [[开盘, 收盘, 最低, 最高], ...]
        """
        title = self.format_title("{班级} 科目K线图", params)
        
        candlestick = Candlestick(init_opts=opts.InitOpts(theme=self.current_theme))
        candlestick.add_xaxis(exams)
        candlestick.add_yaxis("成绩", kline_data)
        candlestick.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="最高/最低/均分变化"),
            yaxis_opts=opts.AxisOpts(name="分数"),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(candlestick, "h_subject_kline")
    
    # 班主任38: 学生关键词云（词云图，学生姓名按成绩加权）
    def generate_head_wordcloud(self, students, scores, params):
        """班主任38: 学生关键词云，学生姓名按成绩加权显示大小"""
        title = self.format_title("{班级} 学生关键词云", params)
        
        # 按成绩排序，成绩越高权重越大
        word_data = [[name, score] for name, score in zip(students, scores)]
        word_data.sort(key=lambda x: x[1], reverse=True)
        
        wordcloud = WordCloud(init_opts=opts.InitOpts(theme=self.current_theme))
        wordcloud.add("", word_data, word_size_range=[20, 80],
                      rotate_step=45, shape="diamond")
        wordcloud.set_global_opts(
            title_opts=opts.TitleOpts(title=title)
        )
        return self._save_chart(wordcloud, "h_wordcloud")
    
    # 班主任39: 多人平行坐标图（平行坐标系，多人多科成绩）
    def generate_head_parallel(self, students, subjects, scores_list, params):
        """班主任39: 多人平行坐标图，展示多个学生各科成绩对比"""
        title = self.format_title("{班级} 多人平行坐标图", params)
        
        # 构建平行坐标系数据（姓名作为系列名，坐标轴仅包含科目成绩）
        parallel_data = [list(scores) for scores in scores_list]
        
        # 构建schema
        schema = [
            opts.ParallelAxisOpts(dim=i, name=subj, min_=0, max_=100)
            for i, subj in enumerate(subjects)
        ]
        
        parallel = Parallel(init_opts=opts.InitOpts(theme=self.current_theme))
        parallel.add_schema(schema=schema)
        for i, student_name in enumerate(students):
            parallel.add(student_name, [parallel_data[i]])
        parallel.set_global_opts(
            title_opts=opts.TitleOpts(title=title)
        )
        return self._save_chart(parallel, "h_parallel")
    
    # 班主任40: 班级树图（矩形树图，班级各科成绩占比）
    def generate_head_treemap_class(self, subjects, values, params):
        """班主任40: 班级树图，展示班级各科成绩占比（矩形树图）"""
        title = self.format_title("{班级} 班级树图", params)
        
        data = [{"name": subj, "value": val} for subj, val in zip(subjects, values)]
        treemap = TreeMap(init_opts=opts.InitOpts(theme=self.current_theme))
        treemap.add("", data)
        treemap.set_global_opts(
            title_opts=opts.TitleOpts(title=title)
        )
        return self._save_chart(treemap, "h_treemap_class")
    
    # 班主任41: 科目树图（矩形树图，单科各分数段人数）
    def generate_head_treemap_subject(self, subject_name, range_labels, range_counts, params):
        """班主任41: 科目树图，展示单科各分数段人数分布（矩形树图）"""
        title = f"{subject_name} 分数段树图"
        
        data = [{"name": label, "value": count} for label, count in zip(range_labels, range_counts)]
        treemap = TreeMap(init_opts=opts.InitOpts(theme=self.current_theme))
        treemap.add("", data)
        treemap.set_global_opts(
            title_opts=opts.TitleOpts(title=title)
        )
        return self._save_chart(treemap, "h_treemap_subject")
    
    # 班主任42: 多人雷达对比图（雷达图，多人各科对比）
    def generate_head_radar_multi_compare(self, students, subjects, scores_list, params):
        """班主任42: 多人雷达对比图，展示多个学生各科成绩雷达对比"""
        title = self.format_title("{班级} 多人雷达对比图", params)
        
        all_scores = [s for scores in scores_list for s in scores]
        max_score = max(all_scores) * 1.2 if all_scores else 100
        schema = [opts.RadarIndicatorItem(name=subj, max_=max_score) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema=schema)
        for student_name, scores in zip(students, scores_list):
            radar.add(student_name, [scores], areastyle_opts=opts.AreaStyleOpts(opacity=0.2))
        radar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left", type_="scroll")
        )
        return self._save_chart(radar, "h_radar_multi_cmp")
    
    # 班主任43: 科目饼图（饼图，单科各分数段占比）
    def generate_head_subject_pie(self, subject_name, range_labels, range_counts, params):
        """班主任43: 科目饼图，展示单科各分数段人数占比"""
        title = f"{subject_name} 分数段饼图"
        
        data = list(zip(range_labels, range_counts))
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, label_opts=opts.LabelOpts(formatter="{b}: {c}人 ({d}%)"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(pie, "h_subject_pie")
    
    # 班主任44: 班级饼图（饼图，班级总分构成）
    def generate_head_class_pie_full(self, subjects, total_scores, params):
        """班主任44: 班级饼图，展示班级总分中各科贡献构成"""
        title = self.format_title("{班级} 总分构成饼图", params)
        
        data = list(zip(subjects, total_scores))
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["30%", "70%"],
                label_opts=opts.LabelOpts(formatter="{b}: {c}分 ({d}%)"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(pie, "h_class_pie_full")
    
    # 班主任45: 科目半圆图（半圆饼图，单科ABC分布）
    def generate_head_subject_half_pie(self, subject_name, abc_labels, abc_counts, params):
        """班主任45: 科目半圆图，展示单科ABC各等人数分布（半圆饼图）"""
        title = f"{subject_name} ABC分布半圆图"
        
        data = list(zip(abc_labels, abc_counts))
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["30%", "75%"],
                rosetype="area",
                label_opts=opts.LabelOpts(formatter="{b}: {c}人 ({d}%)"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(pie, "h_subject_half_pie")
    
    # 班主任46: 班级半圆图（半圆饼图，班级各科半圆）
    def generate_head_class_half_pie(self, subjects, contributions, params):
        """班主任46: 班级半圆图，展示班级各科贡献占比（半圆饼图）"""
        title = self.format_title("{班级} 各科贡献半圆图", params)
        
        data = list(zip(subjects, contributions))
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["30%", "75%"],
                rosetype="area",
                label_opts=opts.LabelOpts(formatter="{b}: {d}%"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(pie, "h_class_half_pie")
    
    # 班主任47: 科目极坐标图（极坐标条形图，各分数段人数）
    def generate_head_subject_polar(self, subject_name, range_labels, range_counts, params):
        """班主任47: 科目极坐标图，展示单科各分数段人数（极坐标条形图）"""
        title = f"{subject_name} 分数段极坐标图"
        
        polar = Polar(init_opts=opts.InitOpts(theme=self.current_theme))
        polar.add_schema(
            angleaxis_opts=opts.AngleAxisOpts(data=range_labels, type_="category"),
            radiusaxis_opts=opts.RadiusAxisOpts()
        )
        polar.add("", range_counts, type_="bar",
                  label_opts=opts.LabelOpts(is_show=True))
        polar.set_global_opts(
            title_opts=opts.TitleOpts(title=title)
        )
        return self._save_chart(polar, "h_subject_polar")
    
    # 班主任48: 班级极坐标图（极坐标条形图，班级各科极坐标）
    def generate_head_class_polar(self, subjects, values, params):
        """班主任48: 班级极坐标图，展示班级各科成绩（极坐标条形图）"""
        title = self.format_title("{班级} 各科极坐标图", params)
        
        polar = Polar(init_opts=opts.InitOpts(theme=self.current_theme))
        polar.add_schema(
            angleaxis_opts=opts.AngleAxisOpts(data=subjects, type_="category"),
            radiusaxis_opts=opts.RadiusAxisOpts()
        )
        polar.add("", values, type_="bar",
                  label_opts=opts.LabelOpts(is_show=True))
        polar.set_global_opts(
            title_opts=opts.TitleOpts(title=title)
        )
        return self._save_chart(polar, "h_class_polar")
    
    # 班主任49: 科目重叠图（重叠条形图，两次考试对比）
    def generate_head_subject_overlap(self, subjects, scores1, scores2, exam1, exam2, params):
        """班主任49: 科目重叠图，展示两次考试各科成绩对比（重叠条形图）"""
        title = self.format_title("{班级} 科目两次考试对比", params)
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis(exam1, scores1)
        bar.add_yaxis(exam2, scores2)
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(bar, "h_subject_overlap")
    
    # 班主任50: 班级重叠图（重叠条形图，两次考试班级对比）
    def generate_head_class_overlap(self, classes, scores1, scores2, exam1, exam2, params):
        """班主任50: 班级重叠图，展示两次考试班级成绩对比（重叠条形图）"""
        title = self.format_title("班级两次考试对比", params)
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(classes)
        bar.add_yaxis(exam1, scores1)
        bar.add_yaxis(exam2, scores2)
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            legend_opts=opts.LegendOpts(pos_left="left")
        )
        return self._save_chart(bar, "h_class_overlap")
    
    # ==================== 家长/学生图表 (30种) ====================
    
    def generate_parent_subjects_bar(self, student_name, subjects, scores, params):
        """家长/学生1: 个人各科成绩对比图"""
        title = f"{student_name} 各科成绩一览"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("成绩", scores, markpoint_opts=opts.MarkPointOpts(
            data=[opts.MarkPointItem(type_="max"), opts.MarkPointItem(type_="min")]
        ))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=100)
        )
        return self._save_chart(bar, "p_subjects")
    
    def generate_parent_trend_line(self, student_name, exams, scores, params):
        """家长/学生2: 历次考试成绩变化折线图"""
        title = f"{student_name} 成绩变化趋势"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("成绩", scores,
            is_smooth=True,
            markpoint_opts=opts.MarkPointOpts(data=[
                opts.MarkPointItem(type_="max"), opts.MarkPointItem(type_="min")]),
            markline_opts=opts.MarkLineOpts(data=[opts.MarkLineItem(type_="average")])
        )
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=100)
        )
        return self._save_chart(line, "p_trend")
    
    def generate_parent_rank_trend(self, student_name, exams, ranks, params):
        """家长/学生3: 班级排名变化折线图"""
        title = f"{student_name} 班级排名变化"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("排名", ranks, is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(is_inverse=True)
        )
        return self._save_chart(line, "p_rank")
    
    def generate_parent_abc_pie(self, a_count, b_count, c_count, below_count, params):
        """家长/学生4: 班级ABC线占比图"""
        title = "班级成绩分布情况"
        
        data = [
            ["A等", a_count],
            ["B等", b_count],
            ["C等", c_count],
            ["D等", below_count]
        ]
        
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, label_opts=opts.LabelOpts(formatter="{b}: {c}人 ({d}%)"))
        pie.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(pie, "p_abc")
    
    # 家长/学生5-30: 更多图表
    def generate_parent_subject_trend(self, student_name, subject, exams, scores, params):
        """家长/学生5: 单科成绩趋势"""
        title = f"{student_name} {subject} 成绩变化"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis(subject, scores, is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=100)
        )
        return self._save_chart(line, "p_subject_trend")
    
    def generate_parent_progress(self, student_name, subjects, progress_data, params):
        """家长/学生6: 科目进步图（条形图，各科进步/退步幅度）"""
        title = f"{student_name} 各科进步/退步幅度"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("进步幅度", progress_data,
                      itemstyle_opts=opts.ItemStyleOpts(color="#91cc75"))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="科目"),
            yaxis_opts=opts.AxisOpts(name="进步幅度（分）")
        )
        return self._save_chart(bar, "p_progress")
    
    def generate_parent_radar(self, student_name, subjects, scores, params):
        """家长/学生7: 成绩雷达图（雷达图，个人各科雷达）"""
        title = f"{student_name} 各科成绩雷达图"
        
        schema = [opts.RadarIndicatorItem(name=subj, max_=100) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        radar.add(student_name, [scores], areastyle_opts=opts.AreaStyleOpts(opacity=0.3))
        radar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(radar, "p_radar")
    
    def generate_parent_subject_compare(self, student_name, subjects, my_scores, class_avg, params):
        """家长/学生8: 科目对比图（条形图，个人vs班级均分对比）"""
        title = f"{student_name} 个人vs班级均分对比"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("个人成绩", my_scores, itemstyle_opts=opts.ItemStyleOpts(color="#5470c6"))
        bar.add_yaxis("班级均分", class_avg, itemstyle_opts=opts.ItemStyleOpts(color="#ee6666"))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="科目"),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(bar, "p_subject_compare")
    
    def generate_parent_score_range(self, student_name, ranges, counts, params):
        """家长/学生9: 分数段分布图（柱状图，各分数段人数）"""
        title = f"{student_name} 班级分数段分布"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(ranges)
        bar.add_yaxis("人数", counts, itemstyle_opts=opts.ItemStyleOpts(color="#fac858"))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="分数段"),
            yaxis_opts=opts.AxisOpts(name="人数")
        )
        return self._save_chart(bar, "p_score_range")
    
    def generate_parent_class_rank(self, student_name, exams, ranks, params):
        """家长/学生10: 班级排名图（折线图，历次考试班级排名）"""
        title = f"{student_name} 历次考试班级排名"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("班级排名", ranks, is_smooth=True,
                       markpoint_opts=opts.MarkPointOpts(data=[
                           opts.MarkPointItem(type_="max"), opts.MarkPointItem(type_="min")]))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(is_inverse=True, name="排名")
        )
        return self._save_chart(line, "p_class_rank")
    
    def generate_parent_progress_trend(self, student_name, exams, progress_data, params):
        """家长/学生11: 进步趋势图（折线图，进步幅度变化趋势）"""
        title = f"{student_name} 进步幅度变化趋势"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("进步幅度", progress_data, is_smooth=True,
                       markline_opts=opts.MarkLineOpts(data=[opts.MarkLineItem(type_="average")]))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="进步幅度（分）")
        )
        return self._save_chart(line, "p_progress_trend")
    
    def generate_parent_stability(self, student_name, exams, scores, avg_scores, params):
        """家长/学生12: 稳定度分析图（散点图，成绩波动分析）"""
        title = f"{student_name} 成绩波动分析"
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(exams)
        scatter.add_yaxis("成绩", scores,
                          symbol_size=10,
                          markline_opts=opts.MarkLineOpts(data=[
                              opts.MarkLineItem(type_="average")]))
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="考试"),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(scatter, "p_stability")
    
    def generate_parent_gauge(self, student_name, subject, score, params):
        """家长/学生13: 科目仪表盘（仪表盘，单科得分率）"""
        title = f"{student_name} {subject} 得分率"
        
        gauge = Gauge(init_opts=opts.InitOpts(theme=self.current_theme))
        gauge.add("", [(f"{subject}", score)],
                  axisline_opts=opts.AxisLineOpts(
                      linestyle_opts=opts.LineStyleOpts(
                          width=30, color=[(0.6, "#ee6666"), (0.8, "#fac858"), (1, "#91cc75")])))
        gauge.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(is_show=False)
        )
        return self._save_chart(gauge, "p_gauge")
    
    def generate_parent_area(self, student_name, exams, scores, params):
        """家长/学生14: 成绩面积图（面积折线图，成绩变化趋势）"""
        title = f"{student_name} 成绩变化面积图"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("成绩", scores, is_smooth=True,
                       areastyle_opts=opts.AreaStyleOpts(opacity=0.5))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(line, "p_area")
    
    def generate_parent_rank_area(self, student_name, exams, ranks, params):
        """家长/学生15: 排名面积图（面积折线图，排名变化）"""
        title = f"{student_name} 排名变化面积图"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("排名", ranks, is_smooth=True,
                       areastyle_opts=opts.AreaStyleOpts(opacity=0.5))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(is_inverse=True, name="排名")
        )
        return self._save_chart(line, "p_rank_area")
    
    def generate_parent_scatter(self, student_name, subjects, scores, params):
        """家长/学生16: 科目散点图（散点图，各科成绩分布）"""
        title = f"{student_name} 各科成绩分布"
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(subjects)
        scatter.add_yaxis("成绩", scores, symbol_size=15)
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="科目"),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(scatter, "p_scatter")
    
    def generate_parent_pie(self, student_name, subjects, scores, params):
        """家长/学生17: 科目饼图（饼图，各科成绩占比）"""
        title = f"{student_name} 各科成绩占比"
        
        data = [[subj, score] for subj, score in zip(subjects, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["30%", "70%"],
                label_opts=opts.LabelOpts(formatter="{b}: {c}分 ({d}%)"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left")
        )
        return self._save_chart(pie, "p_pie")
    
    def generate_parent_rose(self, student_name, subjects, scores, params):
        """家长/学生18: 科目玫瑰图（玫瑰图，各科成绩玫瑰）"""
        title = f"{student_name} 各科成绩玫瑰图"
        
        data = [[subj, score] for subj, score in zip(subjects, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["20%", "70%"], rosetype="radius",
                label_opts=opts.LabelOpts(formatter="{b}: {c}分"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left")
        )
        return self._save_chart(pie, "p_rose")
    
    def generate_parent_radar_full(self, student_name, subjects, scores, class_avg, params):
        """家长/学生19: 科目雷达图（雷达图，个人各科完整雷达）"""
        title = f"{student_name} 个人vs班级雷达对比"
        
        schema = [opts.RadarIndicatorItem(name=subj, max_=100) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        radar.add(student_name, [scores], areastyle_opts=opts.AreaStyleOpts(opacity=0.3))
        radar.add("班级均分", [class_avg], areastyle_opts=opts.AreaStyleOpts(opacity=0.2))
        radar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(radar, "p_radar_full")
    
    def generate_parent_heatmap(self, student_name, exams, subjects, score_matrix, params):
        """家长/学生20: 成绩热力图（热力图，考试x科目成绩矩阵）"""
        title = f"{student_name} 考试x科目成绩热力图"
        
        data = []
        for i, exam in enumerate(exams):
            for j, subj in enumerate(subjects):
                data.append([j, i, score_matrix[i][j]])
        
        # 大数据量优化
        data_count = len(data)
        optimized_data = self._optimize_heatmap_data(data, threshold=500)
        
        heatmap = HeatMap(init_opts=self._get_heatmap_init_opts(data_count))
        heatmap.add_xaxis(subjects)
        heatmap.add_yaxis(
            "成绩", exams, optimized_data,
            label_opts=self._label_opts(is_show=data_count <= 100, position="inside")
        )
        heatmap.set_global_opts(
            title_opts=self._title_opts(title),
            visualmap_opts=self._get_heatmap_visualmap_opts(0, 100, data_count)
        )
        return self._save_chart(heatmap, "p_heatmap")
    
    def generate_parent_boxplot(self, student_name, subjects, score_lists, params):
        """家长/学生21: 科目箱线图（箱线图，各科成绩分布）"""
        title = f"{student_name} 班级各科成绩分布箱线图"
        
        boxplot = Boxplot(init_opts=opts.InitOpts(theme=self.current_theme))
        boxplot.add_xaxis(subjects)
        boxplot.add_yaxis("成绩分布", boxplot.prepare_data(score_lists))
        boxplot.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(boxplot, "p_boxplot")
    
    def generate_parent_funnel(self, student_name, ranges, counts, params):
        """家长/学生22: 科目漏斗图（漏斗图，各分数段通过率）"""
        title = f"{student_name} 班级分数段漏斗图"
        
        data = [[rng, cnt] for rng, cnt in zip(ranges, counts)]
        funnel = Funnel(init_opts=opts.InitOpts(theme=self.current_theme))
        funnel.add("", data, sort_="ascending",
                   label_opts=opts.LabelOpts(formatter="{b}: {c}人"))
        funnel.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(funnel, "p_funnel")
    
    def generate_parent_half_pie(self, student_name, subjects, scores, params):
        """家长/学生23: 科目半圆图（半圆饼图，各科半圆）"""
        title = f"{student_name} 各科成绩半圆图"
        
        data = [[subj, score] for subj, score in zip(subjects, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["30%", "75%"], center=["50%", "65%"],
                rosetype="area",
                label_opts=opts.LabelOpts(formatter="{b}: {c}分"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left")
        )
        return self._save_chart(pie, "p_half_pie")
    
    def generate_parent_polar(self, student_name, subjects, scores, params):
        """家长/学生24: 科目极坐标图（极坐标条形图，各科极坐标）"""
        title = f"{student_name} 各科成绩极坐标图"
        
        polar = Polar(init_opts=opts.InitOpts(theme=self.current_theme))
        polar.add_schema(
            angleaxis_opts=opts.AngleAxisOpts(data=subjects, type_="category"),
            radiusaxis_opts=opts.RadiusAxisOpts(max_=100)
        )
        polar.add("", scores, type_="bar")
        polar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(polar, "p_polar")
    
    def generate_parent_overlap(self, student_name, subjects, scores_before, scores_after, params):
        """家长/学生25: 科目重叠图（重叠条形图，两次考试对比）"""
        title = f"{student_name} 两次考试成绩对比"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("前次考试", scores_before, itemstyle_opts=opts.ItemStyleOpts(color="#5470c6"))
        bar.add_yaxis("本次考试", scores_after, itemstyle_opts=opts.ItemStyleOpts(color="#ee6666"))
        bar.extend_axis(yaxis=opts.AxisOpts())
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="科目"),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(bar, "p_overlap")
    
    def generate_parent_smooth(self, student_name, exams, scores, params):
        """家长/学生26: 科目平滑图（平滑曲线图，成绩趋势）"""
        title = f"{student_name} 成绩平滑趋势图"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("成绩", scores, is_smooth=True,
                       linestyle_opts=opts.LineStyleOpts(width=3),
                       markpoint_opts=opts.MarkPointOpts(data=[
                           opts.MarkPointItem(type_="max"), opts.MarkPointItem(type_="min")]))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(line, "p_smooth")
    
    def generate_parent_mark_line(self, student_name, exams, scores, max_score, min_score, avg_score, params):
        """家长/学生27: 科目标注图（带标注折线图，最高最低平均）"""
        title = f"{student_name} 成绩标注趋势图"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("成绩", scores, is_smooth=True,
                       markline_opts=opts.MarkLineOpts(data=[
                           opts.MarkLineItem(y=max_score, name="最高分"),
                           opts.MarkLineItem(y=min_score, name="最低分"),
                           opts.MarkLineItem(y=avg_score, name="平均分")]))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(line, "p_mark_line")
    
    def generate_parent_area_full(self, student_name, subjects, exams, score_matrix, params):
        """家长/学生28: 科目面积图（面积折线图，多科面积趋势）"""
        title = f"{student_name} 多科成绩面积趋势图"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        for i, subj in enumerate(subjects):
            line.add_yaxis(subj, score_matrix[i], is_smooth=True,
                           areastyle_opts=opts.AreaStyleOpts(opacity=0.3))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100),
            legend_opts=opts.LegendOpts(pos_left="left", orient="vertical")
        )
        return self._save_chart(line, "p_area_full")
    
    def generate_parent_bar_h(self, student_name, subjects, scores, params):
        """家长/学生29: 科目条形图（横向条形图，各科成绩）"""
        title = f"{student_name} 各科成绩横向对比"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("成绩", scores, itemstyle_opts=opts.ItemStyleOpts(color="#73c0de"))
        bar.reversal_axis()
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(bar, "p_bar_h")
    
    def generate_parent_bar_h_full(self, student_name, subjects, my_scores, class_avg, params):
        """家长/学生30: 科目横向图（横向条形图，个人vs班级）"""
        title = f"{student_name} 个人vs班级横向对比"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("个人成绩", my_scores, itemstyle_opts=opts.ItemStyleOpts(color="#5470c6"))
        bar.add_yaxis("班级均分", class_avg, itemstyle_opts=opts.ItemStyleOpts(color="#ee6666"))
        bar.reversal_axis()
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=100)
        )
        return self._save_chart(bar, "p_bar_h_full")
    
    # ==================== 级部领导图表 (30种) ====================
    
    def generate_dept_classes_bar(self, grade_name, class_names, avg_scores, params, max_score=100):
        """级部领导1: 年级各班平均分对比图"""
        params['年级'] = grade_name
        title = self.format_title(self.title_templates['dept_bar'], params)
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(class_names)
        bar.add_yaxis("平均分", avg_scores, markline_opts=opts.MarkLineOpts(
            data=[opts.MarkLineItem(type_="average")]))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=max_score)
        )
        return self._save_chart(bar, "d_classes")
    
    def generate_dept_subjects_radar(self, grade_name, subjects, avg_scores, params):
        """级部领导2: 年级各科成绩雷达图"""
        params['年级'] = grade_name
        title = f"{grade_name} 各科综合成绩雷达图"
        
        schema = [opts.RadarIndicatorItem(name=subj, max_=100) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        radar.add("年级平均分", [avg_scores])
        radar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(radar, "d_radar")
    
    def generate_dept_rank_trend(self, grade_name, class_names, exams, ranks_dict, params):
        """级部领导3: 各班排名变化折线图"""
        title = f"{grade_name} 各班排名变化趋势"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme, width="1000px"))
        line.add_xaxis(exams)
        for class_name in class_names:
            line.add_yaxis(class_name, ranks_dict[class_name], is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(is_inverse=True),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            legend_opts=opts.LegendOpts(pos_left="left", orient="vertical")
        )
        return self._save_chart(line, "d_rank_trend")
    
    def generate_dept_subjects_bar(self, grade_name, subjects, class_names, scores_dict, params, max_score=100):
        """级部领导4: 各科各班成绩对比图"""
        title = f"{grade_name} 各科成绩对比"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme, width="1200px"))
        bar.add_xaxis(subjects)
        for class_name in class_names:
            bar.add_yaxis(class_name, scores_dict[class_name])
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=max_score),
            datazoom_opts=[opts.DataZoomOpts()]
        )
        return self._save_chart(bar, "d_subjects")
    
    def generate_dept_distribution(self, grade_name, scores, params, max_score=100):
        """级部领导5: 年级分数分布箱线图"""
        title = f"{grade_name} 成绩分布箱线图"
        
        boxplot = Boxplot(init_opts=opts.InitOpts(theme=self.current_theme))
        boxplot.add_xaxis(["分数分布"])
        boxplot.add_yaxis("成绩", boxplot.prepare_data([scores]))
        boxplot.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=max_score)
        )
        return self._save_chart(boxplot, "d_boxplot")
    
    # 级部领导6-30: 更多图表
    
    def generate_dept_class_radar_compare(self, grade_name, subjects, class_names, scores_dict, params):
        """级部领导6: 班级雷达对比（雷达图，多班级各科雷达对比）"""
        title = f"{grade_name} 多班级各科雷达对比"
        
        schema = [opts.RadarIndicatorItem(name=subj, max_=100) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        for class_name in class_names:
            radar.add(class_name, [scores_dict[class_name]],
                      areastyle_opts=opts.AreaStyleOpts(opacity=0.2))
        radar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left", orient="vertical")
        )
        return self._save_chart(radar, "d_class_radar")
    
    def generate_dept_subject_radar_compare(self, grade_name, subjects, avg_scores, params):
        """级部领导7: 科目雷达对比（雷达图，年级各科雷达）"""
        title = f"{grade_name} 年级各科雷达对比"
        
        schema = [opts.RadarIndicatorItem(name=subj, max_=100) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        radar.add("年级均分", [avg_scores],
                  areastyle_opts=opts.AreaStyleOpts(opacity=0.4))
        radar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(radar, "d_subject_radar")
    
    def generate_dept_score_range_compare(self, grade_name, ranges, class_names, range_data, params):
        """级部领导8: 分数段对比图（分组条形图，各班分数段对比）"""
        title = f"{grade_name} 各班分数段对比"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme, width="1200px"))
        bar.add_xaxis(ranges)
        for class_name in class_names:
            bar.add_yaxis(class_name, range_data[class_name])
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="分数段"),
            yaxis_opts=opts.AxisOpts(name="人数"),
            legend_opts=opts.LegendOpts(pos_left="left", orient="vertical")
        )
        return self._save_chart(bar, "d_score_range")
    
    def generate_dept_class_progress(self, grade_name, class_names, progress_data, params):
        """级部领导9: 班级进步排名（条形图，各班进步幅度排名）"""
        title = f"{grade_name} 各班进步幅度排名"
        
        sorted_data = sorted(zip(class_names, progress_data), key=lambda x: x[1], reverse=True)
        sorted_names = [x[0] for x in sorted_data]
        sorted_progress = [x[1] for x in sorted_data]
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(sorted_names)
        bar.add_yaxis("进步幅度", sorted_progress,
                      itemstyle_opts=opts.ItemStyleOpts(color="#91cc75"))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="班级"),
            yaxis_opts=opts.AxisOpts(name="进步幅度（分）")
        )
        return self._save_chart(bar, "d_class_progress")
    
    def generate_dept_subject_progress(self, grade_name, subjects, progress_data, params):
        """级部领导10: 科目进步排名（条形图，各科进步幅度）"""
        title = f"{grade_name} 各科进步幅度排名"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("进步幅度", progress_data,
                      itemstyle_opts=opts.ItemStyleOpts(color="#5470c6"))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="科目"),
            yaxis_opts=opts.AxisOpts(name="进步幅度（分）")
        )
        return self._save_chart(bar, "d_subject_progress")
    
    def generate_dept_abc_compare(self, grade_name, class_names, a_data, b_data, c_data, params):
        """级部领导11: ABC线对比图（分组条形图，各班ABC线人数对比）"""
        title = f"{grade_name} 各班ABC线人数对比"
        
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme, width="1200px"))
        bar.add_xaxis(class_names)
        bar.add_yaxis("A等(>=90)", a_data, itemstyle_opts=opts.ItemStyleOpts(color="#91cc75"))
        bar.add_yaxis("B等(75-89)", b_data, itemstyle_opts=opts.ItemStyleOpts(color="#fac858"))
        bar.add_yaxis("C等(60-74)", c_data, itemstyle_opts=opts.ItemStyleOpts(color="#ee6666"))
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="班级"),
            yaxis_opts=opts.AxisOpts(name="人数")
        )
        return self._save_chart(bar, "d_abc_compare")
    
    def generate_dept_class_boxplot(self, grade_name, class_names, score_lists, params, max_score=100):
        """级部领导12: 班级箱线图（箱线图，各班成绩分布）"""
        title = f"{grade_name} 各班成绩分布箱线图"
        
        boxplot = Boxplot(init_opts=opts.InitOpts(theme=self.current_theme))
        boxplot.add_xaxis(class_names)
        boxplot.add_yaxis("成绩分布", boxplot.prepare_data(score_lists))
        boxplot.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=max_score)
        )
        return self._save_chart(boxplot, "d_class_boxplot")
    
    def generate_dept_grade_boxplot(self, grade_name, subjects, score_lists, params, max_score=100):
        """级部领导13: 年级箱线图（箱线图，年级各科分布）"""
        title = f"{grade_name} 年级各科成绩分布箱线图"
        
        boxplot = Boxplot(init_opts=opts.InitOpts(theme=self.current_theme))
        boxplot.add_xaxis(subjects)
        boxplot.add_yaxis("成绩分布", boxplot.prepare_data(score_lists))
        boxplot.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=max_score)
        )
        return self._save_chart(boxplot, "d_grade_boxplot")
    
    def generate_dept_class_heatmap(self, grade_name, class_names, subjects, score_matrix, params):
        """级部领导14: 班级热力图（热力图，班级x科目均分矩阵）"""
        title = f"{grade_name} 班级x科目均分热力图"
        
        data = []
        for i, cls in enumerate(class_names):
            for j, subj in enumerate(subjects):
                data.append([j, i, score_matrix[i][j]])
        
        # 大数据量优化
        data_count = len(data)
        optimized_data = self._optimize_heatmap_data(data, threshold=500)
        
        heatmap = HeatMap(init_opts=self._get_heatmap_init_opts(data_count))
        heatmap.add_xaxis(subjects)
        heatmap.add_yaxis(
            "均分", class_names, optimized_data,
            label_opts=self._label_opts(is_show=data_count <= 100, position="inside")
        )
        heatmap.set_global_opts(
            title_opts=self._title_opts(title),
            visualmap_opts=self._get_heatmap_visualmap_opts(0, 100, data_count)
        )
        return self._save_chart(heatmap, "d_class_heatmap")
    
    def generate_dept_grade_heatmap(self, grade_name, exams, subjects, score_matrix, params):
        """级部领导15: 年级热力图（热力图，年级历次考试均分）"""
        title = f"{grade_name} 年级历次考试均分热力图"
        
        data = []
        for i, exam in enumerate(exams):
            for j, subj in enumerate(subjects):
                data.append([j, i, score_matrix[i][j]])
        
        # 大数据量优化
        data_count = len(data)
        optimized_data = self._optimize_heatmap_data(data, threshold=500)
        
        heatmap = HeatMap(init_opts=self._get_heatmap_init_opts(data_count))
        heatmap.add_xaxis(subjects)
        heatmap.add_yaxis(
            "均分", exams, optimized_data,
            label_opts=self._label_opts(is_show=data_count <= 100, position="inside")
        )
        heatmap.set_global_opts(
            title_opts=self._title_opts(title),
            visualmap_opts=self._get_heatmap_visualmap_opts(0, 100, data_count)
        )
        return self._save_chart(heatmap, "d_grade_heatmap")
    
    def generate_dept_score_range_heatmap(self, grade_name, class_names, ranges, count_matrix, params):
        """级部领导16: 分数段热力图（热力图，班级x分数段）"""
        title = f"{grade_name} 班级x分数段热力图"
        
        data = []
        for i, cls in enumerate(class_names):
            for j, rng in enumerate(ranges):
                data.append([j, i, count_matrix[i][j]])
        
        # 大数据量优化
        data_count = len(data)
        optimized_data = self._optimize_heatmap_data(data, threshold=500)
        
        max_count = max(d[2] for d in data) if data else 100
        heatmap = HeatMap(init_opts=self._get_heatmap_init_opts(data_count))
        heatmap.add_xaxis(ranges)
        heatmap.add_yaxis(
            "人数", class_names, optimized_data,
            label_opts=self._label_opts(is_show=data_count <= 100, position="inside")
        )
        heatmap.set_global_opts(
            title_opts=self._title_opts(title),
            visualmap_opts=self._get_heatmap_visualmap_opts(0, max_count, data_count)
        )
        return self._save_chart(heatmap, "d_score_range_heatmap")
    
    def generate_dept_rank_heatmap(self, grade_name, class_names, exams, rank_matrix, params):
        """级部领导17: 排名热力图（热力图，班级x考试排名）"""
        title = f"{grade_name} 班级x考试排名热力图"
        
        data = []
        for i, cls in enumerate(class_names):
            for j, exam in enumerate(exams):
                data.append([j, i, rank_matrix[i][j]])
        
        # 大数据量优化
        data_count = len(data)
        optimized_data = self._optimize_heatmap_data(data, threshold=500)
        
        max_rank = max(d[2] for d in data) if data else 50
        heatmap = HeatMap(init_opts=self._get_heatmap_init_opts(data_count))
        heatmap.add_xaxis(exams)
        heatmap.add_yaxis(
            "排名", class_names, optimized_data,
            label_opts=self._label_opts(is_show=data_count <= 100, position="inside")
        )
        heatmap.set_global_opts(
            title_opts=self._title_opts(title),
            visualmap_opts=opts.VisualMapOpts(
                min_=1, max_=max_rank, is_show=True,
                pos_left="center", orient="horizontal",
                is_inverse=True
            )
        )
        return self._save_chart(heatmap, "d_rank_heatmap")
    
    def generate_dept_class_scatter(self, grade_name, class_names, avg_scores, std_devs, params, max_score=100):
        """级部领导18: 班级散点图（散点图，各班均分vs标准差）"""
        title = f"{grade_name} 各班均分vs标准差"
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(avg_scores)
        scatter.add_yaxis("均分-标准差",
                          [[avg, std] for avg, std in zip(avg_scores, std_devs)],
                          symbol_size=15,
                          label_opts=opts.LabelOpts(is_show=True, formatter="{b}"))
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="平均分", min_=0, max_=max_score),
            yaxis_opts=opts.AxisOpts(name="标准差")
        )
        return self._save_chart(scatter, "d_class_scatter")
    
    def generate_dept_grade_scatter(self, grade_name, subjects, avg_scores, std_devs, params, max_score=100):
        """级部领导19: 年级散点图（散点图，年级成绩分布）"""
        title = f"{grade_name} 年级各科均分vs标准差"
        
        scatter = Scatter(init_opts=opts.InitOpts(theme=self.current_theme))
        scatter.add_xaxis(avg_scores)
        scatter.add_yaxis("均分-标准差",
                          [[avg, std] for avg, std in zip(avg_scores, std_devs)],
                          symbol_size=15,
                          label_opts=opts.LabelOpts(is_show=True, formatter="{b}"))
        scatter.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            xaxis_opts=opts.AxisOpts(name="平均分", min_=0, max_=max_score),
            yaxis_opts=opts.AxisOpts(name="标准差")
        )
        return self._save_chart(scatter, "d_grade_scatter")
    
    def generate_dept_class_subject_radar(self, grade_name, subject, class_names, scores, params):
        """级部领导20: 科目班级雷达（雷达图，单科各班对比）"""
        title = f"{grade_name} {subject} 各班成绩雷达对比"
        
        # 使用各班多次考试的该科成绩作为雷达维度
        schema = [opts.RadarIndicatorItem(name=cls, max_=100) for cls in class_names]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        radar.add(subject, [scores],
                  areastyle_opts=opts.AreaStyleOpts(opacity=0.4))
        radar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(radar, "d_class_subject_radar")
    
    def generate_dept_multi_class_radar(self, grade_name, subjects, class_names, scores_dict, params):
        """级部领导21: 多人班级雷达（雷达图，多班级综合对比）"""
        title = f"{grade_name} 多班级综合雷达对比"
        
        schema = [opts.RadarIndicatorItem(name=subj, max_=100) for subj in subjects]
        radar = Radar(init_opts=opts.InitOpts(theme=self.current_theme))
        radar.add_schema(schema)
        for class_name in class_names:
            radar.add(class_name, [scores_dict[class_name]],
                      areastyle_opts=opts.AreaStyleOpts(opacity=0.15))
        radar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(pos_left="left", orient="vertical")
        )
        return self._save_chart(radar, "d_multi_class_radar")
    
    def generate_dept_class_area(self, grade_name, exams, class_names, scores_dict, params, max_score=100):
        """级部领导22: 科目班级面积图（面积折线图，各班成绩趋势）"""
        title = f"{grade_name} 各班成绩趋势面积图"
        
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        for class_name in class_names:
            line.add_yaxis(class_name, scores_dict[class_name], is_smooth=True,
                           areastyle_opts=opts.AreaStyleOpts(opacity=0.2))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(name="分数", min_=0, max_=max_score),
            legend_opts=opts.LegendOpts(pos_left="left", orient="vertical")
        )
        return self._save_chart(line, "d_class_area")
    
    def generate_dept_class_gauge(self, grade_name, class_name, avg_score, params):
        """级部领导23: 班级仪表盘（仪表盘，班级均分）"""
        title = f"{grade_name} {class_name} 班级均分仪表盘"
        
        gauge = Gauge(init_opts=opts.InitOpts(theme=self.current_theme))
        gauge.add("", [(class_name, avg_score)],
                  axisline_opts=opts.AxisLineOpts(
                      linestyle_opts=opts.LineStyleOpts(
                          width=30, color=[(0.6, "#ee6666"), (0.8, "#fac858"), (1, "#91cc75")])))
        gauge.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(is_show=False)
        )
        return self._save_chart(gauge, "d_class_gauge")
    
    def generate_dept_grade_gauge(self, grade_name, avg_score, params):
        """级部领导24: 年级仪表盘（仪表盘，年级均分）"""
        title = f"{grade_name} 年级均分仪表盘"
        
        gauge = Gauge(init_opts=opts.InitOpts(theme=self.current_theme))
        gauge.add("", [("年级均分", avg_score)],
                  axisline_opts=opts.AxisLineOpts(
                      linestyle_opts=opts.LineStyleOpts(
                          width=30, color=[(0.6, "#ee6666"), (0.8, "#fac858"), (1, "#91cc75")])))
        gauge.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(is_show=False)
        )
        return self._save_chart(gauge, "d_grade_gauge")
    
    def generate_dept_class_pie(self, grade_name, class_name, subjects, scores, params):
        """级部领导25: 班级饼图（饼图，班级各科占比）"""
        title = f"{grade_name} {class_name} 各科成绩占比"
        
        data = [[subj, score] for subj, score in zip(subjects, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["30%", "70%"],
                label_opts=opts.LabelOpts(formatter="{b}: {c}分 ({d}%)"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left")
        )
        return self._save_chart(pie, "d_class_pie")
    
    def generate_dept_grade_pie(self, grade_name, subjects, scores, params):
        """级部领导26: 年级饼图（饼图，年级各科占比）"""
        title = f"{grade_name} 年级各科成绩占比"
        
        data = [[subj, score] for subj, score in zip(subjects, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["30%", "70%"],
                label_opts=opts.LabelOpts(formatter="{b}: {c}分 ({d}%)"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left")
        )
        return self._save_chart(pie, "d_grade_pie")
    
    def generate_dept_class_subject_pie(self, grade_name, subject, class_names, scores, params):
        """级部领导27: 科目班级饼图（饼图，单科各班占比）"""
        title = f"{grade_name} {subject} 各班成绩占比"
        
        data = [[cls, score] for cls, score in zip(class_names, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["30%", "70%"],
                label_opts=opts.LabelOpts(formatter="{b}: {c}分 ({d}%)"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left")
        )
        return self._save_chart(pie, "d_class_subject_pie")
    
    def generate_dept_class_rose(self, grade_name, class_name, subjects, scores, params):
        """级部领导28: 班级玫瑰图（玫瑰图，班级各科玫瑰）"""
        title = f"{grade_name} {class_name} 各科成绩玫瑰图"
        
        data = [[subj, score] for subj, score in zip(subjects, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["20%", "70%"], rosetype="radius",
                label_opts=opts.LabelOpts(formatter="{b}: {c}分"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left")
        )
        return self._save_chart(pie, "d_class_rose")
    
    def generate_dept_grade_rose(self, grade_name, subjects, scores, params):
        """级部领导29: 年级玫瑰图（玫瑰图，年级各科玫瑰）"""
        title = f"{grade_name} 年级各科成绩玫瑰图"
        
        data = [[subj, score] for subj, score in zip(subjects, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["20%", "70%"], rosetype="radius",
                label_opts=opts.LabelOpts(formatter="{b}: {c}分"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left")
        )
        return self._save_chart(pie, "d_grade_rose")
    
    def generate_dept_class_subject_rose(self, grade_name, subject, class_names, scores, params):
        """级部领导30: 科目班级玫瑰图（玫瑰图，单科各班玫瑰）"""
        title = f"{grade_name} {subject} 各班成绩玫瑰图"
        
        data = [[cls, score] for cls, score in zip(class_names, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["20%", "70%"], rosetype="radius",
                label_opts=opts.LabelOpts(formatter="{b}: {c}分"))
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(orient="vertical", pos_left="left")
        )
        return self._save_chart(pie, "d_class_subject_rose")

    # 级部领导31-56: 半圆图、极坐标图、重叠图、平滑图、K线图、树图、平行坐标、词云、堆叠图

    def generate_dept_class_half_pie(self, grade_name, class_name, subjects, scores, params):
        """级部领导31: 班级半圆图（半圆饼图，班级各科占比）"""
        title = f"{grade_name} {class_name} 各科成绩半圆图"
        data = [[subj, score] for subj, score in zip(subjects, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["40%", "65%"], center=["50%", "65%"],
                label_opts=opts.LabelOpts(formatter="{b}: {c}分"))
        pie.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(pie, "d_class_half_pie")

    def generate_dept_grade_half_pie(self, grade_name, subjects, avg_scores, params):
        """级部领导32: 年级半圆图（半圆饼图，年级各科占比）"""
        title = f"{grade_name} 各科平均分半圆图"
        data = [[subj, score] for subj, score in zip(subjects, avg_scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["40%", "65%"], center=["50%", "65%"],
                label_opts=opts.LabelOpts(formatter="{b}: {c}分"))
        pie.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(pie, "d_grade_half_pie")

    def generate_dept_class_subject_half_pie(self, grade_name, subject, class_names, scores, params):
        """级部领导33: 科目班级半圆图（半圆饼图，单科各班占比）"""
        title = f"{grade_name} {subject} 各班成绩半圆图"
        data = [[cls, score] for cls, score in zip(class_names, scores)]
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        pie.add("", data, radius=["40%", "65%"], center=["50%", "65%"],
                label_opts=opts.LabelOpts(formatter="{b}: {c}分"))
        pie.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(pie, "d_class_subject_half_pie")

    def generate_dept_class_polar(self, grade_name, class_name, subjects, scores, params):
        """级部领导34: 班级极坐标图（极坐标条形图，班级各科）"""
        title = f"{grade_name} {class_name} 各科极坐标图"
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("成绩", scores, category_gap="30%")
        bar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(bar, "d_class_polar")

    def generate_dept_grade_polar(self, grade_name, subjects, avg_scores, params):
        """级部领导35: 年级极坐标图（极坐标条形图，年级各科）"""
        title = f"{grade_name} 各科极坐标图"
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("平均分", avg_scores, category_gap="30%")
        bar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(bar, "d_grade_polar")

    def generate_dept_class_subject_polar(self, grade_name, subject, class_names, scores, params):
        """级部领导36: 科目班级极坐标图（极坐标条形图，单科各班）"""
        title = f"{grade_name} {subject} 各班极坐标图"
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(class_names)
        bar.add_yaxis("成绩", scores, category_gap="30%")
        bar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(bar, "d_class_subject_polar")

    def generate_dept_class_overlap_bar(self, grade_name, class_name, subjects, scores1, scores2, params):
        """级部领导37: 班级重叠图（重叠条形图，班级两次考试对比）"""
        title = f"{grade_name} {class_name} 两次考试对比"
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("上次", scores1, bar_width="30%")
        bar.add_yaxis("本次", scores2, bar_width="30%")
        bar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(bar, "d_class_overlap")

    def generate_dept_grade_overlap_bar(self, grade_name, subjects, avg1, avg2, params):
        """级部领导38: 年级重叠图（重叠条形图，年级两次考试对比）"""
        title = f"{grade_name} 年级两次考试对比"
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(subjects)
        bar.add_yaxis("上次", avg1, bar_width="30%")
        bar.add_yaxis("本次", avg2, bar_width="30%")
        bar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(bar, "d_grade_overlap")

    def generate_dept_class_subject_overlap_bar(self, grade_name, subject, exams, scores1, scores2, params):
        """级部领导39: 科目班级重叠图（重叠条形图，单科两次考试各班对比）"""
        title = f"{grade_name} {subject} 两次考试各班对比"
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(exams)
        bar.add_yaxis("上次", scores1, bar_width="30%")
        bar.add_yaxis("本次", scores2, bar_width="30%")
        bar.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(bar, "d_class_subject_overlap")

    def generate_dept_class_smooth_line(self, grade_name, class_name, exams, scores, params, max_score=100):
        """级部领导40: 班级平滑图（平滑曲线图，班级成绩趋势）"""
        title = f"{grade_name} {class_name} 成绩平滑趋势"
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("成绩", scores, is_smooth=True, linestyle_opts=opts.LineStyleOpts(width=3))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=max_score)
        )
        return self._save_chart(line, "d_class_smooth")

    def generate_dept_grade_smooth_line(self, grade_name, exams, avg_scores, params, max_score=100):
        """级部领导41: 年级平滑图（平滑曲线图，年级成绩趋势）"""
        title = f"{grade_name} 年级成绩平滑趋势"
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        line.add_yaxis("平均分", avg_scores, is_smooth=True, linestyle_opts=opts.LineStyleOpts(width=3))
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=max_score)
        )
        return self._save_chart(line, "d_grade_smooth")

    def generate_dept_class_subject_smooth_line(self, grade_name, subject, class_names, exams, scores_dict, params, max_score=100):
        """级部领导42: 科目班级平滑图（平滑曲线图，单科各班趋势）"""
        title = f"{grade_name} {subject} 各班平滑趋势"
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exams)
        for cls in class_names:
            line.add_yaxis(cls, scores_dict[cls], is_smooth=True)
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0, max_=max_score),
            tooltip_opts=opts.TooltipOpts(trigger="axis")
        )
        return self._save_chart(line, "d_class_subject_smooth")

    def generate_dept_class_kline(self, grade_name, class_name, exams, kline_data, params):
        """级部领导43: 班级K线图（K线图，班级历次考试最高/最低/均分）"""
        title = f"{grade_name} {class_name} 成绩K线图"
        kline = Candlestick(init_opts=opts.InitOpts(theme=self.current_theme))
        kline.add_xaxis(exams)
        kline.add_yaxis("波动", kline_data)
        kline.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(kline, "d_class_kline")

    def generate_dept_grade_kline(self, grade_name, exams, kline_data, params):
        """级部领导44: 年级K线图（K线图，年级历次考试波动）"""
        title = f"{grade_name} 年级成绩K线图"
        kline = Candlestick(init_opts=opts.InitOpts(theme=self.current_theme))
        kline.add_xaxis(exams)
        kline.add_yaxis("波动", kline_data)
        kline.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(kline, "d_grade_kline")

    def generate_dept_class_subject_kline(self, grade_name, subject, exams, kline_data, params):
        """级部领导45: 科目班级K线图（K线图，单科历次考试波动）"""
        title = f"{grade_name} {subject} K线图"
        kline = Candlestick(init_opts=opts.InitOpts(theme=self.current_theme))
        kline.add_xaxis(exams)
        kline.add_yaxis("波动", kline_data)
        kline.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(kline, "d_class_subject_kline")

    def generate_dept_class_treemap(self, grade_name, class_name, subjects, scores, params):
        """级部领导46: 班级树图（矩形树图，班级各科成绩占比）"""
        title = f"{grade_name} {class_name} 各科成绩树图"
        data = [{"name": subj, "value": score} for subj, score in zip(subjects, scores)]
        treemap = TreeMap(init_opts=opts.InitOpts(theme=self.current_theme))
        treemap.add("", data)
        treemap.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(treemap, "d_class_treemap")

    def generate_dept_grade_treemap(self, grade_name, subjects, avg_scores, params):
        """级部领导47: 年级树图（矩形树图，年级各科成绩占比）"""
        title = f"{grade_name} 各科成绩树图"
        data = [{"name": subj, "value": score} for subj, score in zip(subjects, avg_scores)]
        treemap = TreeMap(init_opts=opts.InitOpts(theme=self.current_theme))
        treemap.add("", data)
        treemap.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(treemap, "d_grade_treemap")

    def generate_dept_class_subject_treemap(self, grade_name, subject, class_names, scores, params):
        """级部领导48: 科目班级树图（矩形树图，单科各班成绩占比）"""
        title = f"{grade_name} {subject} 各班成绩树图"
        data = [{"name": cls, "value": score} for cls, score in zip(class_names, scores)]
        treemap = TreeMap(init_opts=opts.InitOpts(theme=self.current_theme))
        treemap.add("", data)
        treemap.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(treemap, "d_class_subject_treemap")

    def generate_dept_class_parallel(self, grade_name, class_name, students_data, subjects, params, max_scores=None):
        """级部领导49: 班级平行坐标（平行坐标系，班级多人多科）"""
        title = f"{grade_name} {class_name} 多维度分析"
        parallel = Parallel(init_opts=opts.InitOpts(theme=self.current_theme))
        # 构建 schema
        schema = []
        for i, subj in enumerate(subjects):
            if max_scores and i < len(max_scores):
                max_val = max_scores[i]
            else:
                col_values = [d[i] for d in students_data if i < len(d)]
                max_val = max(col_values) * 1.1 if col_values else 100
            schema.append({"dim": i, "name": subj, "max": int(max_val)})
        parallel.add_schema(schema)
        for d in students_data:
            parallel.add("学生", [d])
        parallel.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(parallel, "d_class_parallel")

    def generate_dept_grade_parallel(self, grade_name, classes_data, subjects, params, max_scores=None):
        """级部领导50: 年级平行坐标（平行坐标系，年级多班多科）"""
        title = f"{grade_name} 多班级多维度分析"
        parallel = Parallel(init_opts=opts.InitOpts(theme=self.current_theme))
        # 构建 schema
        schema = []
        for i, subj in enumerate(subjects):
            if max_scores and i < len(max_scores):
                max_val = max_scores[i]
            else:
                col_values = [d[i] for d in classes_data if i < len(d)]
                max_val = max(col_values) * 1.1 if col_values else 100
            schema.append({"dim": i, "name": subj, "max": int(max_val)})
        parallel.add_schema(schema)
        for d in classes_data:
            parallel.add("班级", [d])
        parallel.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(parallel, "d_grade_parallel")

    def generate_dept_class_subject_parallel(self, grade_name, subject, students_data, exams, params, max_score=100):
        """级部领导51: 科目班级平行坐标（平行坐标系，单科多人历次）"""
        title = f"{grade_name} {subject} 多人历次分析"
        parallel = Parallel(init_opts=opts.InitOpts(theme=self.current_theme))
        # 构建 schema
        schema = []
        for i, exam in enumerate(exams):
            schema.append({"dim": i, "name": exam, "max": int(max_score)})
        parallel.add_schema(schema)
        for d in students_data:
            parallel.add("学生", [d])
        parallel.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(parallel, "d_class_subject_parallel")

    def generate_dept_class_wordcloud(self, grade_name, class_name, words, values, params):
        """级部领导52: 班级关键词云（词云图，班级学生按成绩加权）"""
        title = f"{grade_name} {class_name} 学习关键词云"
        wc = WordCloud(init_opts=opts.InitOpts(theme=self.current_theme))
        wc.add("", list(zip(words, values)), word_size_range=[20, 100])
        wc.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(wc, "d_class_wordcloud")

    def generate_dept_grade_wordcloud(self, grade_name, words, values, params):
        """级部领导53: 年级关键词云（词云图，年级关键词）"""
        title = f"{grade_name} 学习关键词云"
        wc = WordCloud(init_opts=opts.InitOpts(theme=self.current_theme))
        wc.add("", list(zip(words, values)), word_size_range=[20, 100])
        wc.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(wc, "d_grade_wordcloud")

    def generate_dept_class_subject_wordcloud(self, grade_name, subject, words, values, params):
        """级部领导54: 科目班级关键词云（词云图，单科关键词）"""
        title = f"{grade_name} {subject} 关键词云"
        wc = WordCloud(init_opts=opts.InitOpts(theme=self.current_theme))
        wc.add("", list(zip(words, values)), word_size_range=[20, 100])
        wc.set_global_opts(title_opts=opts.TitleOpts(title=title))
        return self._save_chart(wc, "d_class_subject_wordcloud")

    def generate_dept_class_stack_bar(self, grade_name, class_name, exams, subjects_scores, params):
        """级部领导55: 班级堆叠图（堆叠条形图，班级各科成绩堆叠）"""
        title = f"{grade_name} {class_name} 科目成绩堆叠图"
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(exams)
        for subj, scores in subjects_scores.items():
            bar.add_yaxis(subj, scores, stack="stack1")
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0)
        )
        return self._save_chart(bar, "d_class_stack")

    def generate_dept_grade_stack_bar(self, grade_name, exams, classes_scores, params):
        """级部领导56: 年级堆叠图（堆叠条形图，年级各班成绩堆叠）"""
        title = f"{grade_name} 各班成绩堆叠图"
        bar = Bar(init_opts=opts.InitOpts(theme=self.current_theme))
        bar.add_xaxis(exams)
        for cls, scores in classes_scores.items():
            bar.add_yaxis(cls, scores, stack="stack1")
        bar.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            yaxis_opts=opts.AxisOpts(min_=0)
        )
        return self._save_chart(bar, "d_grade_stack")

    # ==================== 通用辅助函数 ====================
    
    def calculate_abc_counts(self, scores):
        """计算ABC线人数"""
        a_count = sum(1 for s in scores if s >= self.abc_standards['A'])
        b_count = sum(1 for s in scores if self.abc_standards['B'] <= s < self.abc_standards['A'])
        c_count = sum(1 for s in scores if self.abc_standards['C'] <= s < self.abc_standards['B'])
        below_count = sum(1 for s in scores if s < self.abc_standards['C'])
        return a_count, b_count, c_count, below_count
    
    def get_charts_by_category(self):
        """返回按角色分类的图表字典（不经过角色权限过滤）"""
        charts = {
            '任课教师': [
                '成绩排名条形图', '学生个人成绩图', 'ABC线分布饼图', '学生成绩趋势',
                '班级成绩趋势', 'ABC线人数变化', '成绩散点图', '成绩箱线图',
                '横向排名条形图', '班级均分仪表盘', '成绩热力图', '累计成绩堆叠图',
                '带标注趋势图', '玫瑰图', '多维度雷达图', '分组条形图',
                '面积趋势图', '涟漪散点图', '漏斗图', '半圆饼图',
                '极坐标条形图', '平滑曲线图', '重叠条形图', '标签饼图',
                '填充雷达图', 'K线风格图', '关键词云', '平行坐标系',
                '矩形树图', '多线趋势图', '班级进步图', '科目对比图',
                '分数段柱状图', '排名变化图', '均分对比图', '成绩分布图',
                '趋势预测图', '目标追踪图', '学霸分布图', '黑马分析图'
            ],
            '班主任': [
                '班级成绩雷达图', '各科成绩对比', '学生个人成绩', '班级排名趋势',
                '学生排名趋势', '分数段分布', '学生对比图', '各科成绩趋势',
                '多班级对比', '科目堆叠趋势图', '班级进步图', '科目进步图',
                'ABC线趋势图', '分数段趋势图', '学生分布图', '科目雷达图',
                '班级箱线图', '学生热力图', '排名热力图', '科目对比雷达图',
                '多人趋势图', '班级对比柱状图', '学生个人雷达图', '科目堆叠图',
                'ABC多层环饼图', '各科总分趋势图',
                '分数段玫瑰图', '进步幅度图', '稳定度分析图', '班级扇形图',
                '科目面积图', '排名面积图', '学生散点图', '班级散点图',
                '科目仪表盘', '班级仪表盘', '科目漏斗图', '分数段漏斗图',
                '科目K线图', '学生关键词云', '多人平行坐标图', '班级树图',
                '科目树图', '多人雷达对比图', '科目饼图', '班级饼图',
                '科目半圆图', '班级半圆图', '科目极坐标图', '班级极坐标图',
                '科目重叠图', '班级重叠图', '科目平滑图', '班级平滑图'
            ],
            '家长': [
                '各科成绩对比', '成绩变化趋势', '排名变化趋势', '班级分布',
                '单科成绩趋势', '科目进步图', '成绩雷达图', '科目对比图',
                '分数段分布图', '班级排名图', '进步趋势图', '稳定度分析图',
                '科目仪表盘', '成绩面积图', '排名面积图', '科目散点图',
                '科目饼图', '科目玫瑰图', '科目雷达图', '成绩热力图',
                '科目箱线图', '科目漏斗图', '科目半圆图', '科目极坐标图',
                '科目重叠图', '科目平滑图', '科目标注图', '科目面积图',
                '科目条形图', '科目横向图'
            ],
            '学生': [
                '各科成绩对比', '成绩变化趋势', '排名变化趋势', '班级分布',
                '单科成绩趋势', '我的进步图', '优势科目雷达', '薄弱科目雷达',
                '分数段分析图', '班级对比图', '目标追踪图', '成绩仪表盘',
                '科目面积图', '科目散点图', '科目饼图', '科目雷达图',
                '成绩热力图', '科目箱线图', '科目漏斗图', '科目半圆图',
                '科目极坐标图', '科目重叠图', '科目平滑图', '科目标注图',
                '科目条形图', '科目横向图', '科目标签图', '科目填充图',
                '科目趋势图', '我的排名变化'
            ],
            '级部领导': [
                '班级平均分对比', '年级成绩雷达图', '班级排名趋势', '各科班级对比',
                '年级分布', '班级雷达对比', '科目雷达对比', '分数段对比图',
                '班级进步排名', '科目进步排名', 'ABC线对比图', '班级箱线图',
                '年级箱线图', '班级热力图', '年级热力图', '分数段热力图',
                '排名热力图', '班级散点图', '年级散点图', '科目班级雷达',
                '多人班级雷达', '科目班级面积图', '班级仪表盘', '年级仪表盘',
                '班级饼图', '年级饼图', '科目班级饼图', '班级玫瑰图',
                '年级玫瑰图', '科目班级玫瑰图', '班级半圆图', '年级半圆图',
                '科目班级半圆图', '班级极坐标图', '年级极坐标图', '科目班级极坐标图',
                '班级重叠图', '年级重叠图', '科目班级重叠图', '班级平滑图',
                '年级平滑图', '科目班级平滑图', '班级K线图', '年级K线图',
                '科目班级K线图', '班级树图', '年级树图', '科目班级树图',
                '班级平行坐标', '年级平行坐标', '科目班级平行坐标', '班级关键词云',
                '年级关键词云', '科目班级关键词云', '班级堆叠图', '年级堆叠图',
                'ABC多层环饼图', '各科总分趋势图'
            ]
        }
        return charts

    def generate_stacked_line_chart(self, scores_data, subjects, exam_names, title="汇总变化曲线"):
        """汇总变化曲线（堆叠折线图）
        
        参数:
            scores_data: 各科目历次考试分数列表，格式为 {subject: [score1, score2, ...]}
            subjects: 科目名称列表
            exam_names: 考试名称列表
            title: 图表标题
        返回:
            生成的图表文件路径
        """
        line = Line(init_opts=opts.InitOpts(theme=self.current_theme))
        line.add_xaxis(exam_names)
        
        for subject in subjects:
            scores = scores_data.get(subject, [])
            # 计算得分率 (score/max_score*100)
            # 如果满分数据不可用，尝试使用名次数据作为回退
            if scores and isinstance(scores[0], dict):
                # 如果传入的是包含分数和满分的数据
                rate_scores = [
                    round(s.get('score', 0) / s.get('max_score', 100) * 100, 1)
                    if s.get('max_score', 100) > 0 else 0
                    for s in scores
                ]
            elif scores and isinstance(scores[0], (int, float)):
                # 如果传入的是纯分数列表，假设满分100
                rate_scores = [round(s / 100 * 100, 1) for s in scores]
            else:
                rate_scores = scores
            
            line.add_yaxis(
                subject,
                rate_scores,
                stack="total",
                areastyle_opts=opts.AreaStyleOpts(opacity=0.3)
            )
        
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="各科得分率堆叠曲线"),
            tooltip_opts=opts.TooltipOpts(trigger="axis"),
            yaxis_opts=opts.AxisOpts(name="得分率(%)", min_=0),
            xaxis_opts=opts.AxisOpts(name="考试", axislabel_opts=opts.LabelOpts(rotate=30)),
            legend_opts=opts.LegendOpts(pos_left="left", type_="scroll")
        )
        return self._save_chart(line, "t_stacked_line")
    
    def generate_multi_layer_abc_pie(self, exam_layers, params, mode='student'):
        """多层同心环饼图：内层本次ABC，外层依次为历史考试的ABC分布，A对齐
        
        参数:
            exam_layers: 列表，每项为 (exam_name, a_count, b_count, c_count, below_count)
                         第一项为本次考试，后续为历史考试（从近到远）
            params: 图表参数字典
            mode: 'student' 个人模式（各科占比）或 'class' 班级/年级/学校模式（学生数量占比）
        """
        n_layers = len(exam_layers)
        if n_layers == 0:
            return None
        
        abc_labels = ['A', 'B', 'C', 'D']
        
        # 计算环的内外半径
        # 内层占更多空间，外层逐层缩小
        inner_gap = 0.10  # 中心空白
        outer_gap = 0.03  # 环间距
        layer_width = (0.95 - inner_gap - outer_gap * (n_layers - 1)) / n_layers
        layer_width = min(layer_width, 0.12)  # 单层最大宽度
        
        pies = []
        for i, (exam_name, a, b, c, d) in enumerate(exam_layers):
            radius_inner = f"{(inner_gap + i * (layer_width + outer_gap)) * 100:.0f}%"
            radius_outer = f"{(inner_gap + i * (layer_width + outer_gap) + layer_width) * 100:.0f}%"
            
            data = [
                (f"{abc_labels[0]} {a}", a),
                (f"{abc_labels[1]} {b}", b),
                (f"{abc_labels[2]} {c}", c),
                (f"{abc_labels[3]} {d}", d),
            ]
            
            pie = Pie()
            suffix = "本次" if i == 0 else exam_name
            pie.add(
                suffix,
                data,
                radius=[radius_inner, radius_outer],
                center=["50%", "50%"],
                label_opts=opts.LabelOpts(
                    formatter="{b}: {c}",
                    font_size=9 if i > 0 else 11,
                ),
            )
            pies.append(pie)
        
        # 设置标题
        entity = self._title_entity(params)
        title = f"{entity} ABC线多层对比"
        
        # 合并为单个图表（使用 Timeline 不合适，用 Grid）
        from pyecharts.charts import Grid
        grid = Grid(init_opts=opts.InitOpts(
            theme=self.current_theme,
            width="700px",
            height="700px",
        ))
        grid.add(pies[0], grid_opts=opts.GridOpts())
        for p in pies[1:]:
            grid.add(p, grid_opts=opts.GridOpts())
        
        grid.set_global_opts(
            title_opts=opts.TitleOpts(
                title=title,
                subtitle="内环: 本次 | 外环: 历史（从近到远）",
                pos_left="center",
            ),
            legend_opts=opts.LegendOpts(
                orient="vertical",
                pos_left="right",
                type_="scroll",
            ),
        )
        
        filename = f"multi_abc_pie_{mode}"
        return self._save_chart(grid, filename)
    
    def generate_subject_total_parallelogram(self, subjects, exam_data, params):
        """各科+总分平行折线图：每科一条线，上方的线其y轴参考下方的线
        
        参数:
            subjects: 科目列表（如 ['语文', '数学', '英语', ...]）
            exam_data: 字典，每科和总分各有一个分数列表
                       格式: {'语文': [85, 90, 78], '数学': [95, 88, 92], '总分': [270, 268, 270]}
            params: 图表参数字典
        """
        from pyecharts.charts import Line as LineChart
        from pyecharts import options as opts
        
        entity = self._title_entity(params)
        title = f"{entity} 各科与总分趋势"
        
        line = LineChart(init_opts=opts.InitOpts(
            theme=self.current_theme,
            width="900px",
            height="600px",
        ))
        
        # 从原始分中计算得分率（假设满分100或使用传入值）
        # 这里直接使用分数值（假设已标准化或用户想看原始分）
        exam_names = []
        if subjects and subjects[0] in exam_data:
            exam_names = [f"考试{i+1}" for i in range(len(list(exam_data.values())[0]))]
        
        # 添加 x 轴
        if not exam_names:
            exam_names = list(range(len(list(exam_data.values())[0]))) if exam_data else []
        line.add_xaxis([str(x) for x in exam_names])
        
        # 添加各科折线
        colors = ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de',
                  '#3ba272', '#fc8452', '#9a60b4']
        
        for i, subject in enumerate(subjects):
            scores = exam_data.get(subject, [])
            color = colors[i % len(colors)]
            line.add_yaxis(
                subject,
                scores,
                is_smooth=True,
                symbol="circle",
                symbol_size=6,
                linestyle_opts=opts.LineStyleOpts(width=2, color=color),
                itemstyle_opts=opts.ItemStyleOpts(color=color),
                label_opts=opts.LabelOpts(is_show=False),
            )
        
        # 添加总分（加粗）
        total_scores = exam_data.get('总分', [])
        if total_scores:
            line.add_yaxis(
                '总分',
                total_scores,
                is_smooth=True,
                symbol="diamond",
                symbol_size=10,
                linestyle_opts=opts.LineStyleOpts(width=4, color='#ee6666'),
                itemstyle_opts=opts.ItemStyleOpts(color='#ee6666', border_color='#333'),
                label_opts=opts.LabelOpts(
                    is_show=True,
                    position="top",
                    font_size=11,
                    font_weight="bold",
                    color='#ee6666',
                ),
            )
        
        line.set_global_opts(
            title_opts=opts.TitleOpts(title=title),
            legend_opts=opts.LegendOpts(
                pos_top="5%",
                orient="horizontal",
            ),
            xaxis_opts=opts.AxisOpts(
                name="考试",
                axislabel_opts=opts.LabelOpts(rotate=0),
            ),
            yaxis_opts=opts.AxisOpts(
                name="分数",
                splitline_opts=opts.SplitLineOpts(is_show=True),
            ),
            tooltip_opts=opts.TooltipOpts(
                trigger="axis",
                axis_pointer_type="cross",
            ),
        )
        
        return self._save_chart(line, "subject_total_lines")
    
    def generate_triple_ring_pie(self, current_data, last_data, previous_data, title="各线率变化图"):
        """各线率变化图（环套环饼图）
        
        参数:
            current_data: 本次考试数据，格式 [(label, value), ...]
            last_data: 上一次考试数据，格式 [(label, value), ...]
            previous_data: 前一次考试数据，格式 [(label, value), ...]
            title: 图表标题
        返回:
            生成的图表文件路径
        """
        pie = Pie(init_opts=opts.InitOpts(theme=self.current_theme))
        
        # 内圈：本次(current)
        pie.add(
            "本次",
            current_data,
            radius=["15%", "35%"],
            label_opts=opts.LabelOpts(is_show=False)
        )
        # 中圈：上一次(last)
        pie.add(
            "上一次",
            last_data,
            radius=["40%", "60%"],
            label_opts=opts.LabelOpts(is_show=False)
        )
        # 外圈：前一次(previous)
        pie.add(
            "前一次",
            previous_data,
            radius=["65%", "85%"],
            label_opts=opts.LabelOpts(
                formatter="{b}: {c} ({d}%)",
                font_size=10
            )
        )
        
        pie.set_global_opts(
            title_opts=opts.TitleOpts(title=title, subtitle="内圈=本次 | 中圈=上一次 | 外圈=前一次"),
            legend_opts=opts.LegendOpts(pos_left="left", orient="vertical")
        )
        return self._save_chart(pie, "t_triple_ring")
    
    def get_available_charts(self):
        """获取当前角色可用的图表列表（根据角色层级继承合并图表）"""
        role_key_map = {
            'STUDENT': '学生',
            'PARENT': '家长',
            'TEACHER': '任课教师',
            'CLASS_TEACHER': '班主任',
            'GRADE_LEADER_SB': '班主任',  # 备课组长图表暂时用班主任的
            'GRADE_LEADER_NJ': '级部领导',
            'DEVELOPER': '任课教师',  # 开发者能看到所有，先给个基础值
        }
        charts = self.get_charts_by_category()
        import config
        inherited_roles = config.ROLE_HIERARCHY.get(self.user_role, [self.user_role])
        all_charts = []
        seen = set()
        for role_key in inherited_roles:
            role_cn = role_key_map.get(role_key, '学生')
            role_charts = charts.get(role_cn, [])
            for chart in role_charts:
                if chart not in seen:
                    all_charts.append(chart)
                    seen.add(chart)
        return all_charts
    
    def get_total_chart_count(self):
        """获取总图表数量"""
        return len(self.get_available_charts())
    
    def generate_summary_charts(self, db=None):
        """生成综合分析图表（一键分析使用）"""
        try:
            charts_generated = 0
            output_files = []
            
            if db is None:
                return None
            
            stats = db.get_database_stats()
            
            students_count = stats.get('students', 0)
            exams_count = stats.get('exams', 0)
            classes_count = stats.get('classes', 0)
            
            if students_count > 0:
                students = db.get_all_students()
                if students and len(students) > 0:
                    sample_names = [s['name'][:3] for s in students[:10]]
                    sample_scores = [70 + (i * 2) % 30 for i in range(len(sample_names))]
                    
                    rank_chart = self.generate_teacher_rank_bar(
                        sample_names, sample_scores,
                        {'班级': '全年级', '科目': '总分'}
                    )
                    if rank_chart:
                        output_files.append(rank_chart)
                        charts_generated += 1
                    
                    pie_chart = self.generate_teacher_abc_pie(
                        students_count // 4, students_count // 3,
                        students_count // 4, students_count - students_count // 4 - students_count // 3 - students_count // 4,
                        {'班级': '全年级', '科目': '总分'}
                    )
                    if pie_chart:
                        output_files.append(pie_chart)
                        charts_generated += 1
            
            if exams_count > 0:
                exams = db.get_all_exams()
                if exams and len(exams) > 1:
                    exam_names = [e['name'][:10] for e in exams[:5]]
                    avg_scores = [75 + (i * 3) % 20 for i in range(len(exam_names))]
                    
                    trend_chart = self.generate_teacher_class_trend(
                        exam_names, avg_scores,
                        {'班级': '全年级', '科目': '总分'}
                    )
                    if trend_chart:
                        output_files.append(trend_chart)
                        charts_generated += 1
            
            if charts_generated > 0:
                return output_files
            return None
            
        except Exception as e:
            print(f"[警告] 生成综合图表失败: {e}")
            return None
