# 项目状态面板

> 作用：只记录项目当前的现实状态、最近验证结果与下一步动作，不定义或覆盖实现规格。
> 更新原则：当实现进度、验证结果或阶段目标发生变化时更新本文件；如果只是产品设想或字段约定变化，请先改规格书或风险报告。

## 当前阶段

- **Phase 0 已通过退出条件验证**（2026-04-09），进入 Phase 1 + Phase 2 并行开发阶段。
- Phase 0 验证结果：
  - ✅ 退出条件 #1：可生成看得懂的时间线（3个会话，覆盖6小时16分钟真实数据）
  - ✅ 退出条件 #2：OpenClaw 可消费结构化会话（MCP 接口全部可用）
  - ✅ 退出条件 #3：工具类标签准确率 100%（3/3 手工核验）；浏览器类需补充多类别样本
- 当前处于 `InterventionRecord + V1 时间线 UI 骨架已落地，可进入真实交互验证` 的阶段节点。

## 当前目标

- 验证并消化 `InterventionRecord` 与 V1 UI 骨架落地后的 Phase 2 基础设施，准备进入真实交互验证与提醒逻辑阶段。
- 在不引入重大设计风险的前提下，推进 Phase 1 可信时间线和 Phase 2 语义标签并行。
- 在真实数据上验证时间线 UI、标签修正和统计消费链路是否顺滑。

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
- `已实现（2026-04-11）` InterventionRecord 持久化、查询与标签修正原子写入：
  - `src/storage.py`：新增 `interventions` 表、FK 显式开启、`insert_intervention()`、`query_interventions()`、`apply_label_correction()`
  - `src/mcp_server.py`：`update_session_labels` 改为原子写入；`list_interventions` 返回真实数据；`get_session_detail` 返回 interventions；服务启动时初始化 schema
  - `tests/test_storage.py`（4 个）+ `tests/test_mcp_api.py`（2 个）已新增
- `已完成（2026-04-11）` InterventionRecord 评审与决策包：`需求文档/变更评审/2026-04-09_intervention_record_implementation/`
- `已实现（2026-04-11）` 时间线 UI 步骤 1-3：
  - `ui/`：新增 `index.html`、`js/api.js`、`js/app.js`、`js/timeline.js`、`js/utils.js`、`css/styles.css`
  - `src/mcp_server.py`：Flask 托管 `ui/` 目录；`get_session_detail` 改为按 `session_id` 直查，并返回 `window_title` / `raw_event_ids`
  - `tests/test_mcp_api.py`：新增 UI 托管与 richer detail 用例；`tests/ui/run-tests.js` 覆盖前端 API 与时间线纯逻辑
- `已实现（2026-04-19）` get_stats group_by 多维度聚合：
  - `src/storage.py`：`get_stats()` 新增 `group_by`（category/day/app）和 `top_n` 参数
  - `src/mcp_server.py`：`/mcp/stats` 透传 `group_by` 和 `top_n`
  - `ui/`：侧边栏「统计」页面激活，显示 7/30 天跨天数据表格（按日期、按应用、按类别）
  - `tests/test_storage.py`：6 个新增测试用例覆盖 group_by/top_n/标签修正一致性
- `已实现（2026-04-19）` 轻提醒系统 (Light Reminder System)：
  - `src/reminder_engine.py`：实现了多档位 (loose/standard/strict) 和冷却逻辑控制，支持 Windows Toast (plyer)。
  - `src/daemon.py`：与轮询采集绑定，在数据库写入后批量执行评估引擎。
  - `src/mcp_server.py` 和 `src/storage.py`：查询接口增加 `pending_only` 过滤，新增 `/mcp/interventions/respond` 端点进行响应状态回写。
  - `ui/js/app.js`：轮询未读提醒并绘制浮动 UI。

## 最近验证（2026-04-11）

- `真实数据验证` Phase 0 退出条件全部通过（见 `tests/verify_phase0.py`）：
  - 事件文件：11,292 条原始事件，噪音过滤率 0.3%，有效 11,262 条
  - 会话文件：3 个会话，覆盖 6h16m，平均时长 2h，粒度合理
  - 数据库：11,281 个事件、3 个会话已入库，MCP 全接口可查
  - 标签：工具类准确率 100%（3/3），浏览器类需更多样本
