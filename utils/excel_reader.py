# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
Excel读取模块 - 处理Excel文件读取和表格识别
"""

import os
import unicodedata
import pandas as pd

import config


def normalize_text(text):
    """
    规范化文本：处理全角字符、中文引号、全角括号等
    
    Args:
        text: 输入文本
        
    Returns:
        str: 规范化后的文本
    """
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


class ExcelReader:
    """
    Excel文件读取器
    支持xls和xlsx格式
    """
    
    def __init__(self):
        self.supported_formats = config.SUPPORTED_EXCEL_FORMATS
    
    def read_excel(self, file_path, sheet_name=None):
        """
        读取Excel文件
        
        Args:
            file_path: Excel文件路径
            sheet_name: 工作表名称（可选，默认读取第一个）
        
        Returns:
            tuple: (DataFrame, error_message)
        """
        if not os.path.exists(file_path):
            return None, '文件不存在'
        
        # 检查文件格式
        _, ext = os.path.splitext(file_path)
        if ext.lower() not in self.supported_formats:
            return None, f'不支持的文件格式：{ext}，仅支持 {", ".join(self.supported_formats)}'
        
        try:
            # 根据扩展名选择引擎：.xls 使用 xlrd，.xlsx/.xlsm 使用 openpyxl
            ext_lower = ext.lower()
            engine = 'xlrd' if ext_lower == '.xls' else 'openpyxl'
            if sheet_name:
                df = pd.read_excel(file_path, sheet_name=sheet_name, engine=engine)
            else:
                df = pd.read_excel(file_path, engine=engine)
            
            # 对字符串列进行全角字符规范化
            df = self._normalize_dataframe(df)
            
            return df, None
        except Exception as e:
            return None, f'读取文件失败：{str(e)}'
    
    def _normalize_dataframe(self, df):
        """
        对 DataFrame 中的字符串列进行全角字符规范化
        
        Args:
            df: pandas DataFrame
            
        Returns:
            DataFrame: 规范化后的数据
        """
        for col in df.columns:
            if df[col].dtype == object:
                df[col] = df[col].apply(lambda x: normalize_text(x) if pd.notna(x) else x)
        # 同时规范化列名
        df.columns = [normalize_text(str(c)) for c in df.columns]
        return df
    
    def get_sheet_names(self, file_path):
        """
        获取Excel文件中所有工作表名称
        
        Args:
            file_path: Excel文件路径
        
        Returns:
            tuple: (sheet_names, error_message)
        """
        try:
            with pd.ExcelFile(file_path) as xls:
                return xls.sheet_names, None
        except Exception as e:
            return None, f'获取工作表失败：{str(e)}'
    
    def auto_detect_table(self, df):
        """
        自动识别成绩表格结构
        
        Args:
            df: pandas DataFrame
        
        Returns:
            dict: 表格结构信息
        """
        columns = df.columns.tolist()
        
        result = {
            'name_column': None,
            'score_columns': [],
            'rank_columns': [],
            'class_column': None,
            'grade_column': None,
            'all_columns': columns,
            'detected_subjects': [],
            'has_total': False,
            'confidence': 0.0
        }
        
        # 识别姓名列
        name_keywords = ['姓名', '学生姓名', '名字', 'name', '学生']
        for col in columns:
            col_str = str(col).lower().strip()
            if any(keyword in col_str for keyword in name_keywords):
                result['name_column'] = col
                break

        # 识别班级列
        class_keywords = ['班级', '班', 'class']
        for col in columns:
            col_str = str(col).lower().strip()
            if any(keyword in col_str for keyword in class_keywords):
                result['class_column'] = col
                break

        # 识别年级列
        grade_keywords = ['年级', 'grade']
        for col in columns:
            col_str = str(col).lower().strip()
            if any(keyword in col_str for keyword in grade_keywords):
                result['grade_column'] = col
                break

        # 识别成绩列和科目
        for col in columns:
            col_str = str(col).strip()

            # 检查是否是名次列
            if '名次' in col_str or '排名' in col_str or 'rank' in col_str.lower():
                result['rank_columns'].append(col)
                continue

            # 检查是否是常见科目（精确匹配，避免误匹配）
            for subject in config.COMMON_SUBJECTS:
                if subject == col_str:
                    result['score_columns'].append(col)
                    if subject != '总分':
                        result['detected_subjects'].append(subject)
                    else:
                        result['has_total'] = True
                    break
            else:
                # 检查是否包含"分"、"成绩"、"分数"等关键词（更精确的匹配）
                score_keywords = ['成绩', '分数', 'score', 'mark']
                # 避免将"班级"、"年级"等误匹配为成绩列
                exclude_keywords = ['班级', '年级', '姓名', '学号', '性别', '备注']
                col_lower = col_str.lower()
                has_score_keyword = any(keyword in col_lower for keyword in score_keywords)
                has_exclude = any(keyword in col_str for keyword in exclude_keywords)
                if has_score_keyword and not has_exclude:
                    result['score_columns'].append(col)
        
        # 计算置信度
        confidence = 0.0
        if result['name_column']:
            confidence += 0.3
        if result['score_columns']:
            confidence += 0.4
        if result['detected_subjects']:
            confidence += 0.2
        if result['has_total']:
            confidence += 0.1
        
        result['confidence'] = min(confidence, 1.0)
        
        return result
    
    def validate_table_structure(self, df, structure):
        """
        验证表格结构
        
        Args:
            df: pandas DataFrame
            structure: 表格结构信息
        
        Returns:
            list: 问题列表
        """
        issues = []
        
        if not structure['name_column']:
            issues.append('未找到姓名列，请确保表格包含"姓名"列')
        
        if not structure['score_columns']:
            issues.append('未找到成绩列，请确保表格包含科目成绩列')
        
        # 检查数据完整性
        if structure['name_column']:
            missing_names = df[structure['name_column']].isna().sum()
            if missing_names > 0:
                issues.append(f'有 {missing_names} 条数据缺少姓名')
            
            # 检查是否有重复姓名
            duplicates = df[structure['name_column']].duplicated().sum()
            if duplicates > 0:
                issues.append(f'有 {duplicates} 个重复的姓名')
        
        # 检查成绩列的数据类型
        for col in structure['score_columns']:
            if col in df.columns:
                non_numeric = df[col].apply(lambda x: not isinstance(x, (int, float)) and not pd.isna(x)).sum()
                if non_numeric > 0:
                    issues.append(f'列 "{col}" 有 {non_numeric} 个非数值数据')
        
        return issues
    
    def clean_data(self, df, structure):
        """
        清理数据
        
        Args:
            df: pandas DataFrame
            structure: 表格结构信息
        
        Returns:
            DataFrame: 清理后的数据
        """
        df_clean = df.copy()
        
        # 删除姓名为空的行
        if structure['name_column']:
            df_clean = df_clean.dropna(subset=[structure['name_column']])
        
        # 清理成绩数据
        for col in structure['score_columns']:
            if col in df_clean.columns:
                # 将非数值转换为NaN，但保留"缺考"等特殊字符串
                def preserve_absence(val):
                    if pd.isna(val):
                        return val
                    val_str = str(val).strip()
                    if val_str in ('缺考', '缺', '免考', '缓考', '作弊', '取消'):
                        return val_str
                    try:
                        return float(val_str)
                    except ValueError:
                        return pd.NA

                df_clean[col] = df_clean[col].apply(preserve_absence)
        
        # 重置索引
        df_clean = df_clean.reset_index(drop=True)
        
        return df_clean
    
    def calculate_statistics(self, df, score_columns):
        """
        计算统计数据
        
        Args:
            df: pandas DataFrame
            score_columns: 成绩列列表
        
        Returns:
            dict: 统计数据
        """
        stats = {}
        
        for col in score_columns:
            if col in df.columns:
                scores = df[col].dropna()
                
                stats[col] = {
                    'count': len(scores),
                    'mean': scores.mean(),
                    'median': scores.median(),
                    'std': scores.std(),
                    'min': scores.min(),
                    'max': scores.max(),
                    'sum': scores.sum()
                }
        
        return stats
    
    def calculate_ranks(self, df, score_columns, group_column=None):
        """
        计算排名
        
        Args:
            df: pandas DataFrame
            score_columns: 成绩列列表
            group_column: 分组列（如班级）
        
        Returns:
            DataFrame: 添加了排名列的数据
        """
        df_ranked = df.copy()
        
        for col in score_columns:
            if col in df_ranked.columns:
                rank_col = f'{col}_排名'
                
                if group_column and group_column in df_ranked.columns:
                    # 按组计算排名
                    df_ranked[rank_col] = df_ranked.groupby(group_column)[col].rank(
                        method='min', ascending=False
                    )
                else:
                    # 全局排名
                    df_ranked[rank_col] = df_ranked[col].rank(
                        method='min', ascending=False
                    )
        
        return df_ranked
    
    def detect_abc_lines(self, df, score_columns, standards=None):
        """
        检测ABC线
        
        Args:
            df: pandas DataFrame
            score_columns: 成绩列列表
            standards: ABC线标准（可选）
        
        Returns:
            dict: ABC线统计
        """
        if standards is None:
            standards = config.ABC_LINE_STANDARDS
        
        abc_stats = {}
        
        for col in score_columns:
            if col in df.columns:
                scores = df[col].dropna()
                
                a_count = (scores >= standards.get('A', 0)).sum()
                b_count = ((scores >= standards.get('B', 0)) & (scores < standards.get('A', 0))).sum()
                c_count = ((scores >= standards.get('C', 0)) & (scores < standards.get('B', 0))).sum()
                below_c_count = (scores < standards.get('C', 0)).sum()
                
                total = len(scores)
                
                abc_stats[col] = {
                    'A': {'count': a_count, 'ratio': a_count / total if total > 0 else 0},
                    'B': {'count': b_count, 'ratio': b_count / total if total > 0 else 0},
                    'C': {'count': c_count, 'ratio': c_count / total if total > 0 else 0},
                    'below_C': {'count': below_c_count, 'ratio': below_c_count / total if total > 0 else 0}
                }
        
        return abc_stats
    
    def export_to_dict(self, df, structure):
        """
        将DataFrame转换为字典列表
        
        Args:
            df: pandas DataFrame
            structure: 表格结构信息
        
        Returns:
            list: 字典列表
        """
        records = []
        
        for _, row in df.iterrows():
            record = {}
            
            if structure['name_column']:
                record['name'] = row[structure['name_column']]
            
            if structure['class_column']:
                record['class'] = row[structure['class_column']]
            
            if structure['grade_column']:
                record['grade'] = row[structure['grade_column']]
            
            record['scores'] = {}
            for col in structure['score_columns']:
                if col in row:
                    record['scores'][col] = row[col]
            
            records.append(record)
        
        return records
    
    def preview_data(self, df, rows=5):
        """
        预览数据
        
        Args:
            df: pandas DataFrame
            rows: 预览行数
        
        Returns:
            str: 预览文本
        """
        preview = f"数据预览（前{rows}行）：\n\n"
        preview += df.head(rows).to_string()
        preview += f"\n\n总计 {len(df)} 行，{len(df.columns)} 列"
        
        return preview
