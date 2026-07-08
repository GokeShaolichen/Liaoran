# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
数据导入模块 - 支持灵活格式的成绩导入
支持多种Excel格式，自动识别列结构
"""

import os
import re
import unicodedata
from datetime import datetime
from typing import Dict, List, Tuple

try:
    import pandas as pd
    import openpyxl
    HAS_EXCEL = True
except ImportError:
    HAS_EXCEL = False

import config
from data.database import DatabaseManager


class FlexibleImporter:
    """
    灵活数据导入器
    支持多种数据格式：

    1. 宽格式（每科目一列）：
       姓名, 语文, 数学, 英语
       张三, 85, 92, 88

    2. 长格式（每行一成绩）：
       姓名, 科目, 成绩
       张三, 语文, 85

    3. 成绩+名次格式：
       姓名, 语文, 语次, 数学, 数次, 英语, 英次
       张三, 85, 5, 92, 2, 88, 8

    4. 带名次格式：
       姓名, 语文, 数学, 名次
       张三, 85, 92, 1
    """

    def __init__(self):
        self.db = DatabaseManager()
        self.required_columns = ['name', 'score']
        self.optional_columns = ['student_id', 'subject', 'class', 'rank', 'total', 'exam']
        self.subject_keywords = ['语文', '数学', '英语', '物理', '化学', '生物',
                                '政治', '历史', '地理', '音乐', '美术', '体育',
                                '信息技术', '通用技术', '外语', '日语', '俄语']
        self.name_patterns = ['姓名', '名字', '学生', '学生姓名', 'name']
        self.score_patterns = ['成绩', '分数', '得分', 'score', '分']
        self.subject_patterns = ['科目', '学科', '课程', 'subject']
        self.class_patterns = ['班级', '班', 'class']
        self.id_patterns = ['学号', '编号', 'id', 'student_id', '号码']
        self.rank_patterns = ['次', '名次', '排名', 'rank']

    def import_from_excel(self, file_path: str, exam_id: int = None,
                         class_id: int = None, subject_id: int = None) -> Dict:
        """
        从Excel导入数据

        支持的格式见类文档

        Args:
            file_path: Excel文件路径
            exam_id: 考试ID（可选，自动从文件名识别）
            class_id: 班级ID（可选）
            subject_id: 科目ID（可选，用于长格式）

        Returns:
            dict: {'success': bool, 'count': int, 'errors': list, 'warnings': list}
        """
        if not HAS_EXCEL:
            return {'success': False, 'count': 0, 'errors': ['Excel库未安装']}

        if not os.path.exists(file_path):
            return {'success': False, 'count': 0, 'errors': ['文件不存在']}

        try:
            if file_path.endswith('.xlsx'):
                df = pd.read_excel(file_path, engine='openpyxl')
            else:
                df = pd.read_excel(file_path, engine='xlrd')

            df = df.fillna('')
            # 对字符串列进行全角字符规范化（处理中文引号、全角括号等）
            df = self._normalize_dataframe(df)

            format_type, column_mapping = self._detect_format(df)

            result = self._process_import(df, format_type, column_mapping,
                                        exam_id, class_id, subject_id)

            return result

        except Exception as e:
            return {'success': False, 'count': 0, 'errors': [str(e)]}

    def _detect_format(self, df: pd.DataFrame) -> Tuple[str, Dict]:
        """
        自动检测数据格式

        Returns:
            tuple: (format_type, column_mapping)
        """
        columns = [str(c).strip() for c in df.columns]

        column_mapping = {
            'name': None,
            'scores': {},
            'ranks': {},
            'subject': None,
            'class': None,
            'student_id': None,
            'rank': None,
            'total': None
        }

        # 第一步：识别姓名列
        for i, col in enumerate(columns):
            if self._matches_any(col, self.name_patterns):
                column_mapping['name'] = df.columns[i]
                break

        # 第二步：检测成绩+名次格式（科目名 + 科目+次）
        subjects_with_ranks = []
        subjects_without_ranks = []

        for i, col in enumerate(columns):
            col_stripped = col.strip()

            # 检查是否是科目名称（不带"次"）
            if col_stripped in self.subject_keywords:
                # 检查下一个列是否是对应的"XX次"列
                if i + 1 < len(columns):
                    next_col = columns[i + 1].strip()
                    # 检查是否是"语次"、"数次"等
                    if next_col.endswith('次') and len(next_col) == 2 and next_col[0] in col_stripped:
                        # 语文 -> 语次
                        subjects_with_ranks.append((col_stripped, df.columns[i], df.columns[i + 1]))
                        continue
                    else:
                        # 没有对应的"次"列，作为普通成绩列
                        if (col_stripped, df.columns[i]) not in subjects_without_ranks:
                            subjects_without_ranks.append((col_stripped, df.columns[i]))
                else:
                    subjects_without_ranks.append((col_stripped, df.columns[i]))

        # 如果识别到成绩+名次格式
        if subjects_with_ranks:
            column_mapping['scores'] = {s[0]: s[1] for s in subjects_with_ranks}
            column_mapping['ranks'] = {s[0]: s[2] for s in subjects_with_ranks}
            return 'score_with_rank', column_mapping

        # 第三步：其他格式检测
        for i, col in enumerate(columns):
            col_lower = col.lower()

            if column_mapping['name'] is not None and df.columns[i] == column_mapping['name']:
                continue

            if self._matches_any(col, self.subject_patterns):
                column_mapping['subject'] = df.columns[i]

            elif self._matches_any(col, self.class_patterns):
                column_mapping['class'] = df.columns[i]

            elif self._matches_any(col, self.id_patterns):
                column_mapping['student_id'] = df.columns[i]

            elif self._matches_any(col, self.score_patterns):
                column_mapping['scores'][col] = df.columns[i]

            elif self._is_subject_name(col, self.subject_keywords):
                if col not in column_mapping['scores']:
                    column_mapping['scores'][col] = df.columns[i]

        # 判断格式类型
        if column_mapping['subject'] and column_mapping['scores']:
            return 'long_format', column_mapping

        if len(column_mapping['scores']) >= 2:
            return 'wide_format', column_mapping

        if column_mapping['scores']:
            return 'single_subject', column_mapping

        return 'unknown', column_mapping

    def _matches_any(self, text: str, patterns: List[str]) -> bool:
        """检查文本是否匹配任一模式"""
        text_lower = text.lower()
        for pattern in patterns:
            if pattern.lower() in text_lower:
                return True
        return False

    def _is_subject_name(self, text: str, subjects: List[str]) -> bool:
        """检查是否为科目名称"""
        return text in subjects

    def _process_import(self, df: pd.DataFrame, format_type: str,
                      column_mapping: Dict, exam_id: int = None,
                      class_id: int = None, subject_id: int = None) -> Dict:
        """处理导入数据"""
        result = {
            'success': True,
            'count': 0,
            'errors': [],
            'warnings': []
        }

        if format_type == 'unknown':
            result['success'] = False
            result['errors'].append('无法识别数据格式，请检查列标题')
            return result

        try:
            if format_type == 'wide_format':
                success_count, warnings = self._import_wide_format(
                    df, column_mapping, exam_id, class_id)
                result['count'] = success_count
                result['warnings'].extend(warnings)

            elif format_type == 'score_with_rank':
                success_count, warnings = self._import_score_with_rank(
                    df, column_mapping, exam_id, class_id)
                result['count'] = success_count
                result['warnings'].extend(warnings)

            elif format_type == 'long_format':
                success_count, warnings = self._import_long_format(
                    df, column_mapping, exam_id, class_id)
                result['count'] = success_count
                result['warnings'].extend(warnings)

            elif format_type == 'single_subject':
                success_count, warnings = self._import_single_subject(
                    df, column_mapping, exam_id, class_id, subject_id)
                result['count'] = success_count
                result['warnings'].extend(warnings)

        except Exception as e:
            result['success'] = False
            result['errors'].append(str(e))

        return result

    def _import_score_with_rank(self, df: pd.DataFrame, column_mapping: Dict,
                               exam_id: int, class_id: int) -> Tuple[int, List[str]]:
        """
        导入成绩+名次格式

        格式：
        姓名, 班级, 语文, 语次, 数学, 数次, 英语, 英次
        张三, 1班, 85, 5, 92, 2, 88, 8
        """
        warnings = []
        count = 0
        duplicates_found = []

        name_col = column_mapping['name']
        scores = column_mapping['scores']
        ranks = column_mapping.get('ranks', {})
        class_col = column_mapping.get('class')

        if not name_col:
            warnings.append('未找到姓名列')
            return 0, warnings

        if not scores:
            warnings.append('未找到成绩列')
            return 0, warnings

        name_counts = {}

        # 获取或创建科目
        subject_ids = {}
        for subject_name in scores.keys():
            try:
                existing = None
                all_subjects = self.db.get_all_subjects()
                for s in all_subjects:
                    s_name = s[1] if isinstance(s, tuple) else s.get('name', '')
                    if s_name == subject_name:
                        existing = s
                        break
                if existing:
                    subject_id = existing[0] if isinstance(existing, tuple) else existing.get('id')
                else:
                    subject_id = self.db.add_subject(subject_name, 100)
                subject_ids[subject_name] = subject_id
            except Exception:
                subject_id = self.db.add_subject(subject_name, 100)
                subject_ids[subject_name] = subject_id

        # 导入每一行
        for idx, row in df.iterrows():
            name = str(row[name_col]).strip()
            if not name or name == 'nan':
                continue

            class_name = None
            if class_col:
                class_name = str(row[class_col]).strip() if row[class_col] else None

            class_name_for_student = class_name
            original_name = name
            name, is_duplicate = self._handle_duplicate_name(name, class_name_for_student, name_counts)
            if is_duplicate:
                duplicates_found.append(f'{original_name} (班级: {class_name or "未指定"})')

            resolved_class_id = class_id
            if class_name and class_name not in ['', 'nan', 'None']:
                resolved_class_id = self._get_or_create_class(class_name)

            student_id = self._get_or_create_student(name, resolved_class_id)

            for subject_name, score_col in scores.items():
                try:
                    score = float(row[score_col])
                except (ValueError, TypeError):
                    continue

                subject_id = subject_ids.get(subject_name)

                try:
                    score_id = self.db.add_score(student_id, exam_id, subject_id, score)
                    count += 1

                    if subject_name in ranks:
                        rank_col = ranks[subject_name]
                        try:
                            rank = int(row[rank_col])
                        except (ValueError, TypeError):
                            rank = None

                        if rank is not None and score_id:
                            try:
                                self.db.update_score(score_id, rank=rank)
                            except Exception:
                                pass

                except Exception:
                    pass

        if duplicates_found:
            unique_duplicates = list(set(duplicates_found))[:10]
            warnings.append(f'检测到重名学生已自动添加序号：{", ".join(unique_duplicates)}')

        return count, warnings

    def _import_wide_format(self, df: pd.DataFrame, column_mapping: Dict,
                           exam_id: int, class_id: int) -> Tuple[int, List[str]]:
        """导入宽格式数据（每科目一列）"""
        warnings = []
        count = 0
        duplicates_found = []

        name_col = column_mapping['name']
        class_col = column_mapping.get('class')

        if not name_col:
            warnings.append('未找到姓名列，数据可能导入不完整')
            return 0, warnings

        subjects_scores = column_mapping['scores']

        if not subjects_scores:
            warnings.append('未找到成绩列')
            return 0, warnings

        name_counts = {}

        # 获取或创建科目
        subject_ids = {}
        for subject_name in subjects_scores.keys():
            try:
                existing = None
                all_subjects = self.db.get_all_subjects()
                for s in all_subjects:
                    s_name = s[1] if isinstance(s, tuple) else s.get('name', '')
                    if s_name == subject_name:
                        existing = s
                        break
                if existing:
                    subject_id = existing[0] if isinstance(existing, tuple) else existing.get('id')
                else:
                    subject_id = self.db.add_subject(subject_name, 100)
                subject_ids[subject_name] = subject_id
            except Exception:
                subject_id = self.db.add_subject(subject_name, 100)
                subject_ids[subject_name] = subject_id

        for idx, row in df.iterrows():
            name = str(row[name_col]).strip()
            if not name or name == 'nan':
                continue

            class_name = None
            if class_col:
                class_name = str(row[class_col]).strip() if row[class_col] else None

            original_name = name
            name, is_duplicate = self._handle_duplicate_name(name, class_name, name_counts)
            if is_duplicate:
                duplicates_found.append(f'{original_name} (班级: {class_name or "未指定"})')

            resolved_class_id = class_id
            if class_name and class_name not in ['', 'nan', 'None']:
                resolved_class_id = self._get_or_create_class(class_name)

            student_id = self._get_or_create_student(name, resolved_class_id)

            for subject_name, score_col in subjects_scores.items():
                try:
                    score = float(row[score_col])
                except (ValueError, TypeError):
                    continue

                subject_id = subject_ids.get(subject_name)

                try:
                    self.db.add_score(student_id, exam_id, subject_id, score)
                    count += 1
                except Exception:
                    pass

        if duplicates_found:
            unique_duplicates = list(set(duplicates_found))[:10]
            warnings.append(f'检测到重名学生已自动添加序号：{", ".join(unique_duplicates)}')

        return count, warnings

    def _import_long_format(self, df: pd.DataFrame, column_mapping: Dict,
                           exam_id: int, class_id: int) -> Tuple[int, List[str]]:
        """导入长格式数据（每行一成绩）"""
        warnings = []
        count = 0
        duplicates_found = []

        name_col = column_mapping['name']
        subject_col = column_mapping['subject']
        class_col = column_mapping.get('class')
        score_col = list(column_mapping['scores'].values())[0] if column_mapping['scores'] else None

        if not all([name_col, subject_col, score_col]):
            warnings.append('缺少必要的列：姓名、科目、成绩')
            return 0, warnings

        name_counts = {}

        for idx, row in df.iterrows():
            name = str(row[name_col]).strip()
            subject_name = str(row[subject_col]).strip()
            if not name or name == 'nan' or not subject_name or subject_name == 'nan':
                continue

            class_name = None
            if class_col:
                class_name = str(row[class_col]).strip() if row[class_col] else None

            original_name = name
            name, is_duplicate = self._handle_duplicate_name(name, class_name, name_counts)
            if is_duplicate:
                duplicates_found.append(f'{original_name} (班级: {class_name or "未指定"})')

            resolved_class_id = class_id
            if class_name and class_name not in ['', 'nan', 'None']:
                resolved_class_id = self._get_or_create_class(class_name)

            try:
                score = float(row[score_col])
            except (ValueError, TypeError):
                continue

            try:
                existing = None
                all_subjects = self.db.get_all_subjects()
                for s in all_subjects:
                    s_name = s[1] if isinstance(s, tuple) else s.get('name', '')
                    if s_name == subject_name:
                        existing = s
                        break
                if existing:
                    subject_id = existing[0] if isinstance(existing, tuple) else existing.get('id')
                else:
                    subject_id = self.db.add_subject(subject_name, 100)
            except Exception:
                subject_id = self.db.add_subject(subject_name, 100)

            student_id = self._get_or_create_student(name, resolved_class_id)

            try:
                self.db.add_score(student_id, exam_id, subject_id, score)
                count += 1
            except Exception:
                pass

        if duplicates_found:
            unique_duplicates = list(set(duplicates_found))[:10]
            warnings.append(f'检测到重名学生已自动添加序号：{", ".join(unique_duplicates)}')

        return count, warnings

    def _import_single_subject(self, df: pd.DataFrame, column_mapping: Dict,
                             exam_id: int, class_id: int, subject_id: int) -> Tuple[int, List[str]]:
        """导入单科目数据"""
        warnings = []
        count = 0
        duplicates_found = []

        name_col = column_mapping['name']
        class_col = column_mapping.get('class')
        score_col = list(column_mapping['scores'].values())[0] if column_mapping['scores'] else None

        if not name_col or not score_col:
            warnings.append('缺少姓名或成绩列')
            return 0, warnings

        name_counts = {}

        for idx, row in df.iterrows():
            name = str(row[name_col]).strip()
            if not name or name == 'nan':
                continue

            class_name = None
            if class_col:
                class_name = str(row[class_col]).strip() if row[class_col] else None

            original_name = name
            name, is_duplicate = self._handle_duplicate_name(name, class_name, name_counts)
            if is_duplicate:
                duplicates_found.append(f'{original_name} (班级: {class_name or "未指定"})')

            resolved_class_id = class_id
            if class_name and class_name not in ['', 'nan', 'None']:
                resolved_class_id = self._get_or_create_class(class_name)

            try:
                score = float(row[score_col])
            except (ValueError, TypeError):
                continue

            student_id = self._get_or_create_student(name, resolved_class_id)

            try:
                self.db.add_score(student_id, exam_id, subject_id, score)
                count += 1
            except Exception:
                pass

        if duplicates_found:
            unique_duplicates = list(set(duplicates_found))[:10]
            warnings.append(f'检测到重名学生已自动添加序号：{", ".join(unique_duplicates)}')

        return count, warnings

    def _handle_duplicate_name(self, name: str, class_name: str, name_counts: dict) -> Tuple[str, bool]:
        """
        处理重名学生姓名，自动添加序号标识

        Args:
            name: 原始姓名
            class_name: 班级名称
            name_counts: 姓名计数器字典

        Returns:
            tuple: (处理后的姓名, 是否为重复姓名)
        """
        key = f'{name}|{class_name or "default"}'

        if key not in name_counts:
            name_counts[key] = 1
            return name, False
        else:
            name_counts[key] += 1
            new_name = f'{name}({name_counts[key]})'
            return new_name, True

    def _get_or_create_class(self, class_name: str) -> int:
        """获取或创建班级"""
        if not class_name or class_name in ['', 'nan', 'None']:
            return None

        classes = self.db.get_all_classes()
        for cls in classes:
            cls_data = dict(cls) if hasattr(cls, 'keys') else {'id': cls[0], 'name': cls[1]}
            if cls_data.get('name') == class_name:
                return cls_data.get('id')

        grade = self._extract_grade_from_class_name(class_name)
        return self.db.add_class(class_name, grade)

    def _extract_grade_from_class_name(self, class_name: str) -> str:
        """从班级名称中提取年级信息，支持多种中文格式"""
        import re
        # 汉字数字映射
        cn_num = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6,
                  '七': 7, '八': 8, '九': 9, '十': 10,
                  '1': 1, '2': 2, '3': 3, '4': 4, '5': 5, '6': 6,
                  '7': 7, '8': 8, '9': 9, '10': 10}
        
        s = class_name.strip()
        
        # "X年级Y班" 或 "X年级" (如 "三年级2班", "七年级", "高一3班")
        m = re.match(r'^(高三|高二|高一|初三|初二|初一|.*年级)', s)
        if m:
            grade_prefix = m.group(1)
            # 高一→高一, 初一→初一 等
            return grade_prefix
        
        # "X班" (如 "2班", "五班")
        m = re.match(r'^([一二三四五六七八九十\d]+)班', s)
        if m:
            num_str = m.group(1)
            if num_str in cn_num:
                return f'{cn_num[num_str]}年级'
            return f'{num_str}年级'
        
        # "第X班"
        m = re.match(r'^第([一二三四五六七八九十\d]+)班', s)
        if m:
            num_str = m.group(1)
            if num_str in cn_num:
                return f'{cn_num[num_str]}年级'
            return f'{num_str}年级'
        
        return '未知'

    def _get_or_create_student(self, name: str, class_id: int = None) -> int:
        """获取或创建学生（优先查找已存在的学生，避免重复创建）"""
        existing = self.db.find_student_by_name(name, class_id)
        if existing:
            return existing['id']

        return self.db.add_student(name, class_id)

    def _normalize_dataframe(self, df):
        """
        对 DataFrame 中的字符串列进行全角字符规范化
        处理中文引号、全角括号、全角空格等
        """
        for col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].apply(
                    lambda x: self._normalize_text(x) if pd.notna(x) and x != '' else x
                )
        # 同时规范化列名
        df.columns = [self._normalize_text(str(c)) for c in df.columns]
        return df

    @staticmethod
    def _normalize_text(text):
        """规范化单个文本"""
        if text is None:
            return ''
        text = str(text)
        # 使用 NFKC 规范化全角字符
        text = unicodedata.normalize('NFKC', text)
        # 处理中文引号
        text = text.replace('\u201c', '"').replace('\u201d', '"')
        text = text.replace('\u2018', "'").replace('\u2019', "'")
        # 处理全角括号
        text = text.replace('（', '(').replace('）', ')')
        # 处理全角空格
        text = text.replace('\u3000', ' ')
        return text.strip()

    def import_with_preview(self, file_path: str) -> Dict:
        """
        预览导入数据（不实际导入）

        Returns:
            dict: {'format': str, 'columns': list, 'row_count': int, 'preview': list, 'suggestions': list}
        """
        if not HAS_EXCEL:
            return {'error': 'Excel库未安装'}

        try:
            if file_path.endswith('.xlsx'):
                df = pd.read_excel(file_path, engine='openpyxl', nrows=5)
            else:
                df = pd.read_excel(file_path, engine='xlrd', nrows=5)

            df = df.fillna('')
            # 对字符串列进行全角字符规范化
            df = self._normalize_dataframe(df)

            format_type, column_mapping = self._detect_format(df)

            # 获取总行数
            if file_path.endswith('.xlsx'):
                total_df = pd.read_excel(file_path, engine='openpyxl')
            else:
                total_df = pd.read_excel(file_path, engine='xlrd')
            total_rows = len(total_df)

            preview = df.head(5).to_dict('records')

            suggestions = []
            if not column_mapping['name']:
                suggestions.append('建议添加"姓名"列')
            if not column_mapping['scores']:
                suggestions.append('未识别到成绩列，请检查列标题')

            format_descriptions = {
                'wide_format': '宽格式（每科目一列）',
                'score_with_rank': '成绩+名次格式',
                'long_format': '长格式（每行一成绩）',
                'single_subject': '单科目格式',
                'unknown': '无法识别'
            }

            return {
                'format': format_descriptions.get(format_type, format_type),
                'format_code': format_type,
                'columns': list(df.columns),
                'row_count': total_rows,
                'preview': preview,
                'suggestions': suggestions,
                'mapping': {k: v for k, v in column_mapping.items() if v}
            }

        except Exception as e:
            return {'error': str(e)}

    def export_template(self, template_type: str = 'wide') -> str:
        """
        导出导入模板

        Args:
            template_type: 'wide', 'score_with_rank', 或 'long'

        Returns:
            str: 模板文件路径
        """
        if template_type == 'wide':
            data = {
                '姓名': ['张三', '李四', '王五'],
                '语文': [85, 90, 78],
                '数学': [92, 88, 95],
                '英语': [88, 92, 85]
            }
        elif template_type == 'score_with_rank':
            data = {
                '姓名': ['张三', '李四', '王五'],
                '语文': [85, 90, 78],
                '语次': [5, 2, 8],
                '数学': [92, 88, 95],
                '数次': [2, 5, 1],
                '英语': [88, 92, 85],
                '英次': [6, 3, 4]
            }
        else:  # long
            data = {
                '姓名': ['张三', '张三', '张三', '李四', '李四', '李四'],
                '科目': ['语文', '数学', '英语', '语文', '数学', '英语'],
                '成绩': [85, 92, 88, 90, 88, 92]
            }

        df = pd.DataFrame(data)
        template_path = os.path.join(config.EXPORT_DIR, f'import_template_{template_type}.xlsx')
        os.makedirs(config.EXPORT_DIR, exist_ok=True)
        df.to_excel(template_path, index=False)

        return template_path


class RankCalculator:
    """名次计算器"""

    @staticmethod
    def calculate_ranks(scores: List[Dict], rank_key: str = 'score',
                       order: str = 'desc') -> List[Dict]:
        """
        计算排名

        Args:
            scores: 成绩列表 [{'name': '张三', 'score': 85}, ...]
            rank_key: 用于排名的键
            order: 'desc' 降序（高分在前）或 'asc' 升序（低分在前）

        Returns:
            list: 带排名的成绩列表
        """
        sorted_scores = sorted(scores, key=lambda x: x.get(rank_key, 0),
                              reverse=(order == 'desc'))

        result = []
        same_count = 0
        last_score = None

        for i, score in enumerate(sorted_scores):
            current_score = score.get(rank_key, 0)

            if last_score is not None and current_score == last_score:
                same_count += 1
            else:
                same_count = 0

            score['rank'] = i + 1
            score['rank_type'] = 'rank'

            if same_count > 0:
                score['rank'] = i + 1 - same_count

            result.append(score)
            last_score = current_score

        return result

    @staticmethod
    def calculate_percentile(scores: List[float]) -> List[float]:
        """计算百分位"""
        sorted_scores = sorted(scores)
        n = len(sorted_scores)

        percentiles = []
        for score in scores:
            rank = sorted_scores.index(score)
            percentile = (rank / (n - 1)) * 100 if n > 1 else 50
            percentiles.append(percentile)

        return percentiles

    @staticmethod
    def calculate_class_rank(scores: List[Dict], class_key: str = 'class_id',
                           score_key: str = 'score') -> List[Dict]:
        """计算班级排名"""
        from collections import defaultdict

        by_class = defaultdict(list)
        for score in scores:
            by_class[score.get(class_key)].append(score)

        result = []
        for class_id, class_scores in by_class.items():
            ranked = RankCalculator.calculate_ranks(class_scores, score_key)
            for score in ranked:
                score['class_rank'] = score.pop('rank')
            result.extend(ranked)

        return result
