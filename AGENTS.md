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
- **UI 规格书**：`需求文档/ui_spec.md` — Web UI 唯一设计真相（功能清单、API 规格、视觉约束 Section 8）；**任何 AI 修改 UI 前必须先读此文档**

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
4. **变更分级自动判断**：主导 AI 接到任务后必须先按「变更分级与评审流程」判断级别（🔴/🟡/🟢），再按对应流程执行。重大变更走 `REVIEW_PROTOCOL.md`，普通变更直接实施
5. **隐私优先**：不默认做重隐私采集（截图、录屏、OCR、剪贴板），最小化数据暴露面
6. **轻干预**：系统只做轻提醒，不做强控制

### 多方案对比工作流

当用户明确表达以下意图之一时，AI 应自动进入“多方案对比”工作流，而不是只实现单一版本：
- “都试试，我看看哪个好”
- “做三版 / 做几版给我比较”
- “我想直观看不同方案”
- “先别定稿，先让我比较”

执行规则：
1. **默认目标是比较，不是直接合并**：用户明确进入多方案对比时，AI 默认先产出可比较原型，不直接把任一方案并入 `main`
2. **结构差异大时用独立 compare 分支 / worktree**：如果多个方案会改动不同实现路径、不同文件结构、不同交互骨架，优先创建本地 `compare/<topic>-<variant>` 分支，并放入 `.worktrees/<topic>-<variant>/`
3. **差异集中时用单原型内切换**：如果多个方案共享同一页面骨架、同一数据、同一主流程，只是展示策略或局部交互不同，优先在单个 compare 原型里做页内切换器，让用户同页比较
4. **对比必须公平**：多版本比较时，应尽量复用同一份 demo 数据、同一套测试入口、同一套说明标识，只让“被比较的策略本身”发生变化
5. **要给用户清晰识别**：并行原型必须带方案名 / 演示数据标识，避免用户同时打开多个窗口时混淆
6. **用户选中后再回收主线**：当用户明确说“这个版本最好 / 就用这个”时，AI 再把胜出方案收回 `main`，并清理 compare 分支 / worktree；未被选中的比较版本默认不进入主线
7. **经验要沉淀到规则，而不是只停留在口头**：若某次多方案比较暴露出稳定有效的协作方式，AI 应优先把经验写回 `AGENTS.md` 或其他项目规则文件，避免下次重复沟通

### 命名规范
- 事件 ID：`evt_YYYYMMDD_NNN`
- 会话 ID：`ses_YYYYMMDD_NNN`
- 标签 ID：`lab_<label_name>`
- 干预记录 ID：`int_YYYYMMDD_NNN`
- 规则 ID：`rule_<scope>_<target>_NNN`

### 错误码
所有接口需支持统一错误码：`INVALID_ARGUMENT`, `INVALID_TIME_RANGE`, `SESSION_NOT_FOUND`, `UNAUTHORIZED_CALLER`, `WRITE_DISABLED`, `BACKEND_UNAVAILABLE`

## 变更分级与评审流程

> 主导 AI（Claude）在接到任务时**必须先自动判断变更级别**，然后按对应流程执行。
> 不需要用户判断是否需要评审 — 这是 AI 的职责。

### 分级标准

| 级别 | 触发条件（满足任一即触发） | 流程 |
|------|--------------------------|------|
| 🔴 **重大** | 新增/删除核心数据表；改变 MCP 接口语义；改变隐私采集边界；跨 Phase 引入新能力；改变核心对象定义 | 提案 → 用户切模型评审（1-2份）→ 决策 → 实施 |
| 🟡 **中等** | 新增 MCP 接口（不改已有接口语义）；重构核心模块内部实现；改变配置格式或存储格式 | 提案 → 主导 AI 自审 → 用户确认 → 实施 |
| 🟢 **普通** | 实现已决策的功能；补测试；修 bug；加索引；改文档；优化性能 | 直接实施 |

### 主导 AI 行为规范

1. **接到任务后先声明级别**：在开始工作前，先输出一行判断，例如："🟢 普通变更：实现已决策的 InterventionRecord，直接实施。"
2. **🔴 重大变更时**：
   - **【强制约束】**写提案前，**必须先使用工具读取 `REVIEW_PROTOCOL.md` 并使用其中的严格模板**！绝对禁止凭通用知识或直觉编造提案章节！
   - 严格按模板写好 `00_提案.md` 放入 `需求文档/变更评审/<日期>_<主题>/`
   - 告诉用户：**"这是重大变更，请切到其他模型，让它评审提案。"**
   - 不需要给用户额外说明 — 评审 AI 会自己读 AGENTS.md 和提案
3. **🟡 中等变更时**：主导 AI 自己写提案并自审，列出风险点，请用户确认后实施
4. **🟢 普通变更时**：直接实施，跑测试，报告结果

### 评审 AI 行为规范（Gemini / GPT / 其他模型）

> 当用户切换模型并要求评审时，评审 AI 应：

1. **先读** 项目 `AGENTS.md`，理解项目规则和评审标准
2. **再读** `REVIEW_PROTOCOL.md`，理解评审格式要求
3. **再读** 被指定的 `00_提案.md`
4. **按需读** 规格书、`STATUS.md`、相关源码
5. **独立写出评审意见**，放入对应的 `0N_review_*.md` 文件
6. **不需要用户额外解释任何背景** — 所有规则和上下文都在文档中

### 用户的最简操作

- **普通变更**：直接提需求，AI 会自动做
- **重大变更**：AI 写好提案后，用户只需切模型 + 说一句："**评审 `需求文档/变更评审/xxx/00_提案.md`**"
- **决策**：评审完成后切回主导 AI，说："**评审完了，写决策**"

想看 UI，都需要先在终端运行这行命令
& "D:\anaconda\envs\screen-tracker\python.exe" src/mcp_server.py
