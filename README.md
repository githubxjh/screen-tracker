# Screen Tracker · 屏幕检测系统

> 一个本地优先的"注意力镜子"——帮你看到自己的时间到底去了哪。

```text
你每天在电脑前花 N 小时。
你的感知："我大部分时间在工作。"
实际数据：45% 工作，20% 通讯，15% 娱乐，10% 浏览器（未知），10% 其他。

你不是不自律，你只是缺少一面镜子。
```

---

## 它解决什么问题

人对自己时间分配的感知是系统性地失真的。现有的解决方案要么**把你的数据交给别人**（RescueTime），要么需要**手工记录**（坚持不过三天）。

这个项目的假设是：**一个全本地、隐私优先、AI 可选的注意力记录器，本身就值得存在。**

- 不截图、不录屏、不读键盘
- 所有数据存在你的电脑上
- AI 分类是可选的（默认不联网）
- 界面友好到你可以直接拿给朋友看

---

## UI 预览

![UI 截图](docs/screenshot.png)

> 说明：当前 UI 以青绿为主色调的浅色卡片风格，左侧导航提供时间线、统计、设置三大视图。时间线以彩色时间块展示每日行为会话，支持标签修正和提醒管理。

---

## 核心功能

| 功能 | 状态 | 说明 |
|------|------|------|
| **前台窗口采集** | ✅ 可用 | 通过 Win32 API 采集前台应用、窗口标题、活跃/空闲状态 |
| **会话聚合** | ✅ 可用 | 自动将原始事件合并为有意义的"行为会话" |
| **语义标签** | ⚠️ 规则引擎 | 通过预设规则打标签，浏览器内行为区分度有限 |
| **Web UI 时间线** | ✅ 可用 | 彩色时间线、统计图表、标签修正入口 |
| **轻提醒** | ✅ 可用 | 注意力偏离时温和提醒（三档可调）|
| **AI 感知框架** | 🏗️ 骨架就位 | V1b 数据契约已锁定，等待真实 AI 调用接入 |
| **CorrectionMemory** | 📋 已提案 | 见 [RFC-0001](RFC-0001-correction-memory-hybrid-ai.md) |
| **自启动/安装器** | ❌ 未开始 | 目前需要手动启动 |

---

## 快速开始

### 环境要求

- Windows 10/11
- Python 3.11+
- [Anaconda](https://www.anaconda.com/)（推荐）或 Miniconda

```powershell
# 1. 创建环境
conda create -n screen-tracker python=3.11
conda activate screen-tracker

# 2. 安装依赖
pip install -r requirements.txt
```

### 启动（日常使用）

```powershell
# 一键启动（推荐）
scripts\start_today_tracking.cmd

# 或手动启动：
# 窗口一：采集守护进程
python src\daemon.py --cycle 10

# 窗口二：Web UI 服务器
python src\mcp_server.py

# 打开浏览器访问
# http://127.0.0.1:5000/ui/index.html
```

### 快速测试

```powershell
# 采集 60 秒 + 自动分析
python src\phase0\pipeline.py --duration 60

# 查看数据库
python src\query.py stats
python src\query.py sessions
```

---

## 架构

```text
Win32 API 事件采集
    ↓ raw_events (SQLite / JSONL)
会话引擎 (90s/180s 空闲检测)
    ↓ behavior_sessions
标签引擎 (规则 → AI → 用户修正)
    ↓ semantic_labels
SQLite 持久化
    ↓
MCP HTTP API ← Web UI / OpenClaw
```

五个核心对象（详见[规格书](需求文档/第二轮收敛/OpenClaw兼容行为会话记录层实现规格书.md)）：

- **RawEvent** — 最小原始事件（应用焦点、活跃状态）
- **BehaviorSession** — 聚合会话，核心业务对象
- **SemanticLabel** — 会话语义标签，支持修正历史
- **InterventionRecord** — 干预记录（提醒、标签修正）
- **CorrectionMemory** 📋 — [提案中](RFC-0001-correction-memory-hybrid-ai.md)

---

## 当前状态（诚实版）

这不是一个"已完成"的项目，而是一个**正在被验证想法的早期原型**。

**已经可以的：**
- 采集和聚合能够稳定跑一天不出问题
- UI 可以看到昨天的时间线并修正标签
- 提醒系统能工作（Windows Toast + 页面内提醒）

**还差的：**
- ❌ 没有安装器/自启动（需要手动开两个终端窗口）
- ❌ 浏览器内"学习 vs 娱乐"识别不准（规则引擎的固有限制）
- ❌ 没有洞察——只展示数据，不帮用户理解数据
- ❌ 冷启动体验差——新用户看到的是空时间线

**正在讨论的（详见 RFC-0001）：**
- CorrectionMemory：让系统从用户纠错中学习，越用越准
- Hybrid AI：规则兜底 + LLM 处理难例

---

## 项目哲学

1. **隐私是默认值，不是权衡项**：不上传、不截图、不录屏、不读键盘和剪贴板
2. **镜子，不是管教**：系统帮你看见，不做强制控制
3. **AI 是可选增强，不是核心依赖**：本地离线可用
4. **越用越好**：用户的每一次纠错都让系统更了解用户

---

## 贡献

- [贡献指南](CONTRIBUTING.md)
- [RFC-0001：CorrectionMemory + Hybrid AI](RFC-0001-correction-memory-hybrid-ai.md)
- [行为准则](CONTRIBUTING.md#行为准则)

本项目欢迎任何形式的贡献——代码、文档、想法、Bug 报告，甚至"这个方向我觉着不对"。

---

## 许可

[MIT](LICENSE)

---

*"The most precious resource we all have is time." — Steve Jobs*