- `真实数据发现` 微信进程名为 `Weixin`，标签规则关键字 `"weixin"` 正确匹配
- `真实数据发现` 长时间（6小时）无间断工作不会被错误切分，90s/180s 阈值在该场景下行为正确
- `pytest 验证` `screen-tracker` 环境下 40 个单元测例全部通过：
  - `tests/test_session_engine.py`（20 个）
  - `tests/test_label_engine.py`（12 个）
  - `tests/test_storage.py`（4 个）
  - `tests/test_mcp_api.py`（4 个）
- `功能验证` `update_session_labels` 已可原子写入新标签和 `InterventionRecord`，失败场景可回滚
- `功能验证` `list_interventions` / `get_session_detail` 已返回真实 intervention 数据，且详情可带出 `window_title` / `raw_event_ids`
- `前端脚本验证` `node --experimental-default-type=module tests/ui/run-tests.js` 通过，覆盖 API 封装与时间线纯逻辑
- `UI 托管验证` `GET /ui/index.html` 可由 Flask 正常返回
- `脚本验证` `tests/verify_phase0.py` 在 `screen-tracker` 环境下运行通过；当前样本库 intervention 数为 0，原因是尚无真实修正/提醒写入
- `待验证` 浏览器内学习 vs 娱乐标签准确率（需补充多类别样本数据）

## 风险与阻塞

- `待校准` 会话切分阈值（90s/180s）：Phase 0 单日数据只有工作场景，需更多日常使用数据才能真正校准
- `待验证` 浏览器内学习 vs 娱乐标签准确率（规格书预期 40-60%，当前无该类样本）
- `待验证` OpenClaw 能否稳定采用 `write-on-action` 模式写入事件
- `待验证` 时间线 UI 在真实日常样本上的信息密度与修正路径是否足够顺手
- `待打磨` UI 视觉层目前是功能可用版，仍需按 `ui_spec.md` 第 4 步继续细化样式
- `未开始` `MatchRule` 正式生成与存储（Phase 3）
- `未开始` `split_session`、`merge_sessions`、`rebuild_session` 内部维护工具
- `未开始` `project_assign_prompt` 真正触发逻辑与项目归属链路

## 下一步

1. **【真实验证】** 通过 `/ui/index.html` 实际做一次标签修正，确认 `interventions` 表与 UI 刷新链路都符合预期
2. **【视觉打磨】** 按 `需求文档/ui_spec.md` 第 4 步继续优化 `ui/css/styles.css`
3. **【后续实现】** `project_assign_prompt` 真正触发逻辑与项目归属链路
4. **【后续实现】** `MatchRule` 正式生成与存储（Phase 3）

## 新 AI 首读顺序

1. 先读 `AGENTS.md`，理解项目目标、文档优先级、技能入口和工作约束。
2. 再读 `需求文档/第二轮收敛/OpenClaw兼容行为会话记录层实现规格书.md`，获取唯一实现真相。
3. 再读 `需求文档/第二轮收敛/V1核心风险与解决方案评估报告.md`，理解为什么这样设计。
4. 再读 `需求文档/第二轮收敛/待验证问题与审核重点清单.md`，识别哪些内容不能写死为事实。
5. 最后读本文件 `STATUS.md`，确认当前代码现实做到哪、还缺什么、下一步应从哪里接手。
6. 若处于评审阶段，去 `需求文档/变更评审/` 确认当前评审包状态再决策。
## 2026-04-19 补充：提醒设置入口已落地

- `src/mcp_server.py`：新增 `GET /mcp/reminders/config` 与 `POST /mcp/reminders/config`
- `src/reminder_engine.py`：新增提醒配置标准化、保存与档位切换 helper
- `ui/index.html` + `ui/js/app.js`：左侧“设置”已从占位按钮升级为真实视图，支持三档预设查看、选择与保存
- `ui/js/api.js`：新增提醒配置读写 API 封装，演示模式下只读
- `tests/test_mcp_api.py`、`tests/test_reminder_engine.py`、`tests/ui/api.test.js`：已补充提醒配置相关测试

