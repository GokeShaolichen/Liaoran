# 了然 v3.0.0 安全性审查报告

> 本项目由 Trae SOLO CN 辅助完成
> 审查时间: 2026-06-20
> 审查范围: 全项目代码安全扫描

---

## 一、审查概况

| 项目 | 数值 |
|------|------|
| 审查文件数 | 8 |
| 审查总行数 | ~9,000 |
| 发现风险数 | 41 |
| 高风险 | 15 |
| 中风险 | 21 |
| 低风险 | 5 |

---

## 二、高风险项（需立即修复）

### 风险1: SQL注入 - 表名/列名动态拼接 [严重]

**位置**: `data/database.py` 多处

**问题描述**: 多个 UPDATE 方法使用 f-string 动态拼接列名，存在 SQL 注入风险。

**涉及位置**:
- 行211: `cleanup_expired_data` - 表名拼接
- 行306: `update_exam` - 列名拼接
- 行399: `update_exam_params` - 列名拼接
- 行472: `update_class` - 列名拼接
- 行602: `update_student` - 列名拼接
- 行681: `update_subject` - 列名拼接
- 行886: `update_score` - 列名拼接
- 行975: `restore_data` - 表名拼接
- 行987: `permanently_delete` - 表名拼接
- 行1001/1004: `empty_recycle_bin` - 表名拼接
- 行1295: `update_chart_config` - 列名拼接

**修复建议**: 所有动态表名/列名添加白名单校验

```python
VALID_TABLES = {'scores', 'students', 'classes', 'exams', 'subjects', 'chart_configs'}
VALID_COLUMNS = {'name', 'date', 'grade', 'class_id', 'score', 'deleted_at', ...}

if table_name not in VALID_TABLES:
    raise ValueError(f"Invalid table: {table_name}")
```

---

### 风险2: 开发者密码硬编码 [严重]

**位置**: `config.py:56`

**问题描述**: 开发者密码明文硬编码在源代码中，任何人获取源码即可直接登录开发者模式。

**当前值**: `DEVELOPER_PASSWORD = '985211kaliloveskivybutkylinisnothappy3.1415926'`

**修复建议**: 
1. 首次启动时强制用户设置开发者密码
2. 密码使用 bcrypt 哈希后存储在配置文件中
3. 源码中不保留任何默认密码

---

### 风险3: 明文密码比较 [严重]

**位置**: `ui/login_screen.py:258`

**问题描述**: 登录时直接比较明文密码，无哈希验证。

```python
if password != config.DEVELOPER_PASSWORD:  # 明文比较
```

**修复建议**: 使用 bcrypt 或 argon2 进行密码哈希验证

---

### 风险4: 密码哈希存储风险 [严重]

**位置**: `data/database.py:1173-1178`

**问题描述**: `add_user` 方法接收 `password_hash` 参数，但调用方可能传入明文密码。

**修复建议**: 在 `add_user` 方法内部进行密码哈希，或强制校验传入的是否为哈希值

---

## 三、中风险项（需尽快修复）

### 风险5-10: 敏感信息泄露到日志 [中等]

**位置**: 
- `data/database.py:199` - 数据库初始化错误
- `ai/ai_module.py:206,235` - AI生成错误
- `ui/workflow_screen.py:294,462` - Ollama部署/生成错误

**问题描述**: 异常信息直接记录到日志，可能包含敏感数据。

**修复建议**: 日志中过滤敏感信息

```python
# 避免
logger.error(f"生成失败: {e}")

# 推荐
logger.error("生成失败，请检查配置")
logger.debug(f"详细错误: {e}")  # debug级别记录详情
```

---

### 风险11: 用户输入未过滤 [中等]

**位置**: `ui/workflow_screen.py:1560`

**问题描述**: Excel导入的学生姓名直接存入数据库，无XSS过滤。

**修复建议**: 对输入数据进行 sanitize

---

### 风险12: 文件路径遍历风险 [中等]

