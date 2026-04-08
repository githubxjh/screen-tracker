# 屏幕检测系统

> Windows-first 本地行为会话记录层，兼容 OpenClaw MCP 协议。

## 项目概述

采集前台应用、窗口标题、活跃/空闲状态，聚合为语义化的 **BehaviorSession**，提供可供 OpenClaw 查询的结构化本地接口。

```
原始事件 (RawEvent)
    ↓ 会话引擎 (90s/180s 规则)
行为会话 (BehaviorSession)
    ↓ 标签引擎 (规则集 + 标题模式)
语义标签 (SemanticLabel)
    ↓ SQLite 持久化
MCP HTTP 接口 → OpenClaw
```

## 快速接手

建议新进入本仓库的人或 AI 按下面顺序快速建立上下文：

- `AGENTS.md`：项目级 AI 工作准则、文档入口与开发约束
- `需求文档/第二轮收敛/OpenClaw兼容行为会话记录层实现规格书.md`：唯一实现真相
- `需求文档/第二轮收敛/V1核心风险与解决方案评估报告.md`：关键设计决策为什么成立
- `需求文档/第二轮收敛/待验证问题与审核重点清单.md`：仍未锁定、不得写死为事实的事项
- `STATUS.md`：当前代码现实状态、最近验证、风险与下一步
- `HANDOFF.md`：当前会话 / 当前阶段的交接面板
- `CHANGE_PROTOCOL.md`：需求变更与文档同步的顺序规则
- `REVIEW_PROTOCOL.md`：重大需求变更在回写主文档前的提案、独立评审与决策流程

## 快速开始

### 环境要求

```
Python 3.11+（Anaconda 环境 screen-tracker）
依赖：pywin32, psutil, flask
```

安装依赖：
```powershell
D:\anaconda\envs\screen-tracker\python.exe -m pip install -r requirements.txt
```

### 启动方式

**方式 1：一次性采集分析（60秒测试）**
```powershell
D:\anaconda\envs\screen-tracker\python.exe -X utf8 src\phase0\pipeline.py --duration 60
```

**方式 2：重新分析今日已有数据**
```powershell
D:\anaconda\envs\screen-tracker\python.exe -X utf8 src\phase0\pipeline.py --events-only
```

**方式 3：常驻守护进程（推荐日常使用）**
```powershell
# 新建 PowerShell 窗口运行（10分钟一个周期）
D:\anaconda\envs\screen-tracker\python.exe -X utf8 src\daemon.py --cycle 10
```

**方式 4：启动 MCP HTTP 服务器（供 OpenClaw 调用）**
```powershell
# 新建 PowerShell 窗口运行
D:\anaconda\envs\screen-tracker\python.exe src\mcp_server.py --port 5000
```

### 查询数据库

```powershell
# 今日统计
D:\anaconda\envs\screen-tracker\python.exe -X utf8 src\query.py stats

# 今日会话列表
D:\anaconda\envs\screen-tracker\python.exe -X utf8 src\query.py sessions

# 数据库概况
D:\anaconda\envs\screen-tracker\python.exe -X utf8 src\query.py info
```

## MCP 接口

服务器启动后监听 `http://127.0.0.1:5000`，Token 存储于 `data/.local_token`。

| 接口 | 方法 | 鉴权 | 说明 |
|------|------|------|------|
| `/health` | GET | 无 | 健康检查 |
| `/mcp/sessions/list` | POST | 无 | 查询会话列表 |
| `/mcp/sessions/detail` | POST | 无 | 会话详情 |
| `/mcp/stats` | POST | 无 | 时间聚合统计 |
| `/mcp/interventions/list` | POST | 无 | 干预记录（Phase 0 返回空）|
| `/mcp/events/submit_ai` | POST | **需 token** | AI 来源事件写入 |
| `/mcp/sessions/update_labels` | POST | **需 token** | 标签修正 |

### OpenClaw 调用示例

```python
import requests, json

BASE  = "http://127.0.0.1:5000"
TOKEN = open("data/.local_token").read().strip()

# 查询今日统计
resp = requests.post(f"{BASE}/mcp/stats", json={
    "time_range": {"start": "2026-04-08T00:00:00", "end": "2026-04-08T23:59:59"}
})
print(resp.json())

# 修正标签
resp = requests.post(f"{BASE}/mcp/sessions/update_labels",
    headers={"Authorization": f"Bearer {TOKEN}"},
    json={
        "session_id": "ses_20260408_001",
        "changes": {"replace_category": "learning", "replace_label": "academic_work",
                    "reason": "WPS毕业设计，判为学术工作"},
        "actor": "openclaw"
    })
print(resp.json())
```

## 项目结构

```
屏幕检测系统/
├── src/
│   ├── phase0/
│   │   ├── collector.py       Win32 事件采集
│   │   ├── session_engine.py  会话聚合引擎
│   │   ├── label_engine.py    语义标签引擎
│   │   └── pipeline.py        一键分析入口
│   ├── storage.py             SQLite 持久化层
│   ├── import_to_db.py        JSONL → DB 工具
│   ├── query.py               命令行查询工具
│   ├── mcp_server.py          MCP HTTP 服务器
│   └── daemon.py              常驻采集守护进程
├── data/
│   ├── tracker.db             SQLite 数据库
│   └── .local_token           MCP 写接口鉴权 token
├── logs/
│   ├── events_YYYY-MM-DD.jsonl    原始事件
│   ├── sessions_YYYY-MM-DD.jsonl  行为会话
│   ├── labels_YYYY-MM-DD.jsonl    语义标签
│   ├── report_YYYY-MM-DD.txt      人类可读报告
│   └── daemon_YYYY-MM-DD.log      守护进程日志
├── 需求文档/                      规格文档
├── requirements.txt
└── README.md
```

## 数据模型（规格书 §4）

- **RawEvent** — 最小原始事件（app_focus / activity_state / ai_action）
- **BehaviorSession** — 聚合会话，核心业务对象
- **SemanticLabel** — 会话语义标签，支持修正历史
- **InterventionRecord** — 干预记录（Phase 1 实现）
- **MatchRule** — 修正规则（Phase 1 实现）

## 隐私设计

- Chrome 等浏览器的窗口标题默认 `<redacted>`（可调整黑名单）
- 不采集截图、录屏、OCR、剪贴板
- 所有数据存储在本地，不上传任何服务器
- 密码管理器类应用自动过滤

## 文档治理约定

- 规格书定义“应该做成什么”，不记录临时进度。
- `STATUS.md` 只记录“当前现实做到哪”，不改写规格。
- `HANDOFF.md` 只服务当前交接，不替代风险报告或规格书。
- `CHANGE_PROTOCOL.md` 规定需求变更后必须同步哪些文档，避免版本漂移。
- `REVIEW_PROTOCOL.md` 规定重大需求改动先形成评审包，再把被采纳的结论同步回主文档。

---

> 实现规格书：`需求文档/第二轮收敛/OpenClaw兼容行为会话记录层实现规格书.md`
