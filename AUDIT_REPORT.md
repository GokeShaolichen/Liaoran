# 代码审计报告

**审计时间**: 2026-07-09
**审计范围**: `gui.py`, `main.py`, `config.py`, `data/database.py`, `data/importer.py`, `charts/chart_generator.py`, `ai/ai_module.py`, `ai/ollama_manager.py`, `updater/version_checker.py`, `updater/updater.py`, `updater/update_worker.py`, `updater/gui_integration.py`
**验证结果**: `python -m py_compile` 全部通过

---

## 修复汇总

| 文件 | 问题类型 | 问题描述 | 修复方式 |
|------|----------|----------|----------|
| `gui.py` | **BUG** | `QTimer` 被使用（脉冲动画）但未导入，运行时会抛出 `NameError` | 在 PyQt6 导入行添加 `QTimer` |
| `gui.py` | **BUG** | `DatabaseManager()` 和 `SmartAIModule()` 实例化后结果未保存，会被立即垃圾回收，可能导致连接/资源提前释放 | 将实例绑定到 `window._db_manager` 和 `window._ai_module`，随窗口生命周期持久化 |
| `data/database.py` | **BUG** | `update_exam`、`update_score`、`update_student` 方法未校验空 ID，传入空字符串可能误更新全表 | 在三个方法入口处添加 `if not id: raise ValueError(...)` 校验 |
| `updater/updater.py` | **WARNING** | `_download` 方法在所有 URL 下载失败后，已创建的部分文件未清理，可能残留脏数据 | 在 `return None` 前添加 `pkg_path.unlink()` 清理逻辑 |
| `charts/chart_generator.py` | **WARNING** | 字体检测块使用裸 `except:`，会捕获 `KeyboardInterrupt` 和 `SystemExit` | 改为 `except Exception:` |

---

## 详细审计记录

### 1. `gui.py`

**问题 1-1: QTimer 未导入 (CRITICAL)**
- **位置**: 第 423、429、475、546 行
- **现象**: `_pulse()`、`_stop_pulse()`、`do_activate()`、`do_reactivate()` 中调用了 `QTimer.singleShot(...)`，但文件顶部/局部导入均未引入 `QTimer`。
- **后果**: 用户点击"激活"或"我已激活过"按钮时，程序会因 `NameError: name 'QTimer' is not defined` 崩溃。
- **修复**: 在局部导入块 `from PyQt6.QtCore import QThread, pyqtSignal` 中追加 `QTimer`。

**问题 1-2: 初始化实例被立即回收 (BUG)**
- **位置**: 第 173、181 行
- **现象**: `DatabaseManager()` 和 `SmartAIModule()` 被实例化后直接丢弃，返回的对象没有引用。
- **后果**: Python 垃圾回收器可能在初始化完成后立即销毁实例，导致底层数据库连接、线程锁等资源被提前释放。虽然各页面可能自行再创建实例，但启动时的初始化失去意义。
- **修复**: 将实例赋值给 `window._db_manager` 和 `window._ai_module`，绑定到主窗口对象的生命周期上，确保实例持续存活。

### 2. `main.py`

- 未发现需修复的 BUG/WARNING。
- 所有导入均有容错处理，角色菜单、图表测试、AI 测试逻辑均正常。

### 3. `config.py`

- 未发现需修复的 BUG/WARNING。
- `get_platform_fonts()` 返回平台字体列表，macOS/Windows/Linux 分支逻辑正确。
- 注: 该模块依赖 `bcrypt`，若未安装会在导入时抛出 `ImportError`，已由 `main.py` 的 `try/except` 捕获并友好提示。

### 4. `data/database.py`

**问题 4-1: update_* 方法缺少空 ID 校验 (BUG)**
- **位置**: `update_exam` (约 328 行)、`update_score` (约 961 行)、`update_student` (约 657 行)
- **现象**: 三个方法在构建 UPDATE SQL 后，直接将传入的 ID 作为 WHERE 条件参数。若调用方误传空字符串 `''` 或 `None`，SQL 会变成 `UPDATE ... WHERE id = ''` 或 `WHERE id = NULL`，不会命中目标记录；极端情况下若 ORM/调用层处理不当，可能导致更大范围更新。
- **后果**: 数据更新失败且静默无记录，或潜在的误更新风险。
- **修复**: 在每个方法开头添加:
  ```python
  if not exam_id:
      raise ValueError("考试ID不能为空")
  ```
  （score_id / student_id 同理）

