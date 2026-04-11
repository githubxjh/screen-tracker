# 屏幕检测系统 — 项目级 AI 指引

> 本文件为本项目的 AI 助手提供项目上下文与可用技能索引。
> 后续 Antigravity / Codex 会话打开本工作区时，应自动读取此文件。

## 项目概述

本项目是一个 **Windows-first 本地行为会话记录层**，核心目标：
1. 采集前台应用、窗口标题、活跃/空闲状态等最小行为事实
2. 将原始事件聚合为语义化的 **BehaviorSession**
3. 提供人类可读的时间线 UI 与 OpenClaw 可查询的结构化接口

### 技术栈（已确定 / 推荐）

| 维度 | 选型 |
|------|------|
| 平台 | Windows-first |
| 事件采集 | Win32 API (`SetWinEventHook`, `GetForegroundWindow`, `GetLastInputInfo`) |
| 本地存储 | SQLite + SQLCipher，密钥存 DPAPI |
| 接口协议 | MCP-first（本地 HTTP / IPC 备选） |
| 前端 UI | 待定（WinUI 3 为首选候选） |
| AI 集成 | OpenClaw 适配器，`write-on-action` 模式 |

### 核心文档

- 实现规格书：`需求文档/第二轮收敛/OpenClaw兼容行为会话记录层实现规格书.md` — **唯一实现真相**
- 风险报告：`需求文档/第二轮收敛/V1核心风险与解决方案评估报告.md`
- 评审意见：`需求文档/第二轮收敛/Antigravity独立评审意见与优化建议.md`
- 验证清单：`需求文档/第二轮收敛/待验证问题与审核重点清单.md`
- 当前状态：`STATUS.md` — 当前代码现实、最近验证与下一步
- 当前交接：`HANDOFF.md` — 当前会话 / 当前阶段的接手面板
- 变更协议：`CHANGE_PROTOCOL.md` — 需求变更后的文档同步顺序
- 重大评审：`REVIEW_PROTOCOL.md` — 重大需求变更前的提案、独立评审与决策流程

## 推荐使用的 Skills

以下 skills 位于 `C:\Users\xiepro\.codex\skills\`，在本项目开发过程中可按需调用。

### 🏗️ 架构与设计

| Skill | 路径 | 何时使用 |
|-------|------|----------|
| `architecture-review` | `C:\Users\xiepro\.codex\skills\architecture-review\SKILL.md` | 评估系统架构、模块分层、接口边界设计时使用 |
| `security-threat-model` | `C:\Users\xiepro\.codex\skills\security-threat-model\SKILL.md` | 对行为记录层做威胁建模、枚举信任边界和攻击面时使用 |
| `security-best-practices` | `C:\Users\xiepro\.codex\skills\security-best-practices\SKILL.md` | 安全最佳实践审查（DPAPI 密钥管理、SQLCipher 配置、本地 token 鉴权等） |

### 🖥️ Windows 桌面开发

| Skill | 路径 | 何时使用 |
|-------|------|----------|
| `winui-app` | `C:\Users\xiepro\.codex\skills\winui-app\SKILL.md` | 创建 / 开发 WinUI 3 桌面界面（时间线 UI、今日概览、标签修正入口等） |

### 🔧 开发流程

| Skill | 路径 | 何时使用 |
|-------|------|----------|
| `develop-feature` | `C:\Users\xiepro\.codex\skills\develop-feature\SKILL.md` | 新增功能（如会话引擎、标签引擎、提醒模块、MCP 接口）多文件改动时 |
| `fix-bug` | `C:\Users\xiepro\.codex\skills\fix-bug\SKILL.md` | 处理缺陷、回归、崩溃、输出异常时 |
| `refactor` | `C:\Users\xiepro\.codex\skills\refactor\SKILL.md` | 代码结构调整（模块拆分、性能优化、接口重构）时 |
| `review-code` | `C:\Users\xiepro\.codex\skills\review-code\SKILL.md` | 代码评审，检查正确性、安全性、性能与可维护性 |

### 🧪 测试与调试

| Skill | 路径 | 何时使用 |
|-------|------|----------|
| `playwright` | `C:\Users\xiepro\.codex\skills\playwright\SKILL.md` | 浏览器自动化测试（如测试 Web UI 界面、MCP 接口调试） |
| `screenshot` | `C:\Users\xiepro\.codex\skills\screenshot\SKILL.md` | 桌面截图（UI 验证、调试界面问题） |

### 📋 版本控制与交付

| Skill | 路径 | 何时使用 |
|-------|------|----------|
| `git` | `C:\Users\xiepro\.codex\skills\git\SKILL.md` | Git 操作、提交、冲突处理与安全回滚 |
| `yeet` | `C:\Users\xiepro\.codex\skills\yeet\SKILL.md` | 一键 stage → commit → push → 开 PR |
| `github` | `C:\Users\xiepro\.codex\skills\github\SKILL.md` | GitHub 集成、gh CLI 操作 |

### 📝 文档与知识

| Skill | 路径 | 何时使用 |
|-------|------|----------|
| `doc` | `C:\Users\xiepro\.codex\skills\doc\SKILL.md` | 创建/编辑 .docx 文档（如正式规格文档输出） |
| `word-docx` | `C:\Users\xiepro\.codex\skills\word-docx\SKILL.md` | Word 文档高保真编辑（含样式、修订、兼容性） |
| `summarize` | `C:\Users\xiepro\.codex\skills\summarize\SKILL.md` | 摘要提取（URL、PDF、文件） |
| `handoff` | `C:\Users\xiepro\.codex\skills\handoff\SKILL.md` | 跨会话交接、上下文保存或长任务中断续接时使用 |

### 🔍 搜索与研究

| Skill | 路径 | 何时使用 |
|-------|------|----------|
| `exa-web-search-free` | `C:\Users\xiepro\.codex\skills\exa-web-search-free\SKILL.md` | 免费 AI 搜索（查询 Win32 API 文档、开源库信息等） |
| `multi-search-engine` | `C:\Users\xiepro\.codex\skills\multi-search-engine\SKILL.md` | 多搜索引擎集成（中英文技术资料检索） |
| `openai-docs` | `C:\Users\xiepro\.codex\skills\openai-docs\SKILL.md` | 查询 OpenAI API 文档（如 MCP 协议、Agent SDK 等） |

### 🤖 自我改进

| Skill | 路径 | 何时使用 |
|-------|------|----------|
| `self-improving-agent` | `C:\Users\xiepro\.codex\skills\self-improving-agent\SKILL.md` | 捕获错误与修正，持续改进开发质量 |
| `skill-vetter` | `C:\Users\xiepro\.codex\skills\skill-vetter\SKILL.md` | 安装新 skill 前的安全审查 |

## 开发环境（本项目）

### Python 环境

- **conda 环境名**：`screen-tracker`
- **Python 路径**：`D:\anaconda\envs\screen-tracker\python.exe`（Python 3.11.15）
- **pytest 路径**：`D:\anaconda\envs\screen-tracker\Scripts\pytest.exe`（pytest 9.0.3）
- **pip 路径**：`D:\anaconda\envs\screen-tracker\Scripts\pip.exe`
- **已安装依赖**：见 `requirements.txt`（pywin32, psutil, flask, pytest, pytest-mock）
- **项目配置**：`pyproject.toml`（pytest、ruff、mypy 配置统一管理）

### 项目结构

| 目录/文件 | 作用 |
|-----------|------|
| `src/phase0/` | Phase 0 原型代码（collector, session_engine, label_engine, pipeline） |
| `src/storage.py` | SQLite 持久化层 |
| `src/mcp_server.py` | MCP HTTP 接口 |
| `src/daemon.py` | 守护进程 |
| `src/import_to_db.py` | JSONL 导入数据库 |
| `src/query.py` | 统计查询 |
| `tests/` | pytest 测试（38 个测例） |
| `data/` | 数据库和本地 token（已 gitignore） |
| `logs/` | JSONL 日志文件（已 gitignore） |

## AI 操作范式

> 以下命令是多 AI 协作时的标准操作方式，**所有 AI 必须遵守**，不要自行猜测或使用其他变体。

### 运行测试

```powershell
# 运行全部测试
& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/ -v

