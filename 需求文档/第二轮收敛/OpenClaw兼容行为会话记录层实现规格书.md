# OpenClaw 兼容行为会话记录层实现规格书

> 文档目的：给后续审核 AI、规划 AI、实现 AI 作为统一输入，避免在产品定位、对象模型和接口边界上各自脑补。
>
> 当前状态：V1 规格草案，可直接用于评审、拆计划和原型实现。
>
> 适用口径：主推“本地行为记录层 + OpenClaw 适配器”架构；同时兼容“直接做成 OpenClaw 插件/技能”的实现路线。两种路线必须复用同一份对象模型和查询能力。
>
> 文档体系约定：
> - 本文是当前唯一实现真相，后续实现 AI 以本文为准。
> - 风险报告是决策日志；其中被接受的结论，只有同步到本文后才算生效。
> - 待验证清单只记录尚未锁定或仍待实验的事项，不覆盖本文已经定稿的字段与接口约定。
> - 本版已同步 `V1核心风险与解决方案评估报告` 与 `Antigravity独立评审意见与优化建议` 中已接受的结构性修订。

## 1. 背景与目标

### 1.1 这不是普通任务记录器

传统任务记录器通常依赖手动开始/结束计时，或者只停留在”某个软件用了多久”的统计层。这个项目要解决的问题不同：

1. 它需要把碎片行为整理成可读的`行为会话`，而不是堆原始事件。
2. 它需要同时服务两类读者：
   - 人类用户：回顾今天做了什么、哪里偏离了目标、哪些时间花得值。
   - 本地/个人 AI 助手（如 OpenClaw、Claude Desktop 或任何支持 MCP 协议的助手）：把这些行为作为结构化上下文继续总结、归档、提醒、对话。
3. 它需要把人的行为和 AI 参与行为放进同一条时间线，但明确来源与置信度，而不是把”AI 参与”做成事后补丁。

#### 主要用户定位

本系统的主要用户是 **AI 个人助手的宿主用户**——即已经在使用或计划使用本地/个人 AI 助手的用户。

人类可读的时间线和 Dashboard 是数据质量控制面板，不是产品本体。产品的核心价值在于：为 AI 助手持续积累结构化的用户行为记忆，使助手能够在不频繁询问用户的情况下，理解”用户最近在做什么””时间都花在哪里””有哪些行为模式值得关注”。

对”了解自己时间分配”有需求的用户，是附加受益群体，不是主要设计对象。

系统的竞争护城河来自**数据积累**，而不是 AI 算法：AI 助手产品来了又去，但用户在本地积累的行为记录是持续有价值的资产。打标所用的 AI 对用户应透明可替换，数据结构不绑定任何单一助手产品。

### 1.2 为什么需要“人类与助手共读”的数据层

如果只做成人类界面，后续 AI 助手只能读日报或截图，难以做精细查询。
如果只做成助手黑盒插件，人类用户又无法直接判断记录是否可信。

因此 V1 的核心不是完整桌面产品，而是一层可复用的`行为会话记录层`：

- 对人类，它输出可信时间线、轻提醒和可修正标签。
- 对 OpenClaw，它输出结构化查询能力，而不是只输出自然语言摘要。

### 1.3 V1 目标

V1 只做三件事：

1. 形成可信的行为会话时间线。
2. 给行为会话打上可修正的语义标签。
3. 允许人类和 OpenClaw 基于这条时间线做回顾、轻提醒和查询。

### 1.4 V1 成功标准

1. 用户能看懂自己一天的主要行为会话，而不是面对噪音事件流。
2. OpenClaw 能直接回答“今天做了什么”“本周某类活动花了多久”“最近有哪些偏移行为”等问题。
3. 人类或 OpenClaw 修正过的标签会被系统保留，并影响后续解释。
4. AI 参与会话可以进入统一时间线，但来源不确定时必须明确标记为 `unknown` 或低置信度。

### 1.5 失败信号

1. 系统输出的主要仍是原始事件，用户无法快速复盘。
2. OpenClaw 只能读摘要文本，不能做结构化查询。
3. 标签错误无法修正或修正后无法持续生效。
4. 提醒逻辑过强，用户觉得被打扰或被规训。
5. 产品退化成“高级 activity tracker”，但没有形成会话级语义价值。

## 2. 产品边界

### 2.1 V1 要做什么

1. 记录稳定的最小行为事实：
   - 前台应用
   - 窗口标题
   - 活跃/空闲切换
   - 可选网页上下文
   - 可选 AI 来源事件
2. 将原始事实聚合为连续的行为会话。
3. 对会话做规则驱动的语义解释。
4. 提供轻提醒：
   - 偏离提醒
   - 会话续记提醒
   - 项目/类别归类提醒
5. 提供给人类的最小可读界面：
   - 时间线
   - 今日概览
   - 标签修正入口
   - 采集控制区（显示后端在线、daemon 运行态、开始/停止采集）
6. 提供给 OpenClaw 的最小结构化接口：
   - 查询会话
   - 查询聚合统计
   - 查询提醒和修正历史
   - 接收 AI 来源事件

### 2.2 V1 不做什么

1. 不做强控制：
   - 不锁软件
   - 不封网站
   - 不做强制番茄钟
2. 不默认做重隐私采集：
   - 不默认全量截图
   - 不默认录屏
   - 不默认 OCR
   - 不默认剪贴板历史
3. 不把复杂 AI 总结、评分、洞察当成关键路径。
4. 不把跨平台支持放入 V1。
5. 不要求一开始就支持所有 AI Agent。
6. 不默认把已采集数据发往云端 AI 服务；云端 AI 感知层须用户显式 `opt-in`，且发送字段范围受感知层级授权约束，并始终建立在本节既有隐私红线之内。

### 2.3 V1 默认边界

| 维度 | 默认值 |
|------|--------|
| 平台 | Windows-first |
| 架构主推 | 本地行为记录层 + 开放 MCP 接口，支持任意符合 MCP 协议的个人 AI 助手接入 |
| 替代实现 | 直接做成特定助手的插件/技能，但必须保留相同数据模型，且接口层不得绑定单一产品 |
| 记录粒度 | 会话 + 语义 |
| 干预方式 | 轻提醒 |
| AI 行为位置 | 统一时间线中的一等对象 |
| 默认采集策略 | 事件优先、低侵入优先 |
| 行为模型 | 单焦点主会话模型 |
| 交付策略 | V1a 人类端优先，V1b 助手端接入 |

