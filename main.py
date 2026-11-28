# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
了然 - 主程序
成绩分析系统入口
支持GUI和终端双模式
容错处理完善
"""

import sys
import os

# ============================================================
# 1. 配置导入容错
# ============================================================
try:
    import config
    _CONFIG_OK = True
except ImportError as e:
    print(f"[错误] 配置文件导入失败: {e}")
    print("请检查 config.py 是否存在")
    sys.exit(1)
except Exception as e:
    print(f"[错误] 配置加载异常: {e}")
    sys.exit(1)

# ============================================================
# 2. 目录创建容错
# ============================================================
def _ensure_dirs():
    """确保必要的目录存在"""
    dirs_to_create = [
        getattr(config, 'OUTPUT_DIR', None),
        getattr(config, 'EXPORT_DIR', None),
        getattr(config, 'LOG_DIR', None),
        getattr(config, 'APP_DATA_PATH', None),
    ]
    for d in dirs_to_create:
        if d:
            try:
                os.makedirs(d, exist_ok=True)
            except Exception:
                pass

_ensure_dirs()

# ============================================================
# 3. 模块导入容错
# ============================================================

# GUI模块
GUI_AVAILABLE = False
GUI_MODULE = None

try:
    from gui import run_gui
    GUI_AVAILABLE = True
    GUI_MODULE = run_gui
except ImportError:
    print("[提示] GUI模块不可用（PyQt6未安装）")
except Exception as e:
    print(f"[提示] GUI模块加载失败: {e}")

# 数据库模块
DatabaseManager = None

try:
    from data.database import DatabaseManager
except ImportError:
    print("[提示] 数据库模块不可用（pandas/openpyxl未安装）")
except Exception as e:
    print(f"[提示] 数据库模块加载失败: {e}")

# 图表模块
ChartGenerator = None

try:
    from charts.chart_generator import ChartGenerator
except ImportError:
    print("[提示] 图表模块不可用（pyecharts未安装）")
except Exception as e:
    print(f"[提示] 图表模块加载失败: {e}")

# AI模块
AIModule = None

try:
    from ai.ai_module import SmartAIModule
    AIModule = SmartAIModule
except ImportError:
    print("[提示] AI模块不可用（requests未安装）")
except Exception as e:
    print(f"[提示] AI模块加载失败: {e}")

# 日志模块
Logger = None

try:
    from utils.logger import Logger
except ImportError:
    print("[提示] 日志模块不可用")
except Exception as e:
    print(f"[提示] 日志模块加载失败: {e}")

# 安全模块
PermissionManager = None
DeveloperTools = None

try:
    from utils.security import PermissionManager, DeveloperTools
except ImportError:
    print("[提示] 安全模块不可用")
except Exception as e:
    print(f"[提示] 安全模块加载失败: {e}")


# ============================================================
# 4. 终端应用类
# ============================================================
class TerminalApp:
    """终端版应用"""

    def __init__(self):
        self.db = None
        self.log = None

        # 数据库初始化
        if DatabaseManager:
            try:
                self.db = DatabaseManager()
                print("[OK] 数据库模块加载成功")
            except Exception as e:
                print(f"[警告] 数据库初始化失败: {e}")
                self.db = None

        # 日志初始化
        if Logger:
            try:
                self.log = Logger()
                self.log.info(f"{getattr(config, 'APP_NAME', '了然')} 启动 - 终端模式")
            except Exception:
                pass

    def run(self):
        """运行终端界面"""
        app_name = getattr(config, 'APP_NAME', '了然')
        version = getattr(config, 'VERSION', '1.0.0')

        print(f"\n{'='*60}")
        print(f"{app_name} v{version} - 成绩分析系统")
        print(f"{'='*60}")
        print(f"\n可用模块:")
        print(f"  - 数据库: {'已加载' if self.db else '未加载'}")
        print(f"  - AI评价: {'已加载' if AIModule else '未加载'}")
        print(f"  - 图表: {'已加载' if ChartGenerator else '未加载'}")
        print(f"  - GUI: {'已加载' if GUI_AVAILABLE else '未加载'}")
        print(f"\n请选择您的角色：")
        print("1. 学生")
        print("2. 家长")
        print("3. 任课教师")
        print("4. 班主任")
        print("5. 学科备课组长")
        print("6. 年级主任")
        print("7. 开发者")
        print("0. 退出")

        while True:
            try:
                choice = input("\n请输入选项 (0-7): ").strip()

                if choice == "0":
                    print("\n感谢使用！")
                    break
                elif choice in ["1", "2", "3", "4", "5", "6", "7"]:
                    self.role_menu(choice)
                else:
                    print("无效选项！")
            except KeyboardInterrupt:
                print("\n\n已退出")
                break
            except Exception as e:
                print(f"操作出错: {e}")

    def role_menu(self, role_choice):
        """角色菜单"""
        roles = {
            "1": ("学生", "STUDENT"),
            "2": ("家长", "PARENT"),
            "3": ("任课教师", "TEACHER"),
            "4": ("班主任", "CLASS_TEACHER"),
            "5": ("学科备课组长", "GRADE_LEADER_SB"),
            "6": ("年级主任", "GRADE_LEADER_NJ"),
            "7": ("开发者", "DEVELOPER")
        }

        role_name, role_id = roles.get(role_choice, ("未知", "UNKNOWN"))

        print(f"\n{'='*40}")
        print(f"角色: {role_name}")
        print(f"{'='*40}")

        if role_choice == "7":
            self.developer_menu()
        else:
            self.user_menu(role_id, role_name)

    def user_menu(self, role_id, role_name):
        """普通用户菜单"""
        print(f"\n欢迎, {role_name}!")
        print("\n可用操作:")
        print("1. 查看仪表板")
        if AIModule:
            print("2. 测试AI评价")
        if ChartGenerator:
            print("3. 测试图表生成")
        if self.db:
            print("4. 查看考试列表")
        print("0. 返回")

        while True:
            try:
                choice = input("\n请选择: ").strip()

                if choice == "0":
                    break
                elif choice == "1":
                    self.show_dashboard()
                elif choice == "2" and AIModule:
                    self.test_ai()
                elif choice == "3" and ChartGenerator:
                    self.test_charts()
                elif choice == "4" and self.db:
                    self.list_exams()
                else:
                    print("无效选项或功能不可用")
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"操作出错: {e}")

    def show_dashboard(self):
        """显示仪表板"""
        print("\n--- 仪表板 ---")

        if not self.db:
            print("[错误] 数据库不可用")
            return

        try:
            stats = self.db.get_database_stats()
            print(f"考试数: {stats.get('exams', 0)}")
            print(f"班级数: {stats.get('classes', 0)}")
            print(f"学生数: {stats.get('students', 0)}")
            print(f"成绩数: {stats.get('scores', 0)}")
        except Exception as e:
            print(f"获取统计失败: {e}")

    def list_exams(self):
        """列出考试"""
        if not self.db:
            print("[错误] 数据库不可用")
            return

        try:
            exams = self.db.get_all_exams()
            if not exams:
                print("暂无考试数据")
                return

            print(f"\n考试列表 (共{len(exams)}个):")
            for exam in exams:
                print(f"  ID:{exam.get('id', '')} | {exam.get('name', '')} | {exam.get('date', '')}")
        except Exception as e:
            print(f"获取考试列表失败: {e}")

    def test_charts(self):
        """测试图表"""
        if not ChartGenerator:
            print("[错误] 图表模块不可用")
            return

        print("\n--- 图表测试 ---")
        try:
            roles = ["TEACHER", "CLASS_TEACHER", "STUDENT"]
            role_names = ["任课教师", "班主任", "学生"]

            for i, (role, name) in enumerate(zip(roles, role_names), 1):
                cg = ChartGenerator(role)
                charts = cg.get_available_charts()
                print(f"{i}. {name}图表: {len(charts)}种")
        except Exception as e:
            print(f"图表测试失败: {e}")

    def test_ai(self):
        """测试AI"""
        if not AIModule:
            print("[错误] AI模块不可用")
            return

        print("\n--- AI评价测试 ---")
        try:
            ai = AIModule()
            mode = "离线" if not getattr(ai, 'use_online_mode', True) else "在线"
            print(f"AI模式: {mode}")

            student_data = {
                'name': '测试学生',
                'class': '1班',
                'exam': '测试考试',
                'scores': {'语文': 85, '数学': 88, '英语': 82}
            }

            print("正在生成评价...")
            class_avg = sum(student_data['scores'].values()) / len(student_data['scores'])
            feedback, error = ai.generate_student_feedback(student_data, class_avg)

            if feedback:
                print("\n[OK] 评价生成成功！")
                print("-" * 50)
                print(feedback[:500])
                print("-" * 50)
            else:
                print(f"[错误] 评价生成失败: {error}")
        except Exception as e:
            print(f"AI测试失败: {e}")

    def developer_menu(self):
        """开发者菜单"""
        print("\n--- 开发者模式 ---")
        print("1. 查看日志")
        print("2. 导出数据")
        print("3. 清理回收站")
        print("4. 数据库统计")
        print("5. 重新初始化数据库")
        print("0. 返回")

        while True:
            try:
                choice = input("\n请选择: ").strip()

                if choice == "0":
                    break
                elif choice == "1":
                    self.view_logs()
                elif choice == "2":
                    self.export_data()
                elif choice == "3":
                    self.clean_recycle_bin()
                elif choice == "4":
                    self.show_stats()
                elif choice == "5":
                    self.init_database()
                else:
                    print("无效选项")
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"操作出错: {e}")

    def view_logs(self):
        """查看日志"""
        log_dir = getattr(config, 'LOG_DIR', './logs')
        try:
            if not os.path.exists(log_dir):
                print("[提示] 日志目录不存在")
                return

            log_files = [f for f in os.listdir(log_dir) if f.endswith('.log')]
            if not log_files:
                print("[提示] 暂无日志文件")
                return

            print(f"\n日志文件:")
            for f in log_files:
                print(f"  {f}")
        except Exception as e:
            print(f"读取日志失败: {e}")

    def export_data(self):
        """导出数据"""
        print("[提示] 请使用GUI中的导出功能")
        if self.db:
            try:
                from utils.export_helper import ExportHelper
                exporter = ExportHelper()
                history = exporter.get_export_history()
                print(f"已导出 {len(history)} 个文件")
            except Exception as e:
                print(f"导出模块加载失败: {e}")

    def clean_recycle_bin(self):
        """清理回收站"""
        if not self.db:
            print("[错误] 数据库不可用")
            return

        try:
            count = self.db.empty_recycle_bin()
            print(f"[OK] 已清空回收站，删除 {count} 条记录")
        except Exception as e:
            print(f"清理失败: {e}")

    def show_stats(self):
        """显示统计"""
        if not self.db:
            print("[错误] 数据库不可用")
            return

        try:
            stats = self.db.get_database_stats()
            print("\n--- 数据库统计 ---")
            for key, value in stats.items():
                print(f"  {key}: {value}")
        except Exception as e:
            print(f"获取统计失败: {e}")

    def init_database(self):
        """初始化数据库"""
        if not self.db:
            print("[错误] 数据库不可用")
            return

        try:
            # 添加测试数据
            exam_id = self.db.add_exam("测试考试", "2024-01-01", "高一")
            class_id = self.db.add_class("1班", "高一")
            subject_id = self.db.add_subject("语文", 100)
            student_id = self.db.add_student("测试学生", class_id)
            self.db.add_score(student_id, exam_id, subject_id, 85)
            print("[OK] 测试数据添加成功")
        except Exception as e:
            print(f"初始化失败: {e}")


# ============================================================
# 5. 主函数
# ============================================================
def run_terminal():
    """运行终端模式"""
    try:
        TerminalApp().run()
    except Exception as e:
        print(f"[错误] 程序运行出错: {e}")
        import traceback
        traceback.print_exc()


def main():
    """主函数"""
    app_name = getattr(config, 'APP_NAME', '了然')
    version = getattr(config, 'VERSION', '1.0.0')

    print(f"\n{'='*60}")
    print(f"  {app_name} v{version}")
    print(f"  成绩分析系统")
    print(f"{'='*60}")

    # SSH 密钥自动部署（首次运行时从加密密钥包部署到注册表）
    try:
        from utils.ssh_registry import auto_deploy_from_bundle
        auto_deploy_from_bundle()
    except Exception:
        pass  # 部署失败不影响程序运行，回退到 ~/.ssh/ 默认行为

    # API Token 自动部署（首次运行时从加密 Token 包部署到注册表）
    try:
        from tools.deploy_token import decrypt_and_deploy as _deploy_token
        _deploy_token()
    except Exception:
        pass  # 部署失败不影响程序运行，写入功能将不可用

    # 尝试启动GUI
    if GUI_AVAILABLE and GUI_MODULE:
        print("[提示] 图形界面可用，正在启动...")
        try:
            GUI_MODULE()
            return
        except Exception as e:
            print(f"[警告] GUI启动失败: {e}")
            print("[提示] 自动切换到终端模式...")
    else:
        print("[提示] 图形界面不可用，使用终端模式")

    # 终端模式
    try:
        run_terminal()
    except KeyboardInterrupt:
        print("\n\n已退出")
    except Exception as e:
        print(f"\n[错误] 程序异常退出: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
