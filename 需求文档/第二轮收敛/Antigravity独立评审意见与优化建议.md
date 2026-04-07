# Antigravity 独立评审意见与优化建议

> 评审对象：
> - `OpenClaw兼容行为会话记录层实现规格书.md`（主规格）
> - `待验证问题与审核重点清单.md`（问题清单）
> - `V1核心风险与解决方案评估报告.md`（风险报告）
>
> 评审立场：我不是这套文档的作者，以外部技术审稿人身份给出独立意见。
> 原则：不改原文，只给建议。

---

## 一、总体印象：这套文档的质量在哪个水平？

**结论：在同类 AI 生成规格文档里，这套文档的质量属于上游水准，但存在几处系统性问题，不处理的话会在实现阶段引发麻烦。**

### 值得肯定的地方

1. **产品边界划得清晰**。"V1 不做什么"的列表不是摆设，每一条都是真实决策——不做强控制、不默认截图、不做跨平台。这说明写这套文档的 AI 有产品意识，没有试图用 V1 解决所有问题。

2. **对象模型设计合理**。`RawEvent → BehaviorSession → SemanticLabel → InterventionRecord` 这条主链的层次划分是对的，每个对象的职责没有严重重叠。JSON 示例也写了，降低了理解成本。

3. **明确承认了不确定点**。"待验证问题清单"这份文档存在本身就是加分项——它没有假装所有事情都已搞清楚。`90 秒续接 / 180 秒切断只是启动值而非真相` 这句话写进去了，这很重要。

4. **风险报告有真实的判断过程**。不是逢质疑必接受，`applies_to_future` 的外推风险被接受，MCP 唯一化被部分拒绝——这说明写文档的 AI 有在思考，而不是在做意见汇总。

5. **路线图有阶段性退出条件**。Phase 0 / 1 / 2 / 3 每个阶段都写了"退出条件"，不只是列功能清单。这是好习惯。

---

## 二、系统性问题：必须处理，否则会在实现阶段出问题

### 问题 1：文档有内部不一致，主规格与风险报告之间存在版本漂移

**现象**：

风险报告（`V1核心风险报告`）里已经明确决定要修改主规格的若干条，例如：
- `applies_to_future` 语义需要从"静默自动生效"改为"生成未来建议"
- 标签模型需要加 `category_id` 受控主类
- 单焦点模型需要显式写进产品边界

但主规格书的对应章节**还没有更新**。

`SemanticLabel` 的字段表里，`applies_to_future` 还是 `boolean` 并且说明是"是否将这次修正规则外推到后续类似会话"——这恰好是风险报告说要改掉的语义。

标签模型里也没有 `category_id` 字段。

**影响**：实现 AI 读主规格，会按旧语义实现。读风险报告，才能发现修正。这造成"哪份文档是最终版本"的混乱。

**建议**：
- 方案 A（推荐）：在主规格书顶部加一行"本规格已被以下修订意见覆盖，见 V1核心风险报告第 X 节"，明确优先级顺序。
- 方案 B：合并一次，把风险报告的决策同步回主规格，形成单一真相版本。

---

### 问题 2：`SemanticLabel.applies_to_future` 的语义需要重新设计，不只是改一个字段名

**现象**：

当前字段设计是 `applies_to_future: boolean`。

风险报告已接受"不应静默外推，而是生成未来建议"，但没说清楚这个"建议"的数据结构应该是什么。

**深层问题**：如果只是把 `applies_to_future` 改成"触发建议"，那"建议存在哪里"？在 `InterventionRecord` 里？在新的 `LabelSuggestion` 对象里？目前没有答案。

**建议**：

引入一个显式的 `MatchRule` 轻量对象，和标签修正记录分开存储：

```
MatchRule:
  rule_id       // 唯一 ID
  triggered_by  // 来自哪条修正 (label_id / intervention_id)
  match_scope   // "app_name" / "domain" / "title_pattern"
  match_value   // 匹配值
  suggest_label // 建议打的标签
  confidence    // 建议置信度
  active        // 是否启用
  created_by    // user / openclaw
```

这样"未来建议"就有了结构，而不是藏在 boolean 里，也不会静默修改历史数据。

---

### 问题 3：`InterventionRecord` 和 `SemanticLabel` 的职责边界模糊

**现象**：

