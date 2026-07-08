# 了然 - 成绩分析系统

<p align="center">
  <img src="assets/logo.png" alt="了然 Logo" width="200">
</p>

---

## 项目简介

**了然** 是一款开源的中小学成绩分析系统，专为教师、班主任、家长、学生和年级领导设计。提供全面的成绩统计、图表展示、AI智能评价和数据分析功能。

**v3.1.0** | PyQt6 桌面版

---

## 核心特性

- **6步工作流** - 导入数据 → 设置信息 → 配置分数线 → AI模式选择 → 一键生成 → 导出
- **177+ 图表** - 覆盖5种角色视角（学生/家长/教师/班主任/级部领导）
- **AI智能评价** - 支持 Ollama 本地部署（DeepSeek-R1、Qwen2.5 等），离线自动回退
- **历史对比** - 支持选择历史考试数据生成趋势对比图表
- **灵活导入** - 支持 Excel 数据导入，自动检测表格结构
- **一键导出** - 支持 HTML 图表包、TXT 报告、压缩包导出（可选密码保护）
- **数据管理** - 普通用户可软删除（隐藏）数据，开发者可在数据中心恢复或永久删除
- **配置持久化** - 各科满分、ABC 分数线、AI 配置自动保存
- **日志持久化** - 项目根目录 `logs/liaoran.log`，只增不减，10MB 自动轮转

---

## 快速开始

### 运行环境

- **Python**: 3.13+
- **系统**: Windows 10+

### 安装依赖

```bash
# 使用虚拟环境（推荐）
python -m venv .venv
.venv\Scripts\activate  # Windows
# source .venv/bin/activate  # Linux/macOS

pip install -r requirements.txt
```

### 运行程序

```bash
# GUI 模式
python gui.py

# 或
python main.py
```

---

## 用户角色

| 角色 | 权限范围 |
|------|---------|
| 学生 | 查看自己成绩、图表、AI评价 |
| 家长 | 查看孩子成绩、图表、AI评价 |
| 任课教师 | 管理科目成绩、导入/导出、图表、AI评价 |
| 班主任 | 管理班级所有数据、查看全部数据 |
| 年级主任 | 查看年级全部数据 |
| 开发者 | 系统管理、查看日志、修改配置、导出所有数据、数据中心 |

---

## 项目结构

```
Liaoran/
├── ai/                          # AI 模块
│   ├── ai_module.py             # AI 智能评价（在线/离线双模式）
│   └── ollama_manager.py        # Ollama 自动管理
├── charts/                      # 图表模块
│   └── chart_generator.py       # 177+ 图表生成
├── data/                        # 数据模块
│   ├── database.py              # SQLite 数据库（软删除机制）
│   └── importer.py              # Excel 数据导入
├── ui/                          # UI 模块（PyQt6）
│   ├── login_screen.py          # 登录界面
│   ├── main_screen.py           # 主界面
│   ├── workflow_screen.py       # 6步工作流（核心）
│   ├── data_management_screen.py # 数据管理（普通用户）
│   ├── recycle_bin_screen.py    # 数据中心（开发者）
│   ├── system_settings.py       # 系统设置
│   └── developer_tools.py       # 开发者工具
├── utils/                       # 工具模块
│   ├── logger.py                # 日志（持久化、轮转）
│   ├── excel_reader.py          # Excel 读取
│   ├── report_generator.py      # 报告生成
│   ├── export_helper.py         # 导出辅助
│   ├── encryption.py            # 加密
│   ├── security.py              # 安全
│   └── font_helpers.py          # 设计系统
├── packaging/                   # 打包脚本
│   ├── windows/                 # Windows 打包
│   └── linux/                   # Linux 打包
├── logs/                        # 日志目录（自动创建）
├── 输出/                        # 输出目录（自动创建）
├── config.py                    # 全局配置
├── gui.py                       # GUI 入口
├── main.py                      # 主程序
└── requirements.txt             # 依赖列表
```

---

## 性能指标

| 指标 | 数据 |
|------|------|
| 代码行数 | 18,866 |
| Python 文件 | 32 |
| 图表生成方法 | 177 |
| 数据库表 | 9 |
| 用户角色 | 6 |
| AI 模型支持 | 9（含 DeepSeek-R1 7B/14B、Qwen2.5 7B/14B） |

---

## 打包指南

### Windows 打包

```bash
cd packaging\windows
build_windows.bat
```

输出：`dist\了然.exe`

### Linux 打包

```bash
cd packaging/linux
chmod +x build_linux.sh
./build_linux.sh
```

输出：`dist/liaoran`

---

## 开发相关

- [用户说明书](docs/user_manual.md)
- [开发者文档](docs/developer_manual.md)
- [LICENSE](LICENSE)

---

## 开源协议

本项目采用双协议：用户许可协议 + 开源许可协议。详见 [LICENSE](LICENSE) 文件。

---

## 联系我们

- 开发者: GokeShaolichen
- 邮箱: mashangxiangfeng@qq.com

---

**本项目由 Trae SOLO CN 辅助完成**