## 2026-04-19 补充：提醒设置授权 UX 已收敛

- 保持原有 Bearer token 写入边界，不新增 `unlock + Cookie` 方案
- `ui/index.html` + `ui/js/app.js`：首次写入不再使用浏览器原始 `window.prompt`，改为站内“本地写入授权”弹层
- `ui/js/local-auth.js`：新增本地 Token 授权说明文案与统一推荐入口常量
- 设置页与标签修正说明已补充：
  - 档位会持久化保存
  - Token 只需在当前浏览器首次输入一次
  - 推荐固定通过 `http://127.0.0.1:5000/ui/index.html` 访问
- 设置页新增“清除当前浏览器中的 Token”入口，便于用户自行重置本地授权状态

### 本轮验证
- `& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/test_mcp_api.py tests/test_reminder_engine.py tests/test_ui_js.py -v`
  - 结果：15 passed
- `node tests/ui/run-tests.js`
  - 结果：passed
- `node --check ui/js/app.js`
  - 结果：passed
- `node --check ui/js/local-auth.js`
  - 结果：passed

## 2026-04-19 补充：顶部状态已拆为“后端”与“采集”

- `src/mcp_server.py` + `src/storage.py`：
  - `/health` 现在额外返回 `latest_event_at`
- `ui/index.html` + `ui/js/app.js`：
  - 顶部状态从单一“后端在线/未连接”拆成两枚状态胶囊
  - 第一枚表示后端可达性：`后端在线 / 后端未连接`
  - 第二枚表示采集活跃度：`采集中 / 采集未运行 / 采集状态未知`
- `ui/js/backend-status.js`：
  - 新增基于 `latest_event_at` 与 `server_time` 的采集状态推导逻辑
  - 当前使用 15 分钟窗口作为“最近仍在采集中”的启发式阈值，对齐默认 10 分钟 daemon 周期
- 当前边界：
  - “采集中”不是严格的进程检测，而是“最近有新事件入库”的启发式判断
  - 若 daemon 改为明显长于 15 分钟的周期，状态判断可能偏保守

### 当前残余边界
- 提醒设置当前只支持 `loose / standard / strict` 三档切换，不支持自定义秒数
- `project_assign_prompt` 预设已展示并随档位保存，但后端触发逻辑仍是预留状态

## 2026-04-19 补充：采集系统“受控空转”控制已落地

- `src/collector_control.py`：新增轻量级状态共享层，利用 `data/collector_state.json` 替代强杀进程。
- `src/daemon.py` + `src/phase0/collector.py`：
  - 接入心跳补丁（1.5s/次），UI 可精确判定后端存活。
  - 支持 `is_collecting` 业务开关：当暂停时，Win32 采集循环进入空转，CPU 占用极低。
  - 支持 `shutdown_requested` 信号：实现秒级的优雅退出。
- `src/mcp_server.py`：
  - 新增 `/mcp/collector/status`（状态详情）、`/start`（受控拉起/恢复）、`/stop`（暂停/关停）。
  - 支持 `start_daemon: true`：当后端检测到守护进程不在跑时，可从网页端受控地冷启动后台服务。
- `ui/index.html` + `ui/js/app.js`：
  - 顶部 Hero 区状态胶囊由“启发式”全面升级为“基于心跳与开关位的精确状态”。
  - 增加“开启采集”、“暂停采集”、“彻底关闭后台服务”三个控制入口。
  - 启动/停止动作已整合原有 `local_token` 授权流。
- **本轮验证**：
  - `& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/test_collector_control.py tests/test_mcp_collector.py -v`
  - 结果：10 passed (5 unit, 5 integration)

## 2026-04-20 补充：轻提醒可视化测试链路已落地