`label_correction` 同时出现在 `InterventionRecord.intervention_type` 里，也出现在 `SemanticLabel.corrected` 字段里。

有人修正了标签，这件事是记在哪里的？

目前看起来两个地方都会记，但规格书没有说清楚它们之间的关系。

**影响**：实现 AI 实现时会自己决定——可能有人只写 `SemanticLabel.corrected = true`，有人同时生成一条 `InterventionRecord`，两者数据不同步。

**建议**：

显式声明：
- `SemanticLabel` 记录"标签当前状态"（结果层）
- `InterventionRecord` 记录"发生了什么动作"（事件层）
- 每次标签修正，**必须**同时产生一条 `InterventionRecord`，`intervention_type = label_correction`，并引用被修正的 `label_id`

这条约束应该写进数据流章节（5.1），不是靠实现 AI 自行脑补。

---

### 问题 4：接口草案缺少错误响应约定

**现象**：

6 个接口（`list_sessions`, `get_session_detail`, `get_stats`, `list_interventions`, `submit_ai_event`, `update_session_labels`）都只有成功响应示例，没有任何错误码约定。

**影响**：
- `submit_ai_event` 写入失败时，调用方是重试？是静默丢弃？是记错误日志？不知道。
- `update_session_labels` 如果 session 不存在，返回什么？不知道。
- OpenClaw 消费这些接口时，没有可以处理的错误格式。

**建议**：

至少加一段统一的错误响应约定，例如：

```json
{
  "error": {
    "code": "SESSION_NOT_FOUND",
    "message": "...",
    "retryable": false
  }
}
```

并为每个接口列出它**必须处理**的错误场景（哪怕 V1 先不完整实现，也要先约定格式）。

---

### 问题 5：`submit_ai_event` 的鉴权需求已被接受，但接口定义没更新

**现象**：

风险报告第 1.9 节和 2.3 节都接受了"写入通道需要最小信任边界"，建议加 token / 签名 / 会话握手之一。

但接口草案 6.5 节的 `submit_ai_event` 输入示例里，完全没有鉴权字段（比如 `auth_token` 或 `caller_id`），主规格 8.6 节也没有补充。

**建议**：

在接口草案 6.5 中补充一个 `auth` 字段（哪怕 V1 是本地 token，也要留位置）：

```json
{
  "auth": {
    "token": "local_token_xxx",
    "caller": "openclaw"
  },
  "payload": { ... }
}
```

同时在 8.6 "实现注意事项"中加一条：`submit_ai_event` 必须验证调用方身份，V1 可使用本地静态 token，但接口层必须预留鉴权字段。

---

## 三、中等问题：不处理也能跑，但会积累技术债

### 问题 6：`BehaviorSession.status` 的状态机没有定义

`status: open / closed / corrected` 出现在字段定义里，但：
- 从 `open` 到 `closed` 的触发条件是什么？（空闲超时？用户手动？）
- 从 `closed` 到 `corrected` 的路径是什么？（任何标签修正都会触发？还是只有特定修正？）
- 能从 `corrected` 回到 `closed` 吗？

这个状态机没有在 5.1 数据流里描述，会导致实现 AI 自己决定状态转移逻辑，不同 Phase 的实现可能不一致。

**建议**：在第 5 章补一个小节，用简单状态图或表格描述 `status` 的转移规则。

---

### 问题 7：对象模型缺少版本字段，会让 rebuild_session 难以实现

`BehaviorSession` 里有 `raw_event_ids`，这是好的——意味着会话可以从事件重建。但没有 `schema_version` 字段。

当 Phase 2 或 Phase 3 引入新字段（比如 `category_id`）时，旧会话如何处理？读取时用默认值填充？还是标记为 `legacy`？

这个问题现在不需要解决，但 **重建接口 `rebuild_session`** 要实现时必须面对。

**建议**：在 `BehaviorSession` 中加一个 `schema_version` 字段，值从 `1` 开始，不对外暴露给普通查询，只供内部迁移和重建用。

---

### 问题 8：会话路线图与对象模型之间缺少映射关系

路线图（第 7 章）里：
- Phase 1 交付 `list_sessions` 和 `get_session_detail`
- Phase 2 交付 `get_stats` 和 `list_interventions`  
- Phase 3 交付 `submit_ai_event` 和 `update_session_labels`

