# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
登录界面 - PyQt6 现代化设计
"""

import sys
import os
import re
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox,
    QFrame, QSizePolicy,
    QDialog, QTextBrowser
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCursor

import config
from utils.font_helpers import (
    create_chinese_label as create_label,
    create_chinese_button as create_button,
    BG_PRIMARY, BG_SECONDARY, BG_CARD, ACCENT, ACCENT_LIGHT,
    TEXT_PRIMARY, TEXT_SECONDARY, BORDER,
    RADIUS_SM, RADIUS_MD, RADIUS_LG,
    SPACING_XS, SPACING_SM, SPACING_MD, SPACING_LG
)


class RoleCard(QFrame):
    """角色选择卡片 - 自定义 QWidget"""

    clicked = pyqtSignal(str)  # 发射 role_key

    def __init__(self, role_key='', role_name='', role_desc='', parent=None):
        super().__init__(parent)
        self.role_key = role_key
        self.role_name = role_name
        self.role_desc = role_desc
        self._is_selected = False

        self.setMinimumSize(140, 52)
        self.setMaximumSize(200, 80)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._apply_default_style()

        # 内部布局
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(4)

        # 角色名
        self.name_label = QLabel(role_name)
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_label.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 13px; font-weight: bold; "
            f"background: transparent; border: none;"
        )
        layout.addWidget(self.name_label)

        # 角色描述（截取简短描述）
        short_desc = role_desc.split('\uff1a')[-1] if '\uff1a' in role_desc else role_desc
        self.desc_label = QLabel(short_desc)
        self.desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.desc_label.setWordWrap(True)
        self.desc_label.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 9px; "
            f"background: transparent; border: none;"
        )
        layout.addWidget(self.desc_label)

    def _apply_default_style(self):
        self.setStyleSheet(
            f"RoleCard {{"
            f"  background-color: {BG_CARD};"
            f"  border: 2px solid {BORDER};"
            f"  border-radius: {RADIUS_MD}px;"
            f"}}"
        )

    def set_selected(self, selected):
        self._is_selected = selected
        if selected:
            self.setStyleSheet(
                f"RoleCard {{"
                f"  background-color: #1a3a6e;"
                f"  border: 2px solid {ACCENT};"
                f"  border-radius: {RADIUS_MD}px;"
                f"}}"
            )
        else:
            self._apply_default_style()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.role_key)
        super().mousePressEvent(event)


class LoginScreen(QWidget):
    """PyQt6 登录界面"""

    navigate_to_main = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.role_cards = {}
        self.selected_role_key = ''
        self.developer_warning_accepted = False
        self._build_ui()
        # 首次启动显示隐私政策
        self._check_first_launch()

    def _check_first_launch(self):
        """首次启动时显示隐私政策"""
        privacy_flag = os.path.join(config.APP_DATA_PATH, '.privacy_accepted')
        if not os.path.exists(privacy_flag):
            self._show_privacy_dialog(privacy_flag)

    def _show_privacy_dialog(self, flag_path):
        """显示隐私政策对话框"""
        dialog = QDialog(self)
        dialog.setWindowTitle('隐私政策与使用协议')
        dialog.setMinimumSize(600, 500)
        dialog.setStyleSheet(f"""
            QDialog {{ background-color: {BG_PRIMARY}; }}
            QLabel {{ color: {TEXT_PRIMARY}; font-size: 14px; }}
            QTextBrowser {{ 
                background-color: {BG_CARD}; 
                color: {TEXT_PRIMARY}; 
                border: 1px solid {BORDER}; 
                border-radius: {RADIUS_SM}px;
                padding: 10px;
                font-size: 13px;
            }}
            QPushButton {{
                background-color: {ACCENT};
                color: white;
                border: none;
                border-radius: {RADIUS_SM}px;
                padding: 8px 24px;
                font-size: 14px;
            }}
            QPushButton:hover {{ background-color: {ACCENT_LIGHT}; }}
        """)

        layout = QVBoxLayout(dialog)

        title = QLabel('隐私政策与使用协议')
        title.setStyleSheet(f'font-size: 18px; font-weight: bold; color: {TEXT_PRIMARY};')
        layout.addWidget(title)

        text_browser = QTextBrowser()
        text_browser.setOpenExternalLinks(True)
        privacy_text = """<h3>一、数据收集范围</h3>