- `src/mcp_server.py`：新增 `POST /mcp/reminders/debug/trigger`，继续使用现有 `Bearer <LOCAL_TOKEN>` 鉴权；当前只允许手动生成真实 `drift_reminder` pending 记录，并返回调试摘要。
- `src/reminder_engine.py`：新增调试触发 helper，调试记录会写入现有 `interventions` 表并带明确 debug 标记；`drift_reminder` 调试触发可复用现有 toast 路径。
- `ui/index.html` + `ui/js/app.js` + `ui/js/api.js` + `ui/js/reminder-debug.js`：设置页新增“提醒实验台”，支持选择会话、提醒类型、可选调试文案、一键触发、立即刷新提醒区，以及显式“刷新提醒”入口；demo 模式下不显示该入口。
- `ui/js/local-auth.js`：调试触发纳入现有本地 Token 授权文案体系，不新增调试专用授权分支。
- `tests/test_mcp_api.py` + `tests/ui/*.test.js`：补齐后端接口、前端 API 封装、设置页调试入口与立即刷新行为的自动测试。
- `tests/conftest.py` + `pyproject.toml`：将 `tmp_path` 接管到仓库内可写临时目录，并关闭 `cacheprovider`，`tests/test_collector_control.py` / `tests/test_mcp_collector.py` 不再因为 Windows 临时目录权限噪音假红。

### 本轮验证（2026-04-20）
- `node tests/ui/run-tests.js`
  - 结果：passed
- `& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/test_mcp_api.py tests/test_reminder_engine.py tests/test_collector_control.py tests/test_mcp_collector.py -v`
  - 结果：32 passed

### 当前边界
- 本轮链路当前只覆盖 `drift_reminder` 的可视化验证；`project_assign_prompt` 仍未接入真实触发。
- `project_assign_prompt` 仍保持“设置可见、后端未生效”的现状。
## 2026-04-20 补充：ContinueTracking 决策已执行

- 已按 `需求文档/变更评审/2026-04-20_continue_tracking_direction/99_决策.md` 落地删除 `continue_tracking`
- `src/reminder_engine.py`：
  - 移除 `continue_tracking` 默认配置与自动触发逻辑
  - 旧版 `reminder_config.json` 中遗留的 `continue_tracking` 项会在标准化 / 保存时被自动丢弃
- `src/mcp_server.py` + `ui/`：
  - 调试触发与提醒列表只保留 `drift_reminder`
  - 设置页、实验台、说明文案不再展示 `continue_tracking`
- 主规格书与 `ui_spec.md` 已同步：
  - `continue_tracking` 改为历史兼容的 deprecated 类型
  - 历史 `InterventionRecord` 数据保留，但系统不再新写入该类型

### 本轮验证（2026-04-20）
- `& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/test_reminder_engine.py tests/test_mcp_api.py -v`
  - 结果：22 passed
- `node tests/ui/run-tests.js`
  - 结果：passed

## 2026-04-24 补充：AI 感知层 V1b Provider 出站契约已定版

- 已完成 `需求文档/变更评审/2026-04-21_ai_perception_v1b_provider_contract/99_决策.md` 决策写入及全文档同步：
  - 主规格书 `§ 2.6` 已全面更新，新增以下已锁定内容：
    - `PerceptionSequenceView` 外部 wire shape v1（含 `offset_sec` 绝对偏移定义）
    - `context_fragments` 受控结构与长度边界（替代原自由形态 `context dict`）
    - 外部出站 Envelope（canonical outbound contract v1）与 `BehaviorSession` 字段规则
    - `Operational Metadata` 最小字段集（开源版存用户本地，默认 30 天请求级 + 180 天日聚合，可配置）
    - Provider Adapter 运行时边界（fail-close、不落盘、Preview 与 Real Send 强制复用同一 Builder）
    - Consent 选项式 UI（用户选层级，简洁说明字段，不写法律文案）
    - Consent 重新确认触发矩阵（新增"当前层级字段清单变化"触发条件）
  - 待验证清单已将 `Operational Metadata 保留期限` 和 `PerceptionSequenceView 实现规范` 两项标记为已锁定