### 2.4 已明确的工程前提

以下内容在本轮收敛后，从“完全待验证”提升为“工程上已明确可行，但附带注意事项”。

#### Windows 最小事件源

V1 需要的三个核心事件源，在 Windows 上都有成熟 API 可用：

| 能力 | 推荐 API | 状态 |
|------|----------|------|
| 前台应用切换 | `SetWinEventHook` + `EVENT_SYSTEM_FOREGROUND`；兜底可轮询 `GetForegroundWindow()` + `GetWindowThreadProcessId()` | 已明确可用 |
| 窗口标题 | `GetWindowText()`；个别 UWP 或特殊窗口可补 `UI Automation` | 已明确可用 |
| 活跃/空闲 | `GetLastInputInfo()` | 已明确可用 |

需要在实现中显式处理的注意事项：

1. 管理员权限窗口可能导致普通权限采集进程拿不到标题。
2. 全屏独占游戏下窗口标题可能不稳定。
3. 虚拟桌面下只能看到当前桌面的前台窗口，这与 V1 的单焦点模型一致。

#### AI 来源事件接入模式

V1 不应假设主流 AI 工具会主动向外“推送”事件。当前更现实的模式是：

1. 行为记录层提供 MCP Tool 或等价本地工具能力。
2. OpenClaw 或其他助手在执行动作时，顺手调用 `submit_ai_event` 记录来源事件。
3. 如果助手端无法写入，则退回只读查询模式。

这意味着本项目的推荐接入语义不是“push”，而是 `write-on-action`。

#### 网页上下文获取的分级方案

V1 与后续增强应分开处理：

1. V1 兜底方案：
   - 直接解析浏览器窗口标题
   - 优点是零安装成本
   - 局限是拿不到 URL，只能做粗粒度判断
2. Phase 2 增强方案：
   - 通过浏览器扩展获取当前标签页 URL 与标题
   - 使用 Native Messaging 与本地行为层通信
   - 适合需要更高学习/娱乐区分精度的场景

### 2.5 默认工程值

以下为当前推荐默认值，若后续产品决策未反对，实现 AI 可直接采用：

| 能力 | 推荐默认值 | 说明 |
|------|------------|------|
| 本地加密 | SQLite + SQLCipher，密钥存 Windows DPAPI | 兼顾安全与免交互 |
| 原始事件保留 | 默认 90 天 | 原始事件体积大、价值衰减快 |
| 会话级数据保留 | 默认长期保留 | 会话是核心资产 |
| 物理删除 | 支持按日期范围删除所有数据 | 最小用户控制权要求 |
| 默认黑名单 | 密码管理器、银行类应用 | 降低标题与上下文泄露风险 |
| 默认白名单 | 不启用 | 降低上手门槛，避免预配置成本 |
| 云端 AI 感知 | 默认关闭，用户显式 `opt-in` | 不影响本地规则引擎运行 |
| 默认出站层级 | 层级 1（仅 `app_name` / `activity_state` / 聚合结果） | `window_title`、`url`、`context`、`PerceptionSequenceView` 默认不出站 |

### 2.6 AI 感知层数据授权框架

本节定义**数据出站授权边界与外部出站契约**，不定义具体云端接口的内部实现。所有授权均建立在 § 2.2 的既有隐私红线之内；用户不能通过 consent 突破”不采”的边界。

> 适用阶段说明：本节大部分条款针对”用户自填 API key 直连 AI provider”的开源场景。标注 `[收费版]` 的条款适用于产品方自建 AI 服务的未来阶段，当前无需实现。

#### 分级授权模型

##### 层级 1：基础感知

首次启用云端 AI 感知时默认生效，允许出站的字段为：

- `app_name`
- `activity_state`
- `candidate_scene`
- `duration_sec`

能力目标：

- 基础时间追踪
- 粗粒度场景分类
- 与本地规则引擎接近的基础分析

##### 层级 2：场景理解

需用户逐项确认后才允许增加以下字段：

- `window_title`
- `url`

能力目标：

- 提升项目、文件类型、工作 vs 娱乐等场景理解能力

##### 层级 3：深度感知

需用户单独确认后才允许增加以下字段：

- `context_fragments`（独立授权，不与 `PerceptionSequenceView` 绑定）
- `PerceptionSequenceView`

`PerceptionSequenceView` 不是完整 `RawEvent` 原始流，而是为云端分析准备的脱敏事件序列视图。外部 wire shape 已锁定为 v1：

```json
{
  “version”: “v1”,
  “event_count”: 2,
  “events”: [
    {
      “offset_sec”: 0,
      “event_type”: “foreground_change”,
      “app_name”: “cursor”,
      “activity_state”: “active”
    },
    {
      “offset_sec”: 40,
      “event_type”: “activity_tick”,
      “app_name”: “cursor”,
      “activity_state”: “active”
    }
  ]
}
```

字段规则：

| 字段 | 规则 |
|------|------|
| `version` | 必填，固定 `v1` |
| `event_count` | 必填，必须等于 `events.length` |
| `offset_sec` | 必填，整数秒，从**会话起点**算起的累计偏移（绝对偏移，非 delta），单调不减 |
| `event_type` | 必填 |
| `app_name` | 必填 |
| `activity_state` | 必填 |

明确禁止字段：绝对时间戳、`event_id`、`source`、`window_title`、`url`、`context`、`exe_name`、黑名单应用相关任何字段。

完整 `RawEvent` 原始流不进入本授权框架；若后续需要开放，必须另起重大变更评审。

能力目标：

- 工作流模式分析
- 习惯模式识别（`offset_sec` 绝对偏移保留会话内完整节奏信息）
- 更深层的个性化建议

#### 永远不出站清单

以下数据在任何层级下都不允许出站：

- 黑名单应用的任何数据
- 黑名单应用切段后形成的敏感会话的所有字段
- 剪贴板内容
- 截图、录屏、OCR 结果
- 原始键盘输入内容

黑名单命中规则固定为：

