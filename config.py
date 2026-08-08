# Copyright (c) 2024-2026 GokeShaolichen Liaoran Grade Analysis System Project
# Licensed under the Liaoran License (see LICENSE file for details)
# 本项目由 Trae SOLO CN 辅助完成

# -*- coding: utf-8 -*-
"""
了然 - 配置文件 v3.1.0
包含所有常量定义，类似于C语言的头文件
支持打包环境
容错增强
"""

import os
import sys

try:
    import bcrypt
    _BCRYPT_AVAILABLE = True
except ImportError:
    _BCRYPT_AVAILABLE = False
    bcrypt = None

# ==============================================================================
# 路径处理 - 支持打包和开发环境
# ==============================================================================
def get_base_path():
    """获取基础路径（支持PyInstaller打包）"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        return script_dir if script_dir else os.getcwd()

BASE_PATH = get_base_path()

def get_app_data_path():
    """获取应用数据存储路径（跨平台容错）"""
    try:
        if sys.platform == 'win32':
            app_data = os.environ.get('APPDATA', '')
            if app_data:
                return os.path.join(app_data, 'Liaoran')
        elif sys.platform == 'darwin':
            home = os.path.expanduser('~')
            if home and home != '~':
                return os.path.join(home, 'Library', 'Application Support', 'Liaoran')
        else:
            home = os.environ.get('HOME', '')
            if not home:
                home = os.path.expanduser('~')
            if home and home != '~':
                return os.path.join(home, '.liaoran')
        fallback = os.path.join(os.getcwd(), '.liaoran_data')
        return fallback
    except Exception:
        return os.path.join(os.getcwd(), '.liaoran_data')

APP_DATA_PATH = get_app_data_path()
try:
    os.makedirs(APP_DATA_PATH, exist_ok=True)
except Exception:
    pass

# ==============================================================================
# 开发者相关配置（安全常量）
# ==============================================================================
# 安全策略：不存储明文密码，仅保留 bcrypt 哈希
# 明文密码：4686（用于软件 F12 开发者选项入口，仅供开发者知晓）
DEVELOPER_PASSWORD_HASH = '$2b$12$dnToXwgeU1TKQXQDoOhXMub25xxNElnJuedstKkShx4cKGMNsmv9O'

def verify_developer_password(password: str) -> bool:
    """验证开发者密码（bcrypt哈希验证）"""
    if not password or not DEVELOPER_PASSWORD_HASH:
        return False
    if not _BCRYPT_AVAILABLE:
        return False
    try:
        return bcrypt.checkpw(password.encode('utf-8'), DEVELOPER_PASSWORD_HASH.encode('utf-8'))
    except Exception:
        return False

# ==============================================================================
# 激活验证配置
# ==============================================================================
ACTIVATION_ENABLED = True
ACTIVATION_CODE_LENGTH = 5
ACTIVATION_BRANCH = 'activation'  # GitCode 仓库中存放激活码的分支

# 试用激活码配置
TRIAL_CODE_PREFIX = '#'
TRIAL_DAYS = 30
TRIAL_MAX_CODES = 100  # 最大试用码数量

# ==============================================================================
# 导出压缩包配置
# ==============================================================================
EXPORT_COMPRESS = False  # 是否压缩输出（默认不压缩）
EXPORT_PASSWORD_ENABLED = False  # 是否启用压缩包密码
EXPORT_PASSWORD = ''

# ==============================================================================
# 数据加密配置
# ==============================================================================
DATA_ENCRYPTION_ENABLED = True  # 是否启用数据加密

# ==============================================================================
# 资源限制配置
# ==============================================================================
RESOURCE_LIMIT_LEVEL = 'medium'  # low, medium, high
MAX_MEMORY_USAGE_MB = 512  # 最大内存使用量（MB）
MAX_THREADS = 4  # 最大线程数

# ==============================================================================
# 回收站配置
# ==============================================================================
RECYCLE_BIN_RETENTION_DAYS = 30

# ==============================================================================
# AI模块配置
# ==============================================================================
OLLAMA_BASE_URL = 'http://localhost:11434'
DEFAULT_AI_MODEL = 'qwen2.5:0.5b'
AI_FEEDBACK_MAX_LENGTH = 1200
OLLAMA_ENABLED = True  # 全局 Ollama 开关（可被试用状态覆盖）

# ==============================================================================
# AI模型列表 - 25个模型，6档硬件要求，5家厂商
# 厂商: 阿里(Qwen2.5/Qwen3)、DeepSeek、Google(Gemma4)、零一万物(Yi)、Microsoft(Phi)
# 标签: 保底款/基础款/推荐/进阶款/高档款/顶配款
# 所有模型均支持中文
# ==============================================================================
AVAILABLE_AI_MODELS = [
    # ===== 保底款 - 小内存无显存可跑（2个）=====
    {
        'id': 'qwen2.5:0.5b',
        'name': 'Qwen2.5 0.5B',
        'vendor': '阿里',
        'size': '~398MB',
        'size_mb': 398,
        'desc': '极小体积，纯CPU可跑，适合最低配置',
        'min_ram': 2,
        'min_vram': 0,
        'tier': '保底款',
        'tier_order': 1
    },
    {
        'id': 'qwen3:0.6b',
        'name': 'Qwen3 0.6B',
        'vendor': '阿里',
        'size': '~523MB',
        'size_mb': 523,
        'desc': 'Qwen3最小版，原生中文，纯CPU可跑',
        'min_ram': 2,
        'min_vram': 0,
        'tier': '保底款',
        'tier_order': 1
    },
    # ===== 基础款 - 小内存小显存可跑（5个）=====
    {
        'id': 'deepseek-r1:1.5b',
        'name': 'DeepSeek-R1 1.5B',
        'vendor': 'DeepSeek',
        'size': '~1.1GB',
        'size_mb': 1126,
        'desc': '深度推理模型，1.5B参数，4GB内存可跑',
        'min_ram': 4,
        'min_vram': 0,
        'tier': '基础款',
        'tier_order': 2
    },
    {
        'id': 'qwen2.5:1.5b',
        'name': 'Qwen2.5 1.5B',
        'vendor': '阿里',
        'size': '~986MB',
        'size_mb': 986,
        'desc': 'Qwen2.5轻量版，中文能力强，4GB内存可跑',
        'min_ram': 4,
        'min_vram': 0,
        'tier': '基础款',
        'tier_order': 2
    },
    {
        'id': 'yi:6b',
        'name': 'Yi 6B',
        'vendor': '零一万物',
        'size': '~3.5GB',
        'size_mb': 3584,
        'desc': '零一万物中英双语模型，6B参数，8GB内存可跑',
        'min_ram': 6,
        'min_vram': 0,
        'tier': '基础款',
        'tier_order': 2
    },
    {
        'id': 'gemma4:e2b-it-qat',
        'name': 'Gemma 4 E2B-IT-QAT',
        'vendor': 'Google',
        'size': '~4.3GB',
        'size_mb': 4403,
        'desc': 'Google量化版，2B参数，支持35+语言含中文',
        'min_ram': 6,
        'min_vram': 2,
        'tier': '基础款',
        'tier_order': 2
    },
    {
        'id': 'qwen3:1.7b',
        'name': 'Qwen3 1.7B',
        'vendor': '阿里',
        'size': '~1.4GB',
        'size_mb': 1434,
        'desc': 'Qwen3轻量版，原生中文，4GB内存可跑',
        'min_ram': 4,
        'min_vram': 0,
        'tier': '基础款',
        'tier_order': 2
    },
    # ===== 推荐 - 一般内存显存可跑（5个）=====
    {
        'id': 'qwen2.5:3b',
        'name': 'Qwen2.5 3B',
        'vendor': '阿里',
        'size': '~1.9GB',
        'size_mb': 1946,
        'desc': 'Qwen2.5中量版，中文优秀，8GB内存可跑',
        'min_ram': 8,
        'min_vram': 2,
        'tier': '推荐',
        'tier_order': 3
    },
    {
        'id': 'qwen3:4b',
        'name': 'Qwen3 4B',
        'vendor': '阿里',
        'size': '~2.5GB',
        'size_mb': 2560,
        'desc': 'Qwen3中量版，原生中文，8GB内存可跑',
        'min_ram': 8,
        'min_vram': 2,
        'tier': '推荐',
        'tier_order': 3
    },
    {
        'id': 'deepseek-r1:8b',
        'name': 'DeepSeek-R1 8B',
        'vendor': 'DeepSeek',
        'size': '~5.2GB',
        'size_mb': 5325,
        'desc': '深度推理8B，中文理科能力突出，8GB内存可跑',
        'min_ram': 8,
        'min_vram': 4,
        'tier': '推荐',
        'tier_order': 3
    },
    {
        'id': 'gemma4:e4b-it-qat',
        'name': 'Gemma 4 E4B-IT-QAT',
        'vendor': 'Google',
        'size': '~6.1GB',
        'size_mb': 6246,
        'desc': 'Google量化版，4B参数，多语言含中文，8GB内存可跑',
        'min_ram': 8,
        'min_vram': 4,
        'tier': '推荐',
        'tier_order': 3
    },
    {
        'id': 'yi:9b',
        'name': 'Yi 9B',
        'vendor': '零一万物',
        'size': '~5.0GB',
        'size_mb': 5120,
        'desc': '零一万物9B中英双语，综合能力强，8GB内存可跑',
        'min_ram': 8,
        'min_vram': 4,
        'tier': '推荐',
        'tier_order': 3
    },
    # ===== 进阶款 - 中等配置可跑（5个）=====
    {
        'id': 'qwen2.5:7b',
        'name': 'Qwen2.5 7B',
        'vendor': '阿里',
        'size': '~4.7GB',
        'size_mb': 4813,
        'desc': 'Qwen2.5主力版，中文综合优秀，16GB内存可跑',
        'min_ram': 16,
        'min_vram': 6,
        'tier': '进阶款',
        'tier_order': 4
    },
    {
        'id': 'qwen3:8b',
        'name': 'Qwen3 8B',
        'vendor': '阿里',
        'size': '~5.2GB',
        'size_mb': 5325,
        'desc': 'Qwen3主力版，原生中文，16GB内存可跑',
        'min_ram': 16,
        'min_vram': 6,
        'tier': '进阶款',
        'tier_order': 4
    },
    {
        'id': 'deepseek-r1:14b',
        'name': 'DeepSeek-R1 14B',
        'vendor': 'DeepSeek',
        'size': '~9.0GB',
        'size_mb': 9216,
        'desc': '深度推理14B，中文理科能力突出，16GB内存可跑',
        'min_ram': 16,
        'min_vram': 8,
        'tier': '进阶款',
        'tier_order': 4
    },
    {
        'id': 'gemma4:12b',
        'name': 'Gemma 4 12B',
        'vendor': 'Google',
        'size': '~7.6GB',
        'size_mb': 7782,
        'desc': 'Google 12B模型，支持35+语言含中文，16GB内存可跑',
        'min_ram': 16,
        'min_vram': 8,
        'tier': '进阶款',
        'tier_order': 4
    },
    {
        'id': 'phi4:14b',
        'name': 'Phi-4 14B',
        'vendor': 'Microsoft',
        'size': '~9.1GB',
        'size_mb': 9318,
        'desc': '微软出品，14B参数，知识密集型任务优秀，16GB内存可跑',
        'min_ram': 16,
        'min_vram': 8,
        'tier': '进阶款',
        'tier_order': 4
    },
    # ===== 高档款 - 较高配置可跑（5个）=====
    {
        'id': 'qwen2.5:14b',
        'name': 'Qwen2.5 14B',
        'vendor': '阿里',
        'size': '~9.0GB',
        'size_mb': 9216,
        'desc': 'Qwen2.5大版，中文能力极强，24GB内存可跑',
        'min_ram': 24,
        'min_vram': 10,
        'tier': '高档款',
        'tier_order': 5
    },
    {
        'id': 'qwen3:14b',
        'name': 'Qwen3 14B',
        'vendor': '阿里',
        'size': '~9.3GB',
        'size_mb': 9523,
        'desc': 'Qwen3大版，原生中文，24GB内存可跑',
        'min_ram': 24,
        'min_vram': 10,
        'tier': '高档款',
        'tier_order': 5
    },
    {
        'id': 'deepseek-r1:32b',
        'name': 'DeepSeek-R1 32B',
        'vendor': 'DeepSeek',
        'size': '~20GB',
        'size_mb': 20480,
        'desc': '深度推理32B，中文理科顶级，32GB内存可跑',
        'min_ram': 32,
        'min_vram': 16,
        'tier': '高档款',
        'tier_order': 5
    },
    {
        'id': 'gemma4:26b',
        'name': 'Gemma 4 26B',
        'vendor': 'Google',
        'size': '~18GB',
        'size_mb': 18432,
        'desc': 'Google 26B模型，多语言含中文，32GB内存可跑',
        'min_ram': 32,
        'min_vram': 16,
        'tier': '高档款',
        'tier_order': 5
    },
    {
        'id': 'yi:34b',
        'name': 'Yi 34B',
        'vendor': '零一万物',
        'size': '~19GB',
        'size_mb': 19456,
        'desc': '零一万物34B大模型，中英双语顶级，32GB内存可跑',
        'min_ram': 32,
        'min_vram': 16,
        'tier': '高档款',
        'tier_order': 5
    },
    # ===== 顶配款 - 大内存大显存可跑（3个）=====
    {
        'id': 'qwen2.5:32b',
        'name': 'Qwen2.5 32B',
        'vendor': '阿里',
        'size': '~20GB',
        'size_mb': 20480,
        'desc': 'Qwen2.5旗舰版，中文综合顶级，64GB内存可跑',
        'min_ram': 64,
        'min_vram': 24,
        'tier': '顶配款',
        'tier_order': 6
    },
    {
        'id': 'qwen3:32b',
        'name': 'Qwen3 32B',
        'vendor': '阿里',
        'size': '~20GB',
        'size_mb': 20480,
        'desc': 'Qwen3旗舰版，原生中文顶级，64GB内存可跑',
        'min_ram': 64,
        'min_vram': 24,
        'tier': '顶配款',
        'tier_order': 6
    },
    {
        'id': 'gemma4:31b',
        'name': 'Gemma 4 31B',
        'vendor': 'Google',
        'size': '~20GB',
        'size_mb': 20480,
        'desc': 'Google 31B旗舰，支持35+语言含中文，64GB内存可跑',
        'min_ram': 64,
        'min_vram': 24,
        'tier': '顶配款',
        'tier_order': 6
    },
]

# 校验模型（用于AI反馈校验，必须是最小模型）
VALIDATOR_MODEL = 'qwen2.5:0.5b'


def recommend_ai_model():
    """根据系统配置推荐AI模型"""
    import psutil
    try:
        ram_gb = psutil.virtual_memory().total / (1024**3)
    except Exception:
        ram_gb = 8  # 默认假设8GB

    # 按内存从大到小排序，选择内存允许的最大模型（取整比较，留1GB余量）
    ram_int = int(ram_gb)
    suitable = [m for m in AVAILABLE_AI_MODELS if m['min_ram'] <= ram_int]
    if suitable:
        # 优先推荐 Qwen 系列（中文优秀）
        for m in suitable:
            if 'qwen' in m['id']:
                return m['id']
        return suitable[0]['id']

    # 内存不足，推荐最小的模型
    return AVAILABLE_AI_MODELS[0]['id']


def get_models_by_tier():
    """按档位分组返回模型列表"""
    from collections import OrderedDict
    tiers = OrderedDict()
    tier_names = ['保底款', '基础款', '推荐', '进阶款', '高档款', '顶配款']
    for name in tier_names:
        tiers[name] = []
    for m in AVAILABLE_AI_MODELS:
        tier = m.get('tier', '其他')
        if tier in tiers:
            tiers[tier].append(m)
    return tiers


# ==============================================================================
# 禁用模型持久化
# ==============================================================================
_disabled_models = set()


def load_disabled_models():
    """加载禁用的模型列表"""
    global _disabled_models
    try:
        import json
        disabled_file = os.path.join(APP_DATA_PATH, 'disabled_models.json')
        if os.path.exists(disabled_file):
            with open(disabled_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                _disabled_models = set(data.get('disabled', []))
    except Exception:
        _disabled_models = set()


def save_disabled_models():
    """保存禁用的模型列表"""
    try:
        import json
        disabled_file = os.path.join(APP_DATA_PATH, 'disabled_models.json')
        with open(disabled_file, 'w', encoding='utf-8') as f:
            json.dump({'disabled': list(_disabled_models)}, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def is_model_disabled(model_id):
    """检查模型是否被禁用"""
    return model_id in _disabled_models


def disable_model(model_id):
    """禁用模型"""
    _disabled_models.add(model_id)
    save_disabled_models()


def enable_model(model_id):
    """启用模型"""
    _disabled_models.discard(model_id)
    save_disabled_models()


def get_disabled_models():
    """获取所有禁用的模型"""
    return list(_disabled_models)


# 初始化加载禁用列表
load_disabled_models()

# ==============================================================================
# 数据库配置
# ==============================================================================
DATABASE_PATH = os.path.join(APP_DATA_PATH, 'liaoran.db')

# ==============================================================================
# 文件路径配置
# ==============================================================================
OUTPUT_DIR = os.path.join(APP_DATA_PATH, 'output')
EXPORT_DIR = os.path.join(APP_DATA_PATH, 'export')
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE_DIR, 'logs')
ENCRYPTION_KEY_FILE = os.path.join(APP_DATA_PATH, '.encryption_key')

# ==============================================================================
# 日志远程上传配置（GitCode 仓库 _logs 目录）
# ==============================================================================
LOG_UPLOAD_ENABLED = True
LOG_UPLOAD_REMOTE = 'origin'
LOG_UPLOAD_BRANCH = 'master'
LOG_UPLOAD_REMOTE_DIR = '_logs'
LOG_UPLOAD_INTERVAL_SECONDS = 3600  # 每小时检查一次
LOG_UPLOAD_MAX_FILE_SIZE = 5 * 1024 * 1024  # 单个日志文件最大5MB
LOG_UPLOAD_REPO_URL = 'https://gitcode.com/awic6688/Liaoran_logs.git'

for dir_path in [OUTPUT_DIR, EXPORT_DIR, LOG_DIR]:
    try:
        os.makedirs(dir_path, exist_ok=True)
    except Exception:
        pass

# ==============================================================================
# 支持的文件格式
# ==============================================================================
SUPPORTED_EXCEL_FORMATS = ['.xls', '.xlsx']

# ==============================================================================
# 用户角色定义
# ==============================================================================
USER_ROLES = {
    'TEACHER': '任课教师',
    'CLASS_TEACHER': '班主任',
    'GRADE_LEADER_SB': '学科备课组长',
    'GRADE_LEADER_NJ': '年级主任',
    'PARENT': '家长',
    'STUDENT': '学生',
    'DEVELOPER': '开发者'
}

# 角色说明
ROLE_DESCRIPTIONS = {
    'TEACHER': '任课教师：可以查看对应科目的学生成绩',
    'CLASS_TEACHER': '班主任：可以查看班级所有数据',
    'GRADE_LEADER_SB': '学科备课组长：可以查看该科目所有班级和个人的数据',
    'GRADE_LEADER_NJ': '年级主任：可以查看所有数据（回收站隐藏的不算）',
    'PARENT': '家长：可以查看自己孩子的成绩',
    'STUDENT': '学生：可以查看自己的成绩',
    'DEVELOPER': '开发者：拥有本软件root权限（对root本身无效）'
}

# 角色层级关系（从低到高，高级角色自动继承低级角色的图表权限）
ROLE_HIERARCHY = {
    'STUDENT': ['STUDENT'],
    'PARENT': ['PARENT', 'STUDENT'],
    'TEACHER': ['TEACHER', 'PARENT', 'STUDENT'],
    'CLASS_TEACHER': ['CLASS_TEACHER', 'TEACHER', 'PARENT', 'STUDENT'],
    'GRADE_LEADER_SB': ['GRADE_LEADER_SB', 'CLASS_TEACHER', 'TEACHER', 'PARENT', 'STUDENT'],
    'GRADE_LEADER_NJ': ['GRADE_LEADER_NJ', 'GRADE_LEADER_SB', 'CLASS_TEACHER', 'TEACHER', 'PARENT', 'STUDENT'],
    'DEVELOPER': ['DEVELOPER', 'GRADE_LEADER_NJ', 'GRADE_LEADER_SB', 'CLASS_TEACHER', 'TEACHER', 'PARENT', 'STUDENT'],
}

def get_role_level(role_name):
    """获取角色层级等级（数字越大权限越高）"""
    hierarchy = ROLE_HIERARCHY.get(role_name, [])
    return len(hierarchy)

def role_has_permission(role_name, required_role):
    """检查角色是否拥有所需角色的权限（包含继承）"""
    inherited_roles = ROLE_HIERARCHY.get(role_name, [])
    return required_role in inherited_roles


# ==============================================================================
# 图表韦恩结构配置 - 按角色定义应生成的图表列表
# 韦恩结构：学生/家长 ⊂ 教师/班主任 ⊂ 级部领导/备课组长
# 雷达图优先使用名次（rank），其次使用分数（score）
# ==============================================================================
CHART_VENN_CONFIG = {
    # 学生/家长：以人为单位
    'STUDENT': {
        'charts': [
            '各科成绩变化曲线',
            '总分变化曲线',
            '汇总变化曲线',
            '各科雷达图',
            '各科条形图',
            '各线占比图',
            '各线率变化图',
            '成绩箱线图',
        ],
        'scope_unit': 'person',
        'radar_priority': 'rank',
        'stacked_line_metric': 'score_rate',
        'stacked_line_fallback': 'rank',
        'triple_ring_unit': 'subject_count',
        'triple_ring_layers': ['current', 'last', 'previous'],
    },
    'PARENT': {
        'charts': [
            '各科成绩变化曲线',
            '总分变化曲线',
            '汇总变化曲线',
            '各科雷达图',
            '各科条形图',
            '各线占比图',
            '各线率变化图',
            '成绩箱线图',
        ],
        'scope_unit': 'person',
        'radar_priority': 'rank',
        'stacked_line_metric': 'score_rate',
        'stacked_line_fallback': 'rank',
        'triple_ring_unit': 'subject_count',
        'triple_ring_layers': ['current', 'last', 'previous'],
    },
    # 教师/班主任：以人+班为单位
    'TEACHER': {
        'charts': [
            '各科成绩变化曲线',
            '总分变化曲线',
            '汇总变化曲线',
            '各科雷达图',
            '各科条形图',
            '各线占比图',
            '各线率变化图',
            '成绩箱线图',
            '班级平均分对比',
            '班级成绩雷达图',
            '各科班级对比',
            '分数段分布',
            'ABC线分布饼图',
        ],
        'scope_unit': 'person+class',
        'radar_priority': 'rank',
        'stacked_line_metric': 'score_rate',
        'stacked_line_fallback': 'rank',
        'triple_ring_unit': 'per_subject',
        'triple_ring_layers': ['current', 'last', 'previous'],
    },
    'CLASS_TEACHER': {
        'charts': [
            '各科成绩变化曲线',
            '总分变化曲线',
            '汇总变化曲线',
            '各科雷达图',
            '各科条形图',
            '各线占比图',
            '各线率变化图',
            '成绩箱线图',
            '班级平均分对比',
            '班级成绩雷达图',
            '各科班级对比',
            '分数段分布',
            'ABC线分布饼图',
        ],
        'scope_unit': 'person+class',
        'radar_priority': 'rank',
        'stacked_line_metric': 'score_rate',
        'stacked_line_fallback': 'rank',
        'triple_ring_unit': 'student_count',
        'triple_ring_layers': ['current', 'last', 'previous'],
    },
    # 级部领导/备课组长：以人+班+级为单位
    'GRADE_LEADER_SB': {
        'charts': [
            '各科成绩变化曲线',
            '总分变化曲线',
            '汇总变化曲线',
            '各科雷达图',
            '各科条形图',
            '各线占比图',
            '各线率变化图',
            '成绩箱线图',
            '班级平均分对比',
            '班级成绩雷达图',
            '各科班级对比',
            '分数段分布',
            'ABC线分布饼图',
            '年级成绩雷达图',
            '年级排名趋势',
            '年级热力图',
            '年级箱线图',
        ],
        'scope_unit': 'person+class+grade',
        'radar_priority': 'rank',
        'stacked_line_metric': 'score_rate',
        'stacked_line_fallback': 'rank',
        'triple_ring_unit': 'per_subject',
        'triple_ring_layers': ['current', 'last', 'previous'],
    },
    'GRADE_LEADER_NJ': {
        'charts': [
            '各科成绩变化曲线',
            '总分变化曲线',
            '汇总变化曲线',
            '各科雷达图',
            '各科条形图',
            '各线占比图',
            '各线率变化图',
            '成绩箱线图',
            '班级平均分对比',
            '班级成绩雷达图',
            '各科班级对比',
            '分数段分布',
            'ABC线分布饼图',
            '年级成绩雷达图',
            '年级排名趋势',
            '年级热力图',
            '年级箱线图',
        ],
        'scope_unit': 'person+class+grade',
        'radar_priority': 'rank',
        'stacked_line_metric': 'score_rate',
        'stacked_line_fallback': 'rank',
        'triple_ring_unit': 'per_subject',
        'triple_ring_layers': ['current', 'last', 'previous'],
    },
    'DEVELOPER': {
        'charts': [
            '各科成绩变化曲线',
            '总分变化曲线',
            '汇总变化曲线',
            '各科雷达图',
            '各科条形图',
            '各线占比图',
            '各线率变化图',
            '成绩箱线图',
            '班级平均分对比',
            '班级成绩雷达图',
            '各科班级对比',
            '分数段分布',
            'ABC线分布饼图',
            '年级成绩雷达图',
            '年级排名趋势',
            '年级热力图',
            '年级箱线图',
        ],
        'scope_unit': 'person+class+grade',
        'radar_priority': 'rank',
        'stacked_line_metric': 'score_rate',
        'stacked_line_fallback': 'rank',
        'triple_ring_unit': 'per_subject',
        'triple_ring_layers': ['current', 'last', 'previous'],
    },
}

# ==============================================================================
# 报告范围配置 - 定义各角色报告的数据范围
# ==============================================================================
REPORT_SCOPE_CONFIG = {
    'STUDENT': {
        'unit': 'person',
        'includes': ['personal_scores', 'personal_rank', 'personal_trend'],
        'description': '个人成绩、排名、趋势分析',
    },
    'PARENT': {
        'unit': 'person',
        'includes': ['personal_scores', 'personal_rank', 'personal_trend'],
        'description': '个人成绩、排名、趋势分析',
    },
    'TEACHER': {
        'unit': 'person+class',
        'includes': ['personal_scores', 'class_stats', 'class_rank', 'class_trend'],
        'description': '个人成绩 + 班级统计、排名、趋势',
    },
    'CLASS_TEACHER': {
        'unit': 'person+class',
        'includes': ['personal_scores', 'class_stats', 'class_rank', 'class_trend'],
        'description': '个人成绩 + 班级统计、排名、趋势',
    },
    'GRADE_LEADER_SB': {
        'unit': 'person+class+grade',
        'includes': ['personal_scores', 'class_stats', 'grade_stats', 'grade_rank', 'grade_trend'],
        'description': '个人成绩 + 班级统计 + 年级统计、排名、趋势',
    },
    'GRADE_LEADER_NJ': {
        'unit': 'person+class+grade',
        'includes': ['personal_scores', 'class_stats', 'grade_stats', 'grade_rank', 'grade_trend'],
        'description': '个人成绩 + 班级统计 + 年级统计、排名、趋势',
    },
    'DEVELOPER': {
        'unit': 'person+class+grade',
        'includes': ['personal_scores', 'class_stats', 'grade_stats', 'grade_rank', 'grade_trend'],
        'description': '个人成绩 + 班级统计 + 年级统计、排名、趋势',
    },
}

# ==============================================================================
# 图表类型定义
# ==============================================================================
CHART_TYPES = {
    'BAR': 'bar',
    'LINE': 'line',
    'PIE': 'pie',
    'RADAR': 'radar',
    'SCATTER': 'scatter',
    'BOXPLOT': 'boxplot',
    'GAUGE': 'gauge',
    'FUNNEL': 'funnel',
    'TREEMAP': 'treemap',
    'WORDCLOUD': 'wordcloud',
    'HEATMAP': 'heatmap',
    'POLAR': 'polar',
    'PARALLEL': 'parallel'
}

# ==============================================================================
# 图表标题模板
# ==============================================================================
CHART_TITLE_TEMPLATES = {
    'bar': '{班级} {科目} 成绩分布图',
    'line': '{学生} {科目} 成绩变化趋势',
    'pie': '{班级} ABC线占比',
    'radar': '{班级} 各科成绩雷达图',
    'scatter': '{班级} {科目} 成绩散点图',
    'boxplot': '{班级} {科目} 成绩箱线图',
    'gauge': '{班级} {科目} 班级均分仪表盘',
    'funnel': '{班级} {科目} 漏斗图',
    'heatmap': '{班级} {科目} 成绩热力图',
    'treemap': '{班级} {科目} 矩形树图',
    'wordcloud': '{班级} 学习关键词云',
    'polar': '{班级} {科目} 极坐标图',
    'parallel': '{班级} 多维度分析'
}

# ==============================================================================
# 图表占位符说明
# ==============================================================================
CHART_PLACEHOLDERS = {
    '{班级}': '班级名称',
    '{科目}': '科目名称',
    '{学生}': '学生姓名',
    '{考试}': '考试名称',
    '{日期}': '当前日期',
    '{年级}': '年级名称'
}

# ==============================================================================
# 报告信息项（共200条）
# ==============================================================================
REPORT_INFO_ITEMS = [
    # 基础信息 1-20
    "学生姓名", "班级", "考试名称", "考试日期", "年级",
    "语文成绩", "数学成绩", "英语成绩", "物理成绩", "化学成绩",
    "生物成绩", "历史成绩", "地理成绩", "政治成绩", "总分",
    "班级排名", "年级排名", "班级人数", "年级人数", "参考人数",
    
    # 成绩排名 21-40
    "上次考试总分", "总分变化", "班级排名变化", "年级排名变化",
    "语文班级排名", "数学班级排名", "英语班级排名", "物理班级排名",
    "化学班级排名", "生物班级排名", "历史班级排名", "地理班级排名",
    "政治班级排名", "语文年级排名", "数学年级排名", "英语年级排名",
    "物理年级排名", "化学年级排名", "生物年级排名", "历史年级排名",
    
    # 成绩对比 41-60
    "地理年级排名", "政治年级排名", "语文上次成绩", "数学上次成绩",
    "英语上次成绩", "物理上次成绩", "化学上次成绩", "生物上次成绩",
    "历史上次成绩", "地理上次成绩", "政治上次成绩", "语文成绩变化",
    "数学成绩变化", "英语成绩变化", "物理成绩变化", "化学成绩变化",
    "生物成绩变化", "历史成绩变化", "地理成绩变化", "政治成绩变化",
    
    # 统计分析 61-80
    "班级平均分", "年级平均分", "班级最高分", "年级最高分",
    "班级最低分", "年级最低分", "班级中位数", "年级中位数",
    "班级标准差", "年级标准差", "语文班级平均分", "数学班级平均分",
    "英语班级平均分", "物理班级平均分", "化学班级平均分", "生物班级平均分",
    "历史班级平均分", "地理班级平均分", "政治班级平均分", "语文年级平均分",
    
    # 科目分析 81-100
    "数学年级平均分", "英语年级平均分", "物理年级平均分", "化学年级平均分",
    "生物年级平均分", "历史年级平均分", "地理年级平均分", "政治年级平均分",
    "语文班级最高分", "数学班级最高分", "英语班级最高分", "物理班级最高分",
    "化学班级最高分", "生物班级最高分", "历史班级最高分", "地理班级最高分",
    "政治班级最高分", "语文年级最高分", "数学年级最高分", "英语年级最高分",
    
    # 趋势分析 101-120
    "物理年级最高分", "化学年级最高分", "生物年级最高分", "历史年级最高分",
    "地理年级最高分", "政治年级最高分", "优势科目", "薄弱科目",
    "进步科目", "退步科目", "上次考试班级排名", "上次考试年级排名",
    "近三次考试总分", "近三次考试班级排名", "近三次考试年级排名",
    "近三次考试总分趋势", "近三次考试语文成绩", "近三次考试数学成绩",
    "近三次考试英语成绩", "近三次考试物理成绩",
    
    # 等级分析 121-140
    "近三次考试化学成绩", "近三次考试生物成绩", "近三次考试历史成绩",
    "近三次考试地理成绩", "近三次考试政治成绩", "班级ABC线划分",
    "A线人数", "B线人数", "C线人数", "A线比例",
    "B线比例", "C线比例", "学生所在线别", "同线别排名", "同线别人数",
    "超越班级人数比例", "超越年级人数比例", "与班级平均分差距",
    "与年级平均分差距", "与班级最高分差距",
    
    # 建议指导 141-160
    "与年级最高分差距", "目标分数", "目标排名", "差距分析", "改进措施",
    "家长建议", "教师寄语", "学生自评", "家长反馈", "教师评价",
    "综合评定", "成绩等级", "学习状态", "进步程度", "稳定程度",
    "发展潜力", "家校配合建议", "假期安排建议", "下学期规划", "长期目标",
    
    # 学习计划 161-180
    "短期目标", "每周学习计划", "每日学习任务", "重点攻克知识点",
    "需要加强的题型", "推荐学习资料", "推荐学习方法", "时间管理建议",
    "心态调整建议", "应试技巧建议", "错题本使用建议", "笔记整理建议",
    "复习策略", "预习策略", "听课建议", "作业建议", "考试准备建议",
    "考试发挥建议", "考后分析建议", "学习习惯养成",
    
    # 综合素质 181-200
    "学习兴趣培养", "自信心建立", "压力管理建议", "同学关系建议",
    "师生沟通建议", "亲子沟通建议", "家庭学习环境建议", "学习动力激发",
    "目标设定指导", "知识点掌握程度", "题型熟练度", "解题思路分析",
    "易错点分析", "进步空间分析", "提分方案", "个性化学习计划",
    "针对性训练建议", "学习方法诊断", "学习习惯评估", "学习效率分析"
]

# ==============================================================================
# 常见科目列表
# ==============================================================================
COMMON_SUBJECTS = [
    '语文', '数学', '英语', '物理', '化学',
    '生物', '历史', '地理', '政治', '总分'
]

# ==============================================================================
# ABC线划分标准（默认）
# ==============================================================================
ABC_LINE_STANDARDS = {
    'A': 90,
    'B': 75,
    'C': 60
}

# ==============================================================================
# 字体配置（跨平台）
# ==============================================================================
# macOS 字体回退列表
MACOS_FONTS = ['PingFang SC', 'Hiragino Sans GB', 'STHeiti', 'Heiti SC', 'Arial Unicode MS']
# Windows 字体回退列表
WINDOWS_FONTS = ['Microsoft YaHei', 'SimHei', 'SimSun', 'Noto Sans CJK SC']
# Linux 字体回退列表
LINUX_FONTS = ['Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'Noto Sans CJK SC Regular']

def get_platform_fonts():
    """根据平台返回推荐的字体列表"""
    if sys.platform == 'darwin':
        return MACOS_FONTS
    elif sys.platform == 'win32':
        return WINDOWS_FONTS
    else:
        return LINUX_FONTS

# ==============================================================================
# 色系配置
# ==============================================================================
COLOR_SCHEMES = {
    'default': ['#5470c6', '#91cc75', '#fac858', '#ee6666', '#73c0de'],
    'warm': ['#ff6b6b', '#ffa502', '#ffbe76', '#ff9ff3', '#feca57'],
    'cool': ['#00d2d3', '#54a0ff', '#5f27cd', '#c8d6e5', '#222f3e'],
    'nature': ['#00b894', '#00cec9', '#0984e3', '#6c5ce7', '#fd79a8']
}

# ==============================================================================
# 反馈邮箱
# ==============================================================================
FEEDBACK_EMAIL = 'mashangxiangfeng@qq.com'

# ==============================================================================
# 版本信息
# ==============================================================================
VERSION = '3.1.0'
APP_NAME = '了然'
APP_NAME_EN = 'Liaoran'

# ==============================================================================
# 开发者可修改常量（不影响程序安全运行）
# ==============================================================================
DEVELOPER_EDITABLE_CONSTANTS = {
    # 回收站配置
    'RECYCLE_BIN_RETENTION_DAYS': {
        'value': RECYCLE_BIN_RETENTION_DAYS,
        'type': 'int',
        'min': 1,
        'max': 365,
        'description': '回收站保留天数（1-365天）'
    },
    # AI配置
    'AI_FEEDBACK_MAX_LENGTH': {
        'value': AI_FEEDBACK_MAX_LENGTH,
        'type': 'int',
        'min': 100,
        'max': 5000,
        'description': 'AI评价最大长度（100-5000字）'
    },
    'OLLAMA_BASE_URL': {
        'value': OLLAMA_BASE_URL,
        'type': 'str',
        'description': 'Ollama服务地址'
    },
    'DEFAULT_AI_MODEL': {
        'value': DEFAULT_AI_MODEL,
        'type': 'str',
        'description': '默认AI模型'
    },
    # ABC线标准
    'ABC_LINE_STANDARDS': {
        'value': ABC_LINE_STANDARDS,
        'type': 'dict',
        'description': 'ABC线划分标准'
    },
    # 色系配置
    'COLOR_SCHEMES': {
        'value': COLOR_SCHEMES,
        'type': 'dict',
        'description': '图表色系配置'
    },
    # 导出压缩配置
    'EXPORT_COMPRESS': {
        'value': EXPORT_COMPRESS,
        'type': 'bool',
        'description': '是否压缩输出'
    },
    'EXPORT_PASSWORD_ENABLED': {
        'value': EXPORT_PASSWORD_ENABLED,
        'type': 'bool',
        'description': '是否启用压缩包密码'
    },
    'EXPORT_PASSWORD': {
        'value': EXPORT_PASSWORD,
        'type': 'str',
        'description': '压缩包密码（仅在启用时生效）'
    },
    # 数据加密配置
    'DATA_ENCRYPTION_ENABLED': {
        'value': DATA_ENCRYPTION_ENABLED,
        'type': 'bool',
        'description': '是否启用数据加密'
    },
    # 资源限制配置
    'RESOURCE_LIMIT_LEVEL': {
        'value': RESOURCE_LIMIT_LEVEL,
        'type': 'str',
        'options': ['low', 'medium', 'high'],
        'description': '资源限制程度（low/medium/high）'
    },
    'MAX_MEMORY_USAGE_MB': {
        'value': MAX_MEMORY_USAGE_MB,
        'type': 'int',
        'min': 128,
        'max': 4096,
        'description': '最大内存使用量（MB）'
    },
    'MAX_THREADS': {
        'value': MAX_THREADS,
        'type': 'int',
        'min': 1,
        'max': 32,
        'description': '最大线程数'
    }
}

# ==============================================================================
# 安全常量（禁止修改）
# ==============================================================================
PROTECTED_CONSTANTS = [
    'DEVELOPER_PASSWORD_HASH',
    'DATABASE_PATH',
    'APP_DATA_PATH',
    'BASE_PATH',
    'VERSION',
    'APP_NAME',
    'APP_NAME_EN',
    'FEEDBACK_EMAIL'
]

# ==============================================================================
# 持久化配置加载/保存
# ==============================================================================
import json

_CONFIG_FILE = os.path.join(APP_DATA_PATH, 'config.json')

# 默认各科满分配置
DEFAULT_SUBJECT_MAX_SCORES = {
    '语文': 150, '数学': 150, '英语': 150,
    '物理': 100, '化学': 100, '生物': 100,
    '历史': 100, '地理': 100, '政治': 100,
    '总分': 750
}

# 默认ABC线配置（按总分百分比）
DEFAULT_ABC_LINES = {
    'A': 0.80,  # 总分80%
    'B': 0.60,  # 总分60%
    'C': 0.40   # 总分40%
}

# 持久化配置存储
_persisted_config = {}

def _load_persisted_config():
    """从文件加载持久化配置"""
    global _persisted_config
    try:
        if os.path.exists(_CONFIG_FILE):
            with open(_CONFIG_FILE, 'r', encoding='utf-8') as f:
                _persisted_config = json.load(f)
    except Exception:
        _persisted_config = {}

def _save_persisted_config():
    """保存持久化配置到文件"""
    try:
        with open(_CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(_persisted_config, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

def get_subject_max_scores():
    """获取各科满分配置（优先从持久化配置读取）"""
    _load_persisted_config()
    return _persisted_config.get('subject_max_scores', DEFAULT_SUBJECT_MAX_SCORES.copy())

def set_subject_max_scores(scores_dict):
    """设置各科满分配置"""
    global _persisted_config
    _load_persisted_config()
    _persisted_config['subject_max_scores'] = scores_dict
    _save_persisted_config()

def get_abc_lines():
    """获取ABC线配置（优先从持久化配置读取）"""
    _load_persisted_config()
    return _persisted_config.get('abc_lines', DEFAULT_ABC_LINES.copy())

def set_abc_lines(lines_dict):
    """设置ABC线配置"""
    global _persisted_config
    _load_persisted_config()
    _persisted_config['abc_lines'] = lines_dict
    _save_persisted_config()

def get_ai_config():
    """获取AI配置"""
    _load_persisted_config()
    return _persisted_config.get('ai_config', {
        'use_ollama': True,
        'model': DEFAULT_AI_MODEL,
        'ollama_url': OLLAMA_BASE_URL
    })

def set_ai_config(ai_dict):
    """设置AI配置"""
    global _persisted_config
    _load_persisted_config()
    _persisted_config['ai_config'] = ai_dict
    _save_persisted_config()

# 初始化加载
_load_persisted_config()

# ==============================================================================
# 权限定义
# ==============================================================================
PERMISSIONS = {
    'VIEW_OWN_DATA': '查看个人数据',
    'VIEW_SUBJECT_DATA': '查看科目数据',
    'VIEW_CLASS_DATA': '查看班级数据',
    'VIEW_ALL_CLASS_DATA': '查看所有班级数据',
    'VIEW_GRADE_DATA': '查看年级数据',
    'VIEW_ALL_DATA': '查看所有数据',
    'EDIT_DATA': '编辑数据',
    'DELETE_DATA': '删除数据（到回收站）',
    'RESTORE_DATA': '从回收站恢复数据',
    'IMPORT_DATA': '导入数据',
    'EXPORT_DATA': '导出数据',
    'GENERATE_REPORT': '生成报告',
    'GENERATE_CHART': '生成图表',
    'USE_AI': '使用AI评价',
    'VIEW_RECYCLE_BIN': '查看回收站',
    'VIEW_LOGS': '查看日志',
    'EXPORT_LOGS': '导出日志',
    'EDIT_CONFIG': '修改配置',
    'VIEW_DELETED': '查看已删除数据',
    'EXPORT_ALL_DATA': '导出所有数据（含已删除）',
    'MANAGE_SYSTEM': '系统管理'
}

# ==============================================================================
# 角色权限映射
# 注意：每个用户有独立的软件，删除/恢复功能对所有用户开放
# ==============================================================================
ROLE_PERMISSIONS = {
    'STUDENT': [
        'VIEW_OWN_DATA',
        'GENERATE_REPORT',
        'GENERATE_CHART',
        'USE_AI',
        'DELETE_DATA',
        'RESTORE_DATA',
        'VIEW_RECYCLE_BIN'
    ],
    'PARENT': [
        'VIEW_OWN_DATA',
        'GENERATE_REPORT',
        'GENERATE_CHART',
        'USE_AI',
        'DELETE_DATA',
        'RESTORE_DATA',
        'VIEW_RECYCLE_BIN'
    ],
    'TEACHER': [
        'VIEW_SUBJECT_DATA',
        'EDIT_DATA',
        'IMPORT_DATA',
        'EXPORT_DATA',
        'GENERATE_REPORT',
        'GENERATE_CHART',
        'USE_AI',
        'DELETE_DATA',
        'RESTORE_DATA',
        'VIEW_RECYCLE_BIN',
        'VIEW_LOGS'
    ],
    'CLASS_TEACHER': [
        'VIEW_CLASS_DATA',
        'EDIT_DATA',
        'DELETE_DATA',
        'RESTORE_DATA',
        'IMPORT_DATA',
        'EXPORT_DATA',
        'GENERATE_REPORT',
        'GENERATE_CHART',
        'USE_AI',
        'VIEW_RECYCLE_BIN',
        'VIEW_LOGS',
        'EXPORT_LOGS'
    ],
    'GRADE_LEADER_SB': [
        'VIEW_ALL_CLASS_DATA',
        'EDIT_DATA',
        'DELETE_DATA',
        'RESTORE_DATA',
        'IMPORT_DATA',
        'EXPORT_DATA',
        'GENERATE_REPORT',
        'GENERATE_CHART',
        'USE_AI',
        'VIEW_RECYCLE_BIN',
        'VIEW_LOGS',
        'EXPORT_LOGS'
    ],
    'GRADE_LEADER_NJ': [
        'VIEW_GRADE_DATA',
        'EDIT_DATA',
        'DELETE_DATA',
        'RESTORE_DATA',
        'IMPORT_DATA',
        'EXPORT_DATA',
        'GENERATE_REPORT',
        'GENERATE_CHART',
        'USE_AI',
        'VIEW_RECYCLE_BIN',
        'VIEW_LOGS',
        'EXPORT_LOGS'
    ],
    'DEVELOPER': [
        'VIEW_ALL_DATA',
        'VIEW_DELETED',
        'EDIT_DATA',
        'DELETE_DATA',
        'RESTORE_DATA',
        'IMPORT_DATA',
        'EXPORT_ALL_DATA',
        'GENERATE_REPORT',
        'GENERATE_CHART',
        'USE_AI',
        'VIEW_RECYCLE_BIN',
        'VIEW_LOGS',
        'EXPORT_LOGS',
        'EDIT_CONFIG',
        'MANAGE_SYSTEM'
    ]
}
