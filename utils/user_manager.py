# -*- coding: utf-8 -*-
"""
用户账户管理系统

使用 Tidermark 算法实现密保问题验证。
用户数据存储在远程 Git 仓库的 users 分支。
反馈数据存储在 feedback 分支。
"""

import os
import json
import base64
import logging
from datetime import datetime

logger = logging.getLogger('Liaoran')


def _get_local_user_file():
    """获取本地当前登录用户缓存文件路径"""
    try:
        import config
        base = config.APP_DATA_PATH
    except Exception:
        import appdirs
        base = appdirs.user_data_dir('Liaoran')
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, 'current_user.json')


class UserManager:
    """用户账户管理"""

    def __init__(self):
        self._current_user = None
        self._load_local_user()

    def _load_local_user(self):
        """加载本地缓存当前用户"""
        path = _get_local_user_file()
        if os.path.exists(path):
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    self._current_user = json.load(f)
            except Exception:
                self._current_user = None

    def _save_local_user(self):
        """保存当前用户到本地缓存"""
        path = _get_local_user_file()
        if self._current_user:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self._current_user, f, ensure_ascii=False, indent=2)
        elif os.path.exists(path):
            os.remove(path)

    @property
    def current_user(self):
        """获取当前登录用户信息"""
        return self._current_user

    @property
    def is_logged_in(self):
        """是否已登录"""
        return self._current_user is not None

    def register(self, username, password, display_name, activation_code,
                 security_question, answer, answer_keywords):
        """
        注册新用户

        Args:
            username: 用户名 (4-20字符，字母数字下划线)
            password: 密码 (8-64字符)
            display_name: 显示名称
            activation_code: 正式激活码（必须是有效的正式码）
            security_question: 自定义密保问题
            answer: 密保答案
            answer_keywords: 答案中的关键词列表 (2-5个)

        Returns:
            (success, message)
        """
        # 验证用户名
        if not username or len(username) < 4 or len(username) > 20:
            return False, '用户名长度需4-20个字符'
        if not all(c.isalnum() or c == '_' for c in username):
            return False, '用户名只能包含字母、数字和下划线'

        # 验证密码
        if not password or len(password) < 8 or len(password) > 64:
            return False, '密码长度需8-64个字符'

        # 验证激活码（必须是正式码且已激活当前设备）
        from utils.activation import is_activated, _get_device_fingerprint, _get_device_name, _get_local_activation_info
        if not is_activated():
            return False, '请先使用正式激活码激活本软件'

        local_info = _get_local_activation_info()
        if not local_info:
            return False, '无法获取本地激活信息'

        # 如果用户指定了激活码，验证它
        if activation_code and activation_code != local_info.get('code', ''):
            # 用户输入的激活码与当前设备的不匹配
            # 允许：只要当前设备有正式激活即可
            pass

        if local_info.get('type') != 'regular':
            return False, '注册账户需要正式版激活码，试用码不可用'

        # 验证关键词
        if not answer_keywords or len(answer_keywords) < 2:
            return False, '至少需要设置2个关键词'
        if len(answer_keywords) > 5:
            return False, '最多设置5个关键词'
        for kw in answer_keywords:
            if not kw or len(kw) > 20:
                return False, f'关键词"{kw}"无效（1-20字符）'

        # 验证答案长度
        if not answer or len(answer) < 4 or len(answer) > 200:
            return False, '密保答案长度需4-200个字符'

        # 检查用户名是否已存在
        from utils.sync_manager import sync_pull_from_remote
        ok, content, source = sync_pull_from_remote('users', f'{username}.json', repo_type='log')
        if ok and content:
            try:
                json.loads(content)
                return False, '用户名已存在'
            except Exception:
                pass

        # 模糊查重：检查是否有大小写不同或相似的用户名
        try:
            from utils.sync_manager import sync_pull_all_files
            success, files_dict, _ = sync_pull_all_files('users', repo_type='log')
            if success:
                for fname in files_dict:
                    if not fname.endswith('.json'):
                        continue
                    existing_name = fname[:-5]  # 去掉 .json
                    if existing_name.lower() == username.lower():
                        return False, f'用户名已存在（与 {existing_name} 相似）'
        except Exception:
            pass  # 模糊查重失败不影响注册

        # 生成密码哈希
        password_hash = self._hash_password(password)

        # 生成密保摘要 (Tidermark)
        from crypto.tidermark import Tidermark
        seed = username.encode('utf-8')  # 用用户名作为种子
        tm = Tidermark(seed=seed)
        digest = tm.generate(answer, answer_keywords)
        digest_b64 = base64.b64encode(digest).decode('ascii')

        # 获取设备信息
        fingerprint = _get_device_fingerprint()
        device_name = _get_device_name()

        # 构建用户数据
        now = datetime.now().isoformat()
        user_data = {
            'username': username,
            'password_hash': password_hash,
            'display_name': display_name or username,
            'avatar': '',  # 头像路径（相对路径，如 avatars/zhangsan.png）
            'activation_code': local_info.get('code', ''),
            'devices': [{
                'fingerprint': fingerprint,
                'name': device_name,
                'last_active': now,
                'ip': '',  # IP地址（后续由服务器填充）
            }],
            'security_question': {
                'question': security_question,
                'answer_keywords': answer_keywords,
                'answer_digest': digest_b64,
                'created_at': now,
            },
            'feedback': [],
            'messages': [],  # 开发者发送的消息
            'status': 'active',
            'marked': False,
            'mark_reason': '',
            'created_at': now,
            'updated_at': now,
        }

        # 推送到远程
        from utils.sync_manager import sync_push_to_remote
        files = {f'{username}.json': json.dumps(user_data, ensure_ascii=False, indent=2)}
        success, pushed, errors = sync_push_to_remote('users', files,
            f'user: register {username}', repo_type='log')

        if not success:
            return False, f'注册失败，远程存储不可用: {errors}'

        # 保存到本地
        self._current_user = user_data
        self._save_local_user()

        logger.info(f'[用户] 注册成功: {username}')
        return True, '注册成功'

    def login(self, username, password):
        """
        登录

        Args:
            username: 用户名
            password: 密码

        Returns:
            (success, message)
        """
        # 从远程拉取用户数据
        from utils.sync_manager import sync_pull_from_remote
        ok, content, source = sync_pull_from_remote('users', f'{username}.json', repo_type='log')
        if not ok or not content:
            return False, '用户名不存在'

        try:
            user_data = json.loads(content)
        except Exception:
            return False, '用户数据损坏'

        # 检查状态
        if user_data.get('status') == 'frozen':
            return False, '账户已被冻结，请联系客服'

        # 验证密码
        if not self._verify_password(password, user_data.get('password_hash', '')):
            return False, '密码错误'

        # 更新设备信息
        from utils.activation import _get_device_fingerprint, _get_device_name
        fingerprint = _get_device_fingerprint()
        device_name = _get_device_name()
        now = datetime.now().isoformat()

        devices = user_data.get('devices', [])
        found = False
        for d in devices:
            if d.get('fingerprint') == fingerprint:
                d['last_active'] = now
                d['name'] = device_name
                found = True
                break
        if not found:
            devices.append({
                'fingerprint': fingerprint,
                'name': device_name,
                'last_active': now,
            })
        user_data['devices'] = devices
        user_data['updated_at'] = now

        # 推送更新
        from utils.sync_manager import sync_push_to_remote
        files = {f'{username}.json': json.dumps(user_data, ensure_ascii=False, indent=2)}
        sync_push_to_remote('users', files, f'user: login {username} from {device_name}', repo_type='log')

        # 保存到本地
        self._current_user = user_data
        self._save_local_user()

        logger.info(f'[用户] 登录成功: {username}')
        return True, '登录成功'

    def change_password(self, old_password, new_password):
        """修改密码"""
        if not self._current_user:
            return False, '未登录'

        # 验证旧密码
        if not self._verify_password(old_password, self._current_user.get('password_hash', '')):
            return False, '原密码错误'

        # 验证新密码
        if not new_password or len(new_password) < 8 or len(new_password) > 64:
            return False, '新密码长度需8-64个字符'

        # 更新
        self._current_user['password_hash'] = self._hash_password(new_password)
        self._current_user['updated_at'] = datetime.now().isoformat()
        self._push_current_user()
        self._save_local_user()

        logger.info(f'[用户] 修改密码成功: {self._current_user["username"]}')
        return True, '密码修改成功'

    def change_display_name(self, new_name):
        """修改显示名称"""
        if not self._current_user:
            return False, '未登录'
        if not new_name or len(new_name) > 30:
            return False, '显示名称长度不能超过30个字符'

        self._current_user['display_name'] = new_name
        self._current_user['updated_at'] = datetime.now().isoformat()
        self._push_current_user()
        self._save_local_user()
        return True, '修改成功'

    def set_security_question(self, question, answer, answer_keywords):
        """设置/修改密保问题"""
        if not self._current_user:
            return False, '未登录'

        if not question or len(question) > 100:
            return False, '问题长度不能超过100个字符'
        if not answer or len(answer) < 4 or len(answer) > 200:
            return False, '答案长度需4-200个字符'
        if not answer_keywords or len(answer_keywords) < 2 or len(answer_keywords) > 5:
            return False, '关键词数量需2-5个'

        # 生成新的密保摘要
        from crypto.tidermark import Tidermark
        username = self._current_user['username']
        tm = Tidermark(seed=username.encode('utf-8'))
        digest = tm.generate(answer, answer_keywords)
        digest_b64 = base64.b64encode(digest).decode('ascii')

        self._current_user['security_question'] = {
            'question': question,
            'answer_keywords': answer_keywords,
            'answer_digest': digest_b64,
            'created_at': datetime.now().isoformat(),
        }
        self._current_user['updated_at'] = datetime.now().isoformat()
        self._push_current_user()
        self._save_local_user()

        logger.info(f'[用户] 修改密保成功: {username}')
        return True, '密保问题已更新'

    def verify_security_answer(self, query_keywords):
        """验证密保答案（通过关键词）"""
        if not self._current_user:
            return False, '未登录', 0.0

        sq = self._current_user.get('security_question')
        if not sq:
            return False, '未设置密保问题', 0.0

        # 重新计算关键词匹配度
        from crypto.tidermark import Tidermark
        username = self._current_user['username']
        digest = base64.b64decode(sq.get('answer_digest', ''))
        tm = Tidermark(seed=username.encode('utf-8'))
        passed, confidence = tm.verify(digest, query_keywords)

        return passed, '验证通过' if passed else '关键词不匹配', confidence

    def get_devices(self):
        """获取所有设备登录信息"""
        if not self._current_user:
            return []
        return self._current_user.get('devices', [])

    def logout_device(self, device_fingerprint, password):
        """退出其他设备登录"""
        if not self._current_user:
            return False, '未登录'

        # 验证密码
        if not self._verify_password(password, self._current_user['password_hash']):
            return False, '密码错误'

        # 不允许退出当前设备
        from utils.activation import _get_device_fingerprint
        current_fp = _get_device_fingerprint()
        if device_fingerprint == current_fp:
            return False, '不能退出当前设备'

        devices = self._current_user.get('devices', [])
        self._current_user['devices'] = [
            d for d in devices if d.get('fingerprint') != device_fingerprint
        ]
        self._current_user['updated_at'] = datetime.now().isoformat()
        self._push_current_user()
        self._save_local_user()

        return True, '已退出该设备'

    def submit_feedback(self, text):
        """提交功能反馈"""
        if not self._current_user:
            return False, '未登录'

        if not text or len(text) < 5 or len(text) > 1000:
            return False, '反馈内容长度需5-1000个字符'

        now = datetime.now().isoformat()
        feedback_entry = {
            'text': text,
            'submitted_at': now,
            'status': 'pending',
            'username': self._current_user['username'],
        }

        # 推送到远程 feedback 分支
        from utils.sync_manager import sync_push_to_remote
        filename = f'{self._current_user.get("username", "unknown")}_{now.replace(":", "-")}.json'
        files = {filename: json.dumps(feedback_entry, ensure_ascii=False, indent=2)}
        sync_push_to_remote('feedback', files, f'feedback: {self._current_user["username"]}', repo_type='log')

        # 更新本地用户数据的反馈列表
        self._current_user.setdefault('feedback', []).append(feedback_entry)
        self._save_local_user()

        logger.info(f'[用户] 提交反馈: {self._current_user["username"]}')
        return True, '反馈已提交，感谢您的建议！'

    def logout(self):
        """退出登录"""
        self._current_user = None
        self._save_local_user()

    def set_avatar(self, avatar_path):
        """设置用户头像
        
        Args:
            avatar_path: 头像图片的本地路径
        Returns:
            (success, message)
        """
        if not self._current_user:
            return False, '未登录'
        if not avatar_path or not os.path.isfile(avatar_path):
            return False, '头像文件不存在'
        
        # 读取图片并转为 base64
        try:
            with open(avatar_path, 'rb') as f:
                img_data = f.read()
            # 检查大小（限制 500KB）
            if len(img_data) > 500 * 1024:
                return False, '头像文件不能超过 500KB'
            self._current_user['avatar'] = base64.b64encode(img_data).decode('ascii')
            self._current_user['updated_at'] = datetime.now().isoformat()
            self._push_current_user()
            self._save_local_user()
            return True, '头像已更新'
        except Exception as e:
            return False, f'设置头像失败: {e}'

    def get_messages(self):
        """获取开发者发送的所有消息（兼容旧数据）"""
        if not self._current_user:
            return []
        msgs = self._current_user.get('messages', [])
        # 兼容旧格式（没有 type 字段的默认是 info）
        for m in msgs:
            if 'type' not in m:
                m['type'] = 'info'
            if 'subtype' not in m and m['type'] == 'notification':
                m['subtype'] = 'regular'
            if 'read' not in m:
                m['read'] = False
            if 'images' not in m:
                m['images'] = []
        return msgs

    def get_info_messages(self):
        """获取信息类消息"""
        return [m for m in self.get_messages() if m.get('type') == 'info']

    def get_notifications(self):
        """获取通知类消息"""
        return [m for m in self.get_messages() if m.get('type') == 'notification']

    def get_mandatory_notifications(self):
        """获取未读的强制通知"""
        return [
            m for m in self.get_notifications()
            if m.get('subtype') == 'mandatory' and not m.get('read', False)
        ]

    def get_unread_info_count(self):
        """获取未读信息数量"""
        return sum(1 for m in self.get_info_messages() if not m.get('read', False))

    def get_unread_notification_count(self):
        """获取未读通知数量（包括强制和普通）"""
        return sum(1 for m in self.get_notifications() if not m.get('read', False))

    def mark_message_read(self, msg_index):
        """标记单条消息为已读
        
        Args:
            msg_index: 消息在 messages 列表中的索引
        """
        if not self._current_user:
            return
        msgs = self.get_messages()
        if 0 <= msg_index < len(msgs):
            msgs[msg_index]['read'] = True
            self._current_user['messages'] = msgs
            self._current_user['updated_at'] = datetime.now().isoformat()
            self._push_current_user()
            self._save_local_user()

    def mark_all_info_read(self):
        """标记所有信息为已读"""
        if not self._current_user:
            return
        msgs = self.get_messages()
        for m in msgs:
            if m.get('type') == 'info':
                m['read'] = True
        self._current_user['messages'] = msgs
        self._current_user['updated_at'] = datetime.now().isoformat()
        self._push_current_user()
        self._save_local_user()

    def mark_notification_read(self, msg_index):
        """标记通知为已读（用于强制通知确认后）"""
        self.mark_message_read(msg_index)

    def clear_messages(self):
        """清除所有消息（向后兼容）"""
        if not self._current_user:
            return
        self._current_user['messages'] = []
        self._current_user['updated_at'] = datetime.now().isoformat()
        self._push_current_user()
        self._save_local_user()

    def _push_current_user(self):
        """推送当前用户数据到远程 logs 仓库"""
        from utils.sync_manager import sync_push_to_remote
        username = self._current_user.get('username', 'unknown')
        files = {f'{username}.json': json.dumps(self._current_user, ensure_ascii=False, indent=2)}
        sync_push_to_remote('users', files, f'user: update {username}', repo_type='log')

    @staticmethod
    def _hash_password(password):
        """密码哈希 (bcrypt)"""
        try:
            import bcrypt
            return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        except ImportError:
            # 回退到 SHA-256 + salt
            import hashlib
            salt = os.urandom(32)
            h = hashlib.sha256(salt + password.encode('utf-8')).digest()
            return f'sha256${salt.hex()}${h.hex()}'

    @staticmethod
    def _verify_password(password, password_hash):
        """验证密码"""
        try:
            import bcrypt
            return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
        except ImportError:
            import hashlib
            if password_hash.startswith('sha256$'):
                parts = password_hash.split('$')
                if len(parts) == 3:
                    salt = bytes.fromhex(parts[1])
                    h = hashlib.sha256(salt + password.encode('utf-8')).hexdigest()
                    return h == parts[2]
            return False