1. 黑名单应用一旦命中，强制切段。
2. 切出的敏感会话本地保留，但不可出站。
3. 切断前的完整会话不对外出站。
4. **含黑名单切段的会话必须在进入出站 envelope 之前完成过滤**；provider adapter 不接收含敏感片段的原始 BehaviorSession。

#### 外部出站 Envelope（canonical outbound contract v1）

所有出站请求采用统一 envelope，不把内部数据结构直接映射：

```json
{
  “contract_version”: “ai_perception_v1”,
  “user_payload”: {
    “tier”: “layer_1 | layer_2 | layer_3”,
    “behavior_session”: {},
    “perception_sequence_view”: {},
    “context_fragments”: []
  },
  “operational_metadata”: {}
}
```

`user_payload.behavior_session` 字段规则：

| 字段 | 适用层级 | 规则 |
|------|----------|------|
| `app_name` | 1/2/3 | 必填；本地缺失时可为 `null` |
| `activity_state` | 1/2/3 | 必填；本地缺失时可为 `null` |
| `candidate_scene` | 1/2/3 | 必填；本地缺失时可为 `null` |
| `duration_sec` | 1/2/3 | 必填；整数秒；定义为请求时刻的累计持续秒数（快照值），与最终会话时长可能不一致 |
| `window_title` | 2/3 | 已授权时出现，缺失可为 `null`；**未授权时必须 `omit`，不是 `null`** |
| `url` | 2/3 | 已授权时出现，缺失可为 `null`；**未授权时必须 `omit`** |

`user_payload.context_fragments` 规则：

- 仅在层级 3 且用户单独授权 `context_fragments` 时出现；未授权时必须 `omit`
- 已授权但当前无内容时允许传 `[]`
- 每个 fragment 仅允许：`source`、`kind`、`text`
- 明确禁止：任意嵌套 JSON、原始 DOM/HTML、OCR 原文、剪贴板原文、截图引用
- 长度边界（V1 保守默认值，可在后续版本根据实际效果调整）：单个 `text` 最长 512 字符，单次请求最多 3 个 fragments，`text` 总长度上限 1024 字符

`operational_metadata` 最小字段集（开源版存储在用户本地）：

- 允许：`request_id`、`provider_id`、`contract_version`、`consent_version`、`requested_at`、`response_status`、`latency_ms`、`error_code`、`client_version`
- 禁止：`session_id`、`app_name`、`window_title`、`url`、`context`、任何 payload 摘要或可逆映射字段

#### Provider Adapter 运行时边界

1. **fail-close**：provider 调用失败时直接返回失败，不自动降 tier，不自动换 provider
2. **不自动回退第三方**：即使第三方配置存在，也不允许以可用性为由自动切换
3. **不落盘用户内容负载**：`user_payload` 只在内存中，推断完成或失败后立即释放
4. **不做历史补发**：consent 生效前历史会话不补发；失败请求不落盘排队
5. **Preview 与 Real Send 强制复用同一 Contract Builder（规格硬约束）**：不能出现”preview 看到的是 A，真实出站发的是 B”；代码审计时需验证两者调用同一构建函数
6. **fail-close 时 UI 必须告知**：明确提示”云端 AI 感知暂时不可用，本地记录不受影响”，不允许静默失败

#### Consent UI

采用**选项式 UI**，而不是法律文本：

- 用户选择数据发送层级（Layer 1/2/3），每个选项旁简洁说明包含哪些字段
- 提供推荐默认选项（Layer 2），用户可以在首次使用后调整
- 唯一保留的技术承诺是”推断完成后本地不保留副本”，对应 adapter 运行时边界第 3 条

#### 数据保留策略（开源版）

- 请求级最小运营元数据：默认保留 30 天（用户可配置）
- 账单日级聚合：默认保留 180 天（用户可配置）；只允许保留日期、调用量、token 总量，不含会话粒度字段
- 开源版数据存储在用户本地，不存储在产品方服务器

#### Consent 重新确认触发矩阵

以下任一变化发生时，必须撤销旧 consent 并重新确认：

| 变化 | 是否重新 consent |
|------|------------------|
| 首次开启云端 AI 感知 | 是 |
| provider 从关闭切换到启用 | 是 |
| tier（感知层级）变化 | 是 |
| 当前层级的出站字段清单新增或删除字段 | 是 |
| `context_fragments` 独立授权开关变化 | 是 |
| `contract_version` 变化 | 是 |
| `Operational Metadata` 保留时长变化 | 是 |
| `[收费版]` 官方 provider 受控下游处理方名单变化 | 是 |
| 仅文案润色，不改变字段/保留策略/provider 边界 | 否 |
| 告知界面的视觉设计变化 | 否 |

当感知层级发生重大定义变化时，必须撤销现有存量 consent，并要求用户重新确认。

#### 第三方 Provider 边界

当用户配置第三方 provider 时，系统必须：

1. 明确标识”你正在使用自定义第三方服务，官方不对其数据处理方式负责”
2. 第三方 endpoint 默认关闭，不得静默启用
3. 切换或更新 endpoint 时，必须重新展示字段范围并确认
4. 不允许因官方云端不可用而自动回退到第三方 provider

第三方数据保留策略默认视为未知，界面必须明确提示由用户自行评估。

#### Phase 归属边界

- 层级 1 不早于 `V1b`
- 层级 2/3 随 AI 能力成熟度逐步开放
- 层级 3 在 `V1b` 阶段仅对官方 provider 开放
- 第三方 provider 当前阶段暂限层级 1/2，待层级 3 实现稳定后单独评审放开

## 3. 用户与场景

### 3.1 用户类型

#### A. 学习自控用户

典型需求：

1. 我今天刷了多少视频、打了多久游戏、真正学习了多久。
2. 系统应能区分“学习视频”和“娱乐视频”，即使判断不准也允许我修正。
3. 当我长时间偏离学习目标时，希望被轻提醒，而不是被强行打断。

#### B. 工作记录用户

典型需求：

1. 我今天在哪些任务或项目上花了多久。
2. 系统应能根据软件和上下文推断大致工作类型，例如剪辑、写作、开发、沟通。
3. 当我在一个会话内长时间持续工作时，希望系统帮助我续记或建议归档，而不是要求我手工开关计时器。

#### C. OpenClaw / 私人助手

