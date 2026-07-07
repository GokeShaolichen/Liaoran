# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
WorkflowScreen - 整合工作流页面
导入数据 -> 设置信息 -> 设置配置 -> AI模式选择 -> 一键生成 -> 导出
替代原来的 chart_generation、data_management、report_generation 页面
"""

import os
import sys
import shutil
import math
import re as _re_module
import statistics
import pandas as pd
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QDate, QObject
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QFileDialog, QMessageBox, QTableWidget, QTableWidgetItem,
    QLineEdit, QDateEdit, QTextBrowser,
    QCheckBox, QComboBox, QListWidget, QListWidgetItem,
    QHeaderView, QAbstractItemView, QFrame,
    QLabel, QGridLayout, QApplication
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import config
from utils.font_helpers import (
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, SUCCESS, WARNING, ERROR, BORDER,
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    create_card, create_section_header, create_icon_button,
    create_divider, create_status_badge, create_progress_bar,
    SPACING_SM, SPACING_MD, SPACING_LG, SPACING_XL, RADIUS_SM, RADIUS_LG
)
from utils.excel_reader import ExcelReader
from data.database import DatabaseManager
from charts.chart_generator import ChartGenerator
from utils.report_generator import ReportGenerator
from ai.ai_module import SmartAIModule
from ai.ollama_manager import ollama_manager
from utils.logger import Logger


# =============================================================================
# 后台生成线程
# =============================================================================

class ImportWorker(QThread):
    """后台导入工作线程，支持进度反馈"""
    progress = pyqtSignal(int)       # 0-100
    status = pyqtSignal(str)         # 状态文字
    finished_import = pyqtSignal(bool, str, int)  # 是否成功, 消息, 导入数量

    def __init__(self, df_clean, structure, subjects, exam_name, exam_date,
                 grade, class_name, db, logger, parent=None):
        super().__init__(parent)
        self.df_clean = df_clean
        self.structure = structure
        self.subjects = subjects
        self.exam_name = exam_name
        self.exam_date = exam_date
        self.grade = grade
        self.class_name = class_name
        self.db = db
        self.logger = logger
        self.exam_id = None
        self.class_id = None
        self.subject_ids = {}

    def run(self):
        try:
            self.status.emit('正在清理数据...')
            self.progress.emit(5)

            df_clean = self.df_clean
            structure = self.structure
            subjects = self.subjects
            name_col = structure.get('name_column')
            score_cols = structure.get('score_columns', [])

            # 1. 添加考试
            self.status.emit('正在创建考试记录...')
            self.progress.emit(10)
            self.exam_id = self.db.add_exam(self.exam_name, self.exam_date, self.grade)
            self.logger.info(f"添加考试: {self.exam_name}, ID={self.exam_id}")

            # 2. 添加班级
            self.status.emit('正在创建班级记录...')
            self.progress.emit(15)
            self.class_id = self.db.add_class(self.class_name, self.grade)
            self.logger.info(f"添加班级: {self.class_name}, ID={self.class_id}")

            # 3. 添加科目
            self.status.emit('正在创建科目记录...')
            self.progress.emit(20)
            self.subject_ids = {}
            for subject in subjects:
                sid = self.db.add_subject(subject, 100)
                self.subject_ids[subject] = sid
                self.logger.info(f"添加科目: {subject}, ID={sid}")

            # 4. 添加学生和成绩
            total = len(df_clean)
            imported_count = 0

            self.status.emit(f'正在导入 0/{total} (0%)')

            for i, (_, row) in enumerate(df_clean.iterrows()):
                student_name = str(row.get(name_col, '')).strip() if name_col else ''
                if not student_name:
                    continue

                # 添加学生
                student_id = self.db.add_student(student_name, self.class_id)

                # 添加成绩
                for col in score_cols:
                    subject_name = None
                    for subj in subjects:
                        if subj in str(col):
                            subject_name = subj
                            break

                    if subject_name and subject_name in self.subject_ids:
                        score = row.get(col)
                        if pd.notna(score):
                            self.db.add_score(
                                student_id, self.exam_id,
                                self.subject_ids[subject_name], float(score)
                            )

                imported_count += 1
                pct = int(20 + (i + 1) / total * 80)
                self.progress.emit(pct)
                self.status.emit(f'正在导入 {i+1}/{total} ({pct}%)')

            self.progress.emit(100)
            self.status.emit(f'导入完成，共 {imported_count} 个学生')
            self.logger.info(f"导入完成: {imported_count} 个学生")
            self.finished_import.emit(True, '', imported_count)

        except Exception as e:
            self.logger.error(f"导入失败: {e}")
            self.finished_import.emit(False, str(e), 0)


class GenerationWorker(QThread):
    """后台生成工作线程"""
    progress = pyqtSignal(int, str)          # 进度百分比, 状态消息
    log_message = pyqtSignal(str)            # 日志消息
    chart_generated = pyqtSignal(str, str)   # 图表名称, 文件路径
    report_generated = pyqtSignal(str, str)  # 报告名称, 文件路径
    ai_feedback_generated = pyqtSignal(str, str)  # 学生姓名, 反馈内容
    finished_generation = pyqtSignal(bool, str)   # 是否成功, 消息

    def __init__(self, role_key, exam_id, class_id, subjects, db,
                 abc_lines=None, subject_max_scores=None, use_ollama=True,
                 ollama_model=None, history_exam_id=None, history_exam_ids=None, auto_role='', parent=None):
        super().__init__(parent)
        self.role_key = role_key
        self.exam_id = exam_id
        self.class_id = class_id
        self.subjects = subjects
        self.db = db
        self.abc_lines = abc_lines or config.DEFAULT_ABC_LINES.copy()
        self.subject_max_scores = subject_max_scores or config.DEFAULT_SUBJECT_MAX_SCORES.copy()
        self.use_ollama = use_ollama
        self.ollama_model = ollama_model or config.DEFAULT_AI_MODEL
        self.history_exam_id = history_exam_id
        self.history_exam_ids = history_exam_ids or []
        if history_exam_id and history_exam_id not in self.history_exam_ids:
            self.history_exam_ids.insert(0, history_exam_id)
        self.auto_role = auto_role
        self.chart_gen = ChartGenerator(role_key)
        self.report_gen = ReportGenerator()
        self.ai_module = SmartAIModule()
        self.ai_module.use_online_mode = self.use_ollama
        if self.ollama_model:
            self.ai_module.model_name = self.ollama_model
        self.logger = Logger()
        self.generated_files = []
        self._is_running = True
        self._progress_lock = threading.Lock()
        self._completed = 0
        self._total_tasks = 0
        self._STUDENT_CHART_COUNT = 20  # 每个学生生成的图表数量（与 chart_funcs 列表长度保持同步）

    def _update_progress(self, increment, status_msg=None):
        """线程安全的进度更新"""
        with self._progress_lock:
            self._completed += increment
            if self._total_tasks > 0:
                pct = min(99, int((self._completed / self._total_tasks) * 100))
            else:
                pct = 0
        if status_msg:
            self.progress.emit(pct, status_msg)

    def _gen_student_charts(self, student, scores, exam, class_info,
                            history_scores, history_exam, class_avg):
        """为单个学生生成全部图表（在线程池中执行）"""
        if not self._is_running:
            return None

        student_name = student.get('name', '未知')
        student_id = student['id']
        results = []  # [(chart_name, filepath), ...]

        # 获取该学生各科成绩
        student_scores = self.db.get_scores_by_student(student_id, self.exam_id)
        scores_dict = {}
        for s in student_scores:
            scores_dict[s.get('subject_name', '未知')] = s.get('score', 0)

        subjects = list(scores_dict.keys())
        vals = [scores_dict[s] for s in subjects]

        # 预计算班级统计数据（供多雷达图使用）
        subj_scores = {}
        subj_counts = {}
        for sc in scores:
            subj = sc.get('subject_name', '未知')
            subj_scores[subj] = subj_scores.get(subj, 0) + sc.get('score', 0)
            subj_counts[subj] = subj_counts.get(subj, 0) + 1
        class_avgs = [subj_scores.get(s, 0) / max(subj_counts.get(s, 1), 1) for s in subjects]

        # 预计算全班该科成绩分布（供箱线图使用）
        subj_all_scores = {}
        for sc in scores:
            subj = sc.get('subject_name', '未知')
            if subj not in subj_all_scores:
                subj_all_scores[subj] = []
            subj_all_scores[subj].append(sc.get('score', 0))

        # 计算得分率（用于跨科目对比）
        score_rates = []
        for subj, score in zip(subjects, vals):
            max_s = self.subject_max_scores.get(subj, 100)
            rate = (score / max_s * 100) if max_s > 0 else 0
            score_rates.append(round(rate, 1))

        # 计算班级均分得分率
        class_score_rates = []
        for subj, avg in zip(subjects, class_avgs):
            max_s = self.subject_max_scores.get(subj, 100)
            rate = (avg / max_s * 100) if max_s > 0 else 0
            class_score_rates.append(round(rate, 1))

        # 定义所有要生成的图表函数
        # 各科对比图使用所有科目满分中的最大值作为Y轴最大值
        all_subjects_max = max(self.subject_max_scores.values()) if self.subject_max_scores else 100
        chart_funcs = [
            ('条形图', lambda p: self.chart_gen.generate_teacher_student_bar(student_name, subjects, vals, p, max_score=all_subjects_max)),
            ('雷达图', lambda p: self.chart_gen.generate_teacher_radar_fill(
                subjects, score_rates, p,
                indicator_max={s: 100 for s in subjects}
            )),
            ('箱线图', lambda p: self.chart_gen.generate_teacher_boxplot(
                [subj_all_scores.get(subjects[0], [vals[0]] if vals else [])] if subjects else [], p,
                max_score=self.subject_max_scores.get(subjects[0], 100) if subjects else 100) if subjects else None),
            ('散点图', lambda p: self.chart_gen.generate_teacher_scatter(
                [student_name], [sum(score_rates)], p
            )),
            ('仪表盘', lambda p: self.chart_gen.generate_teacher_gauge(sum(vals) / max(len(vals), 1) if vals else 0, p)),
            ('ABC饼图', lambda p: self._gen_student_abc_pie(subjects, vals, p)),
            ('横向柱状图', lambda p: self.chart_gen.generate_teacher_bar_h(subjects, vals, p, max_score=all_subjects_max)),
            ('趋势图', lambda p: self._gen_student_trend(student_name, vals, history_scores, history_exam, p) if history_scores else None),
            ('玫瑰图', lambda p: self.chart_gen.generate_teacher_pie_rose([(s, v) for s, v in zip(subjects, vals)], p)),
            ('词云', lambda p: self.chart_gen.generate_teacher_wordcloud(
                *self._build_wordcloud_data(subjects, vals, score_rates, class_avgs), p)),
            ('漏斗图', lambda p: self.chart_gen.generate_teacher_funnel(
                sorted([(s, v) for s, v in zip(subjects, vals)], key=lambda x: x[1], reverse=True), p)),
            ('半圆饼图', lambda p: self.chart_gen.generate_teacher_pie_half([(s, v) for s, v in zip(subjects, vals)], p)),
            ('极坐标图', lambda p: self.chart_gen.generate_teacher_bar_polar(subjects, vals, p)),
            ('平滑折线图', lambda p: self.chart_gen.generate_teacher_line_smooth(subjects, vals, p, max_score=all_subjects_max)),
            ('多雷达图', lambda p: self.chart_gen.generate_teacher_radar_multi(
                subjects, [score_rates, class_score_rates], [student_name, '班级均分'], p,
                indicator_max={s: 100 for s in subjects}
            )),
            ('面积折线图', lambda p: self.chart_gen.generate_teacher_line_area(subjects, vals, p, max_score=all_subjects_max)),
            ('进度条', lambda p: self.chart_gen.generate_teacher_progress_bar(subjects, vals,
                [self.subject_max_scores.get(s, 100) for s in subjects], p)),
            ('热力图', lambda p: self.chart_gen.generate_teacher_heatmap(
                [[i, 0, vals[i]] for i in range(len(subjects))], subjects, [student_name], p)),
            ('平行坐标图', lambda p: self.chart_gen.generate_teacher_parallel([vals], p, schema_names=subjects,
                max_scores=[self.subject_max_scores.get(s, 100) for s in subjects])),
            ('矩形树图', lambda p: self.chart_gen.generate_teacher_treemap(
                [{"name": s, "value": v} for s, v in zip(subjects, vals)], p)),
        ]

        for chart_name, func in chart_funcs:
            if not self._is_running:
                break
            try:
                params = self._prepare_params(exam, class_info)
                params['学生'] = student_name
                params['科目'] = '各科'
                filepath = func(params)
                if filepath:
                    results.append((chart_name, filepath))
                    self.generated_files.append(filepath)
            except Exception as e:
                self.log_message.emit(f"  {student_name}-{chart_name}失败: {e}")
            self._update_progress(1)

        return (student_name, results)

    def _gen_student_abc_pie(self, subjects, vals, params):
        """生成学生个人ABC饼图"""
        a = b = c = below = 0
        for subj, score in zip(subjects, vals):
            max_s = self.subject_max_scores.get(subj, 100)
            if score >= max_s * 0.8:
                a += 1
            elif score >= max_s * 0.6:
                b += 1
            elif score >= max_s * 0.4:
                c += 1
            else:
                below += 1
        return self.chart_gen.generate_teacher_abc_pie(a, b, c, below, params)

    def _build_wordcloud_data(self, subjects, vals, score_rates, class_avgs):
        """构建丰富的词云数据，包含学科名、等级评价、学习状态等"""
        words = []
        values = []
        
        for subj, score, rate, avg in zip(subjects, vals, score_rates, class_avgs):
            max_s = self.subject_max_scores.get(subj, 100)
            # 学科名（权重=分数）
            words.append(subj)
            values.append(int(score))
            
            # 等级标签
            if rate >= 90:
                words.append(f'{subj}优秀')
                values.append(int(rate * 1.5))
            elif rate >= 75:
                words.append(f'{subj}良好')
                values.append(int(rate * 1.2))
            elif rate >= 60:
                words.append(f'{subj}及格')
                values.append(int(rate))
            else:
                words.append(f'{subj}待提升')
                values.append(int(rate * 0.8))
            
            # 与班级均分比较
            if rate >= avg:
                words.append(f'{subj}领先')
                values.append(int(rate * 1.1))
            else:
                words.append(f'{subj}需努力')
                values.append(int(rate * 1.1))
            
            # 分数段描述
            actual_score = int(score)
            if actual_score >= max_s * 0.9:
                words.append(f'{subj}高分段')
                values.append(int(rate * 1.3))
            elif actual_score >= max_s * 0.7:
                words.append(f'{subj}中分段')
                values.append(int(rate))
            elif actual_score >= max_s * 0.6:
                words.append(f'{subj}及格段')
                values.append(int(rate * 0.9))
            else:
                words.append(f'{subj}低分段')
                values.append(int(rate * 0.7))
        
        # 整体评价关键词
        avg_rate = sum(score_rates) / len(score_rates) if score_rates else 0
        if avg_rate >= 85:
            words.append('整体优秀')
            values.append(int(avg_rate * 2))
        elif avg_rate >= 70:
            words.append('整体良好')
            values.append(int(avg_rate * 1.8))
        elif avg_rate >= 60:
            words.append('整体及格')
            values.append(int(avg_rate * 1.5))
        else:
            words.append('整体待提升')
            values.append(int(avg_rate * 1.5))
        
        # 找出优势和薄弱科目
        if score_rates:
            best_idx = score_rates.index(max(score_rates))
            worst_idx = score_rates.index(min(score_rates))
            words.append(f'优势科目')
            values.append(int(score_rates[best_idx] * 1.5))
            words.append(subjects[best_idx])
            values.append(int(score_rates[best_idx] * 2))
            words.append(f'薄弱科目')
            values.append(int(score_rates[worst_idx] * 1.5))
            words.append(subjects[worst_idx])
            values.append(int(score_rates[worst_idx] * 2))
        
        return words, values

    def _gen_student_trend(self, student_name, vals, history_scores, history_exam, params):
        """生成学生个人趋势图"""
        hist_total = sum(s.get('score', 0) for s in history_scores if s.get('name') == student_name)
        curr_total = sum(vals)
        exams = [history_exam.get('name', '历史'), params.get('考试', '本次')]
        total_max = sum(self.subject_max_scores.values()) if self.subject_max_scores else 100
        return self.chart_gen.generate_teacher_student_trend(student_name, exams, [hist_total, curr_total], params, max_score=total_max)

    def _gen_student_ai(self, student, class_avg, exam, class_info):
        """为单个学生生成AI评价（在线程池中执行，受信号量控制）"""
        if not self._is_running:
            return None
        student_name = student.get('name', '未知')
        try:
            student_scores = self.db.get_scores_by_student(student['id'], self.exam_id)
            scores_dict = {}
            for s in student_scores:
                scores_dict[s.get('subject_name', '未知')] = s.get('score', 0)
            history_data = self._get_student_history(student['id'])
            student_data = {
                'name': student_name,
                'class': class_info.get('name', '未知') if class_info else '未知',
                'exam': exam.get('name', '未知') if exam else '未知',
                'scores': scores_dict,
                'max_scores': {s: self.subject_max_scores.get(s, 100) for s in scores_dict.keys()}
            }
            feedback, error = self.ai_module.generate_student_feedback(student_data, class_avg, history_data)
            if feedback:
                # 去除重复的 markdown 标题
                lines = feedback.split('\n')
                seen_titles = set()
                deduped = []
                for line in lines:
                    if _re_module.match(r'^#+\s+', line):
                        if line in seen_titles:
                            continue
                        seen_titles.add(line)
                    deduped.append(line)
                feedback = '\n'.join(deduped)
                return (student_name, feedback)
            else:
                self.log_message.emit(f"  AI评价失败: {student_name} - {error}")
                return None
        except Exception as e:
            self.log_message.emit(f"  AI评价异常: {student_name} - {e}")
            return None

    def run(self):
        try:
            self.progress.emit(0, "准备生成...")
            self.log_message.emit("开始生成所有内容...")

            # 获取当前数据
            scores = self.db.get_scores_by_class(self.class_id, self.exam_id)
            students = self.db.get_students_by_class(self.class_id, self.exam_id)
            exam = self.db.get_exam(self.exam_id)
            class_info = self.db.get_class(self.class_id)

            if not scores or not students:
                self.finished_generation.emit(False, "没有可用的成绩数据")
                return

            # 获取历史对比数据
            history_scores = None
            history_exam = None
            history_scores_list = []
            history_exams = []
            if self.history_exam_ids:
                for eid in self.history_exam_ids:
                    try:
                        hs = self.db.get_scores_by_class(self.class_id, eid)
                        if hs:
                            history_scores_list.append(hs)
                            history_exams.append(self.db.get_exam(eid))
                    except Exception as e:
                        self.log_message.emit(f"加载历史数据失败: {str(e)}")
            # 向后兼容：使用第一个历史考试的数据
            if history_scores_list:
                history_scores = history_scores_list[0]
                history_exam = history_exams[0]

            # 计算班级统计数据
            class_avg = self._calc_class_avg(scores)

            # 如果用户明确取消Ollama，强制离线模式，跳过任何检测
            if not self.use_ollama:
                self.ai_module.use_online_mode = False
                self.log_message.emit("已选择离线模式，跳过Ollama检测")
            elif not self.ai_module.can_use_online():
                self.log_message.emit("检测到Ollama未就绪，自动开始部署...")
                try:
                    def deploy_callback(status, prog, msg):
                        self.log_message.emit(f"  [Ollama] {msg}")
                        self.progress.emit(min(95, 60 + prog // 4), msg)

                    success = self.ai_module.ensure_online_available(progress_callback=deploy_callback)
                    if success:
                        self.log_message.emit("Ollama部署完成，继续生成...")
                    else:
                        self.log_message.emit("Ollama部署失败，将自动切换到离线模式...")
                        self.ai_module.use_online_mode = False
                except Exception as e:
                    self.logger.error(f"Ollama自动部署失败: {e}")
                    self.log_message.emit(f"Ollama部署出错: {str(e)}，切换到离线模式...")
                    self.ai_module.use_online_mode = False

            # 计算总任务数
            available_charts = self._get_available_charts()
            n_students = len(students)
            # 每个学生: _STUDENT_CHART_COUNT 张图表 + 1份AI评价
            # 班级: 图表数 + 1份报告 + 1份班级AI = charts + 2
            self._total_tasks = n_students * (self._STUDENT_CHART_COUNT + 1) + len(available_charts) + 2
            self._completed = 0

            # ===== 阶段1: 多线程逐学生生成图表 =====
            self.log_message.emit(f"===== 阶段1: 多线程生成学生报告（共{n_students}人，{min(n_students, 4)}线程）=====")
            max_workers = min(n_students, 4)  # 最多4线程并行

            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                # 提交所有学生的图表生成任务
                future_to_student = {}
                for student in students:
                    if not self._is_running:
                        break
                    future = executor.submit(
                        self._gen_student_charts, student, scores, exam, class_info,
                        history_scores, history_exam, class_avg
                    )
                    future_to_student[future] = student

                # 收集结果
                for future in as_completed(future_to_student):
                    if not self._is_running:
                        break
                    try:
                        result = future.result()
                        if result:
                            student_name, chart_results = result
                            for chart_name, filepath in chart_results:
                                self.chart_generated.emit(student_name, filepath)
                            self.log_message.emit(f"  {student_name}: {len(chart_results)}张图表完成")
                    except Exception as e:
                        student = future_to_student[future]
                        self.log_message.emit(f"  {student.get('name', '?')}图表生成异常: {e}")

            if not self._is_running:
                self.finished_generation.emit(False, "生成已取消")
                return

            # ===== 阶段1b: 多线程生成AI评价（信号量控制并发，避免Ollama过载）=====
            self.log_message.emit("===== 阶段1b: 多线程生成AI评价 =====")
            ai_semaphore = threading.Semaphore(2)  # Ollama并发限制为2

            def ai_with_semaphore(student):
                ai_semaphore.acquire()
                try:
                    return self._gen_student_ai(student, class_avg, exam, class_info)
                finally:
                    ai_semaphore.release()

            with ThreadPoolExecutor(max_workers=min(n_students, 4)) as executor:
                ai_futures = []
                for student in students:
                    if not self._is_running:
                        break
                    future = executor.submit(ai_with_semaphore, student)
                    ai_futures.append(future)

                for future in as_completed(ai_futures):
                    if not self._is_running:
                        break
                    try:
                        result = future.result()
                        if result:
                            student_name, feedback = result
                            self.ai_feedback_generated.emit(student_name, feedback)
                            self.log_message.emit(f"  AI评价: {student_name}")
                    except Exception as e:
                        self.log_message.emit(f"  AI评价异常: {e}")
                    self._update_progress(1)

            if not self._is_running:
                self.finished_generation.emit(False, "生成已取消")
                return

            # ===== 阶段2: 多线程班级级别生成 =====
            self.log_message.emit("===== 阶段2: 多线程生成班级图表 =====")
            chart_methods = self._get_chart_methods()

            def gen_class_chart(chart_name):
                if not self._is_running:
                    return None
                method = chart_methods.get(chart_name)
                if not method:
                    self.log_message.emit(f"  警告: {chart_name} 未找到生成方法")
                    self._update_progress(1)
                    return None
                try:
                    if history_scores_list and history_exams and any(kw in chart_name for kw in ['趋势', '对比', '变化', '进步', '退步']):
                        kwargs = {'history_scores_list': history_scores_list, 'history_exams': history_exams}
                        filepath = method(scores, students, exam, class_info, **kwargs)
                    else:
                        filepath = method(scores, students, exam, class_info)
                    if filepath:
                        self.chart_generated.emit('__class__', filepath)
                        self.generated_files.append(filepath)
                        self.log_message.emit(f"  已生成: {chart_name}")
                except Exception as e:
                    self.log_message.emit(f"  生成失败: {chart_name} - {str(e)}")
                self._update_progress(1)
                return None

            with ThreadPoolExecutor(max_workers=4) as executor:
                chart_futures = []
                for chart_name in available_charts:
                    if not self._is_running:
                        break
                    future = executor.submit(gen_class_chart, chart_name)
                    chart_futures.append(future)
                for future in as_completed(chart_futures):
                    future.result()  # 等待完成（结果已在回调中处理）

            if not self._is_running:
                self.finished_generation.emit(False, "生成已取消")
                return

            # 班级文字报告
            self.log_message.emit("生成班级文字报告...")
            try:
                report_data = self._prepare_report_data(scores, students, exam, class_info)
                if history_scores and history_exam:
                    report_data['history_exam'] = history_exam.get('name', '历史考试')
                    report_data['history_scores'] = history_scores
                report_path = self.report_gen.generate_txt_report(report_data, role=self.role_key or 'CLASS_TEACHER')
                if report_path:
                    self.report_generated.emit('__class__', report_path)
                    self.generated_files.append(report_path)
                    self.log_message.emit("  班级文字报告生成完成")
            except Exception as e:
                self.log_message.emit(f"  班级文字报告生成失败: {str(e)}")
            self._update_progress(1)

            # 班级AI分析
            if self.role_key in ('TEACHER', 'CLASS_TEACHER', 'GRADE_LEADER_SB', 'GRADE_LEADER_NJ', 'DEVELOPER'):
                self.log_message.emit("生成班级AI分析...")
                try:
                    report_data = self._prepare_report_data(scores, students, exam, class_info)
                    class_data = {
                        'class_name': report_data.get('class', '未知'),
                        'grade': report_data.get('grade', '未知'),
                        'exam': report_data.get('exam', '未知'),
                        'student_count': report_data.get('student_count', 0),
                        'scores': report_data.get('scores', {}),
                        'max_scores': report_data.get('max_scores', {}),
                        'min_scores': report_data.get('min_scores', {}),
                    }
                    class_feedback, class_error = self.ai_module.generate_class_feedback_with_validation(class_data)
                    if class_feedback:
                        self.ai_feedback_generated.emit('__class__', class_feedback)
                        self.log_message.emit("  班级AI分析生成完成")
                    else:
                        self.log_message.emit(f"  班级AI分析生成失败: {class_error}")
                except Exception as e:
                    self.log_message.emit(f"  班级AI分析失败: {str(e)}")
            self._update_progress(1)

            self.progress.emit(100, "生成完成！")
            self.finished_generation.emit(True, f"成功生成 {len(self.generated_files)} 个文件")

        except Exception as e:
            self.logger.error(f"生成过程出错: {e}")
            self.finished_generation.emit(False, f"生成失败: {str(e)}")

    def stop(self):
        self._is_running = False
        self.wait(2000)

    def _calc_class_avg(self, scores):
        """计算班级所有科目的平均分"""
        all_scores = [s.get('score', 0) for s in scores if s.get('score') is not None]
        return sum(all_scores) / len(all_scores) if all_scores else 0.0

    def _get_student_history(self, student_id):
        """获取学生历史成绩数据"""
        try:
            all_scores = self.db.get_scores_by_student(student_id)
            if not all_scores:
                return None
            history_dict = {}
            for s in all_scores:
                exam_name = s.get('exam_name', '未知考试')
                if exam_name not in history_dict:
                    history_dict[exam_name] = {}
                history_dict[exam_name][s.get('subject_name', '未知')] = s.get('score', 0)
            return history_dict if len(history_dict) > 1 else None
        except Exception:
            return None

    def _get_available_charts(self):
        """获取当前角色可用的图表列表"""
        # 使用 _get_chart_methods 中定义的图表名
        all_charts = list(self._get_chart_methods().keys())

        # 根据角色过滤
        role_key = self.role_key if self.role_key else 'STUDENT'
        role_charts = config.CHART_VENN_CONFIG.get(role_key, {}).get('charts', [])

        if role_charts:
            # 只保留当前角色 config 中定义的图表名（且在 _get_chart_methods 中存在）
            return [name for name in role_charts if name in all_charts]

        # 如果没有角色配置，返回所有可用图表
        return all_charts

    def _get_chart_methods(self):
        """获取图表名称到生成方法的映射"""
        return {
            # 基础图表
            '成绩排名条形图': lambda sc, st, ex, cl, **kw: self._gen_rank_bar(sc, st, ex, cl),
            'ABC线分布饼图': lambda sc, st, ex, cl, **kw: self._gen_abc_pie(sc, st, ex, cl),
            '班级成绩雷达图': lambda sc, st, ex, cl, **kw: self._gen_radar(sc, st, ex, cl),
            '各科成绩对比': lambda sc, st, ex, cl, **kw: self._gen_subject_compare(sc, st, ex, cl),
            '成绩变化趋势': lambda sc, st, ex, cl, **kw: self._gen_trend(sc, st, ex, cl),
            '成绩散点图': lambda sc, st, ex, cl, **kw: self._gen_scatter(sc, st, ex, cl),
            '成绩箱线图': lambda sc, st, ex, cl, **kw: self._gen_boxplot(sc, st, ex, cl),
            '班级均分仪表盘': lambda sc, st, ex, cl, **kw: self._gen_gauge(sc, st, ex, cl),
            '成绩热力图': lambda sc, st, ex, cl, **kw: self._gen_heatmap(sc, st, ex, cl),
            '分数段分布': lambda sc, st, ex, cl, **kw: self._gen_score_dist(sc, st, ex, cl),
            '班级平均分对比': lambda sc, st, ex, cl, **kw: self._gen_class_compare(sc, st, ex, cl),
            # CHART_VENN_CONFIG 中的图表映射
            '各科成绩变化曲线': lambda sc, st, ex, cl, **kw: self._gen_subject_trend(sc, st, ex, cl, **kw),
            '总分变化曲线': lambda sc, st, ex, cl, **kw: self._gen_total_trend(sc, st, ex, cl, **kw),
            '汇总变化曲线': lambda sc, st, ex, cl, **kw: self._gen_stacked_line(sc, st, ex, cl, **kw),
            '各科雷达图': lambda sc, st, ex, cl, **kw: self._gen_radar(sc, st, ex, cl),
            '各科条形图': lambda sc, st, ex, cl, **kw: self._gen_subject_compare(sc, st, ex, cl),
            '各线占比图': lambda sc, st, ex, cl, **kw: self._gen_abc_pie(sc, st, ex, cl),
            '各线率变化图': lambda sc, st, ex, cl, **kw: self._gen_triple_ring(sc, st, ex, cl, **kw),
            '各科班级对比': lambda sc, st, ex, cl, **kw: self._gen_subject_compare(sc, st, ex, cl),
            '年级成绩雷达图': lambda sc, st, ex, cl, **kw: self._gen_grade_radar(sc, st, ex, cl),
            '年级排名趋势': lambda sc, st, ex, cl, **kw: self._gen_grade_rank_trend(sc, st, ex, cl),
            '年级热力图': lambda sc, st, ex, cl, **kw: self._gen_grade_heatmap(sc, st, ex, cl),
            '年级箱线图': lambda sc, st, ex, cl, **kw: self._gen_grade_boxplot(sc, st, ex, cl),
        }

    def _prepare_params(self, exam, class_info):
        return {
            '班级': class_info.get('name', '班级') if class_info else '班级',
            '年级': class_info.get('grade', '') if class_info else '',
            '考试': exam.get('name', '考试') if exam else '考试',
            '科目': '总分'
        }

    def _gen_rank_bar(self, scores, students, exam, class_info):
        params = self._prepare_params(exam, class_info)
        student_scores = {}
        for s in scores:
            name = s.get('name', '未知')
            score = s.get('score', 0)
            student_scores[name] = student_scores.get(name, 0) + score
        names = list(student_scores.keys())[:30]
        vals = [student_scores[n] for n in names]
        if names and vals:
            return self.chart_gen.generate_teacher_rank_bar(names, vals, params)
        return None

    def _gen_abc_pie(self, scores, students, exam, class_info):
        params = self._prepare_params(exam, class_info)
        # 按科目分组计算ABC线
        subj_scores = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            if subj not in subj_scores:
                subj_scores[subj] = []
            subj_scores[subj].append(s.get('score', 0))

        if not subj_scores:
            return None

        # 使用总分或第一个科目的数据
        first_subj = list(subj_scores.keys())[0]
        all_scores = subj_scores[first_subj]
        if not all_scores:
            return None

        # 获取该科目的满分，计算ABC线
        max_score = self.subject_max_scores.get(first_subj, 100)
        a_line = max_score * self.abc_lines.get('A', 0.80)
        b_line = max_score * self.abc_lines.get('B', 0.60)
        c_line = max_score * self.abc_lines.get('C', 0.40)

        a = sum(1 for x in all_scores if x >= a_line)
        b = sum(1 for x in all_scores if b_line <= x < a_line)
        c = sum(1 for x in all_scores if c_line <= x < b_line)
        d = len(all_scores) - a - b - c
        return self.chart_gen.generate_teacher_abc_pie(a, b, c, d, params)

    def _gen_radar(self, scores, students, exam, class_info):
        params = self._prepare_params(exam, class_info)
        # 检查CHART_VENN_CONFIG中的radar_priority设置
        role_key = self.role_key if self.role_key else 'STUDENT'
        radar_priority = config.CHART_VENN_CONFIG.get(role_key, {}).get('radar_priority', 'score')

        subj_scores = {}
        subj_counts = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            subj_scores[subj] = subj_scores.get(subj, 0) + s.get('score', 0)
            subj_counts[subj] = subj_counts.get(subj, 0) + 1
        subjects = list(subj_scores.keys())[:8]

        if radar_priority == 'rank':
            # 使用名次生成雷达图（名次越靠前数值越大，便于展示）
            # 计算每个学生在每科的名次，然后取名次的倒数（名次1=最大值）
            subj_student_scores = {}
            for s in scores:
                subj = s.get('subject_name', '未知')
                name = s.get('name', '未知')
                if subj not in subj_student_scores:
                    subj_student_scores[subj] = {}
                subj_student_scores[subj][name] = s.get('score', 0)

            rank_values = []
            for subj in subjects:
                if subj in subj_student_scores:
                    # 按分数排序，计算名次
                    sorted_scores = sorted(subj_student_scores[subj].items(), key=lambda x: x[1], reverse=True)
                    # 取班级平均名次（用总人数+1-平均名次的倒数映射到0-100）
                    n = len(sorted_scores)
                    avg_rank = (n + 1) / 2  # 平均名次
                    # 映射：名次1→100，名次n→0，线性映射
                    mapped = max(0, min(100, (n - avg_rank) / (n - 1) * 100)) if n > 1 else 50
                    rank_values.append(round(mapped, 1))
                else:
                    rank_values.append(50)
            values = rank_values
        else:
            values = [subj_scores[s] / max(subj_counts[s], 1) for s in subjects]

        if subjects and values:
            return self.chart_gen.generate_teacher_radar_fill(subjects, values, params)
        return None

    def _gen_subject_compare(self, scores, students, exam, class_info):
        params = self._prepare_params(exam, class_info)
        subj_scores = {}
        subj_counts = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            subj_scores[subj] = subj_scores.get(subj, 0) + s.get('score', 0)
            subj_counts[subj] = subj_counts.get(subj, 0) + 1
        subjects = list(subj_scores.keys())[:8]
        avgs = [subj_scores[s] / max(subj_counts[s], 1) for s in subjects]
        if subjects and avgs:
            return self.chart_gen.generate_teacher_bar_group(subjects, [avgs], ['平均分'], params)
        return None

    def _gen_trend(self, scores, students, exam, class_info, **kwargs):
        """生成成绩变化趋势图（支持多个历史考试）"""
        history_scores_list = kwargs.get('history_scores_list', [])
        history_exams = kwargs.get('history_exams', [])

        params = self._prepare_params(exam, class_info)
        # 单考试无趋势时跳过生成
        if not history_scores_list or not history_exams:
            return None

        # 收集所有考试的班级总平均分
        all_exam_names = []
        all_avgs = []

        # 历史考试
        for hs, he in zip(history_scores_list, history_exams):
            all_exam_names.append(he.get('name', '历史考试') if he else '历史考试')
            hist_total = sum(s.get('score', 0) for s in hs)
            hist_count = len(hs) if hs else 1
            all_avgs.append(hist_total / hist_count)

        # 本次考试
        all_exam_names.append(exam.get('name', '本次考试'))
        total = sum(s.get('score', 0) for s in scores)
        count = len(scores) if scores else 1
        all_avgs.append(total / count)

        total_max = sum(self.subject_max_scores.values()) if self.subject_max_scores else 100
        return self.chart_gen.generate_teacher_class_trend(all_exam_names, all_avgs, params, max_score=total_max)

    def _gen_scatter(self, scores, students, exam, class_info):
        params = self._prepare_params(exam, class_info)
        # 按学生聚合总分，避免同一学生重复出现
        student_totals = {}
        for s in scores:
            name = s.get('name', '未知')
            student_totals[name] = student_totals.get(name, 0) + s.get('score', 0)
        # 取前30个学生
        items = list(student_totals.items())[:30]
        names = [item[0] for item in items]
        vals = [item[1] for item in items]
        if names and vals:
            return self.chart_gen.generate_teacher_scatter(names, vals, params)
        return None

    def _gen_boxplot(self, scores, students, exam, class_info):
        params = self._prepare_params(exam, class_info)
        subj_scores = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            if subj not in subj_scores:
                subj_scores[subj] = []
            subj_scores[subj].append(s.get('score', 0))
        if subj_scores:
            first_subj = list(subj_scores.keys())[0]
            return self.chart_gen.generate_teacher_boxplot([subj_scores[first_subj]], params,
                max_score=self.subject_max_scores.get(first_subj, 100))
        return None

    def _gen_gauge(self, scores, students, exam, class_info):
        params = self._prepare_params(exam, class_info)
        if scores:
            avg = sum(s.get('score', 0) for s in scores) / len(scores)
            return self.chart_gen.generate_teacher_gauge(avg, params)
        return None

    def _gen_heatmap(self, scores, students, exam, class_info):
        params = self._prepare_params(exam, class_info)
        # 简化热力图
        subj_scores = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            if subj not in subj_scores:
                subj_scores[subj] = []
            subj_scores[subj].append(s.get('score', 0))
        subjects = list(subj_scores.keys())[:6]
        if subjects:
            data = []
            for i, subj in enumerate(subjects):
                for j, score in enumerate(subj_scores[subj][:20]):
                    data.append([i, j, score])
            y_labels = [f"学生{i+1}" for i in range(min(20, max((len(subj_scores.get(s, [])) for s in subjects), 1)))]
            return self.chart_gen.generate_teacher_heatmap(data, subjects, y_labels, params)
        return None

    def _gen_score_dist(self, scores, students, exam, class_info):
        params = self._prepare_params(exam, class_info)
        all_scores = [s.get('score', 0) for s in scores]
        if all_scores:
            return self.chart_gen.generate_teacher_score_dist(all_scores, params)
        return None

    def _gen_class_compare(self, scores, students, exam, class_info):
        params = self._prepare_params(exam, class_info)
        # 单班级无对比，生成分数段柱状图
        # 使用配置的ABC线
        first_subj = None
        subj_scores = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            if first_subj is None:
                first_subj = subj
            if subj not in subj_scores:
                subj_scores[subj] = []
            subj_scores[subj].append(s.get('score', 0))

        if not first_subj or first_subj not in subj_scores:
            return None

        all_scores = subj_scores[first_subj]
        max_score = self.subject_max_scores.get(first_subj, 100)
        a_line = max_score * self.abc_lines.get('A', 0.80)
        b_line = max_score * self.abc_lines.get('B', 0.60)
        c_line = max_score * self.abc_lines.get('C', 0.40)

        ranges = [
            f'{int(a_line)}-{int(max_score)}',
            f'{int(b_line)}-{int(a_line)-1}',
            f'{int(c_line)}-{int(b_line)-1}',
            f'0-{int(c_line)-1}'
        ]
        counts = [
            sum(1 for x in all_scores if x >= a_line),
            sum(1 for x in all_scores if b_line <= x < a_line),
            sum(1 for x in all_scores if c_line <= x < b_line),
            sum(1 for x in all_scores if x < c_line),
        ]
        return self.chart_gen.generate_teacher_score_range_bar(ranges, counts, params)

    def _gen_subject_trend(self, scores, students, exam, class_info, **kwargs):
        """各科成绩变化曲线（支持多个历史考试）"""
        history_scores_list = kwargs.get('history_scores_list', [])
        history_exams = kwargs.get('history_exams', [])

        params = self._prepare_params(exam, class_info)
        if not history_scores_list or not history_exams:
            return None

        subj_scores = {}
        subj_counts = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            subj_scores[subj] = subj_scores.get(subj, 0) + s.get('score', 0)
            subj_counts[subj] = subj_counts.get(subj, 0) + 1

        # 收集所有历史考试的各科平均分
        all_exam_avgs = []
        all_exam_names = []

        for hs, he in zip(history_scores_list, history_exams):
            all_exam_names.append(he.get('name', '历史考试') if he else '历史考试')
            hist_subj_scores = {}
            hist_subj_counts = {}
            for s in hs:
                subj = s.get('subject_name', '未知')
                hist_subj_scores[subj] = hist_subj_scores.get(subj, 0) + s.get('score', 0)
                hist_subj_counts[subj] = hist_subj_counts.get(subj, 0) + 1
            subjects = sorted(set(list(subj_scores.keys()) + list(hist_subj_scores.keys())))[:8]
            hist_avgs = [hist_subj_scores.get(s, 0) / max(hist_subj_counts.get(s, 1), 1) for s in subjects]
            all_exam_avgs.append(hist_avgs)

        subjects = sorted(set(list(subj_scores.keys()) + list(hist_subj_scores.keys())))[:8]
        if not subjects:
            return None
        current_avgs = [subj_scores.get(s, 0) / max(subj_counts.get(s, 1), 1) for s in subjects]
        all_exam_names.append(exam.get('name', '本次考试'))
        all_exam_avgs.append(current_avgs)

        return self.chart_gen.generate_teacher_bar_group(subjects, all_exam_avgs, all_exam_names, params)

    def _gen_total_trend(self, scores, students, exam, class_info, **kwargs):
        """总分变化曲线（支持多个历史考试）"""
        history_scores_list = kwargs.get('history_scores_list', [])
        history_exams = kwargs.get('history_exams', [])

        params = self._prepare_params(exam, class_info)
        if not history_scores_list or not history_exams:
            return None

        all_exam_names = []
        all_totals = []

        for hs, he in zip(history_scores_list, history_exams):
            all_exam_names.append(he.get('name', '历史考试') if he else '历史考试')
            all_totals.append(sum(s.get('score', 0) for s in hs))

        all_exam_names.append(exam.get('name', '本次考试'))
        all_totals.append(sum(s.get('score', 0) for s in scores))

        total_max = sum(self.subject_max_scores.values()) if self.subject_max_scores else 100
        return self.chart_gen.generate_teacher_class_trend(all_exam_names, all_totals, params, max_score=total_max)

    def _gen_summary_trend(self, scores, students, exam, class_info, **kwargs):
        """汇总变化曲线（支持多个历史考试）"""
        history_scores_list = kwargs.get('history_scores_list', [])
        history_exams = kwargs.get('history_exams', [])

        params = self._prepare_params(exam, class_info)
        if not history_scores_list or not history_exams:
            return None

        subj_scores = {}
        subj_counts = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            subj_scores[subj] = subj_scores.get(subj, 0) + s.get('score', 0)
            subj_counts[subj] = subj_counts.get(subj, 0) + 1

        # 收集所有历史考试的各科平均分
        all_exam_avgs = []
        all_exam_names = []

        for hs, he in zip(history_scores_list, history_exams):
            all_exam_names.append(he.get('name', '历史考试') if he else '历史考试')
            hist_subj_scores = {}
            hist_subj_counts = {}
            for s in hs:
                subj = s.get('subject_name', '未知')
                hist_subj_scores[subj] = hist_subj_scores.get(subj, 0) + s.get('score', 0)
                hist_subj_counts[subj] = hist_subj_counts.get(subj, 0) + 1
            subjects = sorted(set(list(subj_scores.keys()) + list(hist_subj_scores.keys())))[:8]
            hist_avgs = [hist_subj_scores.get(s, 0) / max(hist_subj_counts.get(s, 1), 1) for s in subjects]
            all_exam_avgs.append(hist_avgs)

        subjects = sorted(set(list(subj_scores.keys()) + list(hist_subj_scores.keys())))[:8]
        if not subjects:
            return None
        current_avgs = [subj_scores.get(s, 0) / max(subj_counts.get(s, 1), 1) for s in subjects]
        all_exam_names.append(exam.get('name', '本次考试'))
        all_exam_avgs.append(current_avgs)

        # 转置：按科目组织数据
        scores_list = []
        for i, subj in enumerate(subjects):
            scores_list.append([exam_avgs[i] for exam_avgs in all_exam_avgs])

        return self.chart_gen.generate_teacher_line_graph(all_exam_names, scores_list, subjects, params)

    def _gen_abc_trend(self, scores, students, exam, class_info, **kwargs):
        """各线率变化图（支持多个历史考试）"""
        history_scores_list = kwargs.get('history_scores_list', [])
        history_exams = kwargs.get('history_exams', [])

        params = self._prepare_params(exam, class_info)
        if not history_scores_list or not history_exams:
            return None

        first_subj = None
        subj_scores = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            if first_subj is None:
                first_subj = subj
            if subj not in subj_scores:
                subj_scores[subj] = []
            subj_scores[subj].append(s.get('score', 0))

        if not first_subj or first_subj not in subj_scores:
            return None
        max_score = self.subject_max_scores.get(first_subj, 100)
        a_line = max_score * self.abc_lines.get('A', 0.80)
        b_line = max_score * self.abc_lines.get('B', 0.60)
        c_line = max_score * self.abc_lines.get('C', 0.40)

        def count_abc(data):
            a = sum(1 for x in data if x >= a_line)
            b = sum(1 for x in data if b_line <= x < a_line)
            c = sum(1 for x in data if c_line <= x < b_line)
            return a, b, c

        all_a, all_b, all_c = [], [], []
        all_exam_names = []

        for hs, he in zip(history_scores_list, history_exams):
            all_exam_names.append(he.get('name', '历史考试') if he else '历史考试')
            hist_subj_scores = {}
            for s in hs:
                subj = s.get('subject_name', '未知')
                if subj not in hist_subj_scores:
                    hist_subj_scores[subj] = []
                hist_subj_scores[subj].append(s.get('score', 0))
            hist_a, hist_b, hist_c = count_abc(hist_subj_scores.get(first_subj, []))
            all_a.append(hist_a)
            all_b.append(hist_b)
            all_c.append(hist_c)

        curr_a, curr_b, curr_c = count_abc(subj_scores[first_subj])
        all_exam_names.append(exam.get('name', '本次考试'))
        all_a.append(curr_a)
        all_b.append(curr_b)
        all_c.append(curr_c)

        return self.chart_gen.generate_teacher_line_counts(all_exam_names, all_a, all_b, all_c, params)

    def _gen_grade_radar(self, scores, students, exam, class_info):
        """年级成绩雷达图（复用班级雷达图）"""
        return self._gen_radar(scores, students, exam, class_info)

    def _gen_grade_rank_trend(self, scores, students, exam, class_info, **kwargs):
        """年级排名趋势（支持多个历史考试）"""
        history_scores_list = kwargs.get('history_scores_list', [])
        history_exams = kwargs.get('history_exams', [])

        params = self._prepare_params(exam, class_info)
        if not history_scores_list or not history_exams:
            return None

        all_exam_names = []
        for he in history_exams:
            all_exam_names.append(he.get('name', '历史考试') if he else '历史考试')
        all_exam_names.append(exam.get('name', '本次考试'))

        # 排名数据暂不可用，使用占位符
        ranks = [0] * len(all_exam_names)
        return self.chart_gen.generate_teacher_rank_change(all_exam_names, ranks, params)

    def _gen_grade_heatmap(self, scores, students, exam, class_info):
        """年级热力图（复用班级热力图）"""
        return self._gen_heatmap(scores, students, exam, class_info)

    def _gen_grade_boxplot(self, scores, students, exam, class_info):
        """年级箱线图（复用班级箱线图）"""
        return self._gen_boxplot(scores, students, exam, class_info)

    def _gen_stacked_line(self, scores, students, exam, class_info, **kwargs):
        """汇总变化曲线 - 堆叠折线图（支持多个历史考试）"""
        history_scores_list = kwargs.get('history_scores_list', [])
        history_exams = kwargs.get('history_exams', [])

        params = self._prepare_params(exam, class_info)
        if not history_scores_list or not history_exams:
            return None

        # 收集各科成绩数据
        subj_scores = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            if subj not in subj_scores:
                subj_scores[subj] = []
            subj_scores[subj].append(s.get('score', 0))

        subjects = sorted(list(subj_scores.keys()))[:8]
        exam_names = []
        scores_data = {}
        for subj in subjects:
            scores_data[subj] = []

        for hs, he in zip(history_scores_list, history_exams):
            exam_names.append(he.get('name', '历史') if he else '历史')
            hist_subj_scores = {}
            for s in hs:
                subj = s.get('subject_name', '未知')
                if subj not in hist_subj_scores:
                    hist_subj_scores[subj] = []
                hist_subj_scores[subj].append(s.get('score', 0))
            for subj in subjects:
                data = hist_subj_scores.get(subj, [0])
                avg = sum(data) / max(len(data), 1)
                scores_data[subj].append(round(avg, 1))

        exam_names.append(exam.get('name', '本次'))
        for subj in subjects:
            data = subj_scores.get(subj, [0])
            avg = sum(data) / max(len(data), 1)
            scores_data[subj].append(round(avg, 1))

        return self.chart_gen.generate_stacked_line_chart(scores_data, subjects, exam_names, f"{params.get('班级','')}汇总变化曲线")

    def _gen_triple_ring(self, scores, students, exam, class_info, **kwargs):
        """各线率变化图 - 三环饼图（支持多个历史考试，取最近两次）"""
        history_scores_list = kwargs.get('history_scores_list', [])
        history_exams = kwargs.get('history_exams', [])

        params = self._prepare_params(exam, class_info)
        if not history_scores_list or not history_exams:
            return None

        first_subj = None
        for s in scores:
            first_subj = s.get('subject_name', '未知')
            break
        if not first_subj:
            return None
        max_score = self.subject_max_scores.get(first_subj, 100)
        a_line = max_score * self.abc_lines.get('A', 0.80)
        b_line = max_score * self.abc_lines.get('B', 0.60)
        c_line = max_score * self.abc_lines.get('C', 0.40)

        def count_abc(data_scores):
            a = sum(1 for x in data_scores if x >= a_line)
            b = sum(1 for x in data_scores if b_line <= x < a_line)
            c = sum(1 for x in data_scores if c_line <= x < b_line)
            d = len(data_scores) - a - b - c
            return {'A线': a, 'B线': b, 'C线': c, 'C线以下': d}

        curr_scores = [s.get('score', 0) for s in scores if s.get('subject_name') == first_subj]
        current_data = list(count_abc(curr_scores).items())

        # 取最近的历史数据
        last_hs = history_scores_list[-1]
        last_scores = [s.get('score', 0) for s in last_hs if s.get('subject_name') == first_subj]
        last_data = list(count_abc(last_scores).items())

        # 如果有两个或以上历史考试，取倒数第二个；否则复用最后一个
        if len(history_scores_list) >= 2:
            prev_hs = history_scores_list[-2]
            prev_scores = [s.get('score', 0) for s in prev_hs if s.get('subject_name') == first_subj]
            previous_data = list(count_abc(prev_scores).items())
        else:
            previous_data = list(count_abc(last_scores).items())

        return self.chart_gen.generate_triple_ring_pie(current_data, last_data, previous_data, f"{params.get('班级','')}各线率变化")

    def _prepare_report_data(self, scores, students, exam, class_info):
        """准备报告数据：根据REPORT_SCOPE_CONFIG按角色过滤数据范围"""
        role_key = self.role_key if self.role_key else 'STUDENT'
        scope_config = config.REPORT_SCOPE_CONFIG.get(role_key, {})
        includes = scope_config.get('includes', [])

        subj_scores = {}
        subj_counts = {}
        subj_max = {}
        subj_min = {}
        for s in scores:
            subj = s.get('subject_name', '未知')
            val = s.get('score', 0)
            subj_scores[subj] = subj_scores.get(subj, 0) + val
            subj_counts[subj] = subj_counts.get(subj, 0) + 1
            subj_max[subj] = max(subj_max.get(subj, 0), val)
            subj_min[subj] = min(subj_min.get(subj, 999), val)
        # 计算各科平均分
        subj_avgs = {}
        for subj in subj_scores:
            subj_avgs[subj] = round(subj_scores[subj] / max(subj_counts[subj], 1), 2)

        report_data = {
            'name': class_info.get('name', '班级') if class_info else '班级',
            'class': class_info.get('name', '未知') if class_info else '未知',
            'exam': exam.get('name', '未知') if exam else '未知',
            'grade': class_info.get('grade', '未知') if class_info else '未知',
            'student_count': len(students) if students else 0,
        }

        # 根据角色数据范围配置填充数据
        if 'personal_scores' in includes or 'class_stats' in includes or 'grade_stats' in includes:
            report_data['scores'] = subj_avgs
            report_data['max_scores'] = subj_max
            report_data['min_scores'] = subj_min

        # 为教师角色添加班级统计数据
        if 'class_stats' in includes:
            stats = {}
            for subj in subj_avgs:
                vals = [s.get('score', 0) for s in scores if s.get('subject_name', '未知') == subj]
                if vals:
                    mean_val = statistics.mean(vals)
                    median_val = statistics.median(vals)
                    stdev_val = statistics.stdev(vals) if len(vals) > 1 else 0
                    pass_rate = sum(1 for v in vals if v >= 60) / len(vals) * 100 if vals else 0
                    stats[subj] = {
                        'mean': round(mean_val, 2),
                        'median': round(median_val, 2),
                        'max': round(max(vals), 2),
                        'min': round(min(vals), 2),
                        'stdev': round(stdev_val, 2),
                        'count': len(vals),
                        'pass_rate': round(pass_rate, 2),
                    }
            report_data['stats'] = stats

        return report_data


# =============================================================================
# 步骤导航组件
# =============================================================================

class StepIndicator(QWidget):
    """步骤指示器 - 显示5个步骤，当前步骤高亮"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.steps = ['导入数据', '设置信息', '设置配置', 'AI模式', '一键生成', '导出']
        self.current_step = 0
        self._setup_ui()

    def _setup_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.step_widgets = []
        for i, step_name in enumerate(self.steps):
            # 步骤圆点 + 文字
            step_widget = QWidget()
            step_layout = QVBoxLayout(step_widget)
            step_layout.setContentsMargins(10, 5, 10, 5)
            step_layout.setSpacing(4)
            step_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            # 圆点
            dot = create_label(str(i + 1), size=14, bold=True, halign='center')
            dot.setMinimumSize(32, 32)
            dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
            dot.setStyleSheet(f"""
                QLabel {{
                    background-color: {BG_CARD};
                    color: {TEXT_SECONDARY};
                    border: 2px solid {BORDER};
                    border-radius: 16px;
                }}
            """)
            step_layout.addWidget(dot, alignment=Qt.AlignmentFlag.AlignCenter)

            # 文字
            text = create_label(step_name, size=12, color=TEXT_SECONDARY, halign='center')
            step_layout.addWidget(text, alignment=Qt.AlignmentFlag.AlignCenter)

            self.step_widgets.append({'widget': step_widget, 'dot': dot, 'text': text})
            layout.addWidget(step_widget)

            # 连接线（除了最后一个）
            if i < len(self.steps) - 1:
                line = QFrame()
                line.setMinimumSize(40, 2)
                line.setMaximumHeight(2)
                line.setStyleSheet(f"background-color: {BORDER};")
                layout.addWidget(line, alignment=Qt.AlignmentFlag.AlignVCenter)

        self.setMinimumHeight(80)
        self._update_styles()

    def set_current_step(self, step_index):
        self.current_step = step_index
        self._update_styles()

    def _update_styles(self):
        for i, step in enumerate(self.step_widgets):
            dot = step['dot']
            text = step['text']
            if i == self.current_step:
                dot.setStyleSheet(f"""
                    QLabel {{
                        background-color: {ACCENT};
                        color: {TEXT_PRIMARY};
                        border: 2px solid {ACCENT};
                        border-radius: 16px;
                    }}
                """)
                text.setStyleSheet(f"color: {ACCENT};")
            elif i < self.current_step:
                dot.setStyleSheet(f"""
                    QLabel {{
                        background-color: {SUCCESS};
                        color: {TEXT_PRIMARY};
                        border: 2px solid {SUCCESS};
                        border-radius: 16px;
                    }}
                """)
                text.setStyleSheet(f"color: {SUCCESS};")
            else:
                dot.setStyleSheet(f"""
                    QLabel {{
                        background-color: {BG_CARD};
                        color: {TEXT_SECONDARY};
                        border: 2px solid {BORDER};
                        border-radius: 16px;
                    }}
                """)
                text.setStyleSheet(f"color: {TEXT_SECONDARY};")


