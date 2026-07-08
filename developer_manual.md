# 了然 v3.1.0 开发者文档

---

## 目录

1. [项目结构](#项目结构)
2. [核心模块](#核心模块)
3. [数据库模块](#数据库模块)
4. [AI模块](#ai模块)
5. [图表模块](#图表模块)
6. [数据导入模块](#数据导入模块)
7. [工具模块](#工具模块)
8. [GUI模块](#gui模块)
9. [扩展开发](#扩展开发)
10. [打包部署](#打包部署)
11. [安全信息](#安全信息)

---

## 安全信息

### 开发者密码

**当前密码**: `4686`

**bcrypt哈希值**: `$2b$12$dnToXwgeU1TKQXQDoOhXMub25xxNElnJuedstKkShx4cKGMNsmv9O`

**验证函数**:
```python
import config
config.verify_developer_password(password)  # 返回 True/False
```

**安全说明**:
- 密码使用 bcrypt 哈希存储，不再明文保存
- 登录时通过 `verify_developer_password()` 进行哈希验证
- 切勿将明文密码提交到版本控制

---

## 项目结构

---

## 项目结构

```
/workspace/
├── config.py              # 全局配置
├── main.py                # 主程序入口
├── gui.py                 # GUI入口
├── test.py                # 测试脚本
├── requirements.txt       # 依赖列表
├── ai/                    # AI模块
│   ├── __init__.py
│   ├── ai_module.py       # AI评价引擎
│   └── ollama_manager.py  # Ollama管理
├── charts/                # 图表模块
│   ├── __init__.py
│   └── chart_generator.py # 图表生成器
├── data/                  # 数据模块
│   ├── __init__.py
│   ├── database.py        # 数据库管理
│   └── importer.py        # 数据导入
├── ui/                    # UI模块
│   ├── __init__.py
│   ├── login_screen.py    # 登录界面
│   ├── main_screen.py     # 主界面
│   ├── data_management.py # 数据管理
│   ├── report_generation.py # 报告生成
│   ├── chart_generation.py # 图表生成
│   ├── system_settings.py # 系统设置
│   └── developer_tools.py # 开发者工具
└── utils/                 # 工具模块
    ├── __init__.py
    ├── logger.py          # 日志系统
    ├── security.py        # 安全模块
    ├── encryption.py      # 加密模块
    ├── export_helper.py   # 导出助手
    ├── report_generator.py # 报告生成
    ├── excel_reader.py    # Excel读取
    └── progress.py        # 进度显示
```

---

## 核心模块

### config.py - 全局配置

#### 核心常量

```python
APP_NAME = "了然"
VERSION = "3.1.0"
```

#### 路径配置

```python
def get_base_path() -> str
    """
    获取基础路径，支持PyInstaller打包
    返回: str - 程序所在路径
    """

def get_app_data_path() -> str
    """
    获取应用数据存储路径，跨平台兼容
    返回: str - 数据存储路径
    异常处理: 路径创建失败时返回当前目录
    """
```

#### 数据目录

```python
OUTPUT_DIR = os.path.join(APP_DATA_PATH, "output")
EXPORT_DIR = os.path.join(APP_DATA_PATH, "export")
LOG_DIR = os.path.join(APP_DATA_PATH, "logs")
ENCRYPTION_KEY_FILE = os.path.join(APP_DATA_PATH, ".encryption_key")
```

#### ABC线标准

```python
ABC_LINE_STANDARDS = {
    "A": 90,
    "B": 75,
    "C": 60
}
```

#### 用户角色与权限

```python
USER_ROLES = {
    "STUDENT": "学生",
    "PARENT": "家长",
    "TEACHER": "任课教师",
    "CLASS_TEACHER": "班主任",
    "GRADE_LEADER_SB": "学科备课组长",
    "GRADE_LEADER_NJ": "年级主任",
    "DEVELOPER": "开发者"
}

ROLE_PERMISSIONS = {
    "STUDENT": [
        "VIEW_OWN_DATA",
        "GENERATE_REPORT",
        "GENERATE_CHART",
        "USE_AI",
        "DELETE_DATA",
        "RESTORE_DATA",
        "VIEW_RECYCLE_BIN"
    ],
    "PARENT": [
        "VIEW_OWN_DATA",
        "GENERATE_REPORT",
        "GENERATE_CHART",
        "USE_AI",
        "DELETE_DATA",
        "RESTORE_DATA",
        "VIEW_RECYCLE_BIN"
    ],
    "TEACHER": [
        "VIEW_SUBJECT_DATA",
        "EDIT_DATA",
        "IMPORT_DATA",
        "EXPORT_DATA",
        "GENERATE_REPORT",
        "GENERATE_CHART",
        "USE_AI",
        "DELETE_DATA",
        "RESTORE_DATA",
        "VIEW_RECYCLE_BIN",
        "VIEW_LOGS"
    ],
    "CLASS_TEACHER": [
        "VIEW_CLASS_DATA",
        "EDIT_DATA",
        "DELETE_DATA",
        "RESTORE_DATA",
        "IMPORT_DATA",
        "EXPORT_DATA",
        "GENERATE_REPORT",
        "GENERATE_CHART",
        "USE_AI",
        "VIEW_RECYCLE_BIN",
        "VIEW_LOGS",
        "EXPORT_LOGS"
    ],
    "GRADE_LEADER_SB": [
        "VIEW_ALL_CLASS_DATA",
        "EDIT_DATA",
        "DELETE_DATA",
        "RESTORE_DATA",
        "IMPORT_DATA",
        "EXPORT_DATA",
        "GENERATE_REPORT",
        "GENERATE_CHART",
        "USE_AI",
        "VIEW_RECYCLE_BIN",
        "VIEW_LOGS",
        "EXPORT_LOGS"
    ],
    "GRADE_LEADER_NJ": [
        "VIEW_GRADE_DATA",
        "EDIT_DATA",
        "DELETE_DATA",
        "RESTORE_DATA",
        "IMPORT_DATA",
        "EXPORT_DATA",
        "GENERATE_REPORT",
        "GENERATE_CHART",
        "USE_AI",
        "VIEW_RECYCLE_BIN",
        "VIEW_LOGS",
        "EXPORT_LOGS"
    ],
    "DEVELOPER": [
        "VIEW_ALL_DATA",
        "VIEW_DELETED",
        "EDIT_DATA",
        "DELETE_DATA",
        "RESTORE_DATA",
        "IMPORT_DATA",
        "EXPORT_ALL_DATA",
        "GENERATE_REPORT",
        "GENERATE_CHART",
        "USE_AI",
        "VIEW_RECYCLE_BIN",
        "VIEW_LOGS",
        "EXPORT_LOGS",
        "EDIT_CONFIG",
        "MANAGE_SYSTEM"
    ]
}
```

---

## 数据库模块

### data/database.py

#### DatabaseManager类

```python
class DatabaseManager:
    def __init__(self, db_path: str = None)
        """
        初始化数据库管理器
        参数:
            db_path: 数据库文件路径，默认为config.DATABASE_PATH
        """
```

#### 数据库初始化

```python
def init_database(self) -> None
    """
    初始化数据库，创建所有表
    创建的表:
        - exams: 考试表
        - exam_params: 考试参数表
        - classes: 班级表
        - students: 学生表
        - subjects: 科目表
        - scores: 成绩表
        - chart_configs: 图表配置表
        - users: 用户表
        - system_config: 系统配置表
    """
```

#### 考试管理

```python
def add_exam(self, name: str, date: str, grade: str = None, params: dict = None) -> int
    """
    添加考试
    参数:
        name: 考试名称
        date: 考试日期
        grade: 年级
        params: 考试参数 {a_line, b_line, c_line, full_score}
    返回: int - 考试ID
    """

def get_exam(self, exam_id: int, include_params: bool = False) -> dict
    """
    获取考试信息
    参数:
        exam_id: 考试ID
        include_params: 是否包含考试参数
    返回: dict - 考试信息
    """

def get_all_exams(self, is_developer: bool = False) -> list
    """
    获取所有考试
    参数:
        is_developer: 是否包含已删除的考试
    返回: list - 考试列表
    """

def delete_exam(self, exam_id: int, is_developer: bool = False) -> None
    """
    删除考试（软删除）
    参数:
        exam_id: 考试ID
        is_developer: 是否永久删除
    """

def restore_exam(self, exam_id: int) -> None
    """
    恢复已删除的考试
    """
```

#### 考试参数管理

```python
def add_exam_params(self, exam_id: int, a_line: float = 90, b_line: float = 75,
                    c_line: float = 60, full_score: float = 100,
                    ranking_method: str = "standard", score_precision: int = 0,
                    description: str = "") -> None
    """
    添加或更新考试参数
    """

def get_exam_params(self, exam_id: int) -> dict
    """
    获取考试参数
    返回: {a_line, b_line, c_line, full_score, ranking_method, score_precision, description}
    """

def update_exam_params(self, exam_id: int, **kwargs) -> None
    """
    更新考试参数
    """

def calculate_abc_level(self, score: float, exam_id: int) -> str
    """
    计算成绩的ABC等级
    参数:
        score: 分数
        exam_id: 考试ID
    返回: str - "A" | "B" | "C" | "D"
    """
```

#### 班级管理

```python
def add_class(self, name: str, grade: str) -> int
    """
    添加班级
    返回: int - 班级ID
    """

def get_class(self, class_id: int) -> dict
    """
    获取班级信息
    """

def get_all_classes(self, is_developer: bool = False) -> list
    """
    获取所有班级
    """
```

#### 学生管理

```python
def add_student(self, name: str, class_id: int, student_id: str = None) -> int
    """
    添加学生
    返回: int - 学生ID
    """

def get_student(self, student_id: int) -> dict
    """
    获取学生信息
    """

def get_all_students(self, is_developer: bool = False) -> list
    """
    获取所有学生
    """

def get_students_by_class(self, class_id: int, exam_id: int = None) -> list
    """
    获取某班学生，可包含某次考试的成绩
    """
```

#### 科目管理

```python
def add_subject(self, name: str, full_score: float = 100) -> int
    """
    添加科目
    """

def get_all_subjects(self, is_developer: bool = False) -> list
    """
    获取所有科目
    """
```

#### 成绩管理

```python
def add_score(self, student_id: int, exam_id: int, subject_id: int, score: float) -> int
    """
    添加成绩
    返回: int - 成绩ID
    """

def add_scores_batch(self, scores_data: list) -> None
    """
    批量添加成绩
    参数:
        scores_data: [(student_id, exam_id, subject_id, score), ...]
    """

def get_scores_by_class(self, class_id: int, exam_id: int, subject_id: int = None) -> list
    """
    获取某班某次考试成绩
    """

def get_scores_by_exam(self, exam_id: int, subject_id: int = None) -> list
    """
    获取某次考试所有成绩
    """

def get_scores_by_student(self, student_id: int, exam_id: int = None) -> list
    """
    获取某学生的成绩
    """
```

#### 统计功能

```python
def get_database_stats(self) -> dict
    """
    获取数据库统计信息
    返回: {exams, classes, students, subjects, scores, deleted_exams}
    """

def get_subject_stats(self, exam_id: int, class_id: int = None) -> list
    """
    获取科目统计信息
    返回: [{name, avg_score, max_score, min_score, count}, ...]
    """

def calculate_abc_counts(self, exam_id: int, class_id: int = None) -> dict
    """
    计算ABC等级人数
    返回: {A, B, C, D, total, params}
    """
```

#### 回收站管理

```python
def get_recycle_bin_data(self) -> dict
    """
    获取回收站数据
    返回: {classes, students, exams, scores_count, subjects}
    """

def restore_data(self, table_name: str, record_id: int) -> tuple
    """
    恢复数据
    """

def empty_recycle_bin(self, is_developer: bool = False) -> None
    """
    清空回收站
    """
```

#### 系统配置

```python
def set_config(self, key: str, value: str) -> None
    """
    设置系统配置
    """

def get_config(self, key: str, default: str = None) -> str
    """
    获取系统配置
    """

def get_all_configs(self) -> dict
    """
    获取所有配置
    """
```

#### 内部方法

```python
def get_connection(self) -> sqlite3.Connection
    """
    获取数据库连接
    返回: sqlite3.Connection - 数据库连接对象
    """

def _ensure_db_path(self, db_path: str) -> str
    """
    确保数据库路径有效
    参数: db_path - 原始路径
    返回: str - 安全的路径
    """

def cleanup_expired_data(self) -> None
    """
    清理超过保留期的已删除数据（30天）
    """
```

---

## AI模块

### ai/ai_module.py

#### SmartAIModule类

```python
class SmartAIModule:
    def __init__(self)
        """
        初始化AI模块
        """
```

#### 模式设置

```python
def set_mode(self, online: bool) -> None
    """
    设置AI模式
    参数: online - True使用在线模式，False使用离线模式
    """

def can_use_online(self) -> bool
    """
    检查是否可以使用在线模式
    返回: bool - 是否可用
    """

def ensure_online_available(self, progress_callback: callable = None) -> bool
    """
    确保在线模式可用
    参数: progress_callback - 进度回调函数
    返回: bool - 是否成功
    """
```

#### 评价生成

```python
def generate_student_feedback(self, student_data: dict, class_avg: float = None,
                               historical_data: dict = None,
                               progress_callback: callable = None) -> tuple
    """
    生成学生评价
    参数:
        student_data: {name, class, exam, scores}
        class_avg: 班级平均分
        historical_data: 历史数据
    返回: (feedback_str, error_str)
    """

def generate_class_feedback(self, class_data: dict) -> tuple
    """
    生成班级评价
    参数:
        class_data: {class_name, exam_name, student_count, stats}
    返回: (feedback_str, error_str)
    """
```

#### 离线评价生成

```python
def _generate_smart_offline(self, student_data: dict, class_avg: float,
                           historical_data: dict) -> str
    """
    使用规则引擎生成离线评价
    返回: str - 评价内容
    """

def _analyze_grade_level(self, avg: float, scores: dict) -> str
    """
    分析成绩水平
    返回: "卓越" | "优秀" | "良好" | ...
    """

def _analyze_personality(self, scores: dict, avg: float) -> str
    """
    分析学习特点
    """

def _analyze_learning_style(self, scores: dict) -> str
    """
    分析学习风格（文科/理科/均衡）
    """

def _generate_subject_suggestions(self, scores: dict, avg: float) -> str
    """
    生成科目建议
    """

def _get_score_status(self, score: float, subject: str, avg: float) -> str
    """
    获取成绩状态描述
    """
```

#### 在线评价生成

```python
def _generate_online(self, student_data: dict, class_avg: float,
                     historical_data: dict) -> tuple
    """
    使用Ollama生成评价
    返回: (feedback_str, error_str)
    """

def _build_smart_prompt(self, student_data: dict, class_avg: float,
                        historical_data: dict) -> str
    """
    构建AI提示词
    """
```

---

### ai/ollama_manager.py

#### OllamaManager类

```python
class OllamaManager:
    def __init__(self)
        """
        初始化Ollama管理器
        """
```

#### 路径配置

```python
def _get_ollama_path(self) -> Path
    """
    获取Ollama安装路径
    返回: Path - Ollama目录
    """

def _get_ollama_bin(self) -> Path
    """
    获取Ollama可执行文件路径
    """
```

#### 平台检测

```python
def _check_platform(self) -> None
    """
    检测平台信息
    设置: self.system, self.arch
    """
```

#### 安装管理

```python
def is_installed(self) -> bool
    """
    检查Ollama是否已安装
    """

def install_ollama(self, callback: callable = None) -> bool
    """
    安装Ollama
    参数: callback - 进度回调
    返回: bool - 是否成功
    """

def _get_download_url(self) -> str
    """
    获取下载地址
    """

def _download_file(self, url: str, callback: callable = None) -> str
    """
    下载文件
    """

def _extract_archive(self, path: str) -> None
    """
    解压文件
    """
```

#### 运行管理

```python
def start_ollama(self) -> bool
    """
    启动Ollama服务
    """

def is_running(self) -> bool
    """
    检查Ollama是否运行
    """
```

#### 模型管理

```python
def pull_model(self, model_name: str = "llama2") -> bool
    """
    下载模型
    """

def check_model(self, model_name: str = "llama2") -> bool
    """
    检查模型是否已下载
    """
```

---

## 图表模块

### charts/chart_generator.py

#### ChartGenerator类

```python
class ChartGenerator:
    def __init__(self, role: str)
        """
        初始化图表生成器
        参数: role - 用户角色
        """
```

#### 图表类型管理

```python
def get_available_charts(self) -> list
    """
    获取当前角色可用的图表类型
    返回: [{'type', 'name', 'description'}, ...]
    """

def get_chart_by_type(self, chart_type: str) -> dict
    """
    获取指定类型图表的配置
    """
```

#### 图表生成

```python
def generate_chart(self, chart_type: str, data: dict, title: str = None,
                   x_template: str = None, y_template: str = None) -> tuple
    """
    生成图表
    参数:
        chart_type: 图表类型
        data: 图表数据
        title: 自定义标题
        x_template: X轴模板
        y_template: Y轴模板
    返回: (html_content, error_str)
    """

def generate_bar_chart(self, data: dict, title: str) -> str
    """
    生成柱状图
    """

def generate_line_chart(self, data: dict, title: str) -> str
    """
    生成折线图
    """

def generate_pie_chart(self, data: dict, title: str) -> str
    """
    生成饼图
    """

def generate_radar_chart(self, data: dict, title: str) -> str
    """
    生成雷达图
    """

def generate_scatter_chart(self, data: dict, title: str) -> str
    """
    生成散点图
    """

def generate_box_chart(self, data: dict, title: str) -> str
    """
    生成箱线图
    """

def generate_gauge_chart(self, data: dict, title: str) -> str
    """
    生成仪表盘
    """

def generate_heatmap_chart(self, data: dict, title: str) -> str
    """
    生成热力图
    """
```

#### 标题格式化

```python
def format_title(self, template: str, data: dict) -> str
    """
    使用占位符格式化标题
    占位符: {班级}, {科目}, {学生}, {考试}, {日期}, {年级}
    """
```

#### 颜色方案

```python
COLOR_SCHEMES = {
    "default": ["#5470c6", "#91cc75", "#fac858", "#ee6666", "#73c0de"],
    "warm": ["#ff6b6b", "#ffa502", "#ffbe76", "#ff9ff3", "#feca57"],
    "cool": ["#00d2d3", "#54a0ff", "#5f27cd", "#c8d6e5", "#222f3e"],
    "nature": ["#00b894", "#00cec9", "#0984e3", "#6c5ce7", "#fd79a8"]
}

#### 角色层级继承

```python
ROLE_HIERARCHY = {
    'STUDENT': ['STUDENT'],
    'PARENT': ['PARENT', 'STUDENT'],
    'TEACHER': ['TEACHER', 'PARENT', 'STUDENT'],
    'CLASS_TEACHER': ['CLASS_TEACHER', 'TEACHER', 'PARENT', 'STUDENT'],
    'GRADE_LEADER_SB': ['GRADE_LEADER_SB', 'CLASS_TEACHER', 'TEACHER', 'PARENT', 'STUDENT'],
    'GRADE_LEADER_NJ': ['GRADE_LEADER_NJ', 'GRADE_LEADER_SB', 'CLASS_TEACHER', 'TEACHER', 'PARENT', 'STUDENT'],
    'DEVELOPER': ['DEVELOPER', 'GRADE_LEADER_NJ', 'GRADE_LEADER_SB', 'CLASS_TEACHER', 'TEACHER', 'PARENT', 'STUDENT'],
}
```

高级角色自动继承低级角色的图表权限。例如，班主任可以看到家长和学生视角的所有图表。
```

---

## 数据导入模块

### data/importer.py

#### FlexibleImporter类

```python
class FlexibleImporter:
    def __init__(self)
        """
        初始化导入器
        """
```

#### 格式检测

```python
def detect_format(self, df: pd.DataFrame) -> tuple
    """
    自动检测Excel格式
    返回: (format_type, column_mapping)
    支持的格式:
        "wide" - 宽格式
        "long" - 长格式
        "score_with_rank" - 成绩+名次格式
        "single_subject" - 单科格式
    """

def _detect_wide_format(self, df: pd.DataFrame) -> tuple
    """
    检测宽格式
    """

def _detect_long_format(self, df: pd.DataFrame) -> tuple
    """
    检测长格式
    """

def _detect_score_with_rank_format(self, df: pd.DataFrame) -> tuple
    """
    检测成绩+名次格式（姓名 语文 语次 数学 数次...）
    """
```

#### 数据导入

```python
def import_from_excel(self, file_path: str, exam_id: int, class_id: int = None) -> dict
    """
    从Excel导入数据
    参数:
        file_path: Excel文件路径
        exam_id: 考试ID
        class_id: 班级ID
    返回: {success, imported_count, errors, warnings}
    """

def import_data(self, df: pd.DataFrame, exam_id: int, class_id: int,
                format_type: str, column_mapping: dict) -> dict
    """
    根据指定格式导入数据
    """

def _import_wide_format(self, df: pd.DataFrame, exam_id: int, class_id: int,
                        column_mapping: dict) -> dict
    """
    导入宽格式数据
    """

def _import_long_format(self, df: pd.DataFrame, exam_id: int, class_id: int,
                        column_mapping: dict) -> dict
    """
    导入长格式数据
    """

def _import_score_with_rank_format(self, df: pd.DataFrame, exam_id: int,
                                    class_id: int, column_mapping: dict) -> dict
    """
    导入成绩+名次格式
    """
```

#### 数据验证

```python
def validate_data(self, df: pd.DataFrame) -> tuple
    """
    验证数据
    返回: (is_valid, errors, warnings)
    """
```

#### 预览功能

```python
def preview_data(self, file_path: str) -> dict
    """
    预览Excel数据
    返回: {format_type, sample_data, column_info}
    """
```

---

## 工具模块

### utils/logger.py

#### Logger类

```python
class Logger:
    def __init__(self, log_dir: str = None)
        """
        初始化日志系统
        """

    def info(self, message: str) -> None
        """
        记录信息级日志
        """

    def warning(self, message: str) -> None
        """
        记录警告级日志
        """

    def error(self, message: str, exception: Exception = None) -> None
        """
        记录错误级日志
        """

    def debug(self, message: str) -> None
        """
        记录调试级日志
        """

    def get_recent_logs(self, count: int = 100) -> list
        """
        获取最近的日志
        """

    def get_log_files(self) -> list
        """
        获取所有日志文件
        """
```

---

### utils/security.py

#### SecurityManager类

```python
class SecurityManager:
    def __init__(self)
        """
        初始化安全管理器
        """

    def hash_password(self, password: str) -> str
        """
        密码哈希（SHA-256）
        """

    def verify_password(self, password: str, hashed: str) -> bool
        """
        验证密码
        """
```

#### PermissionManager类

```python
class PermissionManager:
    def __init__(self)
        """
        初始化权限管理器
        """

    def has_permission(self, role: str, permission: str) -> bool
        """
        检查用户角色是否有权限
        """

    def get_role_permissions(self, role: str) -> list
        """
        获取角色的所有权限
        """

    def get_all_roles(self) -> list
        """
        获取所有角色列表
        """
```

---

### utils/encryption.py

#### DataEncryptor类

```python
class DataEncryptor:
    def __init__(self, key_file: str = None)
        """
        初始化加密器
        """

    def generate_key(self) -> bytes
        """
        生成加密密钥
        """

    def encrypt(self, data: bytes) -> bytes
        """
        加密数据（Fernet对称加密）
        """

    def decrypt(self, encrypted: bytes) -> bytes
        """
        解密数据
        """

    def encrypt_str(self, text: str) -> str
        """
        加密字符串
        """

    def decrypt_str(self, encrypted: str) -> str
        """
        解密字符串
        """
```

---

### utils/export_helper.py

#### ExportHelper类

```python
class ExportHelper:
    def __init__(self)
        """
        初始化导出助手
        """

    def export_to_excel(self, data: list, file_path: str, sheet_name: str = "数据") -> bool
        """
        导出到Excel
        """

    def export_to_word(self, content: str, file_path: str) -> bool
        """
        导出到Word
        """

    def export_to_pdf(self, content: str, file_path: str) -> bool
        """
        导出到PDF
        """

    def export_to_zip(self, files: list, zip_path: str, password: str = None) -> bool
        """
        导出到压缩包（支持加密）
        """

    def get_export_history(self) -> list
        """
        获取导出历史
        """
```

---

### utils/report_generator.py

#### ReportGenerator类

```python
class ReportGenerator:
    def __init__(self)
        """
        初始化报告生成器
        """

    def generate_student_report(self, student_data: dict) -> str
        """
        生成学生报告
        返回: HTML内容
        """

    def generate_class_report(self, class_data: dict) -> str
        """
        生成班级报告
        """

    def generate_exam_report(self, exam_data: dict) -> str
        """
        生成考试报告
        """

    def export_report_to_pdf(self, html_content: str, file_path: str) -> bool
        """
        导出报告为PDF
        """
```

---

### utils/excel_reader.py

#### ExcelReader类

```python
class ExcelReader:
    def __init__(self)
        """
        初始化Excel读取器
        """

    def read_excel(self, file_path: str, sheet_name: int = 0) -> pd.DataFrame
        """
        读取Excel文件
        """

    def read_excel_with_format(self, file_path: str) -> tuple
        """
        读取Excel并返回格式信息
        """

    def detect_encoding(self, file_path: str) -> str
        """
        检测文件编码
        """

    def validate_excel(self, file_path: str) -> tuple
        """
        验证Excel文件
        """
```

---

### utils/progress.py

#### ProgressIndicator类

```python
class ProgressIndicator:
    def __init__(self, total: int, title: str = "进度")
        """
        初始化进度指示器
        """

    def update(self, current: int, message: str = None) -> None
        """
        更新进度
        """

    def finish(self) -> None
        """
        完成进度
        """
```

---

## GUI模块

### gui.py

#### LiaoranApp类

```python
class LiaoranApp(App):
    def build(self)
        """
        构建应用界面
        返回: ScreenManager - 屏幕管理器
        """

    def show_popup(self, title: str, message: str, size: tuple = (0.7, 0.3)) -> None
        """
        显示弹窗
        """
```

#### 界面初始化

```python
def __init__(self, **kwargs)
    """
    初始化应用
    """

    self.title = f"{config.APP_NAME} v{config.VERSION}"
    self.current_user = None
    self.current_role = None
    self.db = DatabaseManager() if DatabaseManager else None
    self.ai = AIModule() if AIModule else None
```

---

### ui/login_screen.py

#### LoginScreen类

```python
class LoginScreen(Screen):
    def on_enter(self) -> None
        """
        进入屏幕时初始化界面
        """

    def setup_ui(self) -> None
        """
        设置界面元素
        """

    def do_login(self, instance) -> None
        """
        处理登录事件
        """
```

---

### ui/main_screen.py

#### MainScreen类

```python
class MainScreen(Screen):
    def on_enter(self) -> None
        """
        进入主界面
        """

    def setup_ui(self) -> None
        """
        初始化界面
        """

    def update_header(self) -> None
        """
        更新顶部导航
        """

    def clear_content(self) -> None
        """
        清空内容区域
        """

    def show_dashboard(self, instance = None) -> None
        """
        显示仪表板
        """

    def show_exam_management(self, instance = None) -> None
        """
        显示考试管理
        """

    def show_student_management(self, instance = None) -> None
        """
        显示学生管理
        """

    def show_score_management(self, instance = None) -> None
        """
        显示成绩管理
        """

    def show_chart_generation(self, instance = None) -> None
        """
        显示图表生成
        """

    def show_report_generation(self, instance = None) -> None
        """
        显示报告生成
        """

    def show_data_import(self, instance = None) -> None
        """
        显示数据导入
        """

    def show_data_export(self, instance = None) -> None
        """
        显示数据导出
        """

    def show_system_settings(self, instance = None) -> None
        """
        显示系统设置
        """

    def show_developer_tools(self, instance = None) -> None
        """
        显示开发者工具
        """

    def show_user_manual(self, instance = None) -> None
        """
        显示用户手册
        """

    def show_recycle_bin(self, instance = None) -> None
        """
        显示回收站
        """

    def create_stat_card(self, title: str, value: str) -> BoxLayout
        """
        创建统计卡片
        """

    def refresh_exam_list(self) -> None
        """
        刷新考试列表
        """
```

---

## 主程序

### main.py

#### TerminalApp类

```python
class TerminalApp:
    """
    终端版应用，作为GUI不可用时的后备
    """

    def __init__(self)
        """
        初始化终端应用
        """

    def run(self) -> None
        """
        运行终端界面
        """

    def role_menu(self, role_choice: str) -> None
        """
        角色菜单
        """

    def user_menu(self, role: str, role_name: str) -> None
        """
        用户菜单
        """

    def show_dashboard(self) -> None
        """
        显示仪表板
        """

    def test_ai(self) -> None
        """
        测试AI功能
        """

    def test_charts(self) -> None
        """
        测试图表功能
        """

    def list_exams(self) -> None
        """
        列出考试
        """

    def developer_menu(self) -> None
        """
        开发者菜单
        """

    def view_logs(self) -> None
        """
        查看日志
        """

    def export_data(self) -> None
        """
        导出数据
        """

    def clean_recycle_bin(self) -> None
        """
        清空回收站
        """

    def show_stats(self) -> None
        """
        显示统计
        """

    def init_database(self) -> None
        """
        初始化数据库（测试用）
        """
```

#### 主函数

```python
def run_terminal() -> None
    """
    运行终端模式
    """

def main() -> None
    """
    主函数
    优先尝试启动GUI，失败则回退到终端
    """
```

---

## 扩展开发

### 添加新的图表类型

1. 在`charts/chart_generator.py`中添加新的生成方法
2. 在`get_available_charts()`中添加配置
3. 更新`config.py`中的图表类型定义

### 添加新的Excel格式

1. 在`data/importer.py`中添加`_detect_xxx_format()`
2. 在`detect_format()`中调用
3. 添加`_import_xxx_format()`处理方法

### 添加新的AI评价模板

1. 在`ai/ai_module.py`的`_generate_smart_offline()`中添加逻辑
2. 更新`_build_smart_prompt()`中的提示词

### 添加新的用户界面

1. 在`ui/`目录下创建新的Screen类
2. 在`gui.py`的`LiaoranApp.build()`中注册

---

## 打包部署

### 依赖安装

```bash
pip install -r requirements.txt
```

### PyInstaller打包（Windows/Linux/macOS）

```bash
# Windows
pyinstaller --onefile --windowed --name="了然" --icon=icon.ico main.py

# Linux
pyinstaller --onefile --windowed --name="了然" main.py

# macOS
pyinstaller --onefile --windowed --name="了然" --icon=icon.icns main.py
```

### Buildozer打包（Android）

```bash
buildozer android debug deploy run
```

---

## 测试

运行完整测试：

```bash
python test.py
```

---

## 技术栈

| 组件 | 版本 | 用途 |
|------|------|------|
| Python | 3.8+ | 开发语言 |
| SQLite3 | 内置 | 数据库 |
| PyQt6 | 6.0+ | GUI框架 |
| pandas | 2.2+ | 数据处理 |
| pyecharts | 2.0+ | 图表生成 |
| requests | 2.31+ | HTTP请求 |
| cryptography | 42+ | 加密 |
| Pillow | 10+ | 图像处理 |
| python-docx | 1.1+ | Word文档 |

---

## 开源声明与第三方许可

### 使用的第三方开源组件

| 组件 | 版权所有 | 许可协议 | 说明 |
|------|---------|---------|------|
| Ollama | Ollama Project | MIT License | 本地大模型运行框架 |
| Qwen 模型 | 阿里云 / 通义千问团队 | Apache License 2.0 | Qwen2.5/Qwen3 系列 |
| Gemma 模型 | Google DeepMind | Apache License 2.0 | Gemma 4 系列 |
| DeepSeek 模型 | DeepSeek AI | DeepSeek License | DeepSeek-R1 系列 |
| Yi 模型 | 01.AI（零一万物）| Yi License | Yi 1.5 系列 |
| Phi 模型 | Microsoft Corporation | MIT License | Phi-4 系列 |

### 许可协议说明

- **MIT License**：允许商业使用、修改、分发和私人使用，但需保留版权声明。
- **Apache License 2.0**：允许商业使用、修改和分发，需保留署名，并附带专利授权条款。
- **DeepSeek License**：允许免费商业和非商业使用，但有特定限制。
- **Yi License**：基于 Apache 2.0，允许商业和非商业使用，需保留署名。

### AI 模型免责声明

本软件集成的 AI 大模型由各自的第三方所有者（阿里巴巴、Google 等）开发和训练。本软件仅提供本地部署和推理接口。AI 生成内容的准确性、客观性和适当性由模型开发者负责，与本软件开发者无关。用户使用各模型时须遵守相应模型的许可协议条款。

### 开发者注意事项

- 在分发本软件时，必须包含上述第三方许可声明
- 不得移除或修改任何开源组件的版权声明
- 如需集成其他模型，请确保其许可协议与本软件兼容

---

**本项目由 Trae SOLO CN 辅助完成**