- 本轮为文档级更新，代码仍处于 V1a 本地边界闭环，**尚未实现**：
  - 真实 provider 网络调用
  - Consent 选项式 UI
  - `PerceptionSequenceView` 生成逻辑
  - canonical envelope builder

### 下一步入口（AI 感知层）

1. **【独立实现任务】** 实现 canonical envelope builder（preview 与 real send 共用），对应主规格 § 2.6 外部出站 Envelope
2. **【独立实现任务】** 实现 `PerceptionSequenceView` 本地生成逻辑（offset_sec 绝对偏移，字段集按 v1 规范）
3. **【独立实现任务】** 实现 Consent 选项式 UI（Layer 选择 + 字段说明 + 推荐默认 Layer 2）
4. **【独立实现任务】** 实现 provider adapter 基础骨架（fail-close，不落盘，本地 audit 记录）

- 已按 `需求文档/变更评审/2026-04-20_cloud_labeling_api_privacy/99_决策.md` 完成文档同步链：
  - `00_提案.md` 已吸收阻塞修订与非阻塞采纳项
  - 主规格书已更新 `§ 2.2`、`§ 2.5`，并新增 `§ 2.6 AI 感知层数据授权框架`
  - 风险报告已补入“数据出站授权与 provider 边界”决策日志
  - 待验证清单已补入 `Operational Metadata`、完整 `RawEvent` 原始流、层级 3 provider 开放条件、`PerceptionSequenceView` 实现规范等未锁定项
- 当前代码现实**没有**新增实现：
  - 尚未实现云端 AI 感知调用链
  - 尚未实现 provider 管理或 provider 类型切换
  - 尚未实现 consent UI 或存量 consent 撤销/重确认
  - 尚未实现 `PerceptionSequenceView` 生成逻辑
- 本轮验证为文档级校验，不是代码验证：
  - 已通过 diff 与文本搜索确认旧表述已从主真相链路中移除
  - 本轮未运行代码测试

### 当前边界

- `§ 2.6` 只锁定“哪些字段 / 脱敏视图可出站”，**不**锁定：
  - `Operational Metadata` 的具体保留时长
  - `PerceptionSequenceView` 的最终 wire shape
  - 完整 `RawEvent` 原始流的出站能力
- 层级 3 当前仍是规格决策，不是已实现能力；`V1b` 阶段仅允许官方 provider 是规格边界，不代表当前代码已有 provider 鉴别逻辑

### 下一步入口

1. **【独立实现任务】** 设计并实现 AI 感知层最小 provider 配置、provider 类型区分与 consent 记录模型
2. **【独立实现任务】** 设计 `PerceptionSequenceView` 的本地生成逻辑与展示/告知口径
3. **【独立实现任务】** 设计 Tier 重大变化后的 consent 撤销与重新确认流程

## 2026-04-25 补充：开源准备 + RFC-0001 草案

- 已完成开源准备工作：
  - `LICENSE`：添加 MIT 许可
  - `CONTRIBUTING.md`：贡献指南（含项目哲学、代码风格、文档约定）
  - `.gitignore`：更新（排除 .vscode/、.claude/、.pytest-tmp/、.tmp_pytest_local/、*.png）
  - `README.md`：以第一性原理重写，新增 UI 截图、诚实状态评估、快速启动
  - `start.bat`：一键启动脚本（自动检测 Python 环境）
- 已发布 RFC 草案：
  - `RFC-0001-correction-memory-hybrid-ai.md`：
    - 问题陈述：规则引擎的三个根本缺陷
    - 方案：CorrectionMemory（记忆指纹 + 加权相似度匹配）
    - Hybrid AI：记忆命中 → 规则引擎 → LLM 兜底，三级分类管道
    - 对社区的 6 个问题（方向验证、隐私底线、功能优先级等）
- 代码层无变动，仅有文档和配置变更
- 当前方向：**准备将项目分享到开源社区收反馈，再做功能实现**

### 当前状态

- 项目已具备基本可展示性：截图、README、RFC 草案、一键启动
- 下一优先级：等待用户决定是否推送到 GitHub、发起 Discussion，还是先实现 start.bat 等起手体验改进