典型需求：

1. 查询用户在某段时间内的主要会话。
2. 聚合某类标签或某个项目的时间投入。
3. 读取提醒和修正历史，形成后续建议或自动归档。
4. 在有能力时主动提交 AI 来源事件，帮助统一时间线。

### 3.2 核心场景

#### 场景 1：学习会话偏移

用户原本在课程网站学习，随后切到 Bilibili 长时间观看娱乐内容。系统应将这两段分成不同会话，并在满足阈值后触发轻提醒。

#### 场景 2：工作会话续记

用户连续使用 Premiere、素材管理器和导出工具工作。系统应将其聚合成一个“视频后期”会话，而不是三段无关的软件使用记录。

#### 场景 3：AI 参与的工作流

用户在 Cursor 中编写代码，OpenClaw 或其他助手同时提交若干 AI 来源事件。系统应把这段记录显示为 `human+ai` 或 `ai`，并让后续查询可区分来源。

#### 场景 4：人类或助手修正标签

系统将某段 YouTube 会话判成 `entertainment`，但用户修正为 `course_learning`。修正后系统必须保留原判定、修正原因和最终标签。

## 4. 核心对象模型

### 4.1 来源枚举

来源字段统一使用以下枚举：

- `human`
- `ai`
- `human+ai`
- `unknown`

所有来源相关字段必须允许附带 `confidence`，数值范围为 `0.0 ~ 1.0`。

### 4.2 RawEvent

最小原始事件对象，只回答“发生了什么”。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `event_id` | string | 是 | 事件唯一 ID |
| `event_type` | string | 是 | 例如 `app_focus`、`window_change`、`url_change`、`activity_state`、`ai_action` |
| `occurred_at` | datetime | 是 | 事件发生时间 |
| `source` | enum | 是 | `human` / `ai` / `human+ai` / `unknown` |
| `source_confidence` | float | 是 | 来源置信度 |
| `app_name` | string | 否 | 例如 `Premiere Pro`、`Cursor` |
| `window_title` | string | 否 | 当前窗口标题 |
| `url` | string | 否 | 当前网页 URL 或规范化域名 |
| `activity_state` | string | 否 | `active` / `idle` / `resume` |
| `context` | object | 否 | 额外上下文，例如页面标题、AI 事件摘要、插件来源等 |

#### RawEvent 示例

```json
{
  "event_id": "evt_20260407_001",
  "event_type": "app_focus",
  "occurred_at": "2026-04-07T19:32:11+08:00",
  "source": "human",
  "source_confidence": 0.96,
  "app_name": "Premiere Pro",
  "window_title": "client_ad_v3.prproj",
  "activity_state": "active",
  "context": {
    "workspace": "video-editing"
  }
}
```

### 4.3 BehaviorSession

行为会话是系统的核心对象。后续展示、统计、提醒、查询都应以它为主，而不是以 RawEvent 为主。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `session_id` | string | 是 | 会话唯一 ID |
| `schema_version` | integer | 是 | 会话结构版本，V1 从 `1` 开始，供内部迁移与重建使用 |
| `started_at` | datetime | 是 | 会话开始时间 |
| `ended_at` | datetime | 是 | 会话结束时间 |
| `duration_sec` | integer | 是 | 持续秒数 |
| `primary_source` | enum | 是 | 会话主来源 |
| `source_confidence` | float | 是 | 会话来源置信度 |
| `apps` | string[] | 是 | 参与应用列表 |
| `urls` | string[] | 否 | 涉及网页域名或关键 URL |
| `raw_event_ids` | string[] | 是 | 构成该会话的事件 ID 集合 |
| `candidate_scene` | string | 是 | 会话引擎给出的粗粒度候选场景，例如 `focus_work`、`learning`、`entertainment`、`mixed` |
| `project_ref` | string | 否 | 项目引用，可为空 |
| `label_ids` | string[] | 否 | 已关联的语义标签 |
| `status` | string | 是 | `open` / `closed`，标签修正不改变会话生命周期状态 |

#### BehaviorSession 示例

```json
{
  "session_id": "ses_20260407_014",
  "schema_version": 1,
  "started_at": "2026-04-07T19:32:11+08:00",
  "ended_at": "2026-04-07T20:14:55+08:00",
  "duration_sec": 2564,
  "primary_source": "human",
  "source_confidence": 0.91,
  "apps": ["Premiere Pro", "Explorer"],
  "urls": [],
  "raw_event_ids": ["evt_001", "evt_002", "evt_003"],
  "candidate_scene": "focus_work",
  "project_ref": "proj_video_campaign",
  "label_ids": ["lab_video_post"],
  "status": "closed"
}
```

### 4.4 SemanticLabel

语义标签负责解释会话“更像什么”，并且必须支持被用户或 OpenClaw 修正。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `label_id` | string | 是 | 标签唯一 ID |
| `session_id` | string | 是 | 所属会话 |
| `category_id` | string | 是 | 受控主类，用于稳定统计口径，例如 `work`、`learning`、`entertainment`、`mixed`、`unknown` |
| `label_name` | string | 是 | 例如 `video_post_production`、`course_learning`、`entertainment_scroll` |
| `confidence` | float | 是 | 标签置信度 |
| `reason` | string | 是 | 判定原因摘要 |
| `generated_by` | string | 是 | `rule_engine` / `user` / `openclaw` / `ai_model` |
| `corrected` | boolean | 是 | 当前标签是否由修正动作生成，而不是首轮规则直接生成 |
| `corrected_from` | string | 否 | 若为修正标签，则记录被替换的原 `label_id` |
| `is_active` | boolean | 是 | 是否为当前生效标签；旧标签保留但设为 `false` |

#### SemanticLabel 示例

```json
{
  "label_id": "lab_course_learning",
  "session_id": "ses_20260407_018",
  "category_id": "learning",
  "label_name": "course_learning",
  "confidence": 0.62,
  "reason": "domain=YouTube 但窗口标题匹配课程关键字",
  "generated_by": "user",
  "corrected": true,
  "corrected_from": "lab_entertainment_scroll",
  "is_active": true
}
```

字段关系说明：

