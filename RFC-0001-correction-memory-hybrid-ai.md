# RFC-0001: CorrectionMemory — 让系统从用户纠错中学习

> **状态**: 草案 · **讨论入口**: [GitHub Issues/Discussions](#)
> **作者**: ZhuanZ · **创建日期**: 2026-04-25

---

## 摘要

当前标签引擎完全依赖硬编码规则集（"看到 Code.exe → code_development"），这种方式有根本性缺陷：

1. **不可扩展**：每新增一个应用就要加一条规则
2. **对浏览器内行为无能为力**：Chrome 里是在写文档还是在刷视频，规则区分不了
3. **不从用户纠错中学习**：用户修正了一个标签，系统下次还会犯同样的错

本 RFC 提出 **CorrectionMemory**——一个让系统从用户每次纠错中学习的轻量机制。每次用户修正标签时，系统记录下"什么情况下应该打什么标签"，并在下次分类时优先使用这些记忆。搭配可选的外部 LLM，形成"记忆命中 → 规则引擎 → LLM 兜底"的三级分类管道。

---

## 问题陈述

### 当前标签引擎做了什么

[label_engine.py](src/phase0/label_engine.py) 维护了一组硬编码规则，比如：

```python
{"app": "code",       "label": "code_development",    "confidence": 0.88}
{"app": "weixin",     "label": "instant_messaging",   "confidence": 0.87}
{"app": "chrome",     "label": "browser_usage",       "confidence": 0.45}
```

规则按顺序评估，取最高置信度命中。

### 这个设计有三个问题

**问题 1：规则是静态的。** 用户装了新软件（Notion、Obsidian、Cursor……），系统不认识，打"unknown"。除非开发者手动加规则。

**问题 2：浏览器是黑箱。** 任何人都知道 Chrome 里可能在学习、工作、摸鱼、开会，但规则无法区分。当前给 browser 打了 0.45 的低置信度，等于说"我不确定，你来定"——但用户每次都要自己订正。

**问题 3：修正了也白修正。** [InterventionRecord](src/storage.py) 记录了每一次用户修正，但这些修正**只在审计日志里躺着**，不会被下次分类用到。

### 为什么不能维护一个映射库

有人会想：那做一个社区维护的 `app → label` 映射库不就行了？

这不是一个好方案：
- 同一款应用在不同人手里做不同的事（Figma 可以做设计也可以摸鱼画图）
- 同一个人的同一个应用在不同时间做不同的事（上午用 Chrome 学习、晚上用 Chrome 娱乐）
- 映射库是静态的，今天装了新 AI 工具，明天就有新 mapping——维护成本永远追不上变化
- 隐私：上传应用 → 标签映射本身就在泄漏行为信息

结论：**系统必须从每个用户的个人使用模式中学习，而不是依赖中心化的知识库。**

---

## 拟议方案：CorrectionMemory

### 核心思路

每次用户通过 UI 修正一个标签时，系统记录一条**纠错记忆**：

```json
{
  "id": "cm_20260425_001",
  "session_fingerprint": {
    "apps": ["Chrome.exe", "Code.exe"],
    "primary_app": "Chrome.exe",
    "title_keywords": ["RFC", "校正"],
    "scene": "focus_work",
    "hour_of_day": 14,
    "day_of_week": 6
  },
  "corrected_label": "work/document_writing",
  "confidence": 0.85,
  "count": 1,
  "created_at": "2026-04-25T14:30:00",
  "last_matched_at": "2026-04-25T14:30:00"
}
```

下次一个新会话进来时，系统计算它与所有记忆的**相似度**：

```
相似度得分 =  
  apps 匹配 (+3) +
  标题关键词匹配 (+2) +
  时段匹配 (+1) +
  场景匹配 (+1)
```

最高分超过阈值（比如 5 分）→ 直接使用该记忆的标签。  
没超过 → 退回规则引擎。规则引擎也不确定 → LLM 兜底。

### 三级分类管道

```
一个新会话需要打标签
    │
    ├─ ① CorrectionMemory 命中（score ≥ 5）→ 直接用记忆标签，置信度 = 记忆.count 归一化
    │
    ├─ ② 规则引擎命中（confidence ≥ 0.70）→ 用规则标签
    │
    └─ ③ 都不确定 → 走 LLM（可选，用户需主动开启）
                      → LLM 结果展示给用户
                      → 用户确认/修正
                      → 自动存入 CorrectionMemory
```

### 为什么用"指纹"而不是精确匹配

精准匹配（"之前把 Chrome + 'RFC' 修正成了 document_writing"）肯定能工作，但覆盖的场景太少。

用**指纹 + 加权相似度**的好处：
- 新会话和某个历史纠错有相同的应用集合但标题不同 → 部分匹配，也可能给出有用提示
- 同一用户的操作模式是有惯性的（"我每周四下午都在写文档"），指纹设计可以捕捉这种模式
- 不需要大量的历史数据——3-5 条高质量纠错就能显著改善分类质量

### 记忆的衰减与清理

- 每条记忆记录 `count`（被命中的次数）和 `last_matched_at`
- 超过 90 天未命中的记忆 → 标记为 `stale`，可归档
- `count` 用于归一化为置信度：`min(0.5 + count * 0.05, 0.95)`
- 用户可一键清理所有记忆（从头开始）

---

## 可选增强：LLM 兜底

当规则和记忆都无法给出高置信度标签时，可以调用外部 LLM。

### 数据出站（仅限明确同意）

发送给 LLM 的上下文是 [PerceptionSequenceView](src/ai_perception.py#L243)（脱敏序列视图）：
- 应用名列表
- 窗口标题（部分，最长 512 字符）
- 活跃/空闲状态
- 持续时长

**不出站**：完整 RawEvent 流、exe 路径、URL 参数、事件原始 ID。

### 调用示例

```
系统发送：
  行为会话摘要：
  - 应用：Chrome
  - 窗口标题："PyTorch Tutorial - YouTube"
  - 持续时长：34 分钟
  - 活跃比例：88%

  请判断用户主要在做什么。输出 JSON：{category, label, confidence}

LLM 返回：
  {"category": "entertainment", "label": "video_watching", "confidence": 0.72}
```

### Local-First 原则

LLM 兜底是**可选的、用户主动开启的**。默认系统走前两级（记忆 + 规则），完全离线可用。

如果用户愿意，可以接入本地 LLM（Ollama）——零成本、不出网。也可接入云端 LLM（Claude API、GPT API），按 V1b 契约走 consent 流程。

---

## 架构变更

### 新增文件

```
src/correction_memory.py      ← 新增：记忆存储、相似度计算、匹配引擎
src/label_pipeline.py         ← 新增：三级分类管道编排
src/ai_classifier.py          ← 新增：LLM 调用封装（Ollama / Cloud）
```

### 新增数据表

```sql
CREATE TABLE IF NOT EXISTS correction_memory (
    cm_id             TEXT PRIMARY KEY,
    apps_json         TEXT NOT NULL,        -- ["Chrome.exe", "Code.exe"]
    primary_app       TEXT,
    title_keywords    TEXT,                  -- "RFC,校正,内存" (用逗号拼接)
    scene             TEXT,
    hour_of_day       INTEGER,
    day_of_week       INTEGER,
    corrected_label   TEXT NOT NULL,         -- "work/document_writing"
    confidence        REAL NOT NULL DEFAULT 0.5,
    match_count       INTEGER NOT NULL DEFAULT 1,
    last_matched_at   TEXT,
    created_at        TEXT NOT NULL,
    stale             INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX idx_cm_primary_app ON correction_memory(primary_app);
```

### 决策流程变化

当前：

```
collect → session_engine → label_engine (rules only) → storage
```

变为：

```
collect → session_engine → label_pipeline (memory → rules → LLM) → storage
                                                      ↓
                                          correction_memory (write on correction)
```

### MCP 接口新增

```
POST /mcp/corrections/list       ← 列出所有记忆（含匹配统计）
POST /mcp/corrections/clear      ← 清空记忆
POST /mcp/corrections/remove     ← 删除单条记忆
```

### 不需要改的

- RawEvent、BehaviorSession、SemanticLabel 的对象定义
- 现有的标签修正 UI 流程（InterventionRecord 照写）
- MCP 现有已有接口的语义
- 数据库迁移：新表通过 CREATE TABLE IF NOT EXISTS 加入，不破坏现有表

---

## 隐私与数据边界

| 数据 | 边界 |
|------|------|
| CorrectionMemory | 全量本地 SQLite |
| 原始标题文本 | 从 fingerprint 中提取关键词后丢弃原文，不出库 |
| LLM 调用上下文 | 见上"数据出站"一节，仅 PerceptionSequenceView，且需用户明确同意 |
| 社区聚合（未来） | 仅匿名化 (app, category, hour_of_day) 三元组，且需用户 opt-in |

---

## 目前不准备做的

- **不搞"会话切分"**：不引入 session split/merge 等维护工具（那是另一件事）
- **不做全局标签库**：不搞中心化 app → label 映射
- **不做多用户**：当前单用户设计，没有用户切换
- **不做自动化的"这是在工作还是摸鱼"判断**：系统提供数据，判断留给用户
- **不做付费/云端方案**：此项目保持免费、本地优先

---

## 对社区想问的问题

1. **这个方向有用吗？** — 你会用这样一个本地注意力记录器吗？为什么？
2. **隐私底线在哪？** — 哪些数据你愿意分享给本地 AI？哪些是红线？
3. **你最缺的功能是什么？** — 如果用了一天，你第一个抱怨会是什么？
4. **CorrectionMemory 的匹配策略够好吗？** — 指纹 + 加权相似度，或者有更好的思路？
5. **关于冷启动：** 新用户第一次打开看到空时间线，怎么样能让第一印象不那么空？
6. **自部署门槛：** 当前要装 Python 环境+手动启动。如果提供一个 `screen-tracker.exe` 双击就能跑，你会试一下吗？

---

## 参考

- [当前标签引擎源码](src/phase0/label_engine.py)
- [AI 感知层 V1b 数据契约](src/ai_perception.py)（`build_canonical_envelope_v1`, `PerceptionSequenceViewBuilder`）
- [InterventionRecord 实现](src/storage.py)（现有用户修正记录）
- [实现规格书 §5.4](需求文档/第二轮收敛/OpenClaw兼容行为会话记录层实现规格书.md) — 标签规则
- [STATUS.md](STATUS.md) — 当前代码现实状态
- [Hacker News "Ask HN" 讨论参考](https://news.ycombinator.com/item?id=31717644) — 为什么人们需要时间追踪工具