<p>了然仅收集成绩分析所必需的最少数据：学生姓名、班级信息、各科成绩、考试名称和日期。<strong>不收集</strong>身份证号、家庭住址、联系方式、照片等敏感个人信息。</p>

<h3>二、数据存储方式</h3>
<p>所有成绩数据保存在您的电脑本地，不会与第三方共享。您完全控制自己的数据，可随时查看、修改、删除。</p>

<h3>三、日志与诊断信息</h3>
<p>为便于排查问题和改善用户体验，本软件会记录运行日志（包含操作记录、错误信息等），日志仅保存在本地。若您连接了远程仓库（GitCode），日志会自动上传至仓库的 <code>_logs</code> 目录。日志中<strong>不包含</strong>学生姓名、成绩等业务数据，仅包含软件运行状态和错误堆栈。您可在开发者工具中随时查看、导出或清除日志。</p>

<h3>四、AI功能声明</h3>
<p>AI评价内容由第三方大语言模型（Ollama）在本地生成，<strong>仅供参考</strong>，不能替代教师的专业判断。使用前请人工审核。AI内容的准确性由模型提供方负责，与本软件开发者无关。Ollama 模型的下载和运行完全在您的设备本地完成，不涉及任何数据外传。</p>

<h3>五、用户权利</h3>
<p>您可随时查看、修改、删除自己的数据。删除的数据进入回收站，30天后自动清理。您可随时清除本地日志，或在隐私设置中关闭日志自动上传功能。</p>

<h3>六、免责声明</h3>
<p>本软件按"原样"提供，不提供任何明示或暗示的担保。开发者不对因使用本软件造成的任何损失承担责任。建议定期备份数据。</p>

<h3>七、使用限制</h3>
<p>本软件仅用于合法的教育和分析目的。请尊重学生隐私，遵守《个人信息保护法》等相关法律法规。严禁将本软件用于任何侵犯他人隐私或违法用途。</p>

<h3>八、隐私政策更新</h3>
<p>本隐私政策可能随软件版本更新而调整。更新后的政策将在软件启动时再次提示您阅读确认。</p>