1. `candidate_scene` 是会话引擎给出的粗粒度候选场景，主要服务于切分、提醒和初始路由。
2. `category_id` 是主统计口径，必须受控，避免聚合统计被自由文本标签打散。
3. `label_name` 是细粒度语义解释，用于表达“具体在做什么”，可以比 `category_id` 更细。

### 4.5 MatchRule

`MatchRule` 不是替代标签的第五个主对象，而是一个辅助内部对象，用来承接“这次修正是否应该影响未来建议”的语义。V1 中它只影响未来建议置信度，不得静默改写历史会话。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `rule_id` | string | 是 | 规则唯一 ID |
| `triggered_by` | string | 是 | 来自哪次修正动作，通常引用 `intervention_id` |
| `source_label_id` | string | 否 | 触发该规则的标签记录 |
| `match_scope` | string | 是 | `app_name` / `domain` / `title_pattern` |
| `match_value` | string | 是 | 具体匹配值 |
| `suggest_category_id` | string | 是 | 建议主类 |
| `suggest_label_name` | string | 是 | 建议细粒度标签 |
| `confidence` | float | 是 | 命中该规则时给出的建议置信度 |
| `active` | boolean | 是 | 是否启用 |
| `created_by` | string | 是 | `user` / `openclaw` |

#### MatchRule 示例

```json
{
  "rule_id": "rule_youtube_course_001",
  "triggered_by": "int_20260407_010",
  "source_label_id": "lab_course_learning",
  "match_scope": "title_pattern",
  "match_value": "机器学习|课程|教程",
  "suggest_category_id": "learning",
  "suggest_label_name": "course_learning",
  "confidence": 0.78,
  "active": true,
  "created_by": "user"
}
```

### 4.6 InterventionRecord

提醒和修正历史也必须是一等对象，因为系统不只记录行为，还记录“系统如何影响了行为”。

| 字段 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `intervention_id` | string | 是 | 干预记录 ID |
| `session_id` | string | 是 | 关联会话 |
| `intervention_type` | string | 是 | 活跃取值：`drift_reminder`、`project_assign_prompt`、`label_correction`；历史兼容：已废弃值 `continue_tracking` 仅保留给旧审计记录读取，不再新写入 |
| `trigger_reason` | string | 是 | 触发原因摘要 |
| `triggered_at` | datetime | 是 | 触发时间 |
| `actor` | string | 是 | `system` / `user` / `openclaw` |
| `related_label_id` | string | 否 | 若本次干预与标签有关，则引用对应 `label_id` |
| `generated_rule_id` | string | 否 | 若本次修正生成了未来建议规则，则引用 `rule_id` |
| `response` | string | 否 | `accepted` / `ignored` / `dismissed` / `edited` |
| `response_payload` | object | 否 | 例如修正后的标签、分配的项目 |

#### InterventionRecord 示例

```json
{
  "intervention_id": "int_20260407_003",
  "session_id": "ses_20260407_020",
  "intervention_type": "drift_reminder",
  "trigger_reason": "entertainment session > 30m during learning block",
  "triggered_at": "2026-04-07T21:01:00+08:00",
  "actor": "system",
  "response": "ignored",
  "response_payload": {}
}
```

## 5. 数据流与判定逻辑

### 5.1 数据流总览

1. 采集层产生 `RawEvent`
2. 会话引擎把连续事件聚合成 `BehaviorSession`
3. 标签引擎给会话生成初始 `SemanticLabel`
4. 当标签被修正时，旧标签保留但设为非活动，新标签成为当前活动标签
5. 每次提醒或标签修正都必须生成一条 `InterventionRecord`
6. 若某次修正希望影响未来建议，系统可以额外创建或更新 `MatchRule`
7. 人类和 OpenClaw 读取的是当前快照，但历史记录必须保持可追溯

结果层与事件层的职责分工必须固定：

1. `SemanticLabel` 记录“当前标签结果”与标签历史。
2. `InterventionRecord` 记录“发生了什么动作”，包括提醒、忽略与标签修正。

### 5.2 会话状态机

`BehaviorSession.status` 只描述会话生命周期，不描述标签是否被修正。

| 当前状态 | 触发条件 | 下一状态 | 说明 |
|----------|----------|----------|------|
| `open` | 新会话创建 | `open` | 会话开始后保持打开状态 |
| `open` | 空闲达到阈值、用户主动结束、来源切换触发强制切段 | `closed` | 会话关闭后不再继续追加事件 |
| `closed` | 标签修正、项目归档、提醒响应 | `closed` | 这些动作只改变标签或历史，不改变生命周期状态 |
| `closed` | 需要重新切分或重建 | `closed` | 应通过 `split_session`、`merge_sessions`、`rebuild_session` 生成新快照，而不是把 `closed` 改回 `open` |

### 5.3 会话聚合默认规则

以下为 V1 默认规则，后续可被实现方调优，但不得改变“以会话为主对象”的原则：

> 说明：`90 秒续接 / 180 秒切断` 只是一组启动默认值，不是已经验证完毕的产品事实。Phase 0 必须对其进行无头日志验证。

1. 当系统检测到新的活跃事件，且当前没有打开会话时，创建新会话。
2. 若满足以下条件，则事件继续并入当前会话：
   - 距离上一事件不超过 90 秒
   - 主应用族未发生显著变化，或变化仍属于同一工作流
   - 来源未发生根本变化
3. 若出现以下情况，则强制切分会话：
   - 空闲时间达到 180 秒或以上
   - 从工作型应用切换到明显不同的娱乐型应用并持续
   - 来源从 `human` 切到高置信度 `ai`
   - 用户或 OpenClaw 主动结束当前会话
4. 会话允许被后处理合并或重建，但必须保留原始事件链路与结构版本。

### 5.4 标签生成默认规则

V1 标签采用“规则优先，修正覆盖”的策略：

1. 先根据应用名、域名、窗口标题、来源生成候选标签。
2. 再根据上下文补充场景，例如：
   - `Premiere Pro` 倾向 `video_post_production`
   - `Bilibili` / `YouTube` 先判为 `video_consumption`
   - 若标题、白名单或历史修正命中课程模式，则可改判 `course_learning`
