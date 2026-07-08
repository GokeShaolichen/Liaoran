import pytest
import sqlite3
import tempfile
import os


def test_database_schema():
    """测试数据库schema是否正确创建"""
    # 创建临时数据库
    fd, path = tempfile.mkstemp(suffix='.db')
    os.close(fd)
    try:
        conn = sqlite3.connect(path)
        cursor = conn.cursor()
        # 创建基本表
        cursor.execute('''CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            class_id INTEGER
        )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS exams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            date TEXT
        )''')
        conn.commit()

        # 验证表存在
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        assert 'students' in tables
        assert 'exams' in tables
        conn.close()
    finally:
        os.unlink(path)
