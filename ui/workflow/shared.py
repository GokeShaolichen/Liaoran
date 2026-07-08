# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-

"""
Shared components for workflow module.
Includes workers, step indicator, and Ollama deploy helper.
"""

import os
import sys
import math
import re as _re_module
import statistics
import pandas as pd
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

from PyQt6.QtCore import Qt, QThread, pyqtSignal, QDate, QObject
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLineEdit, QDateEdit, QTextBrowser,
    QCheckBox, QComboBox, QListWidget, QListWidgetItem,
    QHeaderView, QAbstractItemView, QFrame,
    QLabel, QApplication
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
from data.database import DatabaseManager
from charts.chart_generator import ChartGenerator
from utils.report_generator import ReportGenerator
from ai.ai_module import SmartAIModule
from ai.ollama_manager import ollama_manager
from utils.logger import Logger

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
            self.logger.error(f"导入失败: {type(e).__name__}")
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
                    self.logger.error(f"Ollama自动部署失败: {type(e).__name__}")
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
            self.logger.error(f"生成过程出错: {type(e).__name__}")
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