# 运行单个测试文件
& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/test_storage.py -v

# 运行特定测试类或方法
& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/test_session_engine.py::TestSegmentSessions -v

# 查看测试覆盖率（需先安装 pytest-cov）
& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/ --cov=src --cov-report=term-missing
```

### 运行项目脚本

```powershell
# 运行任意 Python 脚本
& "D:\anaconda\envs\screen-tracker\python.exe" src/<script>.py

# 运行 MCP 服务器
& "D:\anaconda\envs\screen-tracker\python.exe" src/mcp_server.py

# 运行 Phase 0 验证
& "D:\anaconda\envs\screen-tracker\python.exe" -X utf8 tests/verify_phase0.py
```

### 安装依赖

```powershell
# 安装新依赖
& "D:\anaconda\envs\screen-tracker\Scripts\pip.exe" install <package>

# 安装 requirements.txt
& "D:\anaconda\envs\screen-tracker\Scripts\pip.exe" install -r requirements.txt

# 查看已安装包
& "D:\anaconda\envs\screen-tracker\Scripts\pip.exe" list
```

### 禁止事项

- ❌ 不要使用 `python`、`python3`（指向错误的 3.6 环境）
- ❌ 不要使用 `conda activate`（非交互式 shell 不生效）
- ❌ 不要使用 裸 `pip`（指向 base 环境的 pip）
- ✅ `npm` 命令现已可用（ExecutionPolicy 已修复）
- ❌ 不要使用 `gh` 命令（未安装）

## 开发约定

### 工作准则
1. **实现规格书是唯一真相**：所有实现必须以 `OpenClaw兼容行为会话记录层实现规格书.md` 为准
2. **风险报告是决策日志**：被接受的结论只有同步到规格书后才算生效
3. **文档分层必须清晰**：`STATUS.md` 只记录现实状态，`HANDOFF.md` 只服务交接，`CHANGE_PROTOCOL.md` 只定义同步顺序，三者都不得替代规格书与风险报告
4. **重大需求改动先评审后同步**：涉及产品边界、Phase、核心对象、接口、隐私边界或长期维护成本的改动，先按 `REVIEW_PROTOCOL.md` 形成提案、至少 2 份独立 AI 评审和 `99_决策.md`，再按 `CHANGE_PROTOCOL.md` 回写主文档
5. **隐私优先**：不默认做重隐私采集（截图、录屏、OCR、剪贴板），最小化数据暴露面
6. **轻干预**：系统只做轻提醒，不做强控制

### 命名规范
- 事件 ID：`evt_YYYYMMDD_NNN`
- 会话 ID：`ses_YYYYMMDD_NNN`
- 标签 ID：`lab_<label_name>`
- 干预记录 ID：`int_YYYYMMDD_NNN`
- 规则 ID：`rule_<scope>_<target>_NNN`

### 错误码
所有接口需支持统一错误码：`INVALID_ARGUMENT`, `INVALID_TIME_RANGE`, `SESSION_NOT_FOUND`, `UNAUTHORIZED_CALLER`, `WRITE_DISABLED`, `BACKEND_UNAVAILABLE`