<p style="color:gray; margin-top:20px;">详细许可协议请查看项目根目录下的 LICENSE 文件。</p>"""
        text_browser.setHtml(privacy_text)
        layout.addWidget(text_browser)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        agree_btn = QPushButton('我已阅读并同意')
        agree_btn.clicked.connect(dialog.accept)
        btn_layout.addWidget(agree_btn)

        layout.addLayout(btn_layout)

        dialog.exec()

        # 用户点击同意后创建标记文件
        try:
            with open(flag_path, 'w') as f:
                f.write('accepted')
        except Exception:
            pass

    def _build_ui(self):
        # 深色背景
        self.setStyleSheet(f"background-color: {BG_PRIMARY};")

        # 主布局 - 垂直居中
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(60, 40, 60, 30)
        main_layout.setSpacing(20)

        # ---- 顶部标题 ----
        title_label = create_label(
            config.APP_NAME,
            font_size=24,
            bold=True,
            color=TEXT_PRIMARY,
            halign='center',
        )
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)

        # ---- 角色卡片网格（2列）----
        grid_widget = QWidget()
        grid_layout = QGridLayout(grid_widget)
        grid_layout.setSpacing(8)
        grid_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        roles = config.USER_ROLES
        descriptions = config.ROLE_DESCRIPTIONS
        col = 0
        row = 0
        for role_key, role_name in roles.items():
            desc = descriptions.get(role_key, role_name)
            card = RoleCard(
                role_key=role_key,
                role_name=role_name,
                role_desc=desc,
            )
            card.clicked.connect(self._on_role_card_selected)
            self.role_cards[role_key] = card
            grid_layout.addWidget(card, row, col)
            col += 1
            if col >= 2:
                col = 0
                row += 1

        main_layout.addWidget(grid_widget)

        # ---- 密码输入区域（仅开发者可见）----
        self.password_container = QWidget()
        pw_layout = QVBoxLayout(self.password_container)
        pw_layout.setContentsMargins(12, 0, 12, 0)
        pw_layout.setSpacing(4)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText('\u5f00\u53d1\u8005\u5bc6\u7801')
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setMinimumHeight(32)
        self.password_input.setStyleSheet(
            f"QLineEdit {{"
            f"  background-color: {BG_SECONDARY};"
            f"  border: 1px solid {BORDER};"
            f"  border-radius: {RADIUS_SM}px;"
            f"  padding: 4px 8px;"
            f"  color: {TEXT_PRIMARY};"
            f"  font-size: 12px;"
            f"}}"
            f"QLineEdit:focus {{"
            f"  border: 1px solid {ACCENT};"
            f"}}"
        )
        pw_layout.addWidget(self.password_input)
        self.password_container.setVisible(False)
        main_layout.addWidget(self.password_container)

        # ---- 登录按钮 ----
        self.login_btn = QPushButton('\u767b\u5f55')
        self.login_btn.setMinimumHeight(36)
        self.login_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.login_btn.setStyleSheet(
            f"QPushButton {{"
            f"  background-color: {ACCENT};"
            f"  color: {TEXT_PRIMARY};"
            f"  border: none;"
            f"  border-radius: {RADIUS_MD}px;"
            f"  font-size: 14px;"
            f"  font-weight: bold;"
            f"  padding: 4px 32px;"
            f"}}"
            f"QPushButton:hover {{"
            f"  background-color: #ff6b81;"
            f"}}"
        )
        self.login_btn.clicked.connect(self._do_login)
        main_layout.addWidget(self.login_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        # ---- 说明书链接 ----
        self.manual_link = QPushButton('\u8bf4\u660e\u4e66')
        self.manual_link.setMinimumHeight(22)
        self.manual_link.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.manual_link.setStyleSheet(
            f"QPushButton {{"
            f"  background: transparent;"
            f"  color: {TEXT_SECONDARY};"
            f"  border: none;"
            f"  font-size: 11px;"
            f"  text-decoration: underline;"
            f"}}"
            f"QPushButton:hover {{"
            f"  color: {ACCENT_LIGHT};"
            f"}}"
        )
        self.manual_link.clicked.connect(self._show_manual)
        main_layout.addWidget(self.manual_link, alignment=Qt.AlignmentFlag.AlignCenter)

    def _on_role_card_selected(self, role_key):
        """角色卡片点击回调"""
        # 取消之前选中的卡片
        for key, card in self.role_cards.items():
            card.set_selected(False)

        # 选中当前卡片
        if role_key in self.role_cards:
            self.role_cards[role_key].set_selected(True)

        self.selected_role_key = role_key

        # 显示/隐藏密码输入区域
        if role_key == 'DEVELOPER':
            self.password_container.setVisible(True)
        else:
            self.password_container.setVisible(False)
            self.password_input.clear()

    def _do_login(self):
        """登录逻辑"""
        role_key = self.selected_role_key

        if not role_key:
            QMessageBox.information(self, '\u63d0\u793a', '\u8bf7\u9009\u62e9\u7528\u6237\u89d2\u8272')
            return

        if role_key == 'DEVELOPER':
            password = self.password_input.text().strip()
            if not password:
                QMessageBox.warning(self, '\u9519\u8bef', '\u8bf7\u8f93\u5165\u5f00\u53d1\u8005\u5bc6\u7801')
                return
            if not config.verify_developer_password(password):
                QMessageBox.warning(self, '\u9519\u8bef', '\u5f00\u53d1\u8005\u5bc6\u7801\u9519\u8bef')
                return

            if not self.developer_warning_accepted:
                self._show_developer_warning()
                return

            self.developer_warning_accepted = False
        self.navigate_to_main.emit(role_key)

    def _show_developer_warning(self):
        """开发者风险声明弹窗"""
        warning_text = (
            "\u26a0\ufe0f \u5f00\u53d1\u8005\u6a21\u5f0f\u98ce\u9669\u58f0\u660e \u26a0\ufe0f\n\n"
            "\u60a8\u5373\u5c06\u8fdb\u5165\u5f00\u53d1\u8005\u6a21\u5f0f\u3002\u5728\u8fdb\u5165\u4e4b\u524d\uff0c"
            "\u8bf7\u4ed4\u7ec6\u9605\u8bfb\u4ee5\u4e0b\u58f0\u660e\uff1a\n\n"
            "\u3010\u98ce\u9669\u63d0\u793a\u3011\n"
            "\u64c5\u81ea\u8fdb\u5165\u5f00\u53d1\u8005\u6a21\u5f0f\u53ef\u80fd\u5bfc\u81f4\uff1a\n"
            "\u2022 \u6570\u636e\u4e22\u5931\u6216\u6cc4\u9732\n"
            "\u2022 \u8f6f\u4ef6\u65e0\u6cd5\u542f\u52a8\n"
            "\u2022 \u7cfb\u7edf\u5d29\u6e83\n"
            "\u2022 \u65e5\u5fd7\u6b8b\u7f3a\u4e0d\u5168\n"
            "\u2022 \u540e\u671f\u7ef4\u62a4\u66f4\u65b0\u4e0d\u53d7\u4fdd\u62a4\n\n"
            "\u3010\u5f00\u53d1\u8005\u7279\u6743\u3011\n"
            "\u2022 \u53ef\u67e5\u770b\u56de\u6536\u7ad9\u6570\u636e\n"
            "\u2022 \u53ef\u6062\u590d\u5df2\u5220\u9664\u6570\u636e\n"
            "\u2022 \u53ef\u5bfc\u51fa\u6240\u6709\u6570\u636e\uff08\u5305\u62ec\u5df2\u5220\u9664\uff09\n"
            "\u2022 \u53ef\u4fee\u6539\u7cfb\u7edf\u914d\u7f6e\n"
            "\u2022 \u53ef\u67e5\u770b\u6240\u6709\u89d2\u8272\u7684\u56fe\u8868\u548c\u5206\u6790\n\n"
            "\u3010\u6cd5\u5f8b\u58f0\u660e\u3011\n"
            "\u5f00\u53d1\u8005\u6a21\u5f0f\u4e0b\u7684\u4e00\u5207\u64cd\u4f5c\u4e0d\u53d7\u4ee5\u4e0b\u534f\u8bae\u7684\u9650\u5236\u548c\u4fdd\u62a4\uff1a\n"
            "\u2022 \u7528\u6237\u534f\u8bae\n"
            "\u2022 \u5f00\u6e90\u534f\u8bae\n"
            "\u2022 \u7528\u6237\u8bf4\u660e\u4e66\n"
            "\u2022 \u514d\u8d23\u58f0\u660e\n\n"
            "\u5f00\u53d1\u8005\u9700\u81ea\u884c\u627f\u62c5\u6240\u6709\u64cd\u4f5c\u7684\u6cd5\u5f8b\u8d23\u4efb\u548c\u540e\u679c\u3002\n\n"
            "\u786e\u5b9a\u7ee7\u7eed\u5417\uff1f"
        )

        result = QMessageBox.warning(
            self,
            '\u8b66\u544a',
            warning_text,
            QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel
        )

        if result == QMessageBox.StandardButton.Ok:
            self.developer_warning_accepted = True
            self._do_login()

    def _show_manual(self):
        """查看用户说明书 - 使用 QDialog + QTextBrowser 支持滚动和 Markdown 渲染"""
        try:
            docs_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'docs'
            )
            manual_path = os.path.join(docs_dir, 'user_manual.md')

            if not os.path.exists(manual_path):
                QMessageBox.information(self, '提示', '用户说明书文件不存在')
                return

            with open(manual_path, 'r', encoding='utf-8') as f:
                content_text = f.read()

            html_content = self._markdown_to_html(content_text, base_dir=docs_dir)

            dialog = QDialog(self)
            dialog.setWindowTitle('用户说明书')
            dialog.resize(700, 600)

            layout = QVBoxLayout(dialog)
            layout.setContentsMargins(12, 12, 12, 12)

            browser = QTextBrowser()
            browser.setOpenExternalLinks(False)
            browser.setHtml(html_content)
            browser.setStyleSheet(
                f"QTextBrowser {{ background-color: {BG_PRIMARY}; color: {TEXT_PRIMARY}; "
                f"border: 1px solid {BORDER}; border-radius: {RADIUS_SM}px; padding: 12px; "
                f"font-size: 13px; }}"
                f"QTextBrowser h1 {{ color: {TEXT_PRIMARY}; font-size: 22px; font-weight: bold; }}"
                f"QTextBrowser h2 {{ color: {TEXT_PRIMARY}; font-size: 18px; font-weight: bold; }}"
                f"QTextBrowser h3 {{ color: {TEXT_PRIMARY}; font-size: 15px; font-weight: bold; }}"
                f"QTextBrowser p {{ color: {TEXT_SECONDARY}; }}"
                f"QTextBrowser li {{ color: {TEXT_SECONDARY}; }}"
                f"QTextBrowser pre {{ background-color: {BG_SECONDARY}; color: {TEXT_PRIMARY}; "
                f"padding: 8px; border-radius: 4px; }}"
            )
            layout.addWidget(browser)

            close_btn = QPushButton('关闭')
            close_btn.setMinimumHeight(36)
            close_btn.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
            close_btn.setStyleSheet(
                f"QPushButton {{ background-color: {ACCENT}; color: {TEXT_PRIMARY}; "
                f"border: none; border-radius: {RADIUS_SM}px; font-size: 14px; padding: 4px 24px; }}"
                f"QPushButton:hover {{ background-color: #ff6b81; }}"
            )
            close_btn.clicked.connect(dialog.accept)
            layout.addWidget(close_btn, alignment=Qt.AlignmentFlag.AlignCenter)

            dialog.setStyleSheet(
                f"QDialog {{ background-color: {BG_PRIMARY}; }}"
            )
            dialog.exec()
        except FileNotFoundError:
            QMessageBox.information(self, '提示', '用户说明书文件不存在')
        except Exception as e:
            QMessageBox.critical(self, '错误', f'无法打开说明书：{str(e)}')

    @staticmethod
    def _markdown_to_html(md_text, base_dir=None):
        """简单的 Markdown -> HTML 转换，支持图片"""
        lines = md_text.split('\n')
        html_lines = []
        in_code_block = False
        code_block_content = []

        for line in lines:
            # 代码块处理
            if line.strip().startswith('```'):
                if in_code_block:
                    html_lines.append(f'<pre>{"".join(code_block_content)}</pre>')
                    code_block_content = []
                    in_code_block = False
                else:
                    in_code_block = True
                continue

            if in_code_block:
                code_block_content.append(line + '\n')
                continue

            # 图片语法 ![alt](path)
            img_match = re.match(r'!\[([^\]]*)\]\(([^)]+)\)', line.strip())
            if img_match:
                alt_text = img_match.group(1)
                img_path = img_match.group(2)
                # 转换为绝对路径
                if base_dir and not os.path.isabs(img_path):
                    abs_path = os.path.normpath(os.path.join(base_dir, img_path))
                else:
                    abs_path = img_path
                # 使用 pathlib 生成 file:// URL
                abs_path = Path(abs_path).resolve()
                file_url = abs_path.as_uri()
                html_lines.append(
                    f'<img src="{file_url}" alt="{alt_text}" '
                    f'style="max-width:100%; height:auto; margin:8px 0; border-radius:6px;">'
                )
                continue

            # 标题
            if line.startswith('### '):
                html_lines.append(f'<h3>{line[4:]}</h3>')
            elif line.startswith('## '):
                html_lines.append(f'<h2>{line[3:]}</h2>')
            elif line.startswith('# '):
                html_lines.append(f'<h1>{line[2:]}</h1>')
            # 无序列表
            elif line.strip().startswith('- ') or line.strip().startswith('* '):
                item_text = line.strip()[2:]
                item_text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', item_text)
                html_lines.append(f'<li>{item_text}</li>')
            # 空行
            elif line.strip() == '':
                html_lines.append('<br>')
            # 普通段落
            else:
                processed = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', line)
                html_lines.append(f'<p>{processed}</p>')

        return '\n'.join(html_lines)
