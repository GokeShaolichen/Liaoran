# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
数据库管理模块 - SQLite数据库操作
支持考试基本参数（包括ABC线）的管理
容错增强
"""

import sqlite3
import os
import logging
from datetime import datetime, timedelta

try:
    import config
except ImportError:
    class _DummyConfig:
        DATABASE_PATH = './liaoran.db'
        RECYCLE_BIN_RETENTION_DAYS = 30
    config = _DummyConfig()

logger = logging.getLogger(__name__)

# SQL注入防护白名单
VALID_TABLES = {'scores', 'students', 'classes', 'exams', 'subjects', 'chart_configs'}
VALID_COLUMNS = {
    'exams': {'name', 'date', 'grade', 'deleted_at'},
    'students': {'name', 'class_id', 'student_id', 'deleted_at'},
    'classes': {'name', 'grade', 'deleted_at'},
    'subjects': {'name', 'full_score', 'deleted_at'},
    'scores': {'student_id', 'exam_id', 'subject_id', 'score', 'rank', 'class_rank', 'grade_rank', 'deleted_at'},
    'chart_configs': {'chart_type', 'title_template', 'x_axis_template', 'y_axis_template', 'color_scheme', 'deleted_at'},
    'exam_params': {'a_line', 'b_line', 'c_line', 'full_score', 'ranking_method', 'score_precision', 'description', 'updated_at'},
}


def _validate_table(table_name):
    """验证表名合法性"""
    if table_name not in VALID_TABLES:
        raise ValueError(f"Invalid table name: {table_name}")
    return table_name


def _validate_columns(table_name, columns):
    """验证列名合法性"""
    valid = VALID_COLUMNS.get(table_name, set())
    invalid = set(columns) - valid
    if invalid:
        raise ValueError(f"Invalid columns for {table_name}: {invalid}")
    return columns


class DatabaseManager:
    """数据库管理器"""

    def __init__(self, db_path=None):
        if db_path is None:
            db_path = config.DATABASE_PATH
        self.db_path = self._ensure_db_path(db_path)
        self.init_database()

    def _ensure_db_path(self, db_path):
        """确保数据库路径有效（容错）"""
        try:
            db_dir = os.path.dirname(db_path)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)
            return db_path
        except Exception:
            fallback = os.path.join(os.getcwd(), 'liaoran.db')
            try:
                os.makedirs(os.path.dirname(fallback) or '.', exist_ok=True)
            except Exception:
                pass
            return fallback

    def get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path, timeout=30, isolation_level='DEFERRED')
        conn.row_factory = sqlite3.Row
        return conn

    def init_database(self):
        """初始化数据库（容错增强）"""
        conn = None
        try:
            conn = self.get_connection()
            try:
                cursor = conn.cursor()

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS exams (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        date TEXT NOT NULL,
                        grade TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        deleted_at TEXT
                    )
                ''')
                # 迁移：为旧表添加 deleted_at 列
                try:
                    cursor.execute('ALTER TABLE exams ADD COLUMN deleted_at TEXT')
                except Exception:
                    pass  # 列已存在则忽略

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS exam_params (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        exam_id INTEGER NOT NULL UNIQUE,
                        a_line REAL DEFAULT 90,
                        b_line REAL DEFAULT 75,
                        c_line REAL DEFAULT 60,
                        full_score REAL DEFAULT 100,
                        ranking_method TEXT DEFAULT 'standard',
                        score_precision INTEGER DEFAULT 0,
                        description TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS classes (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        grade TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        deleted_at TEXT
                    )
                ''')
                try:
                    cursor.execute('ALTER TABLE classes ADD COLUMN deleted_at TEXT')
                except Exception:
                    pass

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS students (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        class_id INTEGER,
                        student_id TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        deleted_at TEXT,
                        FOREIGN KEY (class_id) REFERENCES classes(id)
                    )
                ''')
                try:
                    cursor.execute('ALTER TABLE students ADD COLUMN deleted_at TEXT')
                except Exception:
                    pass

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS subjects (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name TEXT NOT NULL,
                        full_score REAL DEFAULT 100,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        deleted_at TEXT
                    )
                ''')
                try:
                    cursor.execute('ALTER TABLE subjects ADD COLUMN deleted_at TEXT')
                except Exception:
                    pass

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS scores (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        student_id INTEGER NOT NULL,
                        exam_id INTEGER NOT NULL,
                        subject_id INTEGER NOT NULL,
                        score REAL NOT NULL,
                        rank INTEGER,
                        class_rank INTEGER,
                        grade_rank INTEGER,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        deleted_at TEXT,
                        FOREIGN KEY (student_id) REFERENCES students(id),
                        FOREIGN KEY (exam_id) REFERENCES exams(id),
                        FOREIGN KEY (subject_id) REFERENCES subjects(id)
                    )
                ''')
                try:
                    cursor.execute('ALTER TABLE scores ADD COLUMN deleted_at TEXT')
                except Exception:
                    pass

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS chart_configs (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        chart_type TEXT NOT NULL,
                        title_template TEXT,
                        x_axis_template TEXT,
                        y_axis_template TEXT,
                        color_scheme TEXT,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        deleted_at TEXT
                    )
                ''')
                try:
                    cursor.execute('ALTER TABLE chart_configs ADD COLUMN deleted_at TEXT')
                except Exception:
                    pass

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS users (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT NOT NULL UNIQUE,
                        password_hash TEXT,
                        role TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        last_login TEXT
                    )
                ''')

                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS system_config (
                        key TEXT PRIMARY KEY,
                        value TEXT,
                        updated_at TEXT DEFAULT CURRENT_TIMESTAMP
                    )
                ''')

                conn.commit()
            finally:
                conn.close()

            self.cleanup_expired_data()
        except Exception as e:
            logger.error(f"初始化数据库失败: {type(e).__name__}")
            if conn:
                conn.close()

    def cleanup_expired_data(self):
        """清理30天前已删除的数据"""
        retention_days = config.RECYCLE_BIN_RETENTION_DAYS
        cutoff_date = (datetime.now() - timedelta(days=retention_days)).strftime('%Y-%m-%d %H:%M:%S')

        conn = self.get_connection()
        try:
            cursor = conn.cursor()

            tables = ['scores', 'students', 'classes', 'exams', 'subjects', 'chart_configs']
            for table in tables:
                _validate_table(table)
                cursor.execute(f'DELETE FROM {table} WHERE deleted_at IS NOT NULL AND deleted_at < ?', (cutoff_date,))

            cursor.execute('DELETE FROM exam_params WHERE exam_id NOT IN (SELECT id FROM exams)')

            conn.commit()
        finally:
            conn.close()

    # ==================== 考试管理 ====================

    def add_exam(self, name, date, grade=None, params=None):
        """添加考试（含参数）"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()

            cursor.execute('INSERT INTO exams (name, date, grade) VALUES (?, ?, ?)', (name, date, grade))
            exam_id = cursor.lastrowid

            if params:
                cursor.execute('''
                    INSERT OR REPLACE INTO exam_params
                    (exam_id, a_line, b_line, c_line, full_score, ranking_method, score_precision, description, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (exam_id, params.get('a_line', 90), params.get('b_line', 75),
                      params.get('c_line', 60), params.get('full_score', 100),
                      params.get('ranking_method', 'standard'), params.get('score_precision', 0),
                      params.get('description', ''), datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

            conn.commit()
            return exam_id
        finally:
            conn.close()

    def get_exam(self, exam_id, include_params=False):
        """获取考试信息"""
        conn = None
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM exams WHERE id = ? AND deleted_at IS NULL', (exam_id,))
            exam = cursor.fetchone()

            if exam and include_params:
                params = self.get_exam_params(exam_id)
                result = {
                    'id': exam['id'],
                    'name': exam['name'],
                    'date': exam['date'],
                    'grade': exam['grade'],
                    'created_at': exam['created_at'],
                    'params': params
                }
            else:
                result = dict(exam) if exam else None

            return result
        except Exception as e:
            logger.error(f"获取考试信息失败 (exam_id={exam_id}): {type(e).__name__}")
            return None
        finally:
            if conn:
                conn.close()

    def get_all_exams(self, include_deleted=False, is_developer=None):
        """获取所有考试"""
        if is_developer is not None:
            include_deleted = is_developer
        conn = self.get_connection()
        cursor = conn.cursor()
        if include_deleted:
            cursor.execute('SELECT id, name, date, grade FROM exams')
        else:
            cursor.execute('SELECT id, name, date, grade FROM exams WHERE deleted_at IS NULL')
        exams = cursor.fetchall()
        conn.close()
        return [dict(row) for row in exams]

    def update_exam(self, exam_id, name=None, date=None, grade=None):
        """更新考试信息"""
        if not exam_id:
            raise ValueError("考试ID不能为空")
        conn = self.get_connection()
        try:
            cursor = conn.cursor()

            updates = []
            params_list = []
            used_columns = []

            if name is not None:
                updates.append('name = ?')
                params_list.append(name)
                used_columns.append('name')
            if date is not None:
                updates.append('date = ?')
                params_list.append(date)
                used_columns.append('date')
            if grade is not None:
                updates.append('grade = ?')
                params_list.append(grade)
                used_columns.append('grade')

            if updates:
                _validate_columns('exams', used_columns)
                params_list.append(exam_id)
                cursor.execute(f'UPDATE exams SET {", ".join(updates)} WHERE id = ?', params_list)

            conn.commit()
        except sqlite3.Error as e:
            logger.error(f"更新考试失败: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_exam(self, exam_id, is_developer=False):
        """删除考试（软删除）"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if is_developer:
            cursor.execute('DELETE FROM exams WHERE id = ?', (exam_id,))
        else:
            cursor.execute('UPDATE exams SET deleted_at = ? WHERE id = ?',
                         (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), exam_id))

        conn.commit()
        conn.close()

    def restore_exam(self, exam_id):
        """恢复考试"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE exams SET deleted_at = NULL WHERE id = ?', (exam_id,))
        conn.commit()
        conn.close()

    # ==================== 考试参数管理 ====================

    def add_exam_params(self, exam_id, a_line=90, b_line=75, c_line=60, full_score=100,
                        ranking_method='standard', score_precision=0, description=''):
        """添加考试参数（ABC线等）"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('''
            INSERT OR REPLACE INTO exam_params
            (exam_id, a_line, b_line, c_line, full_score, ranking_method, score_precision, description, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (exam_id, a_line, b_line, c_line, full_score, ranking_method,
              score_precision, description, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

        conn.commit()
        conn.close()

    def get_exam_params(self, exam_id):
        """获取考试参数"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT a_line, b_line, c_line, full_score, ranking_method, score_precision, description
            FROM exam_params WHERE exam_id = ?
        ''', (exam_id,))
        result = cursor.fetchone()
        conn.close()

        if result:
            return {
                'a_line': result[0],
                'b_line': result[1],
                'c_line': result[2],
                'full_score': result[3],
                'ranking_method': result[4],
                'score_precision': result[5],
                'description': result[6]
            }
        return {
            'a_line': 90,
            'b_line': 75,
            'c_line': 60,
            'full_score': 100,
            'ranking_method': 'standard',
            'score_precision': 0,
            'description': ''
        }

    def update_exam_params(self, exam_id, **kwargs):
        """更新考试参数"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()

            updates = []
            params_list = []
            used_columns = []

            for key in ['a_line', 'b_line', 'c_line', 'full_score', 'ranking_method', 'score_precision', 'description']:
                if key in kwargs:
                    updates.append(f'{key} = ?')
                    params_list.append(kwargs[key])
                    used_columns.append(key)

            if updates:
                used_columns.append('updated_at')
                updates.append('updated_at = ?')
                params_list.append(datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                params_list.append(exam_id)
                _validate_columns('exam_params', used_columns)
                cursor.execute(f'UPDATE exam_params SET {", ".join(updates)} WHERE exam_id = ?', params_list)

            conn.commit()
        except sqlite3.Error as e:
            logger.error(f"更新考试参数失败: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_exam_params(self, exam_id):
        """删除考试参数"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM exam_params WHERE exam_id = ?', (exam_id,))
        conn.commit()
        conn.close()

    def get_exam_with_params(self, exam_id):
        """获取考试及参数"""
        exam = self.get_exam(exam_id)
        if exam:
            params = self.get_exam_params(exam_id)
            exam['params'] = params
        return exam

    # ==================== 班级管理 ====================

    def add_class(self, name, grade):
        """添加班级"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO classes (name, grade) VALUES (?, ?)', (name, grade))
        class_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return class_id

    def get_class(self, class_id):
        """获取班级信息"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM classes WHERE id = ? AND deleted_at IS NULL', (class_id,))
        class_info = cursor.fetchone()
        conn.close()
        return dict(class_info) if class_info else None

    def get_all_classes(self, include_deleted=False, is_developer=None):
        """获取所有班级"""
        if is_developer is not None:
            include_deleted = is_developer
        conn = self.get_connection()
        cursor = conn.cursor()
        if include_deleted:
            cursor.execute('SELECT id, name, grade FROM classes')
        else:
            cursor.execute('SELECT id, name, grade FROM classes WHERE deleted_at IS NULL')
        classes = cursor.fetchall()
        conn.close()
        return [dict(row) for row in classes]

    def update_class(self, class_id, name=None, grade=None):
        """更新班级"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()

            updates = []
            params_list = []
            used_columns = []

            if name is not None:
                updates.append('name = ?')
                params_list.append(name)
                used_columns.append('name')
            if grade is not None:
                updates.append('grade = ?')
                params_list.append(grade)
                used_columns.append('grade')

            if updates:
                _validate_columns('classes', used_columns)
                params_list.append(class_id)
                cursor.execute(f'UPDATE classes SET {", ".join(updates)} WHERE id = ?', params_list)

            conn.commit()
        except sqlite3.Error as e:
            logger.error(f"更新班级失败: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_class(self, class_id, is_developer=False):
        """删除班级（软删除）"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if is_developer:
            cursor.execute('DELETE FROM classes WHERE id = ?', (class_id,))
        else:
            cursor.execute('UPDATE classes SET deleted_at = ? WHERE id = ?',
                         (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), class_id))

        conn.commit()
        conn.close()

    def restore_class(self, class_id):
        """恢复班级"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE classes SET deleted_at = NULL WHERE id = ?', (class_id,))
        conn.commit()
        conn.close()

    # ==================== 学生管理 ====================

    def find_student_by_name(self, name, class_id=None):
        """按姓名查找学生（用于导入时避免重复创建）"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if class_id:
            cursor.execute('''
                SELECT id, name, class_id, student_id FROM students
                WHERE name = ? AND class_id = ? AND deleted_at IS NULL
            ''', (name, class_id))
        else:
            cursor.execute('''
                SELECT id, name, class_id, student_id FROM students
                WHERE name = ? AND deleted_at IS NULL
            ''', (name,))

        student = cursor.fetchone()
        conn.close()
        return dict(student) if student else None

    def add_student(self, name, class_id, student_id=None):
        """添加学生"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO students (name, class_id, student_id) VALUES (?, ?, ?)',
                     (name, class_id, student_id))
        new_student_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return new_student_id

    def get_student(self, student_id):
        """获取学生信息"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM students WHERE id = ? AND deleted_at IS NULL', (student_id,))
        student = cursor.fetchone()
        conn.close()
        return dict(student) if student else None

    def get_all_students(self, include_deleted=False, is_developer=None):
        """获取所有学生"""
        if is_developer is not None:
            include_deleted = is_developer
        conn = self.get_connection()
        cursor = conn.cursor()
        if include_deleted:
            cursor.execute('SELECT id, name, class_id, student_id FROM students')
        else:
            cursor.execute('SELECT id, name, class_id, student_id FROM students WHERE deleted_at IS NULL')
        students = cursor.fetchall()
        conn.close()
        return [dict(row) for row in students]

    def get_students_by_class(self, class_id, exam_id=None):
        """获取班级学生"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if exam_id:
            cursor.execute('''
                SELECT s.id, s.name, c.name as class_name, MAX(e.name) as exam_name
                FROM students s
                LEFT JOIN classes c ON s.class_id = c.id
                LEFT JOIN scores sc ON s.id = sc.student_id AND sc.exam_id = ?
                LEFT JOIN exams e ON sc.exam_id = e.id
                WHERE s.class_id = ? AND s.deleted_at IS NULL
                GROUP BY s.id
            ''', (exam_id, class_id))
        else:
            cursor.execute('''
                SELECT s.id, s.name, c.name as class_name
                FROM students s
                LEFT JOIN classes c ON s.class_id = c.id
                WHERE s.class_id = ? AND s.deleted_at IS NULL
            ''', (class_id,))

        students = cursor.fetchall()
        conn.close()
        return [dict(row) for row in students]

    def update_student(self, student_id, name=None, class_id=None, student_id_text=None):
        """更新学生"""
        if not student_id:
            raise ValueError("学生ID不能为空")
        conn = self.get_connection()
        try:
            cursor = conn.cursor()

            updates = []
            params_list = []
            used_columns = []

            if name is not None:
                updates.append('name = ?')
                params_list.append(name)
                used_columns.append('name')
            if class_id is not None:
                updates.append('class_id = ?')
                params_list.append(class_id)
                used_columns.append('class_id')
            if student_id_text is not None:
                updates.append('student_id = ?')
                params_list.append(student_id_text)
                used_columns.append('student_id')

            if updates:
                _validate_columns('students', used_columns)
                params_list.append(student_id)
                cursor.execute(f'UPDATE students SET {", ".join(updates)} WHERE id = ?', params_list)

            conn.commit()
        except sqlite3.Error as e:
            logger.error(f"更新学生失败: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_student(self, student_id, is_developer=False):
        """删除学生（软删除）"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if is_developer:
            cursor.execute('DELETE FROM students WHERE id = ?', (student_id,))
        else:
            cursor.execute('UPDATE students SET deleted_at = ? WHERE id = ?',
                         (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), student_id))

        conn.commit()
        conn.close()

    def restore_student(self, student_id):
        """恢复学生"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE students SET deleted_at = NULL WHERE id = ?', (student_id,))
        conn.commit()
        conn.close()

    # ==================== 科目管理 ====================

    def add_subject(self, name, full_score=100):
        """添加科目"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO subjects (name, full_score) VALUES (?, ?)', (name, full_score))
        subject_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return subject_id

    def get_subject(self, subject_id):
        """获取科目信息"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM subjects WHERE id = ? AND deleted_at IS NULL', (subject_id,))
        subject = cursor.fetchone()
        conn.close()
        return dict(subject) if subject else None

    def get_all_subjects(self, include_deleted=False, is_developer=None):
        """获取所有科目"""
        if is_developer is not None:
            include_deleted = is_developer
        conn = self.get_connection()
        cursor = conn.cursor()
        if include_deleted:
            cursor.execute('SELECT id, name, full_score FROM subjects')
        else:
            cursor.execute('SELECT id, name, full_score FROM subjects WHERE deleted_at IS NULL')
        subjects = cursor.fetchall()
        conn.close()
        return [dict(row) for row in subjects]

    def update_subject(self, subject_id, name=None, full_score=None):
        """更新科目"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()

            updates = []
            params_list = []
            used_columns = []

            if name is not None:
                updates.append('name = ?')
                params_list.append(name)
                used_columns.append('name')
            if full_score is not None:
                updates.append('full_score = ?')
                params_list.append(full_score)
                used_columns.append('full_score')

            if updates:
                _validate_columns('subjects', used_columns)
                params_list.append(subject_id)
                cursor.execute(f'UPDATE subjects SET {", ".join(updates)} WHERE id = ?', params_list)

            conn.commit()
        except sqlite3.Error as e:
            logger.error(f"更新科目失败: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_subject(self, subject_id, is_developer=False):
        """删除科目（软删除）"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if is_developer:
            cursor.execute('DELETE FROM subjects WHERE id = ?', (subject_id,))
        else:
            cursor.execute('UPDATE subjects SET deleted_at = ? WHERE id = ?',
                         (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), subject_id))

        conn.commit()
        conn.close()

    def restore_subject(self, subject_id):
        """恢复科目"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE subjects SET deleted_at = NULL WHERE id = ?', (subject_id,))
        conn.commit()
        conn.close()

    # ==================== 成绩管理 ====================

    def add_score(self, student_id, exam_id, subject_id, score):
        """添加成绩"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO scores (student_id, exam_id, subject_id, score) VALUES (?, ?, ?, ?)',
                     (student_id, exam_id, subject_id, score))
        score_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return score_id

    def add_scores_batch(self, scores_data):
        """批量添加成绩"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.executemany(
            'INSERT INTO scores (student_id, exam_id, subject_id, score) VALUES (?, ?, ?, ?)',
            scores_data
        )

        conn.commit()
        conn.close()

    def get_score(self, score_id):
        """获取成绩信息"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM scores WHERE id = ? AND deleted_at IS NULL', (score_id,))
        score = cursor.fetchone()
        conn.close()
        return dict(score) if score else None

    def get_scores_by_class(self, class_id, exam_id, subject_id=None, include_deleted=False):
        """获取班级成绩"""
        conn = self.get_connection()
        cursor = conn.cursor()

        query = '''
            SELECT s.id, s.name, sc.score, sub.name as subject_name, c.name as class_name
            FROM scores sc
            JOIN students s ON sc.student_id = s.id
            JOIN subjects sub ON sc.subject_id = sub.id
            JOIN classes c ON s.class_id = c.id
            WHERE s.class_id = ? AND sc.exam_id = ?
        '''

        params_list = [class_id, exam_id]

        if not include_deleted:
            query += ' AND sc.deleted_at IS NULL'

        if subject_id:
            query += ' AND sc.subject_id = ?'
            params_list.append(subject_id)

        cursor.execute(query, params_list)
        scores = cursor.fetchall()
        conn.close()
        return [dict(row) for row in scores]

    def get_scores_by_exam(self, exam_id, subject_id=None, include_deleted=False):
        """获取考试成绩"""
        conn = self.get_connection()
        cursor = conn.cursor()

        query = '''
            SELECT s.id, s.name, sc.score, sub.name as subject_name, c.name as class_name
            FROM scores sc
            JOIN students s ON sc.student_id = s.id
            JOIN subjects sub ON sc.subject_id = sub.id
            JOIN classes c ON s.class_id = c.id
            WHERE sc.exam_id = ?
        '''

        params_list = [exam_id]

        if not include_deleted:
            query += ' AND sc.deleted_at IS NULL'

        if subject_id:
            query += ' AND sc.subject_id = ?'
            params_list.append(subject_id)

        cursor.execute(query, params_list)
        scores = cursor.fetchall()
        conn.close()
        return [dict(row) for row in scores]

    def get_scores_by_student(self, student_id, exam_id=None, include_deleted=False):
        """获取学生成绩"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if exam_id:
            query = '''
                SELECT sc.*, sub.name as subject_name, e.name as exam_name
                FROM scores sc
                JOIN subjects sub ON sc.subject_id = sub.id
                JOIN exams e ON sc.exam_id = e.id
                WHERE sc.student_id = ? AND sc.exam_id = ?
            '''
            params = [student_id, exam_id]
        else:
            query = '''
                SELECT sc.*, sub.name as subject_name, e.name as exam_name
                FROM scores sc
                JOIN subjects sub ON sc.subject_id = sub.id
                JOIN exams e ON sc.exam_id = e.id
                WHERE sc.student_id = ?
            '''
            params = [student_id]

        if not include_deleted:
            query += ' AND sc.deleted_at IS NULL'

        cursor.execute(query, params)
        scores = cursor.fetchall()
        conn.close()
        return [dict(row) for row in scores]

    def get_scores_by_subject(self, subject_id, exam_id=None, include_deleted=False):
        """获取科目成绩"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if exam_id:
            query = '''
                SELECT sc.*, s.name as student_name, e.name as exam_name
                FROM scores sc
                JOIN students s ON sc.student_id = s.id
                JOIN exams e ON sc.exam_id = e.id
                WHERE sc.subject_id = ? AND sc.exam_id = ?
            '''
            params = [subject_id, exam_id]
        else:
            query = '''
                SELECT sc.*, s.name as student_name, e.name as exam_name
                FROM scores sc
                JOIN students s ON sc.student_id = s.id
                JOIN exams e ON sc.exam_id = e.id
                WHERE sc.subject_id = ?
            '''
            params = [subject_id]

        if not include_deleted:
            query += ' AND sc.deleted_at IS NULL'

        cursor.execute(query, params)
        scores = cursor.fetchall()
        conn.close()
        return [dict(row) for row in scores]

    def update_score(self, score_id, score=None, rank=None, class_rank=None, grade_rank=None):
        """更新成绩"""
        if not score_id:
            raise ValueError("成绩ID不能为空")
        conn = self.get_connection()
        try:
            cursor = conn.cursor()

            updates = []
            params_list = []
            used_columns = []

            if score is not None:
                updates.append('score = ?')
                params_list.append(score)
                used_columns.append('score')
            if rank is not None:
                updates.append('rank = ?')
                params_list.append(rank)
                used_columns.append('rank')
            if class_rank is not None:
                updates.append('class_rank = ?')
                params_list.append(class_rank)
                used_columns.append('class_rank')
            if grade_rank is not None:
                updates.append('grade_rank = ?')
                params_list.append(grade_rank)
                used_columns.append('grade_rank')

            if updates:
                _validate_columns('scores', used_columns)
                params_list.append(score_id)
                cursor.execute(f'UPDATE scores SET {", ".join(updates)} WHERE id = ?', params_list)

            conn.commit()
        except sqlite3.Error as e:
            logger.error(f"更新成绩失败: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_score(self, score_id, is_developer=False):
        """删除成绩（软删除）"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if is_developer:
            cursor.execute('DELETE FROM scores WHERE id = ?', (score_id,))
        else:
            cursor.execute('UPDATE scores SET deleted_at = ? WHERE id = ?',
                         (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), score_id))

        conn.commit()
        conn.close()

    def restore_score(self, score_id):
        """恢复成绩"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE scores SET deleted_at = NULL WHERE id = ?', (score_id,))
        conn.commit()
        conn.close()

    def calculate_ranks(self, exam_id, class_id=None):
        """计算排名"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if class_id:
            cursor.execute('''
                SELECT s.class_id, sc.id,
                       AVG(sc.score) as avg_score
                FROM scores sc
                JOIN students s ON sc.student_id = s.id
                WHERE sc.exam_id = ? AND s.class_id = ? AND s.deleted_at IS NULL
                GROUP BY s.id
                ORDER BY avg_score DESC
            ''', (exam_id, class_id))
        else:
            cursor.execute('''
                SELECT sc.id, AVG(sc.score) as avg_score
                FROM scores sc
                JOIN students s ON sc.student_id = s.id
                WHERE sc.exam_id = ? AND s.deleted_at IS NULL
                GROUP BY sc.student_id
                ORDER BY avg_score DESC
            ''', (exam_id,))

        results = cursor.fetchall()
        conn.close()
        return [dict(row) for row in results]

    # ==================== 回收站管理 ====================

    def get_recycle_bin_data(self):
        """获取回收站数据"""
        conn = self.get_connection()
        cursor = conn.cursor()

        result = {}

        cursor.execute('SELECT id, name, grade, deleted_at FROM classes WHERE deleted_at IS NOT NULL')
        result['classes'] = [dict(row) for row in cursor.fetchall()]

        cursor.execute('SELECT id, name, class_id, deleted_at FROM students WHERE deleted_at IS NOT NULL')
        result['students'] = [dict(row) for row in cursor.fetchall()]

        cursor.execute('SELECT id, name, date, deleted_at FROM exams WHERE deleted_at IS NOT NULL')
        result['exams'] = [dict(row) for row in cursor.fetchall()]

        cursor.execute('SELECT COUNT(*) FROM scores WHERE deleted_at IS NOT NULL')
        result['scores_count'] = cursor.fetchone()[0]

        cursor.execute('SELECT id, name, full_score, deleted_at FROM subjects WHERE deleted_at IS NOT NULL')
        result['subjects'] = [dict(row) for row in cursor.fetchall()]

        conn.close()
        return result

    def restore_data(self, table_name, record_id):
        """恢复指定数据"""
        try:
            _validate_table(table_name)
        except ValueError:
            return False, f"无效的表名: {table_name}"
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(f'UPDATE {table_name} SET deleted_at = NULL WHERE id = ?', (record_id,))
            conn.commit()
            return True, f"已恢复 {table_name} 记录 #{record_id}"
        except sqlite3.Error as e:
            logger.error(f"恢复数据失败: {e}")
            conn.rollback()
            return False, f"恢复失败: {e}"
        finally:
            conn.close()

    def permanently_delete(self, table_name, record_id):
        """永久删除数据"""
        try:
            _validate_table(table_name)
        except ValueError:
            return False, f"无效的表名: {table_name}"
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(f'DELETE FROM {table_name} WHERE id = ?', (record_id,))
            conn.commit()
            return True, f"已永久删除 {table_name} 记录 #{record_id}"
        except sqlite3.Error as e:
            logger.error(f"永久删除数据失败: {e}")
            conn.rollback()
            return False, f"删除失败: {e}"
        finally:
            conn.close()

    def empty_recycle_bin(self, is_developer=False):
        """清空回收站，返回删除的记录数"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()

            total_deleted = 0
            tables = ['scores', 'students', 'classes', 'exams', 'subjects', 'chart_configs']
            for table in tables:
                _validate_table(table)
                cursor.execute(f'DELETE FROM {table} WHERE deleted_at IS NOT NULL')
                total_deleted += cursor.rowcount

            conn.commit()
            return total_deleted
        except sqlite3.Error as e:
            logger.error(f"清空回收站失败: {e}")
            conn.rollback()
            return 0
        finally:
            conn.close()

    # ==================== 配置管理 ====================

    def set_config(self, key, value):
        """设置配置"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            'INSERT OR REPLACE INTO system_config (key, value, updated_at) VALUES (?, ?, ?)',
            (key, value, datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
        )
        conn.commit()
        conn.close()

    def get_config(self, key, default=None):
        """获取配置"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT value FROM system_config WHERE key = ?', (key,))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else default

    def get_all_configs(self):
        """获取所有配置"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM system_config')
        configs = cursor.fetchall()
        conn.close()
        return {row['key']: row['value'] for row in configs}

    # ==================== 统计信息 ====================

    def get_database_stats(self, include_deleted=False):
        """获取数据库统计"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if include_deleted:
            cursor.execute('SELECT COUNT(*) FROM exams')
            exams = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM classes')
            classes = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM students')
            students = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM subjects')
            subjects = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM scores')
            scores = cursor.fetchone()[0]
        else:
            cursor.execute('SELECT COUNT(*) FROM exams WHERE deleted_at IS NULL')
            exams = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM classes WHERE deleted_at IS NULL')
            classes = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM students WHERE deleted_at IS NULL')
            students = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM subjects WHERE deleted_at IS NULL')
            subjects = cursor.fetchone()[0]

            cursor.execute('SELECT COUNT(*) FROM scores WHERE deleted_at IS NULL')
            scores = cursor.fetchone()[0]

        cursor.execute('SELECT COUNT(*) FROM exams WHERE deleted_at IS NOT NULL')
        deleted_exams = cursor.fetchone()[0]

        conn.close()
        return {
            'exams': exams,
            'classes': classes,
            'students': students,
            'subjects': subjects,
            'scores': scores,
            'deleted_exams': deleted_exams
        }

    def get_subject_stats(self, exam_id, class_id=None):
        """获取科目统计"""
        conn = self.get_connection()
        cursor = conn.cursor()

        params = self.get_exam_params(exam_id)

        if class_id:
            cursor.execute('''
                SELECT sub.name, AVG(sc.score) as avg_score, MAX(sc.score) as max_score,
                       MIN(sc.score) as min_score, COUNT(*) as count
                FROM scores sc
                JOIN subjects sub ON sc.subject_id = sub.id
                JOIN students s ON sc.student_id = s.id
                WHERE sc.exam_id = ? AND s.class_id = ? AND s.deleted_at IS NULL
                GROUP BY sub.id
            ''', (exam_id, class_id))
        else:
            cursor.execute('''
                SELECT sub.name, AVG(sc.score) as avg_score, MAX(sc.score) as max_score,
                       MIN(sc.score) as min_score, COUNT(*) as count
                FROM scores sc
                JOIN subjects sub ON sc.subject_id = sub.id
                JOIN students s ON sc.student_id = s.id
                WHERE sc.exam_id = ? AND s.deleted_at IS NULL
                GROUP BY sub.id
            ''', (exam_id,))

        stats = cursor.fetchall()
        conn.close()
        return [dict(row) for row in stats]

    # ==================== ABC线计算 ====================

    def calculate_abc_level(self, score, exam_id):
        """计算成绩等级"""
        params = self.get_exam_params(exam_id)

        if score >= params['a_line']:
            return 'A'
        elif score >= params['b_line']:
            return 'B'
        elif score >= params['c_line']:
            return 'C'
        else:
            return 'D'

    def calculate_abc_counts(self, exam_id, class_id=None):
        """计算ABC等级人数"""
        params = self.get_exam_params(exam_id)

        conn = self.get_connection()
        cursor = conn.cursor()

        query = 'SELECT score FROM scores WHERE exam_id = ? AND deleted_at IS NULL AND student_id IN (SELECT id FROM students WHERE deleted_at IS NULL)'
        params_list = [exam_id]

        if class_id:
            query += ' AND student_id IN (SELECT id FROM students WHERE class_id = ? AND deleted_at IS NULL)'
            params_list.append(class_id)

        cursor.execute(query, params_list)
        scores = [row[0] for row in cursor.fetchall()]
        conn.close()

        a_count = sum(1 for s in scores if s >= params['a_line'])
        b_count = sum(1 for s in scores if params['b_line'] <= s < params['a_line'])
        c_count = sum(1 for s in scores if params['c_line'] <= s < params['b_line'])
        d_count = len(scores) - a_count - b_count - c_count

        return {
            'A': a_count,
            'B': b_count,
            'C': c_count,
            'D': d_count,
            'total': len(scores),
            'params': params
        }

    # ==================== 用户管理 ====================

    def add_user(self, username, password_hash, role):
        """添加用户"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
                     (username, password_hash, role))
        user_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return user_id

    def get_user(self, username):
        """获取用户信息"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        return dict(user) if user else None

    def update_last_login(self, username):
        """更新最后登录时间"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET last_login = ? WHERE username = ?',
                      (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), username))
        conn.commit()
        conn.close()

    def get_all_users(self):
        """获取所有用户"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT id, username, role, created_at, last_login FROM users')
        users = cursor.fetchall()
        conn.close()
        return [dict(row) for row in users]

    def delete_user(self, username):
        """删除用户"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('DELETE FROM users WHERE username = ?', (username,))
        conn.commit()
        conn.close()

    def update_full_score(self, exam_id: int, full_score: float) -> bool:
        """修改考试满分"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT exam_id FROM exam_params WHERE exam_id = ?', (exam_id,))
        exists = cursor.fetchone()

        if exists:
            cursor.execute('''
                UPDATE exam_params SET full_score = ?, updated_at = ? WHERE exam_id = ?
            ''', (full_score, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), exam_id))
        else:
            cursor.execute('''
                INSERT INTO exam_params (exam_id, full_score, updated_at) VALUES (?, ?, ?)
            ''', (exam_id, full_score, datetime.now().strftime('%Y-%m-%d %H:%M:%S')))

        conn.commit()
        conn.close()
        return True

    def get_full_score(self, exam_id: int) -> float:
        """获取考试满分"""
        params = self.get_exam_params(exam_id)
        return params.get('full_score', 100)

    # ==================== 图表配置管理 ====================

    def add_chart_config(self, chart_type, title_template=None, x_axis_template=None,
                         y_axis_template=None, color_scheme=None):
        """添加图表配置"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO chart_configs (chart_type, title_template, x_axis_template,
                                       y_axis_template, color_scheme)
            VALUES (?, ?, ?, ?, ?)
        ''', (chart_type, title_template, x_axis_template, y_axis_template, color_scheme))
        config_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return config_id

    def get_chart_config(self, config_id):
        """获取图表配置"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM chart_configs WHERE id = ? AND deleted_at IS NULL', (config_id,))
        config = cursor.fetchone()
        conn.close()
        return dict(config) if config else None

    def get_all_chart_configs(self):
        """获取所有图表配置"""
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM chart_configs WHERE deleted_at IS NULL')
        configs = cursor.fetchall()
        conn.close()
        return [dict(row) for row in configs]

    def update_chart_config(self, config_id, **kwargs):
        """更新图表配置"""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()

            updates = []
            params_list = []
            used_columns = []

            for key in ['title_template', 'x_axis_template', 'y_axis_template', 'color_scheme']:
                if key in kwargs:
                    updates.append(f'{key} = ?')
                    params_list.append(kwargs[key])
                    used_columns.append(key)

            if updates:
                _validate_columns('chart_configs', used_columns)
                params_list.append(config_id)
                cursor.execute(f'UPDATE chart_configs SET {", ".join(updates)} WHERE id = ?', params_list)

            conn.commit()
        except sqlite3.Error as e:
            logger.error(f"更新图表配置失败: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def delete_chart_config(self, config_id, is_developer=False):
        """删除图表配置"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if is_developer:
            cursor.execute('DELETE FROM chart_configs WHERE id = ?', (config_id,))
        else:
            cursor.execute('UPDATE chart_configs SET deleted_at = ? WHERE id = ?',
                         (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), config_id))

        conn.commit()
        conn.close()

    # ==================== 数据导入导出 ====================

    def import_scores_from_list(self, data_list):
        """从列表导入成绩"""
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.executemany(
            'INSERT INTO scores (student_id, exam_id, subject_id, score) VALUES (?, ?, ?, ?)',
            data_list
        )

        conn.commit()
        conn.close()

    def export_scores_to_list(self, exam_id, class_id=None):
        """导出成绩到列表"""
        conn = self.get_connection()
        cursor = conn.cursor()

        if class_id:
            cursor.execute('''
                SELECT s.name, sub.name, sc.score, sc.rank, sc.class_rank
                FROM scores sc
                JOIN students s ON sc.student_id = s.id
                JOIN subjects sub ON sc.subject_id = sub.id
                WHERE sc.exam_id = ? AND s.class_id = ?
                ORDER BY s.name, sub.name
            ''', (exam_id, class_id))
        else:
            cursor.execute('''
                SELECT s.name, sub.name, sc.score, sc.rank, sc.grade_rank
                FROM scores sc
                JOIN students s ON sc.student_id = s.id
                JOIN subjects sub ON sc.subject_id = sub.id
                WHERE sc.exam_id = ?
                ORDER BY s.name, sub.name
            ''', (exam_id,))

        scores = cursor.fetchall()
        conn.close()
        return [list(row) for row in scores]
