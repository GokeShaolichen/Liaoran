# -*- coding: utf-8 -*-
"""账户管理界面"""

import os
import sys

from PyQt6.QtCore import Qt, pyqtSignal, QThread
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QDialog, QMessageBox, QFormLayout, QTextEdit,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame
)

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.font_helpers import (
    BG_PRIMARY, BG_CARD, BG_SECONDARY, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, TEXT_MUTED, SUCCESS, WARNING, ERROR, DANGER,
    BORDER, RADIUS_SM, RADIUS_MD, RADIUS_LG,
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    create_card, create_section_header, create_divider,
    SPACING_SM, SPACING_MD, SPACING_LG, SPACING_XL,
)


class AccountScreen(QWidget):
    """账户管理界面"""

    go_back = pyqtSignal()
    login_status_changed = pyqtSignal(bool)  # True=已登录, False=已退出

    def __init__(self):
        super().__init__()
        self._user_manager = None
        self._init_ui()

    def _get_user_manager(self):
        """延迟加载 UserManager"""
        if self._user_manager is None:
            from utils.user_manager import UserManager
            self._user_manager = UserManager()
        return self._user_manager

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(SPACING_LG)

        # 顶部栏
        top_bar = QHBoxLayout()
        back_btn = create_button('← 返回', bg_color='transparent',
                                   text_color=TEXT_SECONDARY, font_size=14)
        back_btn.clicked.connect(self.go_back.emit)
        top_bar.addWidget(back_btn)
        top_bar.addWidget(create_label('账户管理', size=18, bold=True))
        top_bar.addStretch()
        layout.addLayout(top_bar)

        # 内容区（动态切换登录/账户信息）
        self._content_widget = QWidget()
        self._content_layout = QVBoxLayout(self._content_widget)
        self._content_layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._content_widget)

        layout.addStretch()

        # 初始显示
        self._refresh()

    def on_enter(self):
        """每次进入时刷新"""
        self._refresh()

    def _clear_content(self):
        """清空内容区"""
        while self._content_layout.count():
            item = self._content_layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
            elif item.layout():
                self._clear_layout(item.layout())

    def _clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _refresh(self):
        """刷新显示状态"""
        self._clear_content()
        um = self._get_user_manager()

        if um.is_logged_in:
            self._show_account_info()
        else:
            self._show_login_form()

    def _show_login_form(self):
        """显示登录/注册表单"""
        card = create_card()
        form_layout = card.layout()
        form_layout.setSpacing(SPACING_MD)

        # 提示
        form_layout.addWidget(create_label(
            '使用正式版激活码后可注册账户，享受多设备同步、功能反馈等服务。',
            size=12, color=TEXT_MUTED
        ))
        form_layout.addSpacing(SPACING_SM)

        # 登录区
        form_layout.addWidget(create_label('登录', size=16, bold=True))

        login_form = QFormLayout()
        login_form.setSpacing(SPACING_MD)

        self._login_username = QLineEdit()
        self._login_username.setPlaceholderText('用户名')
        login_form.addRow('用户名:', self._login_username)

        self._login_password = QLineEdit()
        self._login_password.setPlaceholderText('密码')
        self._login_password.setEchoMode(QLineEdit.EchoMode.Password)
        login_form.addRow('密码:', self._login_password)

        form_layout.addLayout(login_form)

        btn_row = QHBoxLayout()
        login_btn = create_button('登录', bg_color=ACCENT, text_color='white',
                                     font_size=14, height=38)
        login_btn.clicked.connect(self._do_login)
        btn_row.addWidget(login_btn)

        register_btn = create_button('注册新账户', bg_color=BG_SECONDARY,
                                        text_color=TEXT_PRIMARY, font_size=14, height=38)
        register_btn.clicked.connect(self._do_register)
        btn_row.addWidget(register_btn)

        btn_row.addStretch()
        form_layout.addLayout(btn_row)

        form_layout.addSpacing(SPACING_XL)

        # 分隔线
        form_layout.addWidget(create_divider())
        form_layout.addSpacing(SPACING_MD)

        # 提示
        form_layout.addWidget(create_label(
            '登录/注册需联网进行。账户数据存储在加密远程仓库中。',
            size=11, color=TEXT_MUTED
        ))

        self._content_layout.addWidget(card)

    def _show_account_info(self):
        """显示已登录账户信息"""
        um = self._get_user_manager()
        user = um.current_user

        # 用户信息卡
        info_card = create_card()
        info_layout = info_card.layout()
        info_layout.setSpacing(SPACING_SM)

        # 用户名和显示名
        display_name = user.get('display_name', user['username'])
        info_layout.addWidget(create_label(
            f'{display_name}', size=20, bold=True
        ))
        info_layout.addWidget(create_label(
            f'@{user["username"]}', size=13, color=TEXT_MUTED
        ))

        # 激活状态
        from utils.activation import is_activated
        if is_activated():
            info_layout.addWidget(create_label(
                '正式版已激活', size=12, color=SUCCESS
            ))

        self._content_layout.addWidget(info_card)

        # 功能菜单
        menu_card = create_card()
        menu_layout = menu_card.layout()
        menu_layout.setSpacing(0)

        # 检查未读消息数量
        um = self._get_user_manager()
        unread_info = um.get_unread_info_count() if um.is_logged_in else 0
        unread_notif = um.get_unread_notification_count() if um.is_logged_in else 0

        menu_items = [
            ('📷  设置头像', self._dialog_set_avatar),
            ('📝  修改密码', self._dialog_change_password),
            ('✏️  修改用户名', self._dialog_change_name),
            ('🔐  修改密保问题', self._dialog_change_security),
            ('📱  设备管理', self._dialog_device_manage),
            ('💬  功能反馈', self._dialog_feedback),
        ]

        # 信息菜单项（始终显示，有未读时标数量）
        if unread_info > 0:
            menu_items.append((f'ℹ️  开发者信息 ({unread_info}条未读)', self._dialog_info_messages))
        else:
            menu_items.append(('ℹ️  开发者信息', self._dialog_info_messages))

        # 通知菜单项（始终显示，有未读时标数量）
        if unread_notif > 0:
            menu_items.append((f'🔔  通知 ({unread_notif}条未读)', self._dialog_notifications))
        else:
            menu_items.append(('🔔  通知', self._dialog_notifications))

        for label_text, callback in menu_items:
            btn = QPushButton(label_text)
            btn.setStyleSheet(
                f'QPushButton {{'
                f'  background-color: transparent; border: none; '
                f'  color: {TEXT_PRIMARY}; padding: 12px 16px; '
                f'  text-align: left; font-size: 14px; '
                f'  border-bottom: 1px solid {BORDER};'
                f'}}'
                f'QPushButton:hover {{'
                f'  background-color: {BG_SECONDARY};'
                f'}}'
            )
            btn.clicked.connect(callback)
            menu_layout.addWidget(btn)

        # 退出登录按钮
        logout_btn = QPushButton('退出登录')
        logout_btn.setStyleSheet(
            'QPushButton { background-color: #f38ba8; color: #1e1e2e; border: none; '
            'border-radius: 8px; padding: 12px; font-size: 14px; font-weight: bold; }'
        )
        logout_btn.clicked.connect(self._do_logout)
        menu_layout.addWidget(logout_btn)

        self._content_layout.addWidget(menu_card)
        self._content_layout.addStretch()

    # ---- 操作方法 ----

    def _do_login(self):
        username = self._login_username.text().strip()
        password = self._login_password.text()

        if not username or not password:
            QMessageBox.warning(self, '提示', '请输入用户名和密码')
            return

        success, msg = self._get_user_manager().login(username, password)
        if success:
            self._refresh()
            self.login_status_changed.emit(True)
        else:
            QMessageBox.warning(self, '登录失败', msg)

    def _do_register(self):
        """弹出注册对话框"""
        dialog = QDialog(self)
        dialog.setWindowTitle('注册新账户')
        dialog.setFixedSize(440, 520)
        dialog.setWindowFlags(dialog.windowFlags() & ~Qt.WindowType.WindowContextHelpButtonHint)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        layout.addWidget(create_label('注册新账户', size=16, bold=True))
        layout.addWidget(create_label(
            '注册需使用正式版激活码。请确保已在本设备激活正式版。',
            size=12, color=TEXT_MUTED
        ))

        form = QFormLayout()
        form.setSpacing(10)

        username_input = QLineEdit()
        username_input.setPlaceholderText('4-20字符，字母数字下划线')
        form.addRow('用户名:', username_input)

        pwd_input = QLineEdit()
        pwd_input.setPlaceholderText('8-64字符')
        pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow('密码:', pwd_input)

        pwd2_input = QLineEdit()
        pwd2_input.setPlaceholderText('再次输入密码')
        pwd2_input.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow('确认密码:', pwd2_input)

        display_input = QLineEdit()
        display_input.setPlaceholderText('显示名称（可选）')
        form.addRow('显示名称:', display_input)

        sq_input = QLineEdit()
        sq_input.setPlaceholderText('自定义密保问题（如：你的宠物叫什么？）')
        form.addRow('密保问题:', sq_input)

        answer_input = QLineEdit()
        answer_input.setPlaceholderText('密保答案（4-200字符）')
        form.addRow('密保答案:', answer_input)

        kw_label = create_label('关键词（2-5个，用逗号分隔，答案中需包含这些词）', size=11, color=TEXT_MUTED)
        form.addRow('', kw_label)

        kw_input = QLineEdit()
        kw_input.setPlaceholderText('如：小花,猫,橘色')
        form.addRow('关键词:', kw_input)

        layout.addLayout(form)

        # 按钮
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton('取消')
        cancel_btn.clicked.connect(dialog.reject)
        btn_row.addWidget(cancel_btn)

        reg_btn = QPushButton('注册')
        reg_btn.setStyleSheet(f'background-color: {ACCENT}; color: white; border: none; border-radius: {RADIUS_MD}px; padding: 8px 20px; font-weight: bold;')
        reg_btn.clicked.connect(dialog.accept)
        btn_row.addWidget(reg_btn)

        layout.addLayout(btn_row)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            username = username_input.text().strip()
            pwd = pwd_input.text()
            pwd2 = pwd2_input.text()
            display = display_input.text().strip()
            sq = sq_input.text().strip()
            answer = answer_input.text().strip()
            kw_str = kw_input.text().strip()
            keywords = [k.strip() for k in kw_str.split(',') if k.strip()]

            # 验证
            if pwd != pwd2:
                QMessageBox.warning(self, '错误', '两次输入的密码不一致')
                return

            um = self._get_user_manager()
            success, msg = um.register(
                username=username,
                password=pwd,
                display_name=display,
                activation_code='',
                security_question=sq,
                answer=answer,
                answer_keywords=keywords,
            )
            if success:
                self._refresh()
                QMessageBox.information(self, '成功', msg)
            else:
                QMessageBox.warning(self, '注册失败', msg)

    def _do_logout(self):
        reply = QMessageBox.question(self, '退出登录', '确定要退出登录吗？',
                                      QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self._get_user_manager().logout()
            self._refresh()
            self.login_status_changed.emit(False)

    def _dialog_change_password(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('修改密码')
        dialog.setFixedSize(360, 200)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        form = QFormLayout()
        old_pwd = QLineEdit()
        old_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow('原密码:', old_pwd)

        new_pwd = QLineEdit()
        new_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow('新密码:', new_pwd)

        layout.addLayout(form)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel = QPushButton('取消')
        cancel.clicked.connect(dialog.reject)
        btn_row.addWidget(cancel)
        ok = QPushButton('确定')
        ok.clicked.connect(dialog.accept)
        ok.setStyleSheet(f'background-color: {ACCENT}; color: white; border: none; border-radius: {RADIUS_MD}px; padding: 6px 16px;')
        btn_row.addWidget(ok)
        layout.addLayout(btn_row)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            s, m = self._get_user_manager().change_password(old_pwd.text(), new_pwd.text())
            if s:
                QMessageBox.information(self, '成功', m)
            else:
                QMessageBox.warning(self, '失败', m)

    def _dialog_change_name(self):
        um = self._get_user_manager()
        name, ok = QMessageBox.getText(self, '修改显示名称', '新的显示名称:',
                                         text=um.current_user.get('display_name', ''))
        if ok:
            s, m = um.change_display_name(name.strip())
            if s:
                self._refresh()
                QMessageBox.information(self, '成功', m)
            else:
                QMessageBox.warning(self, '失败', m)

    def _dialog_change_security(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('修改密保问题')
        dialog.setFixedSize(420, 300)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        form = QFormLayout()
        form.setSpacing(10)

        sq = QLineEdit()
        sq.setPlaceholderText('自定义密保问题')
        form.addRow('密保问题:', sq)

        answer = QLineEdit()
        answer.setPlaceholderText('密保答案')
        form.addRow('密保答案:', answer)

        kw = QLineEdit()
        kw.setPlaceholderText('关键词（逗号分隔，2-5个）')
        form.addRow('关键词:', kw)

        layout.addWidget(create_label(
            '关键词是你答案中的关键词汇，验证时需要提供这些关键词。'
            '答案中必须包含这些关键词才能通过验证。',
            size=11, color=TEXT_MUTED
        ))

        layout.addLayout(form)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel = QPushButton('取消')
        cancel.clicked.connect(dialog.reject)
        btn_row.addWidget(cancel)
        ok = QPushButton('确定')
        ok.clicked.connect(dialog.accept)
        ok.setStyleSheet(f'background-color: {ACCENT}; color: white; border: none; border-radius: {RADIUS_MD}px; padding: 6px 16px;')
        btn_row.addWidget(ok)
        layout.addLayout(btn_row)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            keywords = [k.strip() for k in kw.text().split(',') if k.strip()]
            s, m = self._get_user_manager().set_security_question(
                sq.text().strip(), answer.text().strip(), keywords)
            if s:
                QMessageBox.information(self, '成功', m)
            else:
                QMessageBox.warning(self, '失败', m)

    def _dialog_device_manage(self):
        devices = self._get_user_manager().get_devices()

        dialog = QDialog(self)
        dialog.setWindowTitle('设备管理')
        dialog.setFixedSize(500, 300)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        layout.addWidget(create_label(
            '已登录设备列表。可以退出其他设备的登录。',
            size=12, color=TEXT_MUTED
        ))

        table = QTableWidget(len(devices), 3)
        table.setHorizontalHeaderLabels(['设备名称', '最后活跃', '操作'])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)

        from utils.activation import _get_device_fingerprint
        current_fp = _get_device_fingerprint()

        for i, dev in enumerate(devices):
            table.setItem(i, 0, QTableWidgetItem(dev.get('name', '未知')))
            table.setItem(i, 1, QTableWidgetItem(
                dev.get('last_active', '')[:19].replace('T', ' ')))

            if dev.get('fingerprint') == current_fp:
                btn = QPushButton('当前设备')
                btn.setEnabled(False)
            else:
                btn = QPushButton('退出')
                fp = dev.get('fingerprint', '')
                btn.clicked.connect(lambda checked, f=fp: self._logout_device(f, dialog))
            table.setCellWidget(i, 2, btn)

        layout.addWidget(table)

        close_btn = QPushButton('关闭')
        close_btn.clicked.connect(dialog.accept)
        layout.addWidget(close_btn, 0, Qt.AlignmentFlag.AlignRight)

        dialog.exec()

    def _logout_device(self, fingerprint, parent_dialog):
        # 需要密码验证
        pwd, ok = QMessageBox.getText(parent_dialog, '验证', '请输入密码以确认退出其他设备:',
                                        echo=QLineEdit.EchoMode.Password)
        if ok:
            s, m = self._get_user_manager().logout_device(fingerprint, pwd)
            if s:
                parent_dialog.accept()
                self._dialog_device_manage()  # 刷新列表
                QMessageBox.information(self, '成功', m)
            else:
                QMessageBox.warning(self, '失败', m)

    def _dialog_feedback(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('功能反馈')
        dialog.setFixedSize(440, 320)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        layout.addWidget(create_label('提交您的建议或反馈', size=14, bold=True))

        text = QTextEdit()
        text.setPlaceholderText('请输入您的建议或反馈内容（5-1000字符）...')
        layout.addWidget(text)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        cancel = QPushButton('取消')
        cancel.clicked.connect(dialog.reject)
        btn_row.addWidget(cancel)
        submit = QPushButton('提交')
        submit.setStyleSheet(f'background-color: {ACCENT}; color: white; border: none; border-radius: {RADIUS_MD}px; padding: 6px 16px;')
        submit.clicked.connect(dialog.accept)
        btn_row.addWidget(submit)
        layout.addLayout(btn_row)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            s, m = self._get_user_manager().submit_feedback(text.toPlainText().strip())
            if s:
                QMessageBox.information(self, '成功', m)
            else:
                QMessageBox.warning(self, '失败', m)

    def _dialog_set_avatar(self):
        """设置用户头像"""
        from PyQt6.QtWidgets import QFileDialog

        path, _ = QFileDialog.getOpenFileName(
            self, '选择头像图片',
            '', '图片文件 (*.png *.jpg *.jpeg *.gif *.bmp)'
        )
        if path:
            s, m = self._get_user_manager().set_avatar(path)
            if s:
                self._refresh()
                QMessageBox.information(self, '成功', m)
            else:
                QMessageBox.warning(self, '失败', m)

    def _dialog_info_messages(self):
        """查看开发者信息类消息"""
        from PyQt6.QtWidgets import QDialog, QVBoxLayout, QTextBrowser, QPushButton, QHBoxLayout
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QTextDocument, QPixmap
        import base64
        import io

        messages = self._get_user_manager().get_info_messages()

        dialog = QDialog(self)
        dialog.setWindowTitle('开发者信息')
        dialog.resize(550, 450)

        layout = QVBoxLayout(dialog)

        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        if not messages:
            browser.setPlainText('暂无信息')
        else:
            html_parts = []
            for i, msg in enumerate(reversed(messages)):
                time = msg.get('sent_at', '')[:19].replace('T', ' ')
                text = msg.get('text', '')
                target = msg.get('target', '')
                unread_tag = '' if msg.get('read', False) else ' <span style="color:#f38ba8;">[未读]</span>'
                
                html_parts.append(
                    f'<div style="margin-bottom:16px; padding-bottom:12px; border-bottom:1px solid #313244;">'
                    f'<div style="color:#89b4fa; font-size:12px; margin-bottom:4px;">'
                    f'[{time}] {target}{unread_tag}'
                    f'</div>'
                    f'<div style="color:#cdd6f4; white-space:pre-wrap; font-size:13px;">{text}</div>'
                )
                
                # 插入图片
                images = msg.get('images', [])
                for img in images:
                    img_data = img.get('data', '')
                    if img_data:
                        html_parts.append(
                            f'<div style="margin-top:8px;">'
                            f'<img src="data:image;base64,{img_data}" style="max-width:100%; border-radius:6px;" />'
                            f'</div>'
                        )
                
                html_parts.append('</div>')
            
            browser.setHtml(''.join(html_parts))
        layout.addWidget(browser)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton('关闭')
        close_btn.clicked.connect(dialog.accept)
        btn_row.addWidget(close_btn)

        clear_btn = QPushButton('全部已读')
        clear_btn.clicked.connect(lambda: (
            self._get_user_manager().mark_all_info_read(),
            dialog.accept(),
            self._refresh()
        ))
        btn_row.addWidget(clear_btn)
        layout.addLayout(btn_row)

        dialog.exec()

    def _dialog_notifications(self):
        """查看通知类消息（普通通知和强制通知）"""
        from PyQt6.QtWidgets import (
            QDialog, QVBoxLayout, QTextBrowser, QPushButton, QHBoxLayout,
            QCheckBox, QLabel,
        )
        from PyQt6.QtCore import Qt, QTimer
        from PyQt6.QtGui import QTextDocument

        um = self._get_user_manager()
        notifications = um.get_notifications()

        dialog = QDialog(self)
        dialog.setWindowTitle('通知')
        dialog.resize(600, 500)

        layout = QVBoxLayout(dialog)

        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        if not notifications:
            browser.setPlainText('暂无通知')
        else:
            html_parts = []
            for i, msg in enumerate(reversed(notifications)):
                time = msg.get('sent_at', '')[:19].replace('T', ' ')
                text = msg.get('text', '')
                target = msg.get('target', '')
                subtype = msg.get('subtype', 'regular')
                is_mandatory = subtype == 'mandatory'
                unread_tag = '' if msg.get('read', False) else ' <span style="color:#f38ba8;">[未读]</span>'
                type_tag = (
                    f' <span style="background:#f38ba8;color:#1e1e2e;padding:2px 6px;border-radius:4px;font-size:11px;">强制</span>'
                    if is_mandatory else
                    f' <span style="background:#89b4fa;color:#1e1e2e;padding:2px 6px;border-radius:4px;font-size:11px;">普通</span>'
                )
                
                html_parts.append(
                    f'<div style="margin-bottom:16px; padding-bottom:12px; border-bottom:1px solid #313244;">'
                    f'<div style="color:#89b4fa; font-size:12px; margin-bottom:4px;">'
                    f'[{time}] {target}{type_tag}{unread_tag}'
                    f'</div>'
                    f'<div style="color:#cdd6f4; white-space:pre-wrap; font-size:13px;">{text}</div>'
                )
                
                # 插入图片
                images = msg.get('images', [])
                for img in images:
                    img_data = img.get('data', '')
                    if img_data:
                        html_parts.append(
                            f'<div style="margin-top:8px;">'
                            f'<img src="data:image;base64,{img_data}" style="max-width:100%; border-radius:6px;" />'
                            f'</div>'
                        )
                
                html_parts.append('</div>')
            
            browser.setHtml(''.join(html_parts))
        layout.addWidget(browser)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        close_btn = QPushButton('关闭')
        close_btn.clicked.connect(dialog.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

        dialog.exec()