# =============================================================================
# WorkflowScreen 主页面
# =============================================================================

class WorkflowScreen(QWidget):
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

    def _setup_step1(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_LG)

        # 文件选择区域
        file_card = create_card()
        file_layout = QVBoxLayout()
        file_layout.setSpacing(SPACING_MD)

        file_title = create_label('选择Excel文件', size=16, bold=True)
        file_layout.addWidget(file_title)

        file_select_layout = QHBoxLayout()
        self.file_path_label = create_label('未选择文件', color=TEXT_MUTED)
        self.file_path_label.setWordWrap(True)
        file_select_layout.addWidget(self.file_path_label, stretch=1)

        select_btn = create_button('选择Excel文件', bg_color=ACCENT, font_size=14, height=40)
        select_btn.clicked.connect(self._select_excel_file)
        file_select_layout.addWidget(select_btn)
        file_layout.addLayout(file_select_layout)

        file_card.layout().addLayout(file_layout)
        layout.addWidget(file_card)

        # 预览表格
        preview_card = create_card()
        preview_layout = QVBoxLayout()
        preview_layout.setSpacing(SPACING_MD)

        preview_title = create_label('数据预览（前10行）', size=16, bold=True)
        preview_layout.addWidget(preview_title)

        self.preview_table = QTableWidget()
        self.preview_table.setColumnCount(0)
        self.preview_table.setRowCount(0)
        self.preview_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.preview_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.preview_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.preview_table.setMinimumHeight(200)
        self.preview_table.setMaximumHeight(600)
        preview_layout.addWidget(self.preview_table)

        preview_card.layout().addLayout(preview_layout)
        layout.addWidget(preview_card)

        # 结构信息
        structure_card = create_card()
        structure_layout = QVBoxLayout()
        structure_layout.setSpacing(SPACING_MD)

        structure_title = create_label('检测到的结构信息', size=16, bold=True)
        structure_layout.addWidget(structure_title)

        self.structure_info_label = create_label('请先选择Excel文件', color=TEXT_MUTED)
        self.structure_info_label.setWordWrap(True)
        structure_layout.addWidget(self.structure_info_label)

        structure_card.layout().addLayout(structure_layout)
        layout.addWidget(structure_card)

        # 下一步按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.step1_next_btn = create_button('下一步', bg_color=ACCENT, font_size=16, height=48)
        self.step1_next_btn.setEnabled(False)
        self.step1_next_btn.clicked.connect(lambda: self._goto_step(1))
        btn_layout.addWidget(self.step1_next_btn)
        layout.addLayout(btn_layout)

        layout.addStretch()
        self.stack.addWidget(page)

    def _select_excel_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, '选择Excel文件', '',
            'Excel文件 (*.xls *.xlsx);;所有文件 (*)'
        )
        if not file_path:
            return

        self.current_file_path = file_path
        self.file_path_label.setText(file_path)
        self.file_path_label.setStyleSheet(f"color: {TEXT_PRIMARY};")

        # 读取Excel（显示等待光标避免界面卡死）
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            df, error = self.excel_reader.read_excel(file_path)
            if error:
                QMessageBox.critical(self, '读取失败', error)
                return

            self.current_df = df

            # 检测结构
            structure = self.excel_reader.auto_detect_table(df)
            self.current_structure = structure

            # 显示预览
            self._update_preview_table(df)

            # 显示结构信息
            self._update_structure_info(structure)

            # 验证结构
            issues = self.excel_reader.validate_table_structure(df, structure)
            if issues:
                issue_text = '\n'.join([f'- {issue}' for issue in issues])
                QMessageBox.warning(self, '数据验证警告',
                                    f'检测到以下问题：\n\n{issue_text}\n\n请检查数据格式。')

            self.step1_next_btn.setEnabled(True)
            self.logger.info(f"导入文件: {file_path}, 结构置信度: {structure['confidence']}")
        finally:
            QApplication.restoreOverrideCursor()

    def _update_preview_table(self, df):
        preview_df = df.head(10)
        self.preview_table.setColumnCount(len(preview_df.columns))
        self.preview_table.setRowCount(len(preview_df))
        self.preview_table.setHorizontalHeaderLabels([str(c) for c in preview_df.columns])

        for i, row in preview_df.iterrows():
            for j, col in enumerate(preview_df.columns):
                val = row[col]
                if pd.isna(val):
                    item_text = ''
                else:
                    item_text = str(val)
                item = QTableWidgetItem(item_text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.preview_table.setItem(i, j, item)

    def _update_structure_info(self, structure):
        lines = []
        lines.append(f"姓名列: {structure['name_column'] or '未检测到'}")
        lines.append(f"班级列: {structure['class_column'] or '未检测到'}")
        lines.append(f"年级列: {structure['grade_column'] or '未检测到'}")
        lines.append(f"成绩列: {', '.join(structure['score_columns']) or '未检测到'}")
        lines.append(f"检测到的科目: {', '.join(structure['detected_subjects']) or '无'}")
        lines.append(f"包含总分列: {'是' if structure['has_total'] else '否'}")
        lines.append(f"结构置信度: {structure['confidence']*100:.1f}%")

        self.structure_info_label.setText('\n'.join(lines))
        self.structure_info_label.setStyleSheet(f"color: {TEXT_PRIMARY};")

    # =====================================================================
    # 步骤2 - 设置信息
    # =====================================================================

    def _setup_step2(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_LG)

        info_card = create_card()
        info_layout = QVBoxLayout()
        info_layout.setSpacing(SPACING_MD)

        title = create_label('设置考试和班级信息', size=18, bold=True)
        info_layout.addWidget(title)
        info_layout.addWidget(create_divider())

        # 考试名称
        name_layout = QHBoxLayout()
        name_layout.addWidget(create_label('考试名称:', size=14))
        self.exam_name_input = QLineEdit()
        self.exam_name_input.setPlaceholderText('请输入考试名称')
        name_layout.addWidget(self.exam_name_input)
        info_layout.addLayout(name_layout)

        # 考试日期
        date_layout = QHBoxLayout()
        date_layout.addWidget(create_label('考试日期:', size=14))
        self.exam_date_input = QDateEdit()
        self.exam_date_input.setCalendarPopup(True)
        self.exam_date_input.setDate(QDate.currentDate())
        self.exam_date_input.setDisplayFormat('yyyy-MM-dd')
        date_layout.addWidget(self.exam_date_input)
        info_layout.addLayout(date_layout)

        # 年级
        grade_layout = QHBoxLayout()
        grade_layout.addWidget(create_label('年级:', size=14))
        self.grade_input = QLineEdit()
        self.grade_input.setPlaceholderText('如：高一、高二、高三')
        grade_layout.addWidget(self.grade_input)
        info_layout.addLayout(grade_layout)

        # 班级名称
        class_layout = QHBoxLayout()
        class_layout.addWidget(create_label('班级名称:', size=14))
        self.class_name_input = QLineEdit()
        self.class_name_input.setPlaceholderText('如：1班、2班')
        class_layout.addWidget(self.class_name_input)
        info_layout.addLayout(class_layout)

        # 科目列表
        subjects_layout = QHBoxLayout()
        subjects_layout.addWidget(create_label('检测到的科目:', size=14))
        self.subjects_label = create_label('无', color=TEXT_MUTED)
        self.subjects_label.setWordWrap(True)
        subjects_layout.addWidget(self.subjects_label)
        info_layout.addLayout(subjects_layout)

        info_card.layout().addLayout(info_layout)
        layout.addWidget(info_card)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        back_btn = create_button('上一步', bg_color=BG_CARD, font_size=14, height=40)
        back_btn.clicked.connect(lambda: self._goto_step(0))
        btn_layout.addWidget(back_btn)

        self.confirm_import_btn = create_button('确认导入', bg_color=ACCENT, font_size=16, height=48)
        self.confirm_import_btn.clicked.connect(self._confirm_import)
        btn_layout.addWidget(self.confirm_import_btn)

        # 导入进度条
        self._import_progress = create_progress_bar(100)
        self._import_progress.setValue(0)
        self._import_progress.setVisible(False)
        btn_layout.addWidget(self._import_progress)

        self._import_status = create_label('', color=TEXT_SECONDARY, halign='center')
        self._import_status.setVisible(False)
        btn_layout.addWidget(self._import_status)

        layout.addLayout(btn_layout)
        layout.addStretch()
        self.stack.addWidget(page)

    def _goto_step(self, step_index):
        self.step_indicator.set_current_step(step_index)
        self.stack.setCurrentIndex(step_index)

        if step_index == 1:
            self._prepare_step2()
        elif step_index == 2:
            self._prepare_step3()
        elif step_index == 3:
            self._prepare_step4()

    def _prepare_step2(self):
        """从步骤1的数据准备步骤2的默认值"""
        if not self.current_structure:
            return

        # 从文件名推断考试名称
        if self.current_file_path:
            basename = os.path.splitext(os.path.basename(self.current_file_path))[0]
            if not self.exam_name_input.text():
                self.exam_name_input.setText(basename)

        # 自动填充班级名称
        if self.current_structure.get('class_column') and self.current_df is not None:
            class_col = self.current_structure['class_column']
            unique_classes = self.current_df[class_col].dropna().unique()
            if len(unique_classes) > 0:
                class_name = str(unique_classes[0])
                if not self.class_name_input.text():
                    self.class_name_input.setText(class_name)

        # 自动填充年级
        if self.current_structure.get('grade_column') and self.current_df is not None:
            grade_col = self.current_structure['grade_column']
            unique_grades = self.current_df[grade_col].dropna().unique()
            if len(unique_grades) > 0:
                grade_name = str(unique_grades[0])
                if not self.grade_input.text():
                    self.grade_input.setText(grade_name)

        # 显示检测到的科目
        subjects = self.current_structure.get('detected_subjects', [])
        if subjects:
            self.subjects_label.setText('、'.join(subjects))
            self.subjects_label.setStyleSheet(f"color: {SUCCESS};")

    def _confirm_import(self):
        """确认导入数据到数据库"""
        exam_name = self.exam_name_input.text().strip()
        exam_date = self.exam_date_input.date().toString('yyyy-MM-dd')
        grade = self.grade_input.text().strip()
        class_name = self.class_name_input.text().strip()

        if not exam_name:
            QMessageBox.warning(self, '输入错误', '请输入考试名称')
            return
        if not class_name:
            QMessageBox.warning(self, '输入错误', '请输入班级名称')
            return

        try:
            # 清理数据
            df_clean = self.excel_reader.clean_data(self.current_df, self.current_structure)
        except Exception as e:
            QMessageBox.critical(self, '错误', f'数据清理失败: {e}')
            return

        subjects = self.current_structure.get('detected_subjects', [])

        # 禁用按钮，显示进度条
        self.confirm_import_btn.setEnabled(False)
        self.confirm_import_btn.setText('导入中...')
        self._import_progress.setVisible(True)
        self._import_progress.setValue(0)
        self._import_status.setVisible(True)
        self._import_status.setText('准备导入...')

        self._import_worker = ImportWorker(
            df_clean, self.current_structure, subjects,
            exam_name, exam_date, grade, class_name,
            self.db, self.logger, parent=self
        )
        self._import_worker.progress.connect(self._import_progress.setValue)
        self._import_worker.status.connect(self._import_status.setText)
        self._import_worker.finished_import.connect(self._on_import_finished)
        self._import_worker.start()

    def _on_import_finished(self, success, error_msg, imported_count):
        """导入完成回调"""
        self.confirm_import_btn.setEnabled(True)
        self.confirm_import_btn.setText('确认导入')

        if success:
            self._import_progress.setValue(100)
            self._import_status.setText(f'导入完成，共 {imported_count} 个学生')
            # 从 worker 获取 exam_id 和 class_id
            self.exam_id = self._import_worker.exam_id
            self.class_id = self._import_worker.class_id
            self.subject_ids = self._import_worker.subject_ids
            QMessageBox.information(
                self, '导入成功',
                f'成功导入 {imported_count} 个学生的成绩数据！\n'
                f'考试ID: {self.exam_id}, 班级ID: {self.class_id}'
            )
            self._goto_step(2)
        else:
            self._import_progress.setValue(0)
            self._import_status.setText('导入失败')
            QMessageBox.critical(self, '导入失败', f'数据导入失败:\n{error_msg}')

    # =====================================================================
    # 步骤3 - 设置配置
    # =====================================================================

    def _setup_step3(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_LG)

        # 标题
        title_card = create_card()
        title_layout = QVBoxLayout()
        title = create_label('设置各科满分与ABC线', size=18, bold=True)
        title_layout.addWidget(title)
        desc = create_label(
            '为每个科目设置满分和ABC线分数线，用于生成图表和评价。',
            color=TEXT_SECONDARY
        )
        desc.setWordWrap(True)
        title_layout.addWidget(desc)
        title_card.layout().addLayout(title_layout)
        layout.addWidget(title_card)

        # 配置表格区域
        config_card = create_card()
        config_layout = QVBoxLayout()
        config_layout.setSpacing(SPACING_MD)

        # 表头
        header_layout = QHBoxLayout()
        header_layout.addWidget(create_label('科目', size=14, bold=True), stretch=2)
        header_layout.addWidget(create_label('满分', size=14, bold=True), stretch=1)
        header_layout.addWidget(create_label('A线', size=14, bold=True), stretch=1)
        header_layout.addWidget(create_label('B线', size=14, bold=True), stretch=1)
        header_layout.addWidget(create_label('C线', size=14, bold=True), stretch=1)
        config_layout.addLayout(header_layout)
        config_layout.addWidget(create_divider())

        # 科目配置行容器
        self.subject_config_container = QVBoxLayout()
        self.subject_config_container.setSpacing(SPACING_MD)
        config_layout.addLayout(self.subject_config_container)

        config_card.layout().addLayout(config_layout)
        layout.addWidget(config_card)

        # 按钮区域
        btn_card = create_card()
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(SPACING_MD)

        load_config_btn = create_button('从配置加载', bg_color=BG_CARD, font_size=13, height=40)
        load_config_btn.clicked.connect(self._load_config_to_step3)
        btn_layout.addWidget(load_config_btn)

        auto_estimate_btn = create_button('自动估算', bg_color=BG_CARD, font_size=13, height=40)
        auto_estimate_btn.clicked.connect(self._auto_estimate_config)
        btn_layout.addWidget(auto_estimate_btn)

        save_config_btn = create_button('保存到配置', bg_color=ACCENT_LIGHT, font_size=13, height=40)
        save_config_btn.clicked.connect(self._save_config_from_step3)
        btn_layout.addWidget(save_config_btn)

        btn_layout.addStretch()

        back_btn = create_button('上一步', bg_color=BG_CARD, font_size=14, height=40)
        back_btn.clicked.connect(lambda: self._goto_step(1))
        btn_layout.addWidget(back_btn)

        self.step3_next_btn = create_button('下一步', bg_color=ACCENT, font_size=16, height=48)
        self.step3_next_btn.clicked.connect(lambda: self._goto_step(3))
        btn_layout.addWidget(self.step3_next_btn)

        btn_card.layout().addLayout(btn_layout)
        layout.addWidget(btn_card)

        layout.addStretch()
        self.stack.addWidget(page)

    def _prepare_step3(self):
        """准备步骤3：根据检测到的科目生成配置行"""
        # 清空现有行
        while self.subject_config_container.count():
            item = self.subject_config_container.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        self.subject_config_rows = {}

        subjects = list(self.subject_ids.keys()) if self.subject_ids else []
        if not subjects and self.current_structure:
            subjects = self.current_structure.get('detected_subjects', [])

        if not subjects:
            no_data_label = create_label('暂无科目数据，请先导入数据', color=TEXT_MUTED)
            self.subject_config_container.addWidget(no_data_label)
            return

        # 获取默认配置
        default_max = config.DEFAULT_SUBJECT_MAX_SCORES
        default_abc = config.DEFAULT_ABC_LINES

        for subject in subjects:
            row_widget = QWidget()
            row_layout = QHBoxLayout(row_widget)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(SPACING_MD)

            # 科目名
            name_label = create_label(subject, size=14)
            row_layout.addWidget(name_label, stretch=2)

            # 满分输入
            max_input = QLineEdit()
            max_input.setPlaceholderText('满分')
            max_score = default_max.get(subject, 100)
            max_input.setText(str(max_score))
            max_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(max_input, stretch=1)

            # A线输入
            a_input = QLineEdit()
            a_input.setPlaceholderText('A线')
            a_line = int(max_score * default_abc.get('A', 0.80))
            a_input.setText(str(a_line))
            a_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(a_input, stretch=1)

            # B线输入
            b_input = QLineEdit()
            b_input.setPlaceholderText('B线')
            b_line = int(max_score * default_abc.get('B', 0.60))
            b_input.setText(str(b_line))
            b_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(b_input, stretch=1)

            # C线输入
            c_input = QLineEdit()
            c_input.setPlaceholderText('C线')
            c_line = int(max_score * default_abc.get('C', 0.40))
            c_input.setText(str(c_line))
            c_input.setAlignment(Qt.AlignmentFlag.AlignCenter)
            row_layout.addWidget(c_input, stretch=1)

            self.subject_config_container.addWidget(row_widget)
            self.subject_config_rows[subject] = {
                'max': max_input,
                'A': a_input,
                'B': b_input,
                'C': c_input
            }

    def _load_config_to_step3(self):
        """从持久化配置加载到步骤3"""
        saved_max = config.get_subject_max_scores()
        saved_abc = config.get_abc_lines()

        for subject, widgets in self.subject_config_rows.items():
            if subject in saved_max:
                widgets['max'].setText(str(saved_max[subject]))
                max_score = saved_max[subject]
                widgets['A'].setText(str(int(max_score * saved_abc.get('A', 0.80))))
                widgets['B'].setText(str(int(max_score * saved_abc.get('B', 0.60))))
                widgets['C'].setText(str(int(max_score * saved_abc.get('C', 0.40))))

        QMessageBox.information(self, '加载完成', '已从配置文件加载科目配置')

    def _auto_estimate_config(self):
        """根据导入的数据自动估算满分和ABC线"""
        if self.current_df is None or self.current_structure is None:
            QMessageBox.warning(self, '无数据', '请先导入数据')
            return

        score_cols = self.current_structure.get('score_columns', [])
        subjects = self.current_structure.get('detected_subjects', [])

        for col in score_cols:
            subject_name = None
            for subj in subjects:
                if subj in str(col):
                    subject_name = subj
                    break

            if not subject_name or subject_name not in self.subject_config_rows:
                continue

            try:
                scores = pd.to_numeric(self.current_df[col], errors='coerce').dropna()
                if len(scores) == 0:
                    continue

                max_val = scores.max()
                # 向上取整到常见满分
                estimated_max = self._round_to_common_max(max_val)

                widgets = self.subject_config_rows[subject_name]
                widgets['max'].setText(str(estimated_max))
                widgets['A'].setText(str(int(estimated_max * 0.80)))
                widgets['B'].setText(str(int(estimated_max * 0.60)))
                widgets['C'].setText(str(int(estimated_max * 0.40)))
            except Exception:
                continue

        QMessageBox.information(self, '估算完成', '已根据数据自动估算满分和ABC线')

    def _round_to_common_max(self, max_score):
        """将最高分向上取整到常见满分"""
        common_maxes = [60, 100, 120, 150, 200, 300, 750]
        for cm in common_maxes:
            if max_score <= cm:
                return cm
        return int(math.ceil(max_score / 10.0)) * 10

    def _save_config_from_step3(self):
        """保存步骤3的配置到持久化存储"""
        scores_dict = {}
        for subject, widgets in self.subject_config_rows.items():
            try:
                max_score = int(widgets['max'].text() or 100)
                scores_dict[subject] = max_score
            except ValueError:
                scores_dict[subject] = 100

        # 计算ABC线比例（以第一个科目为基准，或总分）
        first_subject = list(self.subject_config_rows.keys())[0] if self.subject_config_rows else None
        if first_subject:
            widgets = self.subject_config_rows[first_subject]
            try:
                max_score = int(widgets['max'].text() or 100)
                a_line = int(widgets['A'].text() or int(max_score * 0.80))
                b_line = int(widgets['B'].text() or int(max_score * 0.60))
                c_line = int(widgets['C'].text() or int(max_score * 0.40))

                lines_dict = {
                    'A': round(a_line / max_score, 2) if max_score > 0 else 0.80,
                    'B': round(b_line / max_score, 2) if max_score > 0 else 0.60,
                    'C': round(c_line / max_score, 2) if max_score > 0 else 0.40
                }
            except ValueError:
                lines_dict = config.DEFAULT_ABC_LINES.copy()
        else:
            lines_dict = config.DEFAULT_ABC_LINES.copy()

        config.set_subject_max_scores(scores_dict)
        config.set_abc_lines(lines_dict)

        # 更新内存中的配置
        self.subject_max_scores = scores_dict
        self.abc_lines = lines_dict

        QMessageBox.information(self, '保存成功', '配置已保存到配置文件')

    def _collect_step3_config(self):
        """收集步骤3的配置到内存"""
        scores_dict = {}
        for subject, widgets in self.subject_config_rows.items():
            try:
                max_score = int(widgets['max'].text() or 100)
                scores_dict[subject] = max_score
            except ValueError:
                scores_dict[subject] = 100
        self.subject_max_scores = scores_dict

        first_subject = list(self.subject_config_rows.keys())[0] if self.subject_config_rows else None
        if first_subject:
            widgets = self.subject_config_rows[first_subject]
            try:
                max_score = int(widgets['max'].text() or 100)
                a_line = int(widgets['A'].text() or int(max_score * 0.80))
                b_line = int(widgets['B'].text() or int(max_score * 0.60))
                c_line = int(widgets['C'].text() or int(max_score * 0.40))
                self.abc_lines = {
                    'A': round(a_line / max_score, 2) if max_score > 0 else 0.80,
                    'B': round(b_line / max_score, 2) if max_score > 0 else 0.60,
                    'C': round(c_line / max_score, 2) if max_score > 0 else 0.40
                }
            except ValueError:
                self.abc_lines = config.DEFAULT_ABC_LINES.copy()

    # =====================================================================
    # 步骤4 - AI模式选择
    # =====================================================================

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
        self.use_ollama_checkbox.setChecked(True)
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
        deploy_thread = QThread(self)
        deploy_worker = _OllamaDeployWorker(do_deploy)
        deploy_worker.moveToThread(deploy_thread)
        deploy_thread.started.connect(deploy_worker.run)
        deploy_worker.finished.connect(deploy_thread.quit)
        deploy_worker.finished.connect(deploy_worker.deleteLater)
        deploy_thread.finished.connect(deploy_thread.deleteLater)
        deploy_thread.start()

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

    # =====================================================================
    # 步骤5 - 一键生成
    # =====================================================================

    def _setup_step5(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_MD)

        # 配置区域（紧凑单行）
        config_card = create_card()
        config_layout = QHBoxLayout()
        config_layout.setSpacing(SPACING_SM)

        grade_layout = QVBoxLayout()
        grade_layout.addWidget(create_label('年级', size=11))
        self.grade_combo = QComboBox()
        self.grade_combo.setMinimumHeight(28)
        self.grade_combo.setStyleSheet(f"""
            QComboBox {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_SM}px; padding: 2px 6px; font-size: 11px; }}
            QComboBox::drop-down {{ border: none; }}
            QComboBox QAbstractItemView {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; selection-background-color: {ACCENT}; }}
        """)
        grade_layout.addWidget(self.grade_combo)
        config_layout.addLayout(grade_layout)

        class_layout = QVBoxLayout()
        class_layout.addWidget(create_label('班级', size=11))
        self.class_combo = QComboBox()
        self.class_combo.setMinimumHeight(28)
        self.class_combo.setStyleSheet(f"""
            QComboBox {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_SM}px; padding: 2px 6px; font-size: 11px; }}
            QComboBox::drop-down {{ border: none; }}
            QComboBox QAbstractItemView {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; selection-background-color: {ACCENT}; }}
        """)
        class_layout.addWidget(self.class_combo)
        config_layout.addLayout(class_layout)

        history_layout = QHBoxLayout()
        history_layout.addWidget(create_label('对比考试', size=11))
        self.history_combos = []
        for i in range(5):
            history_layout.addWidget(create_label(f'{i+1}:', size=11))
            combo = QComboBox()
            combo.setMinimumHeight(28)
            combo.setMinimumWidth(120)
            combo.addItem('无')
            combo.setStyleSheet(f"""
                QComboBox {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; border: 1px solid {BORDER}; border-radius: {RADIUS_SM}px; padding: 4px 8px; font-size: 12px; }}
                QComboBox::drop-down {{ border: none; }}
                QComboBox QAbstractItemView {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; selection-background-color: {ACCENT}; border: 1px solid {BORDER}; }}
            """)
            history_layout.addWidget(combo)
            self.history_combos.append(combo)
        history_layout.addStretch()
        config_layout.addLayout(history_layout)

        refresh_btn = create_button('刷新', bg_color=BG_CARD, font_size=10, height=26)
        refresh_btn.clicked.connect(self._refresh_class_list)
        config_layout.addWidget(refresh_btn, alignment=Qt.AlignmentFlag.AlignBottom)
        config_layout.addStretch()

        config_card.layout().addLayout(config_layout)
        layout.addWidget(config_card)

        # 生成区域
        generate_card = create_card()
        gen_layout = QVBoxLayout()
        gen_layout.setSpacing(SPACING_SM)

        self.start_generate_btn = create_button(
            '开始生成', bg_color=ACCENT, font_size=14, height=40
        )
        self.start_generate_btn.clicked.connect(self._start_generation)
        gen_layout.addWidget(self.start_generate_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.generate_progress = create_progress_bar(100)
        self.generate_progress.setValue(0)
        self.generate_progress.setVisible(False)
        gen_layout.addWidget(self.generate_progress)

        self.progress_status_label = create_label('', color=TEXT_SECONDARY, size=10, halign='center')
        gen_layout.addWidget(self.progress_status_label)

        generate_card.layout().addLayout(gen_layout)
        layout.addWidget(generate_card)

        # 日志+结果（合并为一个紧凑区域）
        results_card = create_card()
        results_card.setMaximumHeight(400)
        results_layout = QVBoxLayout()
        results_layout.setSpacing(SPACING_SM)

        self.log_browser = QTextBrowser()
        self.log_browser.setMinimumHeight(80)
        self.log_browser.setMaximumHeight(150)
        results_layout.addWidget(self.log_browser)

        res_row = QHBoxLayout()
        self.charts_list = QListWidget()
        self.charts_list.setMinimumHeight(60)
        self.charts_list.setMaximumHeight(120)
        res_row.addWidget(self.charts_list)

        self.reports_list = QListWidget()
        self.reports_list.setMinimumHeight(60)
        self.reports_list.setMaximumHeight(120)
        res_row.addWidget(self.reports_list)

        self.ai_list = QListWidget()
        self.ai_list.setMinimumHeight(60)
        self.ai_list.setMaximumHeight(120)
        res_row.addWidget(self.ai_list)
        results_layout.addLayout(res_row)

        self.completion_label = create_label('', size=12, bold=True, color=SUCCESS, halign='center')
        results_layout.addWidget(self.completion_label)

        results_card.layout().addLayout(results_layout)
        layout.addWidget(results_card)

        # 按钮
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        self.step5_next_btn = create_button('下一步：导出', bg_color=ACCENT, font_size=12, height=36)
        self.step5_next_btn.setEnabled(False)
        self.step5_next_btn.clicked.connect(lambda: self._goto_step(5))
        btn_layout.addWidget(self.step5_next_btn)
        layout.addLayout(btn_layout)

        layout.addStretch()
        self.stack.addWidget(page)

    def _refresh_class_list(self):
        """从数据库刷新年级班级列表"""
        try:
            self.grade_combo.clear()
            self.class_combo.clear()
            for combo in self.history_combos:
                combo.clear()
                combo.addItem('无')

            # 获取所有年级（去重）
            classes = self.db.get_all_classes()
            grades = sorted(set([c.get('grade', '') for c in classes if c.get('grade')]))
            self.grade_combo.addItems(grades)

            # 获取所有班级
            for c in classes:
                display = f"{c.get('grade', '')} - {c.get('name', '')}"
                self.class_combo.addItem(display, c.get('id'))

            # 获取所有考试（作为历史对比选项）
            exams = self.db.get_all_exams()
            for combo in self.history_combos:
                for e in exams:
                    display = f"{e.get('name', '')} ({e.get('date', '')})"
                    combo.addItem(display, e.get('id'))

            # 如果有当前导入的数据，默认选中
            if self.class_id:
                for i in range(self.class_combo.count()):
                    if self.class_combo.itemData(i) == self.class_id:
                        self.class_combo.setCurrentIndex(i)
                        break

        except Exception as e:
            self.logger.error(f"刷新班级列表失败: {e}")

    def _start_generation(self):
        # 最终确认use_ollama状态（直接从checkbox读取，避免任何中间状态覆盖）
        checkbox_checked = self.use_ollama_checkbox.isChecked()
        self.use_ollama = checkbox_checked
        
        # 弹窗确认AI模式选择（仅当用户勾选了Ollama时才询问）
        if self.use_ollama:
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle('确认AI模式')
            msg_box.setText('您选择了使用 Ollama 驱动AI评价')
            msg_box.setInformativeText(
                '这将启动本地大语言模型来生成学生评价，可能需要较长时间下载模型。\n'
                '如果不需要AI评价，请点击"否"。\n\n'
                '是否继续使用Ollama模式生成？'
            )
            msg_box.setIcon(QMessageBox.Icon.Question)
            msg_box.setStandardButtons(
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            msg_box.setDefaultButton(QMessageBox.StandardButton.No)
            msg_box.setWindowModality(Qt.WindowModality.ApplicationModal)
            reply = msg_box.exec()
            if reply == QMessageBox.StandardButton.No:
                self.use_ollama = False
                self.use_ollama_checkbox.setChecked(False)
                self._on_ollama_checkbox_changed(0)
                self._on_generation_log('[配置] 用户取消Ollama，切换到离线模式')
            else:
                self._on_generation_log('[配置] 用户确认使用Ollama')
        else:
            self._on_generation_log('[配置] 用户未选择Ollama，使用离线模式')
        
        # 获取用户选择的班级
        selected_class_id = self.class_combo.currentData()
        if selected_class_id:
            self.class_id = selected_class_id

        # 自动识别用户身份
        self.auto_role = self._auto_detect_role()
        self._on_generation_log(f'[身份] 自动识别角色: {self.auto_role}')

        if not self.exam_id or not self.class_id:
            QMessageBox.warning(self, '错误', '请先完成数据导入或选择班级')
            return

        subjects = list(self.subject_ids.keys())
        if not subjects:
            QMessageBox.warning(self, '错误', '没有检测到科目数据')
            return

        # 获取历史对比考试ID
        history_exam_id = None
        self.history_exam_ids = []
        for combo in self.history_combos:
            if combo.currentIndex() > 0:
                eid = combo.currentData()
                if eid and eid not in self.history_exam_ids:
                    self.history_exam_ids.append(eid)
        # 向后兼容：第一个作为 history_exam_id
        if self.history_exam_ids:
            history_exam_id = self.history_exam_ids[0]

        # 确保配置已收集
        self._collect_step3_config()

        # 禁用按钮
        self.start_generate_btn.setEnabled(False)
        self.start_generate_btn.setText('生成中...')

        # 显示进度条
        self.generate_progress.setVisible(True)
        self.generate_progress.setValue(0)

        # 清空列表
        self.charts_list.clear()
        self.reports_list.clear()
        self.ai_list.clear()
        self.generated_charts.clear()   # now stores (name, filepath) tuples
        self.generated_reports.clear()  # now stores (name, filepath) tuples
        self.generated_ai_feedbacks.clear()
        self.log_browser.clear()
        self.completion_label.setText('')

        # 创建并启动工作线程
        self.worker = GenerationWorker(
            self.role_key, self.exam_id, self.class_id, subjects, self.db,
            abc_lines=self.abc_lines,
            subject_max_scores=self.subject_max_scores,
            use_ollama=self.use_ollama,
            ollama_model=self.selected_ollama_model,
            history_exam_id=history_exam_id,
            history_exam_ids=self.history_exam_ids,
            auto_role=self.auto_role,
            parent=self
        )
        self.worker.progress.connect(self._on_generation_progress)
        self.worker.log_message.connect(self._on_generation_log)
        self.worker.chart_generated.connect(self._on_chart_generated)
        self.worker.report_generated.connect(self._on_report_generated)
        self.worker.ai_feedback_generated.connect(self._on_ai_feedback_generated)
        self.worker.finished_generation.connect(self._on_generation_finished)
        self.worker.start()

    def _on_generation_progress(self, progress, message):
        self.generate_progress.setValue(progress)
        self.progress_status_label.setText(message)

    def _on_generation_log(self, message):
        self.log_browser.append(message)
        # 自动滚动到底部
        scrollbar = self.log_browser.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())

    def _on_chart_generated(self, name, filepath):
        self.generated_charts.append((name, filepath))  # (student_name_or '__class__', filepath)
        item = QListWidgetItem(f"  {name}")
        item.setForeground(Qt.GlobalColor.green)
        self.charts_list.addItem(item)

    def _on_report_generated(self, name, filepath):
        self.generated_reports.append((name, filepath))  # (student_name_or '__class__', filepath)
        item = QListWidgetItem(f"  {name}: {os.path.basename(filepath)}")
        item.setForeground(Qt.GlobalColor.cyan)
        self.reports_list.addItem(item)

    def _on_ai_feedback_generated(self, student_name, feedback):
        self.generated_ai_feedbacks.append((student_name, feedback))
        item = QListWidgetItem(f"  {student_name}")
        item.setForeground(Qt.GlobalColor.yellow)
        self.ai_list.addItem(item)

    def _on_generation_finished(self, success, message):
        self.start_generate_btn.setEnabled(True)
        self.start_generate_btn.setText('开始生成所有内容')

        if success:
            self.completion_label.setText(f'生成完成！{message}')
            self.step5_next_btn.setEnabled(True)
            QMessageBox.information(self, '生成完成', message)
        else:
            self.completion_label.setText(f'生成失败: {message}')
            self.completion_label.setStyleSheet(f"color: {ERROR};")
            QMessageBox.critical(self, '生成失败', message)

        # 生成完成后关闭Ollama进程（如果由本程序启动）
        self._stop_ollama_if_needed()

        self.worker = None

    def _stop_ollama_if_needed(self):
        """如果Ollama由本程序启动，关闭它"""
        try:
            from ai.ollama_manager import ollama_manager
            if hasattr(ollama_manager, '_self_started') and ollama_manager._self_started:
                if ollama_manager.is_running():
                    ollama_manager.stop_ollama()
                    self._on_generation_log('[系统] 生成完成，已关闭Ollama进程')
        except Exception:
            pass

    def _auto_detect_role(self):
        """根据导入数据自动识别用户身份
        规则一：科目数量 -> 单科=任课老师/备课组长；多科=班主任/学生/家长/年级主任
        规则二：学生数量 -> 单学生=学生/家长；多学生=教师角色
        规则三：班级/学校数量 -> 无班级或单班=班主任/任课教师；多班单校=年级组/备课组长；多校=多层
        """
        if not self.exam_id:
            return '教师'

        try:
            # 获取科目数量
            subjects = list(self.subject_ids.keys())
            n_subjects = len(subjects)

            # 获取学生数量
            students = []
            if self.class_id:
                students = self.db.get_students_by_class(self.class_id)
            n_students = len(students) if students else 0

            # 获取班级数量
            classes = self.db.get_all_classes()
            n_classes = len(classes) if classes else 0

            # 获取学校数量（通过班级名前缀推断）
            schools = set()
            if classes:
                for cls in classes:
                    name = cls.get('name', '')
                    # 尝试提取学校名（格式如"XX中学-高三(1)班"）
                    parts = name.split('-')
                    if len(parts) > 1:
                        schools.add(parts[0])
            n_schools = len(schools) if schools else 1

            # 规则二：学生数量判断
            if n_students == 1:
                return '学生/家长'
            elif n_students == 0:
                return '教师'

            # 规则一：科目数量判断
            if n_subjects == 1:
                return '任课教师'
            else:
                # 规则三：班级/学校数量判断
                if n_classes <= 1:
                    return '班主任'
                elif n_schools == 1:
                    return '年级组长'
                else:
                    return '年级主任'

        except Exception as e:
            self.logger.error(f"自动识别角色失败: {e}")
            return '教师'

    # =====================================================================
    # 步骤6 - 导出
    # =====================================================================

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
            self.logger.error(f"导出失败: {e}")
            QMessageBox.critical(self, '导出失败', f'导出过程中出错:\n{str(e)}')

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

class _OllamaDeployWorker(QObject):
    """Ollama部署工作器，用于在QThread中运行部署任务"""
    finished = pyqtSignal()

    def __init__(self, deploy_func):
        super().__init__()
        self.deploy_func = deploy_func

    def run(self):
        try:
            self.deploy_func()
        except Exception:
            pass
        self.finished.emit()


# =============================================================================
# 导入 pandas（已移至文件顶部）
# =============================================================================