3. 当人类或 OpenClaw 修正标签后：
   - 原标签不删除
   - 原标签设为 `is_active=false`
   - 新标签成为当前有效标签，并带受控的 `category_id`
   - 修正理由写入 `SemanticLabel.reason`
   - 必须同时生成一条 `InterventionRecord`，`intervention_type = label_correction`
   - 若允许影响未来，则只能创建或更新 `MatchRule`，影响后续建议置信度，不得静默改判未来会话

### 5.5 提醒默认规则

V1 只允许轻提醒，不允许强阻断。

允许的提醒类型：

1. `drift_reminder`
   - 例：学习时段内连续娱乐会话超过阈值
2. `project_assign_prompt`
   - 例：新出现的高时长工作会话尚未归档到项目
3. `label_correction_prompt`
   - 例：低置信度标签需要人类或 OpenClaw 确认

补充说明：
- `continue_tracking` 已在 `2026-04-20_continue_tracking_direction/99_决策.md` 中被正式废弃。
- 历史 `InterventionRecord.intervention_type = continue_tracking` 记录继续保留用于审计查询，但 V1 不再新增该提醒类型。

提醒必须满足以下约束：

1. 不连续轰炸，同类提醒需要冷却时间。
2. 任何提醒都要记录为 `InterventionRecord`。
3. 用户忽略提醒也必须可被后续查询。

### 5.6 人类与 OpenClaw 的修正权限

1. 人类始终拥有最终修正权。
2. OpenClaw 可以建议或直接写入修正，但写入动作必须标记 `actor=openclaw`。
3. 所有修正都必须保留历史，不允许“无痕覆盖”。
4. 若来源置信度不足，OpenClaw 不得把 `unknown` 强行写成 `ai`，除非附带新的证据。
5. V1b 阶段 OpenClaw 允许写入的接口只包括 `submit_ai_event` 与 `update_session_labels`；`split_session`、`merge_sessions`、`rebuild_session` 仅保留给人类端或内部维护工具。

## 6. 接口草案

> 说明：以下为本地结构化能力草案。若走“本地服务 + 适配器”路线，可实现为本地 HTTP、IPC、MCP 工具或其他本地查询接口。若走“直接 OpenClaw 插件/技能”路线，则这些能力应映射为插件工具方法。
>
> 当前推荐顺序：`MCP-first`，但不把协议层锁死成唯一答案。能力层必须保持协议无关，助手写入能力默认视为增强项。

### 6.0 通用约定

1. 读接口可以走本地默认信任边界，但写接口必须预留 `auth` 字段。
2. V1 可使用本地静态 token 作为最小鉴权方案，后续可以升级为签名或会话握手。
3. 所有接口都应支持统一错误响应格式：

```json
{
  "error": {
    "code": "SESSION_NOT_FOUND",
    "message": "session_id ses_018 does not exist",
    "retryable": false
  }
}
```

4. V1 必须预留以下通用错误码：
   - `INVALID_ARGUMENT`
   - `INVALID_TIME_RANGE`
   - `SESSION_NOT_FOUND`
   - `UNAUTHORIZED_CALLER`
   - `WRITE_DISABLED`
   - `BACKEND_UNAVAILABLE`
5. 采集控制必须显式区分两层状态：
   - `daemon` 是否正在运行
   - 当前是否处于 `is_collecting = true`
6. 关闭浏览器页面或标签页不会自动停止采集，也不会自动关闭 `daemon`；网页只是控制面板，不是后台采集服务的生命周期容器。

### 6.1 `list_sessions(time_range, filters)`

用途：查询时间范围内的行为会话列表。

#### 输入示例

```json
{
  "time_range": {
    "start": "2026-04-07T00:00:00+08:00",
    "end": "2026-04-07T23:59:59+08:00"
  },
  "filters": {
    "sources": ["human", "human+ai"],
    "labels": ["video_post_production", "course_learning"],
    "min_duration_sec": 300
  }
}
```

#### 输出示例

```json
{
  "items": [
    {
      "session_id": "ses_014",
      "started_at": "2026-04-07T19:32:11+08:00",
      "ended_at": "2026-04-07T20:14:55+08:00",
      "duration_sec": 2564,
      "primary_source": "human",
      "apps": ["Premiere Pro", "Explorer"],
      "labels": ["video_post_production"]
    }
  ],
  "total": 1
}
```

#### 必须处理的错误场景

- `INVALID_TIME_RANGE`
- `INVALID_ARGUMENT`
- `BACKEND_UNAVAILABLE`

### 6.2 `get_session_detail(session_id)`

用途：读取单个会话的完整上下文，用于时间线详情、OpenClaw 深入问答、人工复盘。

#### 输入示例

```json
{
  "session_id": "ses_014"
}
```

#### 输出示例

```json
{
  "session": {
    "session_id": "ses_014",
    "primary_source": "human",
    "source_confidence": 0.91,
    "apps": ["Premiere Pro", "Explorer"],
    "candidate_scene": "focus_work",
    "project_ref": "proj_video_campaign"
  },
  "labels": [
    {
      "category_id": "work",
      "label_name": "video_post_production",
      "confidence": 0.88,
      "generated_by": "rule_engine",
      "is_active": true
    }
  ],
  "interventions": [],
  "raw_event_ids": ["evt_001", "evt_002", "evt_003"]
}
```

#### 必须处理的错误场景

- `SESSION_NOT_FOUND`
- `INVALID_ARGUMENT`
- `BACKEND_UNAVAILABLE`

### 6.3 `get_stats(time_range, group_by)`

用途：按主类、标签、来源、项目、应用等维度做聚合统计。

#### 输入示例

```json
{
  "time_range": {
    "start": "2026-04-01T00:00:00+08:00",
    "end": "2026-04-07T23:59:59+08:00"
  },
  "group_by": "category"
}
```

#### 输出示例

```json
{
  "items": [
    {
      "group": "work",
      "duration_sec": 18420,
      "session_count": 7
    },
    {
      "group": "entertainment",
      "duration_sec": 5420,
      "session_count": 5
    }
  ]
}
```

#### 必须处理的错误场景

- `INVALID_TIME_RANGE`
- `INVALID_ARGUMENT`
- `BACKEND_UNAVAILABLE`

### 6.4 `list_interventions(time_range, filters)`

用途：读取提醒、修正、忽略记录，供 OpenClaw 或人类查看“系统如何干预了行为”。

#### 输入示例