但对象模型里 `SemanticLabel`、`InterventionRecord` 是 Phase 几才完整可用的？不清楚。

这会导致：Phase 1 实现 `BehaviorSession` 时，是否需要预留 `label_ids` 字段？是否需要初始化空的 `SemanticLabel` 记录？

**建议**：在路线图每个 Phase 下，加一行"本 Phase 依赖的对象"列表，说明哪些字段在这个 Phase 必须可用，哪些可以留空占位。

---

## 四、细节问题：小但值得记录

### 问题 9：`candidate_scene` 和 `label_name` 的关系没说清楚

`BehaviorSession.candidate_scene` 有值（比如 `focus_work`），`SemanticLabel.label_name` 也有值（比如 `video_post_production`）。

这两个是什么关系？`candidate_scene` 是比 `label_name` 更粗粒度的上级分类吗？还是它们是独立维度？

如果 `candidate_scene` 就是 `category_id` 的早期版本，那风险报告决定要加的 `category_id` 是直接替换 `candidate_scene` 还是并存？

**建议**：在第 4 章对象模型里，加一段说明这两个字段的关系，或者明确 `candidate_scene` 在后续版本的演化方向。

---

### 问题 10：V1b 的"写入权限"没有详细描述

V1b 章节描述 OpenClaw 端接入，覆盖"MCP 或等价接口 → 结构化查询 → 可控写入 → 建议"。

但"可控写入"具体是指哪些接口？只有 `submit_ai_event`？还是还包括 `update_session_labels`（`actor=openclaw`）？

写入权限范围如果不明确，OpenClaw 在实现接入时会默认"能写就全写"。

**建议**：在 7.2 `V1b` 节中，列出 OpenClaw 在 V1b 阶段可以调用的具体接口，以及哪些接口被限制为只读。

---

## 五、一个更深层的结构问题：这三份文档的关系架构需要明确

这套文档现在有三层：
1. 主规格（权威来源）
2. 问题清单（辅助审核）
3. 风险报告（包含对主规格的修订决策）

**问题是：第 3 层（风险报告）已经做出了对主规格的修订决策，但主规格本身还没更新。**

这不是内容问题，是文档工作流问题。

建议的文档关系应该是：

```
主规格 (唯一真相)
  ↑ 被持续更新
风险报告 (决策日志)
  → 做出修订决策后，同步触发主规格更新
问题清单 (待验证 checklist)
  → 项目被验证后，状态从"待验证"更新为"已验证/已推翻"
```

目前三份文档之间的关系更像是三条并行的文档流，而不是有主从层次的文档体系。

**建议**：在文档体系里加一个简单的"修订日志"或"决策落地追踪"，记录哪些风险报告里的决策已经同步进主规格，哪些还没有。防止后续实现 AI 读主规格时漏掉已决策的修正。

---

## 六、总结：评分与优先级

| 问题 | 紧迫程度 | 影响范围 |
|------|----------|----------|
| 主规格与风险报告版本漂移 | 🔴 高 | 实现 AI 会按旧版实现 |
| `applies_to_future` 语义未落地 | 🔴 高 | 标签污染风险 |
| `InterventionRecord` 与 `SemanticLabel` 职责重叠 | 🟡 中 | 数据一致性 |
| 接口缺少错误响应约定 | 🟡 中 | 集成健壮性 |
| `submit_ai_event` 鉴权字段未更新 | 🟡 中 | 安全边界 |
| `BehaviorSession.status` 状态机未定义 | 🟡 中 | 实现一致性 |
| 缺 `schema_version` 字段 | 🟢 低 | 未来迁移成本 |
| 路线图与对象模型缺少映射 | 🟢 低 | Phase 间一致性 |
| `candidate_scene` 与 `label_name` 关系不清 | 🟢 低 | 可读性 |
| V1b 写入权限范围未明确 | 🟢 低 | 接入边界 |

**总体评价**：这套文档的思路是对的，产品定位和核心对象模型都值得保留。主要的问题是"文档决策和文档更新之间有时差，需要一次同步"。如果直接把这套文档交给实现 AI，它会在 `applies_to_future`、接口错误处理和标签体系上做出和设计意图不一致的实现选择。

建议在进入 Phase 0 之前，做一次主规格的修订同步，把风险报告的关键决策（尤其是红色高优先项）落实到主规格对应章节。