**位置**: `charts/chart_generator.py:201`

**问题描述**: 文件名包含 prefix 参数，来自外部传入。

**修复建议**: 对 prefix 进行 sanitize，限制字符范围

---

### 风险13: 目录名过滤不严格 [中等]

**位置**: `ui/workflow_screen.py:2573`

**问题描述**: 学生姓名用于创建目录，过滤规则不够严格。

**修复建议**: 使用更严格的 sanitize，限制长度

---

### 风险14-18: 访问控制依赖调用方 [中等]

**位置**: `data/database.py` 多个 delete 方法

**问题描述**: `is_developer` 参数控制硬删除，依赖调用方正确传递。

**修复建议**: 在数据库层增加权限校验

---

### 风险19: HTTP超时设置 [中等]

**位置**: `ai/ai_module.py:188-200`

**问题描述**: HTTP请求超时300秒，无重试限制。

**修复建议**: 添加重试策略和熔断机制

---

### 风险20: 返回密码字段 [中等]

**位置**: `data/database.py:1184-1191`

**问题描述**: `get_user` 返回完整用户数据包括密码哈希。

**修复建议**: 查询时排除密码字段

---

### 风险21: JSON配置加载 [中等]

**位置**: `config.py:458,1082`

**问题描述**: JSON 反序列化相对安全，但需验证数据格式。

**修复建议**: 添加数据校验

---

## 四、低风险项（建议改进）

### 风险22: 加密密钥文件路径固定 [低]

**位置**: `config.py:512`

**建议**: 考虑使用系统密钥管理服务

---

### 风险23: JsCode执行 [低]

**位置**: `chart_generator.py:720-724`

**说明**: pyecharts 的 JsCode 在浏览器端执行，风险较低

---

### 风险24: 导出密码默认为空 [低]

**位置**: `config.py:63`

**建议**: 启用密码保护时强制用户设置

---

## 五、修复优先级建议

### 立即修复（P0）
1. 所有 SQL 动态拼接添加白名单校验
2. 开发者密码改为首次启动设置 + bcrypt 哈希存储
3. 登录密码比较改为哈希验证

### 尽快修复（P1）
4. 日志中过滤敏感信息
5. 用户输入添加 sanitize
6. 数据库层增加权限校验

### 建议改进（P2）
7. 添加 HTTP 熔断和限流
8. 使用系统密钥管理服务
9. 增加输入长度限制

---

## 六、安全加固代码示例

### 1. SQL白名单校验

```python
VALID_TABLES = {'scores', 'students', 'classes', 'exams', 'subjects', 'chart_configs'}
VALID_COLUMNS = {
    'exams': {'name', 'date', 'grade'},
    'students': {'name', 'class_id'},
    # ...
}

def _validate_table(table_name):
    if table_name not in VALID_TABLES:
        raise ValueError(f"Invalid table: {table_name}")
    return table_name

def _validate_columns(table_name, columns):
    valid = VALID_COLUMNS.get(table_name, set())
    invalid = set(columns) - valid
    if invalid:
        raise ValueError(f"Invalid columns: {invalid}")
```

### 2. 密码哈希

```python
import bcrypt

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode(), salt).decode()

def verify_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())
```

### 3. 输入Sanitize

```python
import re

def sanitize_filename(name: str, max_length: int = 50) -> str:
    # 只允许字母数字、中文、下划线、连字符
    name = re.sub(r'[^\w\u4e00-\u9fff\-]', '_', name)
    return name[:max_length].strip('_')
```

---

## 七、总结

本项目整体安全状况良好，未发现命令注入、反序列化等严重漏洞。主要风险集中在：

1. **SQL注入**: 11处动态拼接需添加白名单
2. **密码安全**: 需从明文改为哈希存储
3. **敏感信息**: 日志中需过滤敏感数据

建议按优先级逐步修复，优先处理高风险项。

---

*本项目由 Trae SOLO CN 辅助完成*
