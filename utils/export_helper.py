# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
导出辅助模块 - 处理数据导出和压缩
支持直观的文件结构输出
"""

import zipfile
import os
import json
from datetime import datetime
import shutil
from typing import List, Dict

import config


class ExportHelper:
    """
    导出辅助器
    生成直观的文件结构
    """

    def __init__(self):
        self.output_dir = config.OUTPUT_DIR
        self.export_dir = config.EXPORT_DIR
        os.makedirs(self.output_dir, exist_ok=True)
        os.makedirs(self.export_dir, exist_ok=True)

    def export_scores_with_structure(self, exam_name: str, grade: str, class_name: str,
                                      scores_data: List[Dict], include_charts: bool = False) -> str:
        """
        导出成绩 - 直观的文件结构

        导出结构：
        [考试名称]/
        ├── [班级名称]_成绩单.xlsx          # 总成绩表
        ├── [班级名称]_成绩单.html          # 网页版成绩单
        ├── [班级名称]_统计.txt            # 班级统计
        ├── 📊图表/
        │   ├── 成绩分布.html
        │   ├── 科目对比.html
        │   └── 趋势分析.html
        └── 📝评价/
            └── AI评价汇总.txt

        Args:
            exam_name: 考试名称
            grade: 年级
            class_name: 班级名称
            scores_data: 成绩数据列表
            include_charts: 是否包含图表

        Returns:
            str: 导出目录路径
        """
        safe_exam = self._safe_filename(exam_name)
        safe_class = self._safe_filename(class_name)

        base_dir = os.path.join(self.export_dir, f"[{safe_exam}]")
        os.makedirs(base_dir, exist_ok=True)

        if include_charts:
            charts_dir = os.path.join(base_dir, "📊图表")
            os.makedirs(charts_dir, exist_ok=True)

            eval_dir = os.path.join(base_dir, "📝评价")
            os.makedirs(eval_dir, exist_ok=True)

        self._export_scores_excel(scores_data, base_dir, safe_class, exam_name)
        self._export_scores_html(scores_data, base_dir, safe_class, exam_name)
        self._export_class_summary(scores_data, base_dir, safe_class, exam_name)

        return base_dir

    def _safe_filename(self, name: str) -> str:
        """生成安全文件名"""
        unsafe_chars = '<>:"/\\|?*'
        for char in unsafe_chars:
            name = name.replace(char, '_')
        return name

    def _export_scores_excel(self, scores_data: List[Dict], base_dir: str,
                            class_name: str, exam_name: str):
        """导出Excel格式"""
        try:
            import pandas as pd
            df = pd.DataFrame(scores_data)
            filepath = os.path.join(base_dir, f"{class_name}_成绩单.xlsx")
            df.to_excel(filepath, index=False, sheet_name=exam_name[:31])
        except Exception:
            pass

    def _export_scores_html(self, scores_data: List[Dict], base_dir: str,
                           class_name: str, exam_name: str):
        """导出HTML格式"""
        html_content = self._generate_html_table(scores_data, exam_name)
        filepath = os.path.join(base_dir, f"{class_name}_成绩单.html")
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html_content)

    def _generate_html_table(self, scores_data: List[Dict], exam_name: str) -> str:
        """生成HTML表格"""
        if not scores_data:
            return "<html><body><p>无数据</p></body></html>"

        headers = list(scores_data[0].keys())

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{exam_name} - 成绩单</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1 {{ color: #333; text-align: center; }}
        table {{ border-collapse: collapse; width: 100%; margin-top: 20px; }}
        th, td {{ border: 1px solid #ddd; padding: 12px; text-align: center; }}
        th {{ background-color: #4CAF50; color: white; }}
        tr:nth-child(even) {{ background-color: #f2f2f2; }}
        .high-score {{ color: #4CAF50; font-weight: bold; }}
        .low-score {{ color: #f44336; }}
    </style>
</head>
<body>
    <h1>📊 {exam_name}</h1>
    <table>
        <thead>
            <tr>
"""

        for header in headers:
            display_name = {
                'name': '姓名', 'class': '班级', 'subject': '科目',
                'score': '成绩', 'rank': '排名', 'total': '总分', 'avg': '平均分'
            }.get(header, header)
            html += f"                <th>{display_name}</th>\n"

        html += """            </tr>
        </thead>
        <tbody>
"""

        for row in scores_data:
            html += "            <tr>\n"
            for key in headers:
                value = row.get(key, '')
                cell_class = ''

                if key == 'score':
                    try:
                        score = float(value)
                        if score >= 90:
                            cell_class = 'high-score'
                        elif score < 60:
                            cell_class = 'low-score'
                    except Exception:
                        pass

                html += f'                <td class="{cell_class}">{value}</td>\n'
            html += "            </tr>\n"

        html += """        </tbody>
    </table>
</body>
</html>"""

        return html

    def _export_class_summary(self, scores_data: List[Dict], base_dir: str,
                               class_name: str, exam_name: str):
        """导出班级统计"""
        if not scores_data:
            return

        summary = []
        summary.append("=" * 50)
        summary.append(f"  {exam_name} - {class_name}班级统计")
        summary.append("=" * 50)
        summary.append("")

        subjects = {}
        for row in scores_data:
            subject = row.get('subject', '未知')
            score = row.get('score')
            if score is not None:
                if subject not in subjects:
                    subjects[subject] = []
                subjects[subject].append(float(score))

        if subjects:
            summary.append("📊 各科统计")
            summary.append("-" * 30)
            for subject, scores in sorted(subjects.items()):
                avg = sum(scores) / len(scores) if scores else 0
                max_score = max(scores) if scores else 0
                min_score = min(scores) if scores else 0
                summary.append(f"\n{subject}：")
                summary.append(f"  平均分: {avg:.1f}")
                summary.append(f"  最高分: {max_score:.0f}")
                summary.append(f"  最低分: {min_score:.0f}")

        summary.append("")
        summary.append(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        summary.append("=" * 50)

        filepath = os.path.join(base_dir, f"{class_name}_统计.txt")
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(summary))

    def export_student_report(self, student_name: str, exam_name: str, class_name: str,
                               scores: Dict[str, float], ai_feedback: str = None,
                               output_dir: str = None) -> str:
        """
        导出学生个人报告 - 单个学生报告文件夹

        导出结构：
        [学生姓名]_[考试]/
        ├── 📄成绩单.html              # 网页版成绩单
        ├── 📊成绩单.txt               # 文本版成绩单
        ├── 🤖AI评价.txt               # AI评价
        └── 📈趋势分析.html           # 成绩趋势（如果有历史数据）

        Args:
            student_name: 学生姓名
            exam_name: 考试名称
            class_name: 班级名称
            scores: 成绩字典 {科目: 成绩}
            ai_feedback: AI评价文本
            output_dir: 输出目录

        Returns:
            str: 导出目录路径
        """
        if output_dir is None:
            output_dir = self.export_dir

        safe_name = self._safe_filename(student_name)
        safe_exam = self._safe_filename(exam_name)
        folder_name = f"{safe_name}_{safe_exam}"

        student_dir = os.path.join(output_dir, folder_name)
        os.makedirs(student_dir, exist_ok=True)

        self._export_student_html(student_name, exam_name, class_name, scores, student_dir)
        self._export_student_txt(student_name, exam_name, class_name, scores, student_dir)

        if ai_feedback:
            self._export_ai_feedback(student_name, ai_feedback, student_dir)

        return student_dir

    def _export_student_html(self, name: str, exam: str, class_name: str,
                              scores: Dict[str, float], output_dir: str):
        """导出学生HTML报告"""
        total = sum(scores.values()) if scores else 0
        avg = total / len(scores) if scores else 0

        rows_html = ""
        for subject, score in scores.items():
            icon = self._get_score_icon(score)
            rows_html += f"""            <tr>
                <td>{subject}</td>
                <td>{icon} {score:.0f}</td>
            </tr>
"""

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{name} - 成绩报告</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
        .container {{ max-width: 600px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
        h1 {{ color: #2c3e50; text-align: center; margin-bottom: 10px; }}
        .subtitle {{ text-align: center; color: #7f8c8d; margin-bottom: 30px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 15px; text-align: left; border-bottom: 1px solid #eee; }}
        th {{ background: #3498db; color: white; }}
        .total-row {{ font-weight: bold; background: #f8f9fa; }}
        .score-high {{ color: #27ae60; }}
        .score-low {{ color: #e74c3c; }}
        .footer {{ text-align: center; color: #95a5a6; margin-top: 30px; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📚 {name}</h1>
        <p class="subtitle">{exam} | {class_name}</p>

        <table>
            <thead>
                <tr>
                    <th>科目</th>
                    <th>成绩</th>
                </tr>
            </thead>
            <tbody>
{rows_html}            </tbody>
        </table>

        <table>
            <tr class="total-row">
                <td>📊 总分</td>
                <td>{total:.0f}分</td>
            </tr>
            <tr class="total-row">
                <td>📈 平均分</td>
                <td>{avg:.1f}分</td>
            </tr>
        </table>

        <div class="footer">
            <p>本报告由{config.APP_NAME}自动生成</p>
            <p>{datetime.now().strftime('%Y年%m月%d日 %H:%M')}</p>
        </div>
    </div>
</body>
</html>"""

        filepath = os.path.join(output_dir, "📄成绩单.html")
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)

    def _export_student_txt(self, name: str, exam: str, class_name: str,
                             scores: Dict[str, float], output_dir: str):
        """导出学生文本报告"""
        total = sum(scores.values()) if scores else 0
        avg = total / len(scores) if scores else 0

        content = f"""
{'='*40}
  📚 学生成绩报告
{'='*40}

姓名：{name}
考试：{exam}
班级：{class_name}

{'-'*40}
科目成绩
{'-'*40}
"""

        for subject, score in scores.items():
            icon = self._get_score_icon(score)
            content += f"{icon} {subject}：{score:.0f}分\n"

        content += f"""
{'-'*40}
统计信息
{'-'*40}
总分：{total:.0f}分
平均分：{avg:.1f}分

{'-'*40}

本报告由{config.APP_NAME}自动生成
生成时间：{datetime.now().strftime('%Y年%m月%d日 %H:%M')}
{'='*40}
"""

        filepath = os.path.join(output_dir, "📊成绩单.txt")
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

    def _export_ai_feedback(self, name: str, feedback: str, output_dir: str):
        """导出AI评价"""
        content = f"""【{name}】AI智能评价报告
{'='*40}

{feedback}

{'-'*40}
本评价由{config.APP_NAME} AI智能分析系统生成
仅供参考，不作为官方评价依据
"""

        filepath = os.path.join(output_dir, "🤖AI评价.txt")
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

    def _get_score_icon(self, score: float) -> str:
        """获取成绩图标"""
        if score >= 95:
            return "💯"
        elif score >= 90:
            return "🌟"
        elif score >= 85:
            return "👍"
        elif score >= 80:
            return "✓"
        elif score >= 75:
            return "○"
        elif score >= 70:
            return "△"
        elif score >= 60:
            return "▼"
        else:
            return "⚠️"

    def zip_export(self, source_dir: str, zip_filename: str = None,
                   password: str = None, is_developer: bool = False) -> str:
        """
        压缩导出为ZIP文件

        注意：密码功能需要 pyzipper 库支持，当前版本使用标准 zipfile 不支持密码加密。
        如需密码保护，请安装 pyzipper: pip install pyzipper

        Args:
            source_dir: 源目录
            zip_filename: ZIP文件名（可选）
            password: 密码（可选，当前未使用）
            is_developer: 是否为开发者

        Returns:
            str: ZIP文件路径
        """
        if zip_filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            folder_name = os.path.basename(source_dir)
            zip_filename = f"{folder_name}_{timestamp}.zip"

        zip_path = os.path.join(self.export_dir, zip_filename)

        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(source_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    arcname = os.path.relpath(file_path, source_dir)
                    zipf.write(file_path, arcname)

        return zip_path

    def export_to_json(self, data, filename: str = None) -> str:
        """导出为JSON格式"""
        if filename is None:
            filename = f"data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

        filepath = os.path.join(self.export_dir, filename)

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return filepath

    def export_to_csv(self, data: List[Dict], filename: str = None) -> str:
        """导出为CSV格式"""
        import csv

        if filename is None:
            filename = f"data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"

        filepath = os.path.join(self.export_dir, filename)

        if not data:
            return filepath

        fieldnames = list(data[0].keys())

        with open(filepath, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

        return filepath

    def create_backup(self, db_path: str, backup_dir: str = None) -> str:
        """创建数据库备份"""
        if backup_dir is None:
            backup_dir = os.path.join(self.export_dir, 'backups')

        os.makedirs(backup_dir, exist_ok=True)

        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_filename = f"liaoran_backup_{timestamp}.db"
        backup_path = os.path.join(backup_dir, backup_filename)

        shutil.copy2(db_path, backup_path)

        return backup_path

    def restore_backup(self, backup_path: str, db_path: str) -> bool:
        """从备份恢复数据库"""
        if not os.path.exists(backup_path):
            return False

        try:
            shutil.copy2(backup_path, db_path)
            return True
        except Exception:
            return False

    def get_export_history(self) -> List[Dict]:
        """获取导出历史"""
        exports = []

        for file in os.listdir(self.export_dir):
            file_path = os.path.join(self.export_dir, file)
            if os.path.isfile(file_path):
                exports.append({
                    'name': file,
                    'path': file_path,
                    'size': os.path.getsize(file_path),
                    'modified': datetime.fromtimestamp(
                        os.path.getmtime(file_path)
                    ).strftime('%Y-%m-%d %H:%M:%S')
                })

        return sorted(exports, key=lambda x: x['modified'], reverse=True)

    def _format_size(self, size: int) -> str:
        """格式化文件大小"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f'{size:.2f} {unit}'
            size /= 1024
        return f'{size:.2f} TB'