**其他检查**
- 所有 `get_connection()` 调用均配套 `conn.close()` 或 `try/finally`，无连接泄漏。
- SQL 注入防护: `_validate_columns` 白名单校验 + 参数化查询，防护有效。
- `import_scores_from_list` 等批量操作使用事务包裹，数据一致性良好。

### 5. `data/importer.py`

- 未发现需修复的 BUG/WARNING。
- 全角字符规范化 (`unicodedata.normalize('NFKC', ...)`) 覆盖列名和数据值，处理正确。
- `_get_or_create_student` 调用 `db.find_student_by_name`，方法存在且逻辑合理。
- 导入流程有 `try/except` 包裹，异常时调用 `progress_callback` 报告失败状态。

### 6. `charts/chart_generator.py`

**问题 6-1: 裸 except 子句 (WARNING)**
- **位置**: 第 52 行
- **现象**: 字体文件检测块使用 `except:`。
- **后果**: 会捕获 `KeyboardInterrupt` 和 `SystemExit`，导致用户无法通过 Ctrl+C 中断程序。
- **修复**: 改为 `except Exception:`。

**其他检查**
- 路径遍历防护: `_get_output_path` 使用 `Path(output_dir).resolve()` 与 `allowed_base` 比对，防护有效。
- 字体配置: `_platform_fonts = config.get_platform_fonts()` 返回字符串列表，与 `pyecharts` 的 `font_family` 参数类型匹配，无类型错误。
- 缓存清理逻辑正确，按修改时间排序删除旧文件。

### 7. `ai/ai_module.py`

- 未发现需修复的 BUG/WARNING。
- 日志脱敏: 关键日志使用 `%s` 占位符 + 参数传递，避免提前拼接敏感信息。
- 重试机制、字数校验、pending 队列管理逻辑完整。
- 离线保底模板生成函数逻辑正确。

### 8. `ai/ollama_manager.py`

- 未发现需修复的 BUG/WARNING。
- 架构检测、安装目录/模型目录构建、环境变量注入逻辑正确。
- 下载/解压/安装流程有异常处理和日志记录。

### 9. `updater/version_checker.py`

- 未发现需修复的 BUG/WARNING。
- 版本号比较 `_compare_versions` 使用整数分段比较，逻辑正确。
- `VersionInfo` 的状态判断方法 (`is_force_update`, `is_beta`) 逻辑正确。

### 10. `updater/updater.py`

**问题 10-1: 部分下载文件残留 (WARNING)**
- **位置**: `_download` 方法
- **现象**: 当所有下载 URL 均失败时，之前 `open(pkg_path, 'wb')` 创建的空文件或部分写入文件会残留在临时目录。
- **后果**: 下次启动更新时可能误判该文件为已完成下载，或磁盘残留垃圾。
- **修复**: 在最终 `return None` 前，尝试 `pkg_path.unlink()` 删除残留文件，并包裹 `try/except` 防止清理失败阻断流程。

**其他检查**
- `_verify` 使用 SHA-256 分块读取验签，内存友好。
- `_backup` 使用 `shutil.copytree` + `ignore_patterns` 排除缓存文件，逻辑正确。
- `_update` 的覆盖替换逻辑有待办注释（TODO: 原子替换），属于已知未实现特性，非 BUG。

### 11. `updater/update_worker.py`

- 未发现需修复的 BUG/WARNING。
- 命令行参数解析、版本信息加载、更新执行、主程序重启流程均正常。
- Windows 下使用 `subprocess.STARTUPINFO` + `DETACHED_PROCESS` 实现无控制台后台启动，正确。

### 12. `updater/gui_integration.py`

- 未发现需修复的 BUG/WARNING。
- 启动检查、弹窗提示、退出时静默更新触发流程完整。
- `maybe_trigger_update_on_exit` 将待更新信息写入 JSON 后启动独立更新进程，与主程序解耦，设计合理。

---

## 审计结论

- **已修复 BUG**: 4 处
- **已修复 WARNING**: 2 处
- **语法验证**: 全部 12 个文件 `py_compile` 通过
- **未发现重大问题**: SQL 注入防护、路径遍历防护、资源释放、异常处理等核心安全机制均正常

所有修改均已就地保存到原文件路径。
