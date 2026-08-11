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
import json
import traceback

try:
    from PyQt6.QtWidgets import QApplication, QMainWindow, QStackedWidget
    from PyQt6.QtCore import Qt
    # 高 DPI 缩放：PyQt6 默认已启用，设置舍入策略确保一致性
    try:
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
    except Exception:
        pass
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

# 自动更新（双源回退：GitCode -> Gitee）
VERSION_URLS = [
    'https://gitcode.com/awic6688/Liaoran/raw/updater/version.json',
    'https://gitee.com/GokeShaolichen/Liaoran/raw/updater/version.json',
]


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
        app.processEvents()  # 强制立即渲染 splash，避免延迟

        _init_and_run(app, splash)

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

        # 窗口位置和大小记忆
        window_settings_path = os.path.join(config.APP_DATA_PATH, 'window.json')

        # 屏幕自适应窗口大小（80%屏幕，最小 1000x680）
        screen = QApplication.primaryScreen()
        if screen is not None:
            geo = screen.availableGeometry()
            win_w = max(min(int(geo.width() * 0.80), 1400), 1000)
            win_h = max(min(int(geo.height() * 0.80), 900), 680)
            window.resize(win_w, win_h)
            # 设置最小窗口尺寸，防止过度缩小
            window.setMinimumSize(1000, 680)
            # 居中显示
            window.move(
                geo.x() + (geo.width() - win_w) // 2,
                geo.y() + (geo.height() - win_h) // 2
            )
        else:
            window.resize(1200, 760)
            window.setMinimumSize(1000, 680)

        # 恢复窗口位置和大小
        try:
            if os.path.exists(window_settings_path):
                with open(window_settings_path, 'r', encoding='utf-8') as f:
                    ws = json.load(f)
                window.resize(ws.get('width', window.width()), ws.get('height', window.height()))
                window.move(ws.get('x', window.x()), ws.get('y', window.y()))
        except Exception:
            pass

        # 关闭时停止Ollama后台进程、上传日志并保存窗口位置
        def _on_main_window_close(event):
            # 立即隐藏窗口
            window.hide()
            QApplication.processEvents()  # 强制处理事件队列，确保窗口立刻消失

            # 停止 Ollama
            try:
                from ai.ollama_manager import ollama_manager
                if ollama_manager.is_running():
                    ollama_manager.stop_ollama()
            except Exception:
                pass

            # 保存窗口位置和大小
            try:
                ws = {
                    'width': window.width(),
                    'height': window.height(),
                    'x': window.x(),
                    'y': window.y(),
                }
                os.makedirs(os.path.dirname(window_settings_path), exist_ok=True)
                with open(window_settings_path, 'w', encoding='utf-8') as f:
                    json.dump(ws, f)
            except Exception:
                pass

            # 上传日志
            try:
                from utils.log_uploader import LogUploader
                uploader = LogUploader()
                uploader.upload_logs()
            except Exception:
                pass

            # 触发静默更新（如果有待更新）
            try:
                from updater.gui_integration import maybe_trigger_update_on_exit
                maybe_trigger_update_on_exit(app_name='Liaoran', source_entry='gui.py')
            except Exception:
                pass

            event.accept()
        window.closeEvent = _on_main_window_close

        # 数据库初始化
        try:
            from data.database import DatabaseManager
            window._db_manager = DatabaseManager()
        except Exception as e:
            print(f"[警告] 数据库初始化失败: {e}")
            traceback.print_exc()

        # AI 模块初始化
        try:
            from ai.ai_module import SmartAIModule
            window._ai_module = SmartAIModule()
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

        # 导入页面（不再导入 login_screen）
        from ui.main_screen import MainScreen
        from ui.workflow_screen import WorkflowScreen
        from ui.system_settings import SystemSettingsScreen
        from ui.developer_tools import DeveloperToolsScreen
        from ui.recycle_bin_screen import DeveloperDataCenterScreen
        from ui.data_management_screen import DataManagementScreen
        from ui.account_screen import AccountScreen

        from PyQt6.QtWidgets import (QInputDialog, QLineEdit, QMessageBox,
                                     QDialog, QVBoxLayout, QHBoxLayout,
                                     QPushButton, QLabel, QProgressBar)
        from PyQt6.QtCore import QThread, pyqtSignal, QTimer
        from PyQt6.QtGui import QShortcut, QKeySequence

        # 创建页面容器
        stacked = QStackedWidget()
        window.setCentralWidget(stacked)

        # 创建页面实例
        main_screen = MainScreen()
        workflow_screen = WorkflowScreen()
        settings_screen = SystemSettingsScreen()
        dev_screen = DeveloperToolsScreen()
        data_center_screen = DeveloperDataCenterScreen()
        data_management_screen = DataManagementScreen()
        account_screen = AccountScreen()

        stacked.addWidget(main_screen)             # index 0
        stacked.addWidget(workflow_screen)         # index 1
        stacked.addWidget(settings_screen)         # index 2
        stacked.addWidget(dev_screen)              # index 3
        stacked.addWidget(data_center_screen)      # index 4
        stacked.addWidget(data_management_screen)  # index 5
        stacked.addWidget(account_screen)          # index 6

        # 当前角色
        current_role = ['']

        # 导航快捷键
        QShortcut(QKeySequence("Ctrl+1"), window, activated=lambda: stacked.setCurrentIndex(0))
        QShortcut(QKeySequence("Ctrl+2"), window, activated=lambda: stacked.setCurrentIndex(1))
        QShortcut(QKeySequence("Ctrl+3"), window, activated=lambda: stacked.setCurrentIndex(2))
        QShortcut(QKeySequence("Ctrl+Q"), window, activated=window.close)

        # 窗口标题动态更新
        def _update_title(index):
            titles = ['主页', '工作流', '系统设置', '开发者工具', '数据中心', '数据管理', '账户管理']
            title = titles[index] if index < len(titles) else ''
            window.setWindowTitle(f"了然 v{config.VERSION} - {title}" if title else f"了然 v{config.VERSION}")

        stacked.currentChanged.connect(_update_title)

        # F12 开发者入口
        def _on_f12_pressed(event):
            if event.key() == Qt.Key.Key_F12:
                event.accept()
                # 弹出密码验证
                password, ok = QInputDialog.getText(
                    window, '开发者验证', '请输入开发者密码：',
                    QLineEdit.EchoMode.Password
                )
                if ok and password and config.verify_developer_password(str(password)):
                    stacked.setCurrentIndex(3)  # 开发者工具页面
                    dev_screen.set_role('DEVELOPER')
                elif ok:
                    QMessageBox.warning(window, '错误', '密码错误')
            else:
                QMainWindow.keyPressEvent(window, event)

        window.keyPressEvent = _on_f12_pressed

        # 启动后先激活验证，通过后显示主界面
        is_developer_mode = [False]

        class ActivationWorker(QThread):
            """异步激活验证线程"""
            result_ready = pyqtSignal(bool, str)  # (success, message)

            def __init__(self, code='', is_reactivate=False):
                super().__init__()
                self.code = code
                self.is_reactivate = is_reactivate

            def run(self):
                try:
                    from utils.activation import activate_with_code, reactivate_device
                    if self.is_reactivate:
                        success, msg = reactivate_device()
                    else:
                        success, msg = activate_with_code(self.code)
                    self.result_ready.emit(success, msg)
                except Exception as e:
                    self.result_ready.emit(False, f'验证出错: {e}')
                finally:
                    self.quit()

        def _check_activation():
            """
            检查激活状态，未激活则弹出激活对话框。
            返回 True 表示可以继续使用（已激活/开发者模式），
            返回 False 表示用户退出，应关闭程序。
            """
            if not getattr(config, 'ACTIVATION_ENABLED', False):
                return True
            if is_developer_mode[0]:
                return True
            try:
                from utils.activation import verify_activation, deactivate, is_activated

                # 先验证已有激活状态
                if is_activated():
                    status, msg, should_show_dialog = verify_activation()

                    if status == 'ok':
                        return True

                    if status == 'upgraded':
                        # 试用转正式成功
                        QMessageBox.information(
                            window, '升级成功',
                            f'您的试用版已升级为正式版！\n正式激活码：{msg}\n'
                            f'感谢您使用了然成绩分析系统！'
                        )
                        return True

                    if status == 'offline_trial':
                        # 试用版离线模式，允许使用
                        return True

                    if status == 'offline_formal':
                        # 正式版离线模式，允许使用
                        return True

                    if status == 'degraded':
                        # 正式版被停用，降级为1天临时试用
                        QMessageBox.warning(
                            window, '激活授权变更',
                            f'{msg}\n\n您的正式激活授权已被取消，系统已临时降级为试用版。\n'
                            f'请在1天内联系客服获取新的激活码。'
                        )
                        return True

                    if status == 'expired':
                        # 试用过期或正式版被停用
                        QMessageBox.warning(window, '激活过期', msg)
                        deactivate()
                        # 继续显示激活对话框

                # 显示激活对话框
                while not is_activated():
                    dialog = QDialog(window)
                    dialog.setWindowTitle('激活验证')
                    dialog.setFixedSize(360, 200)
                    dialog.setStyleSheet("""
                        QDialog {
                            background-color: #1e1e2e;
                            color: #cdd6f4;
                        }
                        QLabel {
                            font-size: 14px;
                            padding: 8px;
                        }
                        QLineEdit {
                            background-color: #313244;
                            color: #cdd6f4;
                            border: 1px solid #45475a;
                            border-radius: 6px;
                            padding: 8px 12px;
                            font-size: 14px;
                        }
                        QPushButton {
                            background-color: #89b4fa;
                            color: #1e1e2e;
                            border: none;
                            border-radius: 6px;
                            padding: 10px 20px;
                            font-size: 14px;
                            font-weight: bold;
                        }
                        QPushButton:disabled {
                            background-color: #45475a;
                            color: #6c7086;
                        }
                    """)
                    layout = QVBoxLayout(dialog)

                    info_label = QLabel('请输入正式激活码（5位大写字母+数字），或点击"试用30天"自动获取试用码')
                    layout.addWidget(info_label)
                    code_input = QLineEdit()
                    code_input.setPlaceholderText('5位正式激活码（大写字母+数字）')
                    code_input.setMaxLength(5)
                    layout.addWidget(code_input)

                    status_label = QLabel('')
                    status_label.setStyleSheet('color: #f9e2af; font-size: 12px; padding: 4px;')
                    layout.addWidget(status_label)

                    # 进度条
                    progress_bar = QProgressBar()
                    progress_bar.setRange(0, 0)  # 无限循环动画
                    progress_bar.setTextVisible(False)
                    progress_bar.setStyleSheet("QProgressBar { border: none; background: #313244; height: 4px; } QProgressBar::chunk { background: #89b4fa; }")
                    progress_bar.hide()
                    layout.addWidget(progress_bar)

                    # 主按钮行：激活 + 试用
                    btn_row = QHBoxLayout()
                    activate_btn = QPushButton('激活')
                    activate_btn.setStyleSheet('background-color: #89b4fa; color: #1e1e2e; border: none; border-radius: 6px; padding: 10px 20px; font-size: 14px; font-weight: bold;')
                    trial_btn = QPushButton('试用30天')
                    trial_btn.setStyleSheet('background-color: #a6e3a1; color: #1e1e2e; border: none; border-radius: 6px; padding: 10px 20px; font-size: 14px; font-weight: bold;')
                    btn_row.addWidget(activate_btn)
                    btn_row.addWidget(trial_btn)
                    layout.addLayout(btn_row)

                    # 辅助按钮行
                    btn_row2 = QHBoxLayout()
                    reactivate_btn = QPushButton('我已激活过')
                    cancel_btn = QPushButton('退出')
                    btn_row2.addWidget(reactivate_btn)
                    btn_row2.addWidget(cancel_btn)
                    layout.addLayout(btn_row2)

                    # 已有账户登录按钮
                    def _do_account_login(parent_dialog):
                        """在激活对话框中登录已有账户"""
                        from utils.user_manager import UserManager
                        username, ok1 = QInputDialog.getText(
                            parent_dialog, '登录', '用户名:')
                        if not ok1 or not username:
                            return
                        password, ok2 = QInputDialog.getText(
                            parent_dialog, '登录', '密码:',
                            QLineEdit.EchoMode.Password)
                        if not ok2 or not password:
                            return
                        um = UserManager()
                        success, msg = um.login(username.strip(), password)
                        if success:
                            result['action'] = 'activated'
                            parent_dialog.accept()
                        else:
                            QMessageBox.warning(parent_dialog, '登录失败', msg)

                    login_btn = QPushButton('已有账户？登录')
                    login_btn.setStyleSheet(
                        'color: #a6adc8; border: none; background: transparent; padding: 8px 16px;'
                    )
                    login_btn.clicked.connect(lambda: _do_account_login(dialog))
                    layout.addWidget(login_btn, alignment=Qt.AlignmentFlag.AlignCenter)

                    result = {'action': None}
                    worker = [None]  # 用列表包裹以便在嵌套函数中修改

                    def _wait_worker_finished():
                        """等待 worker 线程安全结束，防止 QThread Destroyed 警告"""
                        if worker[0] is not None:
                            try:
                                if worker[0].isRunning():
                                    worker[0].quit()
                                    worker[0].wait(3000)
                            except Exception:
                                pass
                    pulse_state = {'count': 0, 'timer': None}  # 脉冲动画状态

                    def _pulse():
                        """激活按钮脉冲动画"""
                        pulse_state['count'] += 1
                        if pulse_state['count'] >= 9999:  # 被停止标记
                            activate_btn.setText('激活')
                            return
                        dots = '.' * (pulse_state['count'] % 4)
                        activate_btn.setText(f'验证中{dots}')
                        if pulse_state['count'] < 60:  # 最多30秒
                            pulse_state['timer'] = QTimer.singleShot(500, _pulse)

                    def _stop_pulse():
                        """停止脉冲动画"""
                        pulse_state['count'] = 9999  # 设置为大于60的值，使 _pulse 停止

                    def on_result_ready(success, msg):
                        progress_bar.hide()
                        activate_btn.setEnabled(True)
                        trial_btn.setEnabled(True)
                        reactivate_btn.setEnabled(True)
                        cancel_btn.setEnabled(True)
                        status_label.setText('')
                        pulse_state['count'] = 0
                        activate_btn.setText('激活')
                        trial_btn.setText('试用30天')
                        if success:
                            _wait_worker_finished()
                            QMessageBox.information(dialog, '成功', msg)
                            result['action'] = 'activated'
                            dialog.accept()
                        else:
                            QMessageBox.warning(dialog, '失败', msg)

                    def _cleanup_old_worker():
                        """清理旧的 worker 线程"""
                        if worker[0] is not None:
                            try:
                                if worker[0].isRunning():
                                    worker[0].quit()
                                    worker[0].wait(2000)
                            except Exception:
                                pass

                    def do_activate():
                        _cleanup_old_worker()
                        code = code_input.text().strip().upper()
                        if not code:
                            QMessageBox.warning(dialog, '提示', '请输入激活码')
                            return
                        progress_bar.show()
                        activate_btn.setEnabled(False)
                        reactivate_btn.setEnabled(False)
                        cancel_btn.setEnabled(False)
                        status_label.setText('正在验证...')
                        # 启动脉冲动画
                        pulse_state['count'] = 0
                        QTimer.singleShot(500, _pulse)
                        w = ActivationWorker(code=code)
                        worker[0] = w
                        w.result_ready.connect(on_result_ready)
                        w.start()

                    def do_trial():
                        """自动分配试用码并激活"""
                        _cleanup_old_worker()
                        progress_bar.show()
                        activate_btn.setEnabled(False)
                        trial_btn.setEnabled(False)
                        reactivate_btn.setEnabled(False)
                        cancel_btn.setEnabled(False)
                        status_label.setText('正在分配试用码...')
                        trial_btn.setText('分配中...')

                        def _on_trial_result(success, trial_code, msg):
                            progress_bar.hide()
                            activate_btn.setEnabled(True)
                            trial_btn.setEnabled(True)
                            reactivate_btn.setEnabled(True)
                            cancel_btn.setEnabled(True)
                            status_label.setText('')
                            trial_btn.setText('试用30天')
                            if success:
                                _wait_worker_finished()
                                QMessageBox.information(
                                    dialog, '试用激活成功',
                                    f'{msg}\n\n试用期间部分高级功能（如AI评价）可能受限。'
                                )
                                result['action'] = 'activated'
                                dialog.accept()
                            else:
                                QMessageBox.warning(dialog, '试用激活失败', msg)

                        def _run_trial():
                            try:
                                from utils.activation import auto_assign_trial_code
                                s, c, m = auto_assign_trial_code()
                                _on_trial_result(s, c, m)
                            except Exception as e:
                                _on_trial_result(False, '', f'试用码分配失败: {type(e).__name__}')

                        # 在后台线程中执行，避免阻塞UI
                        from PyQt6.QtCore import QThread

                        class TrialWorker(QThread):
                            result = pyqtSignal(bool, str, str)

                            def run(self):
                                try:
                                    from utils.activation import auto_assign_trial_code
                                    s, c, m = auto_assign_trial_code()
                                    self.result.emit(s, c, m)
                                except Exception as e:
                                    self.result.emit(False, '', f'试用码分配失败: {type(e).__name__}')

                        tw = TrialWorker()
                        worker[0] = tw
                        tw.result.connect(_on_trial_result)
                        tw.start()

                    def do_reactivate():
                        _cleanup_old_worker()
                        progress_bar.show()
                        activate_btn.setEnabled(False)
                        trial_btn.setEnabled(False)
                        reactivate_btn.setEnabled(False)
                        cancel_btn.setEnabled(False)
                        status_label.setText('正在验证...')
                        # 启动脉冲动画
                        pulse_state['count'] = 0
                        QTimer.singleShot(500, _pulse)
                        w = ActivationWorker(is_reactivate=True)
                        worker[0] = w
                        w.result_ready.connect(on_result_ready)
                        w.start()

                    # F12 进入开发者模式（激活对话框中也支持）
                    def _dialog_key(event):
                        if event.key() == Qt.Key.Key_F12:
                            event.accept()
                            password, ok = QInputDialog.getText(
                                dialog, '开发者验证', '请输入开发者密码：',
                                QLineEdit.EchoMode.Password
                            )
                            if ok and password and config.verify_developer_password(str(password)):
                                is_developer_mode[0] = True
                                QMessageBox.information(dialog, '成功', '已切换到开发者模式')
                                result['action'] = 'dev_mode'
                                dialog.accept()
                            elif ok:
                                QMessageBox.warning(dialog, '错误', '密码错误')
                        else:
                            QDialog.keyPressEvent(dialog, event)

                    dialog.keyPressEvent = _dialog_key

                    activate_btn.clicked.connect(do_activate)
                    trial_btn.clicked.connect(do_trial)
                    reactivate_btn.clicked.connect(do_reactivate)
                    cancel_btn.clicked.connect(dialog.reject)

                    # 对话框关闭时清理线程
                    dialog.finished.connect(_wait_worker_finished)

                    dialog.exec()

                    if result['action'] == 'activated' or result['action'] == 'dev_mode':
                        return True
                    # 用户退出或未激活，关闭程序
                    return False
            except Exception as e:
                print(f"[警告] 激活检查失败: {e}")
                return True  # 激活系统出错时不阻止使用

        def _check_for_updates():
            """启动时异步检查更新"""
            try:
                from updater.gui_integration import check_update_on_startup
                checker = check_update_on_startup(
                    parent_widget=window,
                    current_version=config.VERSION,
                    version_urls=VERSION_URLS,
                    app_name='Liaoran',
                    display_name='了然成绩分析系统',
                )
                if checker is not None:
                    window._update_checker = checker
            except Exception as e:
                # 更新检查失败不影响主程序运行
                pass

        def _check_mandatory_notifications(parent):
            """检查并显示未读的强制通知
            
            强制通知需要满足：
            1. 停留至少5秒
            2. 滚动到最底端
            3. 勾选"我已认真阅读上述文本，并认可相关通知"
            4. 点击确认按钮
            """
            try:
                from utils.user_manager import UserManager
                um = UserManager()
                if not um.is_logged_in:
                    return
                
                mandatory = um.get_mandatory_notifications()
                if not mandatory:
                    return
                
                # 获取所有消息的完整列表以找到正确的索引
                all_msgs = um.get_messages()
                
                # 逐条显示强制通知
                for msg in mandatory:
                    _show_mandatory_notification_dialog(parent, um, msg, all_msgs)
                    
            except Exception as e:
                # 强制通知检查失败不影响主程序运行
                pass

        def _show_mandatory_notification_dialog(parent, um, msg, all_msgs):
            """显示单条强制通知对话框"""
            from PyQt6.QtWidgets import (
                QDialog, QVBoxLayout, QHBoxLayout, QTextBrowser,
                QPushButton, QCheckBox, QLabel,
            )
            from PyQt6.QtCore import Qt, QTimer
            
            # 找到消息在列表中的索引
            msg_index = -1
            for i, m in enumerate(all_msgs):
                if m.get('sent_at') == msg.get('sent_at') and m.get('text') == msg.get('text'):
                    msg_index = i
                    break
            
            dialog = QDialog(parent)
            dialog.setWindowTitle('重要通知')
            dialog.setModal(True)
            dialog.setWindowFlags(
                dialog.windowFlags() | Qt.WindowType.WindowStaysOnTopHint
            )
            dialog.resize(650, 550)
            # 禁用关闭按钮
            dialog.setWindowFlag(Qt.WindowType.WindowCloseButtonHint, False)
            
            layout = QVBoxLayout(dialog)
            layout.setSpacing(12)
            layout.setContentsMargins(24, 24, 24, 24)
            
            # 标题
            title_label = QLabel('🔔 重要通知')
            title_label.setStyleSheet('font-size: 18px; font-weight: bold; color: #f38ba8;')
            title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(title_label)
            
            # 时间
            time = msg.get('sent_at', '')[:19].replace('T', ' ')
            target = msg.get('target', '')
            time_label = QLabel(f'发布时间: {time} | 接收对象: {target}')
            time_label.setStyleSheet('font-size: 12px; color: #89b4fa;')
            time_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(time_label)
            
            # 通知内容
            browser = QTextBrowser()
            browser.setOpenExternalLinks(True)
            browser.setStyleSheet('''
                QTextBrowser {
                    background-color: #1e1e2e;
                    border: 1px solid #313244;
                    border-radius: 8px;
                    padding: 12px;
                    color: #cdd6f4;
                    font-size: 13px;
                }
            ''')
            
            # 构建 HTML 内容
            text = msg.get('text', '')
            html_parts = [
                f'<div style="color:#cdd6f4; white-space:pre-wrap; font-size:13px; line-height:1.6;">{text}</div>'
            ]
            
            # 插入图片
            images = msg.get('images', [])
            for img in images:
                img_data = img.get('data', '')
                if img_data:
                    html_parts.append(
                        f'<div style="margin-top:12px;">'
                        f'<img src="data:image;base64,{img_data}" style="max-width:100%; border-radius:6px;" />'
                        f'</div>'
                    )
            
            browser.setHtml(''.join(html_parts))
            layout.addWidget(browser, 1)  # stretch=1
            
            # 状态提示
            status_label = QLabel('请仔细阅读以上内容...')
            status_label.setStyleSheet('font-size: 12px; color: #a6adc8;')
            status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(status_label)
            
            # 确认复选框
            confirm_check = QCheckBox('我已认真阅读上述文本，并认可相关通知')
            confirm_check.setStyleSheet('''
                QCheckBox {
                    color: #cdd6f4;
                    font-size: 13px;
                    padding: 4px 0;
                }
                QCheckBox::indicator {
                    width: 16px;
                    height: 16px;
                    border-radius: 3px;
                    border: 1px solid #6c7086;
                }
                QCheckBox::indicator:checked {
                    background-color: #a6e3a1;
                    border: 1px solid #a6e3a1;
                }
            ''')
            confirm_check.setEnabled(False)  # 初始禁用，等条件满足后启用
            layout.addWidget(confirm_check)
            
            # 确认按钮
            confirm_btn = QPushButton('确认并继续')
            confirm_btn.setEnabled(False)
            confirm_btn.setStyleSheet('''
                QPushButton {
                    background-color: #a6e3a1;
                    color: #1e1e2e;
                    border: none;
                    border-radius: 8px;
                    padding: 12px;
                    font-size: 14px;
                    font-weight: bold;
                }
                QPushButton:disabled {
                    background-color: #45475a;
                    color: #6c7086;
                }
                QPushButton:hover:!disabled {
                    background-color: #94d88f;
                }
            ''')
            layout.addWidget(confirm_btn)
            
            # 状态跟踪
            state = {
                'seconds_passed': 0,
                'scrolled_to_bottom': False,
            }
            
            MIN_SECONDS = 5
            
            def update_confirm_button():
                """更新确认按钮状态"""
                can_confirm = (
                    state['seconds_passed'] >= MIN_SECONDS
                    and state['scrolled_to_bottom']
                    and confirm_check.isChecked()
                )
                confirm_btn.setEnabled(can_confirm)
            
            def on_checkbox_toggled(checked):
                update_confirm_button()
            
            confirm_check.toggled.connect(on_checkbox_toggled)
            
            # 5秒计时器
            timer = QTimer(dialog)
            timer.setInterval(1000)  # 每秒更新
            
            def on_tick():
                state['seconds_passed'] += 1
                remaining = MIN_SECONDS - state['seconds_passed']
                if remaining > 0:
                    status_label.setText(f'请仔细阅读（剩余 {remaining} 秒...）')
                else:
                    if state['scrolled_to_bottom']:
                        status_label.setText('请勾选确认框后点击继续')
                        confirm_check.setEnabled(True)
                    else:
                        status_label.setText('请滚动到底部阅读全部内容')
                update_confirm_button()
                
                if state['seconds_passed'] >= MIN_SECONDS:
                    timer.stop()
            
            timer.timeout.connect(on_tick)
            timer.start()
            
            # 检查滚动到底部
            def check_scroll_position():
                scrollbar = browser.verticalScrollBar()
                if scrollbar.value() >= scrollbar.maximum() - 5:
                    if not state['scrolled_to_bottom']:
                        state['scrolled_to_bottom'] = True
                        if state['seconds_passed'] >= MIN_SECONDS:
                            status_label.setText('请勾选确认框后点击继续')
                            confirm_check.setEnabled(True)
                        update_confirm_button()
            
            browser.verticalScrollBar().valueChanged.connect(lambda _: check_scroll_position())
            
            # 初始检查（如果内容很短不需要滚动）
            QTimer.singleShot(100, check_scroll_position)
            
            # 确认按钮点击
            def on_confirm():
                # 标记为已读
                if msg_index >= 0:
                    um.mark_notification_read(msg_index)
                dialog.accept()
            
            confirm_btn.clicked.connect(on_confirm)
            
            # 禁止通过 Esc 键关闭
            dialog.exec()

        def _on_window_shown():
            """窗口显示后的初始化"""
            main_screen.on_enter()

        # 连接导航信号到子页面
        def go_workflow():
            workflow_screen.set_role(current_role[0])
            stacked.setCurrentIndex(1)

        def go_settings(x):
            stacked.setCurrentIndex(2)

        def go_developer(x):
            stacked.setCurrentIndex(3)

        def go_data_center():
            data_center_screen.set_role(current_role[0])
            stacked.setCurrentIndex(4)

        def go_data_management():
            data_management_screen.set_role(current_role[0])
            stacked.setCurrentIndex(5)

        def go_account():
            account_screen.on_enter()
            stacked.setCurrentIndex(6)

        account_screen.login_status_changed.connect(
            lambda logged_in: main_screen._login_btn.setText('账户管理' if logged_in else '登录 / 注册')
        )

        main_screen.navigate_to_workflow.connect(go_workflow)
        main_screen.navigate_to_settings.connect(go_settings)
        main_screen.navigate_to_developer.connect(go_developer)
        main_screen.navigate_to_data_management.connect(go_data_management)
        main_screen.navigate_to_recycle_bin.connect(go_data_center)
        main_screen.navigate_to_account.connect(go_account)

        # 子页面返回信号 -> 回到主界面
        workflow_screen.go_back.connect(lambda: stacked.setCurrentIndex(0))
        settings_screen.go_back.connect(lambda: stacked.setCurrentIndex(0))
        dev_screen.go_back.connect(lambda: stacked.setCurrentIndex(0))
        data_center_screen.go_back.connect(lambda: stacked.setCurrentIndex(0))
        data_management_screen.go_back.connect(lambda: stacked.setCurrentIndex(0))
        account_screen.go_back.connect(lambda: stacked.setCurrentIndex(0))

        # 设置窗口图标
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'icon.ico')
        if os.path.exists(icon_path):
            from PyQt6.QtGui import QIcon
            window.setWindowIcon(QIcon(icon_path))
            app.setWindowIcon(QIcon(icon_path))

        # 初始化完成，先激活验证，通过后显示主窗口
        def show_main_window():
            splash.close()  # 强制关闭 splash，避免遮挡激活对话框
            # 先完成激活验证，未通过则退出
            if not _check_activation():
                app.quit()
                return
            # 激活成功后才检查更新
            _check_for_updates()
            # 激活通过后，检查 Ollama 权限（试用版禁用 Ollama）
            try:
                from utils import activation
                if not activation.is_ollama_allowed():
                    config.OLLAMA_ENABLED = False
            except Exception:
                pass

            # 新手引导（首次运行时弹出）
            try:
                from ui.first_run_guide import is_first_run, FirstRunGuideDialog, mark_guide_shown
                if is_first_run():
                    guide = FirstRunGuideDialog(parent=window)
                    guide.exec()
                    mark_guide_shown()
            except Exception:
                pass

            # 检查强制通知（必须确认后才能使用主界面）
            try:
                _check_mandatory_notifications(window)
            except Exception:
                pass

            window.show()
            window.raise_()
            window.activateWindow()
            # 窗口显示后执行初始化
            _on_window_shown()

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
