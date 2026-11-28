# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
报告生成模块 - 生成文字报告和AI评价
"""

import os
import logging
from datetime import datetime

import config


logger = logging.getLogger(__name__)


class ReportGenerator:
    """
    报告生成器
    支持TXT和DOCX格式
    """

    def __init__(self):
        self.output_dir = config.OUTPUT_DIR
        os.makedirs(self.output_dir, exist_ok=True)

    def _get_role_label(self, role):
        """获取角色中文标签"""
        return config.USER_ROLES.get(role, role)

    def _build_filename(self, base_name, role, ext):
        """构建带时间戳和角色标识的文件名"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        role_label = self._get_role_label(role)
        return f"{base_name}_{role_label}_{timestamp}.{ext}"

    def _filter_data_by_role(self, data, role):
        """根据角色和 REPORT_SCOPE_CONFIG 过滤数据范围"""
        scope = config.REPORT_SCOPE_CONFIG.get(role)
        if not scope:
            return data
        includes = scope.get('includes', [])
        filtered = {}
        # 保留基础信息
        for key in ['name', 'class', 'exam', 'grade', 'class_name', 'grade_name',
                    'student_count', 'exam_count', 'class_count', 'ai_feedback']:
            if key in data:
                filtered[key] = data[key]
        # 根据 includes 过滤成绩相关数据
        if 'personal_scores' in includes:
            for key in ['scores', 'max_scores', 'min_scores', 'rank', 'trend']:
                if key in data:
                    filtered[key] = data[key]
        if 'class_stats' in includes:
            for key in ['stats', 'class_rankings']:
                if key in data:
                    filtered[key] = data[key]
        if 'grade_stats' in includes:
            for key in ['grade_stats', 'class_rankings']:
                if key in data:
                    filtered[key] = data[key]
        return filtered

    def _write_student_section(self, f, data):
        """学生专属报告内容：个人成绩分析、学习建议"""
        scores = data.get('scores', {})
        if not scores:
            return
        f.write("\n【个人成绩分析】\n")
        f.write("-" * 60 + "\n")
        avg_score = sum(scores.values()) / len(scores)
        f.write(f"  个人平均分：{avg_score:.2f}分\n")
        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        if len(sorted_scores) >= 2:
            f.write(f"  优势科目：{sorted_scores[0][0]}（{sorted_scores[0][1]:.2f}分）\n")
            f.write(f"  薄弱科目：{sorted_scores[-1][0]}（{sorted_scores[-1][1]:.2f}分）\n")
        else:
            f.write(f"  科目：{sorted_scores[0][0]}（{sorted_scores[0][1]:.2f}分）\n")
        f.write("\n【学习建议】\n")
        f.write("-" * 60 + "\n")
        f.write("  1. 保持优势科目的学习节奏，争取更大突破\n")
        f.write("  2. 针对薄弱科目制定专项提升计划\n")
        f.write("  3. 合理安排各科学习时间，均衡发展\n")
        f.write("  4. 建立错题本，定期复习易错知识点\n")

    def _write_parent_section(self, f, data):
        """家长专属报告内容：亲子沟通建议、家庭学习环境"""
        scores = data.get('scores', {})
        f.write("\n【亲子沟通建议】\n")
        f.write("-" * 60 + "\n")
        f.write("  1. 以鼓励为主，关注孩子的努力和进步\n")
        f.write("  2. 与孩子一起分析成绩，共同制定目标\n")
        f.write("  3. 避免过度比较，尊重孩子的个体差异\n")
        f.write("  4. 定期与老师沟通，了解在校表现\n")
        f.write("\n【家庭学习环境建议】\n")
        f.write("-" * 60 + "\n")
        f.write("  1. 营造安静、整洁的学习空间\n")
        f.write("  2. 制定合理的作息时间表\n")
        f.write("  3. 控制电子产品使用时间\n")
        f.write("  4. 关注孩子心理健康，及时疏导压力\n")

    def _write_teacher_section(self, f, data):
        """教师专属报告内容：教学建议、班级薄弱点分析"""
        scores = data.get('scores', {})
        stats = data.get('stats', {})
        f.write("\n【教学建议】\n")
        f.write("-" * 60 + "\n")
        f.write("  1. 根据班级整体水平调整教学进度\n")
        f.write("  2. 对薄弱知识点进行重点讲解和练习\n")
        f.write("  3. 采用分层教学，满足不同层次学生需求\n")
        f.write("  4. 加强课堂互动，提高学生参与度\n")
        if stats:
            f.write("\n【班级成绩统计】\n")
            f.write("-" * 60 + "\n")
            for subject, stat in stats.items():
                mean = stat.get('mean', 0)
                median = stat.get('median', 0)
                stdev = stat.get('std', 0)
                pass_rate = stat.get('pass_rate', 0)
                count = stat.get('count', 0)
                f.write(f"  {subject}：\n")
                f.write(f"    平均分 {mean:.2f}，中位数 {median:.2f}，标准差 {stdev:.2f}\n")
                f.write(f"    参考人数 {count}人，及格率 {pass_rate:.1f}%\n")
            if scores:
                min_subject = min(scores.items(), key=lambda x: x[1])
                max_subject = max(scores.items(), key=lambda x: x[1])
                f.write(f"\n  最高均分科目：{max_subject[0]}（{max_subject[1]:.2f}分）\n")
                f.write(f"  最低均分科目：{min_subject[0]}（{min_subject[1]:.2f}分）\n")
                f.write(f"  需重点关注科目：{min_subject[0]}\n")
            # 识别及格率较低的科目
            low_pass = [(subj, stat) for subj, stat in stats.items() if stat.get('pass_rate', 100) < 60]
            if low_pass:
                f.write("\n【低及格率科目预警】\n")
                f.write("-" * 60 + "\n")
                for subj, stat in sorted(low_pass, key=lambda x: x[1].get('pass_rate', 0)):
                    f.write(f"  {subj} 及格率仅 {stat.get('pass_rate', 0):.1f}%\n")
        elif scores:
            f.write("\n【班级薄弱点分析】\n")
            f.write("-" * 60 + "\n")
            for subject, avg in scores.items():
                f.write(f"  {subject}班级平均分：{avg:.2f}分\n")
            min_subject = min(scores.items(), key=lambda x: x[1])
            f.write(f"  需重点关注科目：{min_subject[0]}\n")

    def _write_class_teacher_section(self, f, data):
        """班主任专属报告内容：班级管理建议、学生个体关注"""
        scores = data.get('scores', {})
        stats = data.get('stats', {})
        f.write("\n【班级管理建议】\n")
        f.write("-" * 60 + "\n")
        f.write("  1. 建立良好的班级学习氛围\n")
        f.write("  2. 关注学生心理健康，及时发现问题\n")
        f.write("  3. 加强家校沟通，形成教育合力\n")
        f.write("  4. 组织学习小组，促进互帮互助\n")
        f.write("\n【学生个体关注】\n")
        f.write("-" * 60 + "\n")
        f.write("  1. 关注成绩波动较大的学生\n")
        f.write("  2. 对学习困难学生进行个别辅导\n")
        f.write("  3. 鼓励优秀学生发挥榜样作用\n")
        f.write("  4. 关注学生综合素质发展\n")
        if stats:
            f.write("\n【班级各科成绩统计】\n")
            f.write("-" * 60 + "\n")
            for subject, stat in stats.items():
                mean = stat.get('mean', 0)
                pass_rate = stat.get('pass_rate', 0)
                stdev = stat.get('std', 0)
                f.write(f"  {subject}：均分 {mean:.2f}，及格率 {pass_rate:.1f}%，标准差 {stdev:.2f}\n")
            # 成绩分化预警
            high_stdev = [(subj, stat) for subj, stat in stats.items() if stat.get('stdev', 0) > 15]
            if high_stdev:
                f.write("\n【成绩分化预警】\n")
                f.write("-" * 60 + "\n")
                f.write("  以下科目成绩分化较大，建议关注两极学生：\n")
                for subj, stat in sorted(high_stdev, key=lambda x: x[1].get('stdev', 0), reverse=True):
                    f.write(f"  - {subj}（标准差 {stat.get('stdev', 0):.2f}）\n")
        elif scores:
            f.write("\n【班级各科平均分】\n")
            f.write("-" * 60 + "\n")
            for subject, avg in scores.items():
                f.write(f"  {subject}：{avg:.2f}分\n")

    def _write_grade_leader_section(self, f, data):
        """级部领导专属报告内容：多班级对比、教学质量评估"""
        class_rankings = data.get('class_rankings', [])
        f.write("\n【多班级对比】\n")
        f.write("-" * 60 + "\n")
        if class_rankings:
            for i, cls in enumerate(class_rankings, 1):
                avg = cls.get('avg_score', 0)
                cls_name = cls.get('class_name', '未知')
                f.write(f"  {i}. {cls_name} - 平均分：{avg:.2f}分\n")
        else:
            f.write("  暂无班级对比数据\n")
        f.write("\n【教学质量评估】\n")
        f.write("-" * 60 + "\n")
        f.write("  1. 对比各班级成绩，找出教学差距\n")
        f.write("  2. 分析优秀教师教学方法，推广经验\n")
        f.write("  3. 对薄弱班级进行重点帮扶\n")
        f.write("  4. 定期组织教学研讨，提升整体水平\n")

    def _write_role_specific_section(self, f, data, role):
        """根据角色写入专属报告内容"""
        if role == 'STUDENT':
            self._write_student_section(f, data)
        elif role == 'PARENT':
            self._write_parent_section(f, data)
        elif role == 'TEACHER':
            self._write_teacher_section(f, data)
        elif role == 'CLASS_TEACHER':
            self._write_class_teacher_section(f, data)
        elif role in ('GRADE_LEADER_SB', 'GRADE_LEADER_NJ'):
            self._write_grade_leader_section(f, data)

    def _get_includes(self, role):
        """获取角色对应的 includes 列表"""
        scope = config.REPORT_SCOPE_CONFIG.get(role, {})
        return scope.get('includes', [])

    def generate_txt_report(self, data, ai_feedback=None, filename=None, role='STUDENT'):
        """
        生成TXT格式报告

        Args:
            data: 报告数据
            ai_feedback: AI反馈（可选）
            filename: 文件名（可选）
            role: 用户角色（默认 STUDENT）

        Returns:
            str: 文件路径，错误时返回 None
        """
        try:
            data = self._filter_data_by_role(data, role)
            includes = self._get_includes(role)

            if filename is None:
                filename = self._build_filename('成绩分析报告', role, 'txt')

            filepath = os.path.join(self.output_dir, filename)

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("=" * 60 + "\n")
                f.write(f"{config.APP_NAME} 成绩分析报告\n")
                f.write("=" * 60 + "\n\n")

                f.write(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"报告角色：{self._get_role_label(role)}\n")
                f.write("-" * 60 + "\n\n")

                if 'personal_scores' in includes or 'personal_rank' in includes or 'personal_trend' in includes:
                    f.write("【基本信息】\n")
                    f.write(f"学生姓名：{data.get('name', '未知')}\n")
                    f.write(f"班级：{data.get('class', '未知')}\n")
                    f.write(f"考试：{data.get('exam', '未知')}\n")
                    f.write(f"年级：{data.get('grade', '未知')}\n\n")

                if 'personal_scores' in includes:
                    f.write("【成绩信息】\n")
                    f.write("-" * 60 + "\n")
                    scores = data.get('scores', {})
                    if scores:
                        for subject, score in scores.items():
                            f.write(f"  {subject}：{score:.2f}分\n")

                        total = sum(scores.values())
                        f.write(f"\n  各科平均分之和：{total:.2f}分\n")
                        f.write(f"  科目平均分：{total / len(scores):.2f}分\n")

                        max_scores = data.get('max_scores', {})
                        min_scores = data.get('min_scores', {})
                        if max_scores and min_scores:
                            f.write(f"\n  各科最高分：\n")
                            for subj, val in max_scores.items():
                                f.write(f"    {subj}：{val:.2f}分\n")
                            f.write(f"\n  各科最低分：\n")
                            for subj, val in min_scores.items():
                                f.write(f"    {subj}：{val:.2f}分\n")

                        student_count = data.get('student_count', 0)
                        if student_count:
                            f.write(f"\n  参考人数：{student_count}人\n")
                    else:
                        f.write("  暂无成绩数据\n")

                    f.write("\n" + "-" * 60 + "\n")

                    # 统计信息
                    if scores:
                        f.write("\n【统计分析】\n")
                        f.write("-" * 60 + "\n")
                        max_score = max(scores.values())
                        min_score = min(scores.values())
                        avg_score = sum(scores.values()) / len(scores)

                        max_subject = next(iter([k for k, v in scores.items() if v == max_score]), None)
                        min_subject = next(iter([k for k, v in scores.items() if v == min_score]), None)

                        if max_subject:
                            f.write(f"  最高分科目：{max_subject}（{max_score:.2f}分）\n")
                        if min_subject:
                            f.write(f"  最低分科目：{min_subject}（{min_score:.2f}分）\n")
                        f.write(f"  各科平均分：{avg_score:.2f}分\n")
                        f.write(f"  分数极差：{max_score - min_score:.2f}分\n")

                # 角色专属内容
                self._write_role_specific_section(f, data, role)

                # AI反馈
                if ai_feedback:
                    f.write("\n" + "=" * 60 + "\n")
                    f.write("【AI智能评价】\n")
                    f.write("=" * 60 + "\n\n")
                    f.write(ai_feedback)
                    f.write("\n")

                f.write("\n" + "=" * 60 + "\n")
                f.write(f"报告生成完毕 - {config.APP_NAME} v{config.VERSION}\n")
                f.write(f"反馈邮箱：{config.FEEDBACK_EMAIL}\n")
                f.write("=" * 60 + "\n")

            return filepath
        except Exception as e:
            logger.error(f"生成TXT报告失败: {type(e).__name__}")
            return None

    def generate_docx_report(self, data, ai_feedback=None, filename=None, role='STUDENT'):
        """
        生成DOCX格式报告

        Args:
            data: 报告数据
            ai_feedback: AI反馈（可选）
            filename: 文件名（可选）
            role: 用户角色（默认 STUDENT）

        Returns:
            str: 文件路径，错误时返回 None
        """
        try:
            from docx import Document
            from docx.shared import Pt, Inches, RGBColor
            from docx.enum.text import WD_ALIGN_PARAGRAPH

            data = self._filter_data_by_role(data, role)
            includes = self._get_includes(role)

            if filename is None:
                filename = self._build_filename('成绩分析报告', role, 'docx')

            filepath = os.path.join(self.output_dir, filename)

            doc = Document()

            # 确保默认样式存在，防止页眉样式错位
            self._ensure_docx_styles(doc)

            # 设置默认字体，避免样式回退问题
            style = doc.styles['Normal']
            font = style.font
            font.name = '宋体'
            font.size = Pt(12)

            # 标题
            title = doc.add_heading(f'{config.APP_NAME} 成绩分析报告', 0)
            title.alignment = WD_ALIGN_PARAGRAPH.CENTER
            # 确保标题段落样式明确
            for run in title.runs:
                run.font.name = '宋体'
                run.font.size = Pt(18)
                run.font.bold = True

            # 生成时间
            p = doc.add_paragraph(f'生成时间：{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph(f'报告角色：{self._get_role_label(role)}')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('')
            p.style = doc.styles['Normal']

            if 'personal_scores' in includes or 'personal_rank' in includes or 'personal_trend' in includes:
                # 基本信息
                doc.add_heading('基本信息', level=1)
                p = doc.add_paragraph(f'学生姓名：{data.get("name", "未知")}')
                p.style = doc.styles['Normal']
                p = doc.add_paragraph(f'班级：{data.get("class", "未知")}')
                p.style = doc.styles['Normal']
                p = doc.add_paragraph(f'考试：{data.get("exam", "未知")}')
                p.style = doc.styles['Normal']
                p = doc.add_paragraph(f'年级：{data.get("grade", "未知")}')
                p.style = doc.styles['Normal']

            if 'personal_scores' in includes:
                # 成绩信息
                doc.add_heading('成绩信息', level=1)

                scores = data.get('scores', {})
                if scores:
                    table = doc.add_table(rows=1, cols=2)
                    table.style = 'Table Grid'
                    hdr_cells = table.rows[0].cells
                    hdr_cells[0].text = '科目'
                    hdr_cells[1].text = '成绩'

                    for subject, score in scores.items():
                        row_cells = table.add_row().cells
                        row_cells[0].text = subject
                        row_cells[1].text = f'{score:.2f}分'

                    # 总分行
                    total = sum(scores.values())
                    row_cells = table.add_row().cells
                    row_cells[0].text = '总分'
                    row_cells[1].text = f'{total:.2f}分'

                    # 平均分行
                    row_cells = table.add_row().cells
                    row_cells[0].text = '平均分'
                    row_cells[1].text = f'{total / len(scores):.2f}分'
                else:
                    p = doc.add_paragraph('暂无成绩数据')
                    p.style = doc.styles['Normal']

                # 统计分析
                if scores:
                    doc.add_heading('统计分析', level=1)

                    max_score = max(scores.values())
                    min_score = min(scores.values())
                    avg_score = sum(scores.values()) / len(scores)

                    max_subject = next(iter([k for k, v in scores.items() if v == max_score]), None)
                    min_subject = next(iter([k for k, v in scores.items() if v == min_score]), None)

                    if max_subject:
                        p = doc.add_paragraph(f'最高分科目：{max_subject}（{max_score:.2f}分）')
                        p.style = doc.styles['Normal']
                    if min_subject:
                        p = doc.add_paragraph(f'最低分科目：{min_subject}（{min_score:.2f}分）')
                        p.style = doc.styles['Normal']
                    p = doc.add_paragraph(f'各科平均分：{avg_score:.2f}分')
                    p.style = doc.styles['Normal']
                    p = doc.add_paragraph(f'分数极差：{max_score - min_score:.2f}分')
                    p.style = doc.styles['Normal']

            # 角色专属内容
            self._write_docx_role_section(doc, data, role)

            # AI反馈
            if ai_feedback:
                doc.add_heading('AI智能评价', level=1)
                p = doc.add_paragraph(ai_feedback)
                p.style = doc.styles['Normal']

            # 页脚
            p = doc.add_paragraph('')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph(f'报告生成完毕 - {config.APP_NAME} v{config.VERSION}')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph(f'反馈邮箱：{config.FEEDBACK_EMAIL}')
            p.style = doc.styles['Normal']

            # 保存前检查样式完整性，防止页眉样式错位
            self._validate_docx_styles(doc)

            doc.save(filepath)
            return filepath
        except Exception as e:
            logger.error(f"生成DOCX报告失败: {type(e).__name__}")
            return None

    @staticmethod
    def _ensure_docx_styles(doc):
        """
        确保DOCX文档的关键样式存在，防止页眉样式错位
        如果样式缺失，添加默认回退样式
        """
        try:
            from docx.shared import Pt

            # 确保 Normal 样式存在且有明确的字体设置
            normal_style = doc.styles['Normal']
            if not normal_style.font.name:
                normal_style.font.name = '宋体'
            if not normal_style.font.size:
                normal_style.font.size = Pt(12)
        except Exception:
            pass

    @staticmethod
    def _validate_docx_styles(doc):
        """
        在保存前验证文档样式的完整性
        检查是否有段落缺少样式，防止页眉样式错位
        """
        try:
            for paragraph in doc.paragraphs:
                if paragraph.style is None:
                    paragraph.style = doc.styles['Normal']
        except Exception:
            pass

    def _write_docx_role_section(self, doc, data, role):
        """在DOCX中写入角色专属内容"""
        if role == 'STUDENT':
            doc.add_heading('个人成绩分析', level=1)
            scores = data.get('scores', {})
            if scores:
                avg_score = sum(scores.values()) / len(scores)
                sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
                p = doc.add_paragraph(f'个人平均分：{avg_score:.2f}分')
                p.style = doc.styles['Normal']
                if len(sorted_scores) >= 2:
                    p = doc.add_paragraph(f'优势科目：{sorted_scores[0][0]}（{sorted_scores[0][1]:.2f}分）')
                    p.style = doc.styles['Normal']
                    p = doc.add_paragraph(f'薄弱科目：{sorted_scores[-1][0]}（{sorted_scores[-1][1]:.2f}分）')
                    p.style = doc.styles['Normal']
                else:
                    p = doc.add_paragraph(f'科目：{sorted_scores[0][0]}（{sorted_scores[0][1]:.2f}分）')
                    p.style = doc.styles['Normal']
            doc.add_heading('学习建议', level=1)
            p = doc.add_paragraph('1. 保持优势科目的学习节奏，争取更大突破')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('2. 针对薄弱科目制定专项提升计划')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('3. 合理安排各科学习时间，均衡发展')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('4. 建立错题本，定期复习易错知识点')
            p.style = doc.styles['Normal']
        elif role == 'PARENT':
            doc.add_heading('亲子沟通建议', level=1)
            p = doc.add_paragraph('1. 以鼓励为主，关注孩子的努力和进步')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('2. 与孩子一起分析成绩，共同制定目标')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('3. 避免过度比较，尊重孩子的个体差异')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('4. 定期与老师沟通，了解在校表现')
            p.style = doc.styles['Normal']
            doc.add_heading('家庭学习环境建议', level=1)
            p = doc.add_paragraph('1. 营造安静、整洁的学习空间')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('2. 制定合理的作息时间表')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('3. 控制电子产品使用时间')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('4. 关注孩子心理健康，及时疏导压力')
            p.style = doc.styles['Normal']
        elif role == 'TEACHER':
            doc.add_heading('教学建议', level=1)
            p = doc.add_paragraph('1. 根据班级整体水平调整教学进度')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('2. 对薄弱知识点进行重点讲解和练习')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('3. 采用分层教学，满足不同层次学生需求')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('4. 加强课堂互动，提高学生参与度')
            p.style = doc.styles['Normal']
            stats = data.get('stats', {})
            if stats:
                doc.add_heading('班级薄弱点分析', level=1)
                for subject, stat in stats.items():
                    mean = stat.get('mean', 0)
                    p = doc.add_paragraph(f'{subject}班级平均分：{mean:.2f}分')
                    p.style = doc.styles['Normal']
        elif role == 'CLASS_TEACHER':
            doc.add_heading('班级管理建议', level=1)
            p = doc.add_paragraph('1. 建立良好的班级学习氛围')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('2. 关注学生心理健康，及时发现问题')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('3. 加强家校沟通，形成教育合力')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('4. 组织学习小组，促进互帮互助')
            p.style = doc.styles['Normal']
            doc.add_heading('学生个体关注', level=1)
            p = doc.add_paragraph('1. 关注成绩波动较大的学生')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('2. 对学习困难学生进行个别辅导')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('3. 鼓励优秀学生发挥榜样作用')
            p.style = doc.styles['Normal']
            p = doc.add_paragraph('4. 关注学生综合素质发展')
            p.style = doc.styles['Normal']
        elif role in ('GRADE_LEADER_SB', 'GRADE_LEADER_NJ'):
            doc.add_heading('多班级对比', level=1)
            class_rankings = data.get('class_rankings', [])
            if class_rankings:
                for i, cls in enumerate(class_rankings, 1):
                    avg = cls.get('avg_score', 0)
                    cls_name = cls.get('class_name', '未知')
                    doc.add_paragraph(f'{i}. {cls_name} - 平均分：{avg:.2f}分')
            else:
                doc.add_paragraph('暂无班级对比数据')
            doc.add_heading('教学质量评估', level=1)
            doc.add_paragraph('1. 对比各班级成绩，找出教学差距')
            doc.add_paragraph('2. 分析优秀教师教学方法，推广经验')
            doc.add_paragraph('3. 对薄弱班级进行重点帮扶')
            doc.add_paragraph('4. 定期组织教学研讨，提升整体水平')

    def generate_class_report(self, class_data, exam_name, ai_feedback=None, role='CLASS_TEACHER'):
        """
        生成班级报告

        Args:
            class_data: 班级数据
            exam_name: 考试名称
            ai_feedback: AI反馈（可选）
            role: 用户角色（默认 CLASS_TEACHER）

        Returns:
            str: 文件路径，错误时返回 None
        """
        try:
            class_data = self._filter_data_by_role(class_data, role)
            includes = self._get_includes(role)

            filename = self._build_filename('班级成绩分析报告', role, 'txt')
            filepath = os.path.join(self.output_dir, filename)

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("=" * 60 + "\n")
                f.write(f"{config.APP_NAME} 班级成绩分析报告\n")
                f.write("=" * 60 + "\n\n")

                f.write(f"考试：{exam_name}\n")
                f.write(f"班级：{class_data.get('class_name', '未知')}\n")
                f.write(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"报告角色：{self._get_role_label(role)}\n\n")

                f.write("【班级概况】\n")
                f.write(f"学生人数：{class_data.get('student_count', 0)}\n")
                f.write(f"参考人数：{class_data.get('exam_count', 0)}\n\n")

                if 'class_stats' in includes or 'class_rank' in includes or 'class_trend' in includes:
                    f.write("【成绩统计】\n")
                    stats = class_data.get('stats', {})
                    for subject, stat in stats.items():
                        f.write(f"\n{subject}：\n")
                        f.write(f"  平均分：{stat.get('mean', 0):.2f}\n")
                        f.write(f"  最高分：{stat.get('max', 0):.2f}\n")
                        f.write(f"  最低分：{stat.get('min', 0):.2f}\n")
                        f.write(f"  中位数：{stat.get('median', 0):.2f}\n")

                # 角色专属内容
                self._write_role_specific_section(f, class_data, role)

                if ai_feedback:
                    f.write("\n" + "=" * 60 + "\n")
                    f.write("【AI班级分析】\n")
                    f.write("=" * 60 + "\n\n")
                    f.write(ai_feedback)

            return filepath
        except Exception as e:
            logger.error(f"生成班级报告失败: {type(e).__name__}")
            return None

    def generate_grade_report(self, grade_data, exam_name, ai_feedback=None, role='GRADE_LEADER_NJ'):
        """
        生成年级报告

        Args:
            grade_data: 年级数据
            exam_name: 考试名称
            ai_feedback: AI反馈（可选）
            role: 用户角色（默认 GRADE_LEADER_NJ）

        Returns:
            str: 文件路径，错误时返回 None
        """
        try:
            grade_data = self._filter_data_by_role(grade_data, role)
            includes = self._get_includes(role)

            filename = self._build_filename('年级成绩分析报告', role, 'txt')
            filepath = os.path.join(self.output_dir, filename)

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("=" * 60 + "\n")
                f.write(f"{config.APP_NAME} 年级成绩分析报告\n")
                f.write("=" * 60 + "\n\n")

                f.write(f"考试：{exam_name}\n")
                f.write(f"年级：{grade_data.get('grade_name', '未知')}\n")
                f.write(f"生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"报告角色：{self._get_role_label(role)}\n\n")

                f.write("【年级概况】\n")
                f.write(f"班级数量：{grade_data.get('class_count', 0)}\n")
                f.write(f"学生人数：{grade_data.get('student_count', 0)}\n\n")

                if 'grade_stats' in includes or 'grade_rank' in includes or 'grade_trend' in includes:
                    f.write("【各班对比】\n")
                    class_rankings = grade_data.get('class_rankings', [])
                    for i, cls in enumerate(class_rankings, 1):
                        f.write(f"{i}. {cls.get('class_name', '未知')} - 平均分：{cls.get('avg_score', 0):.2f}\n")

                # 角色专属内容
                self._write_role_specific_section(f, grade_data, role)

                if ai_feedback:
                    f.write("\n" + "=" * 60 + "\n")
                    f.write("【AI年级分析】\n")
                    f.write("=" * 60 + "\n\n")
                    f.write(ai_feedback)

            return filepath
        except Exception as e:
            logger.error(f"生成年级报告失败: {type(e).__name__}")
            return None

    def get_report_info_items(self):
        """
        获取报告信息项（>=200条）

        Returns:
            list: 信息项列表
        """
        try:
            return config.REPORT_INFO_ITEMS
        except Exception as e:
            logger.error(f"获取报告信息项失败: {type(e).__name__}")
            return []

    def generate_custom_report(self, template_path, data, role='STUDENT'):
        """
        根据模板生成自定义报告

        Args:
            template_path: 模板文件路径
            data: 报告数据
            role: 用户角色（默认 STUDENT）

        Returns:
            str: 生成的报告文件路径，错误时返回 None
        """
        try:
            data = self._filter_data_by_role(data, role)

            if not os.path.exists(template_path):
                logger.error(f"模板文件不存在: {os.path.basename(template_path)}")
                return None

            with open(template_path, 'r', encoding='utf-8') as f:
                template = f.read()

            # 替换占位符
            content = template
            for key, value in data.items():
                placeholder = '{' + key + '}'
                content = content.replace(placeholder, str(value))

            # 保存报告
            filename = self._build_filename('自定义报告', role, 'txt')
            filepath = os.path.join(self.output_dir, filename)

            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)

            return filepath
        except Exception as e:
            logger.error(f"生成自定义报告失败: {type(e).__name__}")
            return None
