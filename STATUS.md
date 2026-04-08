# 项目状态面板

> 作用：只记录项目当前的现实状态、最近验证结果与下一步动作，不定义或覆盖实现规格。
> 更新原则：当实现进度、验证结果或阶段目标发生变化时更新本文件；如果只是产品设想或字段约定变化，请先改规格书或风险报告。

## 当前阶段

- 当前处于 `Phase 0 原型已可运行，正在收敛为可持续接手基线` 的状态。
- 现有仓库已经具备事件采集、会话聚合、标签生成、SQLite 持久化、CLI 查询、MCP HTTP 接口与守护进程等原型能力。
- `V1a` 所需的人类端可信时间线基础已经有代码雏形，但尚未形成稳定的 UI、测试基线和正式交付节奏。

## 当前目标

- 把“能跑的原型”整理成“不同 AI 新开对话也能稳定接手”的仓库。
- 在不改写规格真相的前提下，持续收敛当前实现、验证结果与后续决策入口。
- 为后续 `Phase 0` 校准与 `Phase 1` 可信时间线落地保留清晰的现实边界。

## 已实现

- `已实现` Win32 事件采集原型：`src/phase0/collector.py`
- `已实现` 会话聚合原型：`src/phase0/session_engine.py`
- `已实现` 标签引擎原型：`src/phase0/label_engine.py`
- `已实现` SQLite 持久化与统计查询：`src/storage.py`、`src/query.py`
- `已实现` MCP HTTP 接口骨架与读写入口：`src/mcp_server.py`
- `已实现` JSONL 导入数据库与守护进程：`src/import_to_db.py`、`src/daemon.py`
- `已实现` `schema_version`、`category_id` 等部分规格字段已落到代码层
- `已实现` 重大需求变更 AI 评审协议：`REVIEW_PROTOCOL.md`，后续重大改动可先形成提案、独立评审与决策闭环

## 最近验证

- `静态检查已确认` 仓库内存在可运行入口：`pipeline.py`、`daemon.py`、`query.py`、`mcp_server.py`
- `静态检查已确认` MCP 端点已实现：`/health`、`/mcp/sessions/list`、`/mcp/sessions/detail`、`/mcp/stats`、`/mcp/interventions/list`、`/mcp/events/submit_ai`、`/mcp/sessions/update_labels`
- `静态检查已确认` `InterventionRecord` 与 `MatchRule` 仍未完整落地；当前 `list_interventions` 按 Phase 0 设计返回空列表，`generated_rule_id` 仍为空
- `静态检查已确认` 仓库当前没有独立测试目录或自动化测试基线，运行正确性仍主要依赖手动检查与样本日志
- `静态检查已确认` 当前工作区存在 `data/` 与 `logs/` 运行产物，说明原型曾被实际运行，但本文件不把这些运行结果自动视为“已验收”

## 风险与阻塞

- `待验证` 会话切分阈值是否自然，仍需 Phase 0 日志校准
- `待验证` 标签准确率、修正摩擦和浏览器场景上限，仍需真实样本验证
- `待验证` OpenClaw 或其他 AI 工具能否稳定采用 `write-on-action` 写入事件
- `未开始` WinUI 3 或其他正式时间线 UI
- `未开始` `InterventionRecord` 的完整持久化与读取能力
- `未开始` `MatchRule` 的正式生成、存储与未来建议机制
- `未开始` `split_session`、`merge_sessions`、`rebuild_session` 等内部维护工具
- `未开始` 自动化测试与持续验证流程

## 下一步

1. 用当前文档治理闭环持续维护后续需求变更，避免规格书、风险报告和实现状态再次漂移。
2. 在下一次重大需求改动中完整演练一次 `REVIEW_PROTOCOL.md` + `CHANGE_PROTOCOL.md`，确认评审包、决策和文档同步顺序足够低摩擦。
3. 为 `Phase 0` 与 `Phase 1` 补最小验证基线，优先让“会话可信度”和“标签修正路径”可被重复检查。

## 新 AI 首读顺序

1. 先读 `AGENTS.md`，理解项目目标、文档优先级、技能入口和工作约束。
2. 再读 `需求文档/第二轮收敛/OpenClaw兼容行为会话记录层实现规格书.md`，获取唯一实现真相。
3. 再读 `需求文档/第二轮收敛/V1核心风险与解决方案评估报告.md`，理解为什么这样设计。
4. 再读 `需求文档/第二轮收敛/待验证问题与审核重点清单.md`，识别哪些内容不能写死为事实。
5. 最后读本文件 `STATUS.md`，确认当前代码现实做到哪、还缺什么、下一步应从哪里接手。