```json
{
  "time_range": {
    "start": "2026-04-07T00:00:00+08:00",
    "end": "2026-04-07T23:59:59+08:00"
  },
  "filters": {
    "types": ["drift_reminder", "label_correction"]
  }
}
```

#### 输出示例

```json
{
  "items": [
    {
      "intervention_id": "int_003",
      "session_id": "ses_020",
      "intervention_type": "drift_reminder",
      "actor": "system",
      "response": "ignored"
    }
  ]
}
```

#### 必须处理的错误场景

- `INVALID_TIME_RANGE`
- `INVALID_ARGUMENT`
- `BACKEND_UNAVAILABLE`

### 6.5 `submit_ai_event(auth, payload)`

用途：让 OpenClaw 或其他 AI 工具提交一条 AI 来源事件，参与统一时间线。

推荐语义：这不是“助手后台主动推送日志”，而是“助手在执行动作时顺手调用记录工具”。

#### 输入示例

```json
{
  "auth": {
    "token": "local_token_xxx",
    "caller": "openclaw"
  },
  "payload": {
    "agent_name": "openclaw",
    "action_type": "ai_assist",
    "started_at": "2026-04-07T20:20:00+08:00",
    "ended_at": "2026-04-07T20:25:10+08:00",
    "app_name": "Cursor",
    "target": "project/src/editor.ts",
    "summary": "生成并修改函数注释",
    "evidence": {
      "tool_call_id": "tool_001"
    }
  }
}
```

#### 输出示例

```json
{
  "accepted": true,
  "event_id": "evt_ai_007",
  "source": "ai",
  "source_confidence": 0.95
}
```

#### 必须处理的错误场景

- `UNAUTHORIZED_CALLER`
- `INVALID_ARGUMENT`
- `WRITE_DISABLED`
- `BACKEND_UNAVAILABLE`

### 6.6 `update_session_labels(session_id, changes, actor)`

用途：让人类或 OpenClaw 修正某个会话的语义标签或项目归属。

当 `actor != user` 或请求来自助手侧写入时，请求必须携带 `auth` 字段。

#### 输入示例

```json
{
  "session_id": "ses_018",
  "auth": {
    "token": "local_token_xxx",
    "caller": "openclaw"
  },
  "changes": {
    "replace_category": "learning",
    "replace_label": "course_learning",
    "reason": "这是课程回放，不是娱乐视频",
    "create_match_rule": {
      "match_scope": "domain",
      "match_value": "youtube.com",
      "confidence": 0.72
    }
  },
  "actor": "openclaw"
}
```

#### 输出示例

```json
{
  "updated": true,
  "session_id": "ses_018",
  "active_label": "course_learning",
  "active_category": "learning",
  "history_preserved": true,
  "generated_rule_id": "rule_youtube_course_001"
}
```

#### 必须处理的错误场景

- `SESSION_NOT_FOUND`
- `UNAUTHORIZED_CALLER`
- `INVALID_ARGUMENT`
- `WRITE_DISABLED`
- `BACKEND_UNAVAILABLE`

### 6.7 建议补充的内部能力

以下能力即使不在第一轮对外开放，也建议在内部实现设计中预留：

- `split_session(session_id, split_point)`
- `merge_sessions(session_ids)`
- `rebuild_session(session_id, strategy)`

原因：会话是可重建的解释视图，而不是不可逆真相。

### 6.8 `get_collector_status()`

用途：读取网页端采集控制区的权威状态，用于区分“后端在线”“daemon 运行中”“采集已暂停”“采集服务未启动”等场景。

#### 输出约束

返回至少应覆盖：

- `daemon_running`
- `is_collecting`
- `shutdown_requested`
- `last_heartbeat_at`
- `latest_event_at`
- `server_time`

#### 语义约束

1. `daemon_running` 优先根据 daemon 心跳与运行态字段判断，而不是仅依赖最近事件时间推测。
2. `latest_event_at` 仍保留给 UI 做补充展示，但不再单独承担“是否正在采集”的全部判断。
3. 若 `daemon_running = false`，前端应显示“采集服务未启动”而不是“采集已暂停”。

#### 必须处理的错误场景

- `BACKEND_UNAVAILABLE`

### 6.9 `start_collector(auth, options)`

用途：开启采集。

推荐语义分两种：

1. 若 `daemon` 已在运行：
   - 将 `is_collecting` 置为 `true`
2. 若 `daemon` 未运行，且调用方显式允许拉起后台服务：
   - 启动 `daemon.py`
   - 随后进入 `is_collecting = true`

#### 输入示例

```json
{
  "auth": {
    "token": "local_token_xxx",
    "caller": "user_ui"
  },
  "options": {
    "launch_daemon_if_needed": true
  }
}
```

#### 语义约束

1. 当 `daemon` 未运行时，不得静默失败。
2. 若调用方未显式允许拉起 `daemon`，接口应返回明确错误，而不是假装已经开始采集。
3. 启动能力必须受本地 token 保护。

#### 必须处理的错误场景

- `UNAUTHORIZED_CALLER`
- `INVALID_ARGUMENT`
- `BACKEND_UNAVAILABLE`

### 6.10 `stop_collector(auth, options)`

用途：停止采集，或在用户明确要求时同时关闭后台 daemon。

#### 输入示例

```json
{
  "auth": {
    "token": "local_token_xxx",
    "caller": "user_ui"
  },
  "options": {
    "shutdown_daemon": false
  }
}
```

#### 语义约束

1. 默认语义是“仅暂停采集”，即把 `is_collecting` 置为 `false`。
2. 只有当用户显式要求时，才允许同时关闭 `daemon`。
3. 关闭 `daemon` 时，应优先走“请求 daemon 自行优雅退出”的路线，而不是由外部接口直接强杀进程。

#### 必须处理的错误场景

- `UNAUTHORIZED_CALLER`
- `INVALID_ARGUMENT`
- `BACKEND_UNAVAILABLE`

## 7. V1 路线图

### 7.0 交付节奏

双端同权会显著放大 V1 范围，因此交付应拆为两步，但共享同一套数据模型：

1. `V1a`
   - 人类端完整可用
   - 覆盖：采集 -> 会话 -> 标签 -> 时间线 -> 修正 -> 轻提醒 -> 采集控制区
