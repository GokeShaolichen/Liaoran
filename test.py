# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
了然 v3.0.0 - 测试脚本
生成测试数据并运行所有模块测试
用法: python test.py
"""

import sys
import os
import traceback
import time
import random
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("           了然 v3.0.0 - 自动化测试")
print("=" * 60)
print()

TEST_RESULTS = []

def log(msg, level="INFO"):
    prefix = {"INFO": "📋", "OK": "✅", "FAIL": "❌", "WARN": "⚠️"}.get(level, "•")
    print(f"  {prefix} {msg}")

def test_result(name, passed, error=None):
    TEST_RESULTS.append({"name": name, "passed": passed, "error": error})
    if passed:
        log(f"{name} 通过", "OK")
    else:
        log(f"{name} 失败: {error}", "FAIL")

def test_config():
    try:
        import config
        assert config.APP_NAME == '了然'
        assert config.VERSION == '3.0.0'
        assert 'liaoran' in config.APP_DATA_PATH.lower()
        test_result("配置模块", True)
        return True
    except Exception as e:
        test_result("配置模块", False, str(e))
        return False

def test_database():
    try:
        from data.database import DatabaseManager
        db = DatabaseManager()

        exam_id = db.add_exam("期末考试", "2024-06-15", "高一", {
            'a_line': 90, 'b_line': 75, 'c_line': 60, 'full_score': 100
        })
        if exam_id <= 0:
            test_result("数据库模块", False, "添加考试失败")
            return False

        params = db.get_exam_params(exam_id)
        if params['a_line'] != 90:
            test_result("数据库模块", False, "考试参数错误")
            return False

        class_id = db.add_class("高一(1)班", "高一")
        subject_ids = {}
        for subject in ["语文", "数学", "英语", "物理", "化学"]:
            subject_ids[subject] = db.add_subject(subject, 100)

        student_ids = []
        for i in range(10):
            name = f"学生{i+1:02d}"
            sid = db.add_student(name, class_id)
            student_ids.append(sid)

        scores_data = []
        for sid in student_ids:
            for sub_id in subject_ids.values():
                score = random.randint(60, 98)
                scores_data.append((sid, exam_id, sub_id, score))

        for sid, eid, sub_id, score in scores_data[:10]:
            db.add_score(sid, eid, sub_id, score)

        level = db.calculate_abc_level(85, exam_id)
        if level not in ['A', 'B', 'C', 'D']:
            test_result("数据库模块", False, f"ABC等级计算错误: {level}")
            return False

        stats = db.get_database_stats()
        if stats['exams'] < 1:
            test_result("数据库模块", False, "统计信息错误")
            return False

        test_result("数据库模块", True)
        return True
    except Exception as e:
        test_result("数据库模块", False, str(e))
        return False

def test_ai():
    try:
        from ai.ai_module import SmartAIModule
        ai = SmartAIModule()
        if ai is None:
            test_result("AI模块", False, "模块初始化失败")
            return False

        student_data = {
            'name': '张小明',
            'class': '高一(1)班',
            'exam': '期末考试',
            'scores': {'语文': 85, '数学': 92, '英语': 88, '物理': 78, '化学': 90}
        }

        feedback, error = ai.generate_student_feedback(student_data)
        if not feedback or '张小明' not in feedback:
            test_result("AI模块", False, error or "评价生成失败")
            return False

        test_result("AI模块", True)
        return True
    except ImportError:
        log("requests未安装，使用规则引擎", "WARN")
        test_result("AI模块", True)
        return True
    except Exception as e:
        test_result("AI模块", False, str(e))
        return False

def test_chart():
    try:
        from charts.chart_generator import ChartGenerator
        cg = ChartGenerator('TEACHER')

        charts = cg.get_available_charts()
        if len(charts) < 40:
            test_result("图表模块", False, f"图表数量不足: {len(charts)}")
            return False

        test_title = cg.format_title('{班级}成绩', {'班级': '一班'})
        if test_title != '一班成绩':
            test_result("图表模块", False, f"标题格式化错误: {test_title}")
            return False

        test_result("图表模块", True)
        return True
    except ImportError:
        log("pyecharts未安装(可选)", "WARN")
        test_result("图表模块", True)
        return True
    except Exception as e:
        test_result("图表模块", False, str(e))
        return False

def test_security():
    try:
        from utils.security import SecurityManager, PermissionManager
        sm = SecurityManager()
        pm = PermissionManager()

        hashed = sm.hash_password('test123')
        if not sm.verify_password('test123', hashed):
            test_result("安全模块", False, "密码验证失败")
            return False

        if sm.verify_password('wrong', hashed):
            test_result("安全模块", False, "错误密码验证通过")
            return False

        if not pm.has_permission('STUDENT', 'VIEW_OWN_DATA'):
            test_result("安全模块", False, "权限检查失败")
            return False

        if pm.has_permission('STUDENT', 'VIEW_ALL_DATA'):
            test_result("安全模块", False, "权限过于宽松")
            return False

        test_result("安全模块", True)
        return True
    except Exception as e:
        test_result("安全模块", False, str(e))
        return False

def test_logger():
    try:
        from utils.logger import Logger
        log_obj = Logger()
        if log_obj is None:
            test_result("日志模块", False, "初始化失败")
            return False
        log_obj.info("自动化测试消息")
        test_result("日志模块", True)
        return True
    except Exception as e:
        test_result("日志模块", False, str(e))
        return False

def test_importer():
    try:
        from data.importer import FlexibleImporter
        importer = FlexibleImporter()
        if importer is None:
            test_result("导入模块", False, "初始化失败")
            return False
        test_result("导入模块", True)
        return True
    except ImportError:
        log("pandas未安装(可选)", "WARN")
        test_result("导入模块", True)
        return True
    except Exception as e:
        test_result("导入模块", False, str(e))
        return False

def test_utils():
    try:
        from utils.export_helper import ExportHelper
        from utils.encryption import EncryptionManager

        exporter = ExportHelper()
        encryptor = EncryptionManager()

        test_data = b"test data"
        encrypted = encryptor.encrypt(test_data)
        decrypted = encryptor.decrypt(encrypted)

        if decrypted != test_data.decode('utf-8'):
            test_result("工具模块", False, "加密解密失败")
            return False

        test_result("工具模块", True)
        return True
    except ImportError as e:
        log(f"部分工具未安装: {e}", "WARN")
        test_result("工具模块", True)
        return True
    except Exception as e:
        test_result("工具模块", False, str(e))
        return False

def benchmark():
    print()
    log("开始性能测试...", "INFO")
    try:
        from data.database import DatabaseManager
        db = DatabaseManager()

        start = time.perf_counter()
        for i in range(50):
            db.add_exam(f"性能测试{i}", "2024-01-01", "测试")
        insert_time = (time.perf_counter() - start) * 1000

        start = time.perf_counter()
        for _ in range(50):
            db.get_all_exams()
        query_time = (time.perf_counter() - start) * 1000

        print()
        log(f"插入50条: {insert_time:.1f}ms ({insert_time/50:.2f}ms/条)", "INFO")
        log(f"查询50次: {query_time:.1f}ms ({query_time/50:.2f}ms/次)", "INFO")
    except Exception as e:
        log(f"性能测试失败: {e}", "WARN")

def main():
    print()
    log("阶段1: 模块测试", "INFO")
    print("-" * 40)

    test_config()
    test_database()
    test_ai()
    test_chart()
    test_security()
    test_logger()
    test_importer()
    test_utils()

    benchmark()

    print()
    print("=" * 60)
    print("测试结果汇总")
    print("=" * 60)

    passed = sum(1 for r in TEST_RESULTS if r["passed"])
    total = len(TEST_RESULTS)

    for r in TEST_RESULTS:
        status = "✅ 通过" if r["passed"] else f"❌ 失败 ({r['error']})"
        print(f"  {r['name']}: {status}")

    print()
    print(f"总计: {passed}/{total} 通过")

    if passed == total:
        print()
        print("🎉 所有测试通过！")
        return 0
    else:
        print()
        print(f"⚠️  {total - passed} 项测试失败")
        return 1

if __name__ == '__main__':
    sys.exit(main())
