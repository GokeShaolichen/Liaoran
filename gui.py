# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
了然 - PyQt6 图形界面入口
深色主题、现代化设计
"""

import sys
import os
import traceback

try:
    from PyQt6.QtWidgets import QApplication, QMainWindow, QStackedWidget
    from PyQt6.QtCore import Qt
    PYQT6_AVAILABLE = True
except ImportError:
    print("[提示] PyQt6未安装，请执行: pip install PyQt6")
    PYQT6_AVAILABLE = False
except Exception as e:
    print(f"[提示] PyQt6加载失败: {e}")
    traceback.print_exc()
    PYQT6_AVAILABLE = False

try:
    import config
except Exception as e:
    print(f"[错误] 配置加载失败: {e}")
    traceback.print_exc()
    sys.exit(1)


def run_gui():
    """运行GUI"""
    if not PYQT6_AVAILABLE:
        print("[提示] 图形界面不可用")
        try:
            from main import run_terminal
            run_terminal()
        except Exception as e:
            print(f"[错误] 终端模式也启动失败: {e}")
            traceback.print_exc()
        return

    try:
        app = QApplication(sys.argv)
        app.setStyle('Fusion')

        # 导入并应用全局深色主题 QSS
        try:
            from utils.font_helpers import DARK_STYLESHEET
            app.setStyleSheet(DARK_STYLESHEET)
        except Exception as e:
            print(f"[警告] 主题加载失败: {e}")
            traceback.print_exc()

        # ---- 先显示开屏界面，再进行初始化 ----
        from ui.splash_screen import SplashScreen

        splash = SplashScreen()
        splash.show()

        # 用 QTimer 延迟执行初始化，让 splash 先渲染出来
        from PyQt6.QtCore import QTimer
        QTimer.singleShot(50, lambda: _init_and_run(app, splash))

        sys.exit(app.exec())

    except Exception as e:
        print(f"[错误] GUI运行失败: {e}")
        traceback.print_exc()
        try:
            from main import run_terminal
            run_terminal()
        except Exception as fallback_err:
            print(f"[错误] 终端回退也失败: {fallback_err}")
            traceback.print_exc()


def _init_and_run(app, splash):
    """在开屏界面显示后执行所有初始化工作"""
    try:
        # 创建主窗口
        window = QMainWindow()
        window.setWindowTitle(
            f"{getattr(config, 'APP_NAME', '了然')} v{getattr(config, 'VERSION', '1.0.0')}"
        )

        # 关闭时停止Ollama后台进程并上传日志
        def _on_main_window_close(event):
            try:
                from ai.ollama_manager import ollama_manager
                if ollama_manager.is_running():
                    ollama_manager.stop_ollama()
            except Exception:
                pass
            # 退出时上传日志
            try:
                from utils.log_uploader import LogUploader
                uploader = LogUploader()
                uploader.upload_logs()
            except Exception:
                pass
            event.accept()
        window.closeEvent = _on_main_window_close
        # 屏幕自适应窗口大小（70%屏幕，更紧凑）
        screen = QApplication.primaryScreen()
        geo = screen.availableGeometry()
        win_w = min(int(geo.width() * 0.70), 960)
        win_h = min(int(geo.height() * 0.70), 640)
        window.resize(win_w, win_h)
        # 居中显示
        window.move(
            geo.x() + (geo.width() - win_w) // 2,
            geo.y() + (geo.height() - win_h) // 2
        )

        # 数据库初始化
        db = None
        try:
            from data.database import DatabaseManager
            db = DatabaseManager()
        except Exception as e:
            print(f"[警告] 数据库初始化失败: {e}")
            traceback.print_exc()

        # AI 模块初始化
        ai = None
        try:
            from ai.ai_module import SmartAIModule
            ai = SmartAIModule()
        except Exception as e:
            print(f"[警告] AI模块初始化失败: {e}")
            traceback.print_exc()

        # 日志自动上传启动
        try:
            from utils.log_uploader import LogUploader
            uploader = LogUploader()
            uploader.start_periodic_upload()
        except Exception:
            pass

        # 导入页面
        from ui.login_screen import LoginScreen
        from ui.main_screen import MainScreen
        from ui.workflow_screen import WorkflowScreen
        from ui.system_settings import SystemSettingsScreen
        from ui.developer_tools import DeveloperToolsScreen
        from ui.recycle_bin_screen import DeveloperDataCenterScreen
        from ui.data_management_screen import DataManagementScreen

        # 创建页面容器
        stacked = QStackedWidget()
        window.setCentralWidget(stacked)

        # 创建页面实例
        login_screen = LoginScreen()
        main_screen = MainScreen()
        workflow_screen = WorkflowScreen()
        settings_screen = SystemSettingsScreen()
        dev_screen = DeveloperToolsScreen()
        data_center_screen = DeveloperDataCenterScreen()
        data_management_screen = DataManagementScreen()

        stacked.addWidget(login_screen)            # index 0
        stacked.addWidget(main_screen)             # index 1
        stacked.addWidget(workflow_screen)         # index 2
        stacked.addWidget(settings_screen)         # index 3
        stacked.addWidget(dev_screen)              # index 4
        stacked.addWidget(data_center_screen)      # index 5
        stacked.addWidget(data_management_screen)  # index 6

        # 连接信号：登录 -> 切换到主界面
        current_role = ['']

        def on_navigate_to_main(role_key):
            current_role[0] = role_key
            main_screen.set_role(role_key)
            main_screen.on_enter()
            workflow_screen.set_role(role_key)
            stacked.setCurrentIndex(1)

        login_screen.navigate_to_main.connect(on_navigate_to_main)

        # 连接信号：退出登录 -> 切换到登录界面
        main_screen.logout.connect(lambda: stacked.setCurrentIndex(0))

        # 连接导航信号到子页面
        def go_workflow():
            workflow_screen.set_role(current_role[0])
            stacked.setCurrentIndex(2)

        def go_settings(x):
            stacked.setCurrentIndex(3)

        def go_developer(x):
            stacked.setCurrentIndex(4)

        def go_data_center():
            data_center_screen.set_role(current_role[0])
            stacked.setCurrentIndex(5)

        def go_data_management():
            data_management_screen.set_role(current_role[0])
            stacked.setCurrentIndex(6)

        main_screen.navigate_to_workflow.connect(go_workflow)
        main_screen.navigate_to_settings.connect(go_settings)
        main_screen.navigate_to_developer.connect(go_developer)
        main_screen.navigate_to_data_management.connect(go_data_management)
        main_screen.navigate_to_recycle_bin.connect(go_data_center)

        # 子页面返回信号 -> 回到主界面
        workflow_screen.go_back.connect(lambda: stacked.setCurrentIndex(1))
        settings_screen.go_back.connect(lambda: stacked.setCurrentIndex(1))
        dev_screen.go_back.connect(lambda: stacked.setCurrentIndex(1))
        data_center_screen.go_back.connect(lambda: stacked.setCurrentIndex(1))
        data_management_screen.go_back.connect(lambda: stacked.setCurrentIndex(1))

        # 设置窗口图标
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'icon.ico')
        if os.path.exists(icon_path):
            from PyQt6.QtGui import QIcon
            window.setWindowIcon(QIcon(icon_path))
            app.setWindowIcon(QIcon(icon_path))

        # 初始化完成，通知 splash 关闭并显示主窗口
        def show_main_window():
            window.show()
            window.raise_()
            window.activateWindow()

        splash.finished.connect(show_main_window)
        splash.finish()  # 初始化完毕，通知 splash（保证至少显示3秒）

    except Exception as e:
        print(f"[错误] 初始化失败: {e}")
        traceback.print_exc()
        splash.finish()  # 即使出错也要关闭 splash
        try:
            from main import run_terminal
            run_terminal()
        except Exception as fallback_err:
            print(f"[错误] 终端回退也失败: {fallback_err}")
            traceback.print_exc()


if __name__ == '__main__':
    run_gui()
