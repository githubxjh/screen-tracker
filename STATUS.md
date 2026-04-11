# 项目状态面板

> 作用：只记录项目当前的现实状态、最近验证结果与下一步动作，不定义或覆盖实现规格。
> 更新原则：当实现进度、验证结果或阶段目标发生变化时更新本文件；如果只是产品设想或字段约定变化，请先改规格书或风险报告。

## 当前阶段

- **Phase 0 已通过退出条件验证**（2026-04-09），进入 Phase 1 + Phase 2 并行开发阶段。
- Phase 0 验证结果：
  - ✅ 退出条件 #1：可生成看得懂的时间线（3个会话，覆盖6小时16分钟真实数据）
  - ✅ 退出条件 #2：OpenClaw 可消费结构化会话（MCP 接口全部可用）
  - ✅ 退出条件 #3：工具类标签准确率 100%（3/3 手工核验）；浏览器类需补充多类别样本
- 当前处于 `等待 InterventionRecord 落地提案外部评审` 的阶段节点。

## 当前目标

- 完成 `InterventionRecord` 的评审、决策和实现（Phase 2 基础设施）。
- 在不引入重大设计风险的前提下，推进 Phase 1 可信时间线和 Phase 2 语义标签并行。
- 为时间线 UI 做选型决策（候选：本地 HTML 页面调 MCP 接口）。

## 已实现

- `已实现` Win32 事件采集原型：`src/phase0/collector.py`
- `已实现` 会话聚合原型：`src/phase0/session_engine.py`
- `已实现` 标签引擎原型：`src/phase0/label_engine.py`
- `已实现` SQLite 持久化与统计查询：`src/storage.py`、`src/query.py`
- `已实现` MCP HTTP 接口骨架与读写入口：`src/mcp_server.py`
- `已实现` JSONL 导入数据库与守护进程：`src/import_to_db.py`、`src/daemon.py`
- `已实现` `schema_version`、`category_id` 等部分规格字段已落到代码层
- `已实现` 重大需求变更 AI 评审协议：`REVIEW_PROTOCOL.md`
- `已实现（2026-04-09）` 最小测试基线：`tests/test_session_engine.py`（19个）+ `tests/test_label_engine.py`（13个），32 个全部通过
- `已实现（2026-04-09）` Phase 0 退出条件验证脚本：`tests/verify_phase0.py`
- `已实现（2026-04-09）` VS Code 解释器配置指向 `screen-tracker` conda 环境（Python 3.11.15）
- `评审中（2026-04-09）` InterventionRecord 落地提案：`需求文档/变更评审/2026-04-09_intervention_record_implementation/`

## 最近验证（2026-04-09）

- `真实数据验证` Phase 0 退出条件全部通过（见 `tests/verify_phase0.py`）：
  - 事件文件：11,292 条原始事件，噪音过滤率 0.3%，有效 11,262 条
  - 会话文件：3 个会话，覆盖 6h16m，平均时长 2h，粒度合理
  - 数据库：11,281 个事件、3 个会话已入库，MCP 全接口可查
  - 标签：工具类准确率 100%（3/3），浏览器类需更多样本
- `真实数据发现` 微信进程名为 `Weixin`，标签规则关键字 `"weixin"` 正确匹配
- `真实数据发现` 长时间（6小时）无间断工作不会被错误切分，90s/180s 阈值在该场景下行为正确
- `pytest 验证` 32 个单元测例全部通过（`tests/test_session_engine.py` + `tests/test_label_engine.py`）
- `待验证` `InterventionRecord` 完整落地（提案评审中）
- `待验证` 浏览器内学习 vs 娱乐标签准确率（需补充多类别样本数据）

## 风险与阻塞

- `评审中` `InterventionRecord` 落地：提案已写，等待 2 份外部评审后写 `99_决策.md` 再实现
- `待校准` 会话切分阈值（90s/180s）：Phase 0 单日数据只有工作场景，需更多日常使用数据才能真正校准
- `待验证` 浏览器内学习 vs 娱乐标签准确率（规格书预期 40-60%，当前无该类样本）
- `待验证` OpenClaw 能否稳定采用 `write-on-action` 模式写入事件
- `性能隐患` `get_session_detail` 目前全量扫描后过滤，数据量大时有性能问题
- `未开始` 时间线 UI（候选：本地 HTML 调 MCP；非 WinUI 3 优先）
- `未开始` `MatchRule` 正式生成与存储（Phase 3）
- `未开始` `split_session`、`merge_sessions`、`rebuild_session` 内部维护工具
- `未开始` 提醒触发逻辑（`drift_reminder` 等）

## 下一步

1. **【等待】** 用户将 `00_提案.md` 发给两个外部 AI，收集评审意见填入评审包
2. **【当有 2 份评审后】** 写 `99_决策.md`，解决提案的 6 个挑战问题，形成可执行结论
3. **【实现】** 按决策结论实现 `InterventionRecord`（建表 → 写入路径 → MCP 接口 → 测例）
4. **【并行讨论】** 时间线 UI 选型（本地 HTML 最轻，可快速验收 V1a）

## 新 AI 首读顺序

1. 先读 `AGENTS.md`，理解项目目标、文档优先级、技能入口和工作约束。
2. 再读 `需求文档/第二轮收敛/OpenClaw兼容行为会话记录层实现规格书.md`，获取唯一实现真相。
3. 再读 `需求文档/第二轮收敛/V1核心风险与解决方案评估报告.md`，理解为什么这样设计。
4. 再读 `需求文档/第二轮收敛/待验证问题与审核重点清单.md`，识别哪些内容不能写死为事实。
5. 最后读本文件 `STATUS.md`，确认当前代码现实做到哪、还缺什么、下一步应从哪里接手。
6. 若处于评审阶段，去 `需求文档/变更评审/` 确认当前评审包状态再决策。