2. `V1b`
   - OpenClaw 端接入
   - 覆盖：MCP 或等价接口 -> 结构化查询 -> 可控写入 -> 建议
   - 只读接口：`list_sessions`、`get_session_detail`、`get_stats`、`list_interventions`
   - 可写接口：`submit_ai_event`、`update_session_labels`
   - 不开放：`split_session`、`merge_sessions`、`rebuild_session`

`V1a` 不能被 `V1b` 的接入进度阻塞，但 `V1b` 必须复用 `BehaviorSession` 与 `SemanticLabel`。

### 7.1 Phase 与对象映射

| 阶段 | 必须可用的对象 | 说明 |
|------|----------------|------|
| Phase 0 | `RawEvent`、`BehaviorSession`、`SemanticLabel` | 允许样本化和手工标注，但必须能形成最小时间线与标签基线 |
| Phase 1 | `BehaviorSession` 完整字段、`RawEvent` 链路 | `label_ids` 可以为空占位；`status` 只使用 `open/closed` |
| Phase 2 | `SemanticLabel` 完整字段、`InterventionRecord` | `category_id`、`is_active`、修正历史与提醒记录必须可用 |
| Phase 3 | `MatchRule`、助手侧写入鉴权 | `submit_ai_event` 与 `update_session_labels` 对助手开放，未来建议规则开始生效 |

### Phase 0：规则验证

目标：证明“会话 + 语义 + OpenClaw 查询”这条主线成立。

交付：

1. 最小 RawEvent 样本集
2. 最小会话聚合规则
3. 三类标签样例：
   - 工作
   - 学习
   - 娱乐
4. 标签准确率基线测量：
   - 明确工具类工作/娱乐的高置信区间
   - 浏览器内学习/娱乐区分的误差区间
   - 修正路径点击成本
5. OpenClaw 查询样例：
   - 今天做了什么
   - 本周某类行为花了多久
   - 最近有哪些偏移

退出条件：

1. 能在样本数据上生成看得懂的时间线。
2. OpenClaw 能消费结构化会话，而不是只能消费摘要文本。
3. 对标签准确率有基础量化认知，而不是继续凭感觉争论。

### Phase 1：可信时间线

目标：把稳定采集和会话聚合做好。

交付：

1. Windows 最小事件采集
2. 会话切分与合并
3. 基础人类时间线
4. `list_sessions` 与 `get_session_detail`
5. 网页端采集控制区与 daemon 状态展示

退出条件：

1. 用户能复盘一天的主要行为。
2. 会话对象已成为主数据结构。

### Phase 2：语义标签与轻提醒

目标：让时间线具备解释力和最小干预能力。

交付：

1. 标签规则引擎
2. 标签修正入口
3. 轻提醒逻辑
4. `get_stats` 与 `list_interventions`

退出条件：

1. 学习/工作两类场景都能跑通一条完整链路。
2. 标签修正能够保留历史并影响后续判定。

### Phase 3：OpenClaw 深度整合与增强分析

目标：让助手基于结构化行为层做更深的复盘和建议。

交付：

1. `submit_ai_event`
2. `update_session_labels`
3. 更丰富的聚合维度
4. 助手侧归档、建议、周总结原型

退出条件：

1. OpenClaw 可以主动参与记录、修正和解释。
2. 人类端和助手端读取的是同一份结构化真相。

## 8. 验收标准

### 8.1 功能验收

1. 单软件长时专注会话能够正确聚合。
2. 多软件协同工作会话能够被识别为同一工作流。
3. 娱乐偏移会话能与学习或工作会话分离。
4. AI 参与但来源不确定时不会伪装成确定归因。
5. 标签修正会留下历史，而不是直接覆盖。

### 8.2 人类可读性验收

1. 用户能在时间线中快速识别主要行为段。
2. 用户能理解为什么某段被判为“学习”“娱乐”或“视频后期”。
3. 用户能手动修正错误标签，且修正路径简单。

### 8.3 OpenClaw 可读性验收

1. OpenClaw 能查询“今天做了什么”。
2. OpenClaw 能查询“本周剪辑花了多久”。
3. OpenClaw 能查询“最近有哪些娱乐偏移”。
4. OpenClaw 能读取提醒和修正历史，用于继续建议。

### 8.4 体验验收

1. 轻提醒存在感低，不形成持续打扰。
2. 默认采集策略不依赖重隐私能力。
3. 未知或低置信度来源必须显式呈现，不得伪装成准确判断。
4. 浏览器页面关闭后，若用户曾显式启动 daemon，后台采集服务仍可继续运行。

### 8.5 精度预期与校准要求

以下不是已验证结论，而是当前工程预估，必须在 Phase 0 中校准：

| 场景 | 当前预估准确率 |
|------|----------------|
| 明确工具类工作（Premiere、VS Code、Excel） | 90%+ |
| 明确消费类娱乐（Steam、Netflix 桌面端） | 90%+ |
| 浏览器内学习 vs 娱乐 | 40-60% |
| 浏览器内工作 vs 摸鱼 | 50-65% |
| 混合场景（边看教程边写代码） | 30-50% |

这意味着 V1 必须把“修正路径顺滑”视为产品核心，而不是把“首次分类准确”当成唯一依赖。

### 8.6 实现注意事项

以下事项可以实现时自行选择方案，但不得违背本规格的核心约束：

1. 本地接口的传输方式可以是 HTTP、IPC、MCP 工具或插件 API，但当前推荐优先支持 MCP。
2. 标签规则可以纯规则、规则加小模型，或规则加助手修正。
3. 人类界面可以是桌面 UI、Web 本地面板，或 OpenClaw 内嵌面板。
4. 写接口必须保留统一错误响应与最小鉴权字段，即使 V1 先采用最简单的本地 token。

但以下约束不得被实现方擅自改写：

1. 会话必须是主对象。
2. 人类和 OpenClaw 必须读取同一份结构化行为层。
3. 轻提醒不能升级成默认强控制。
4. 未知来源不能伪装成确定来源。
5. 默认实现应支持最小写入鉴权，避免任意本地进程污染 `submit_ai_event`。
6. `MatchRule` 只能影响未来建议置信度，不能静默回写历史标签或未来会话。
