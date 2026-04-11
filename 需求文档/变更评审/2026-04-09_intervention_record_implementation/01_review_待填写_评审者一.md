# Codex 对《InterventionRecord 正式落地提案》的独立评审

## 总体判断
- 部分支持

## 与项目目标和规格的一致性判断
这个变更方向本身是对的，而且和规格书的主线一致：`InterventionRecord` 已在规格书 §4.6 定义，§5.4 也明确要求标签修正时必须同时生成一条 `InterventionRecord`，`list_interventions` 在 §6.4 也是正式接口，Phase 2 也确实把它列为必须可用对象。因此，“把规格里已有对象正式落到存储层和查询层”这件事，我支持。

但当前提案对代码现实的约束判断还不够完整，至少漏了三件会直接影响实现正确性的事：

1. 当前 `Database` 的事务边界设计，不能自然支持“旧标签失活 + 新标签插入 + intervention 插入”三步原子提交。
2. 当前数据库连接并不会在每次连接时显式开启 SQLite 外键约束，`mcp_server.py` 也没有负责自动跑 `db.init()`，所以“只加 DDL 就能稳定落表”的前提并不成立。
3. 当前标签修正链路里，`corrected_from` 还没有准确指向“被替换的活动标签”，所以如果这次只补 intervention，不同时修正旧标签追溯链，历史仍然不算真正可追溯。

所以我的结论不是反对这件事，而是：方向应采纳，但 `99_决策.md` 里必须把事务、建表落地路径、旧标签追溯链这三个问题先写死，再开始实现。

## 主要问题清单（按严重度排序）
1. `阻塞` 原子性方案与当前存储抽象不匹配，提案里“用一个事务包起来”的说法还不够落地。  
   当前 `src/storage.py` 里的 `insert_label()` 自带 `with self.conn:`，`src/mcp_server.py` 里的 `update_session_labels()` 还在旧标签失活后手动 `commit()`。在这个现实下，如果继续沿用“控制器里串几个方法”的写法，就很容易出现“旧标签已失活 / 新标签已写入 / intervention 没写成功”这类半成功状态。提案把事务原子性列成了挑战问题，但它实际上不是可讨论的优化项，而是必须先解决的实现前提。更稳的做法是把这条链路下沉成一个存储层方法，例如 `apply_label_correction(...)`，由它在单次提交里完成：读取当前活动标签、置旧标签为 `is_active=0`、插入新标签、插入 intervention、必要时返回生成结果。

2. `阻塞` Schema 落地路径不完整，当前代码现实下“DDL 加上就行”过于乐观。  
   `src/storage.py` 的 DDL 里虽然有 `PRAGMA foreign_keys = ON;`，、但 `Database.connect()` 本身没有在每次连接时重新开启这个 pragma；而 SQLite 的外键开关是连接级的，不是数据库级的。与此同时，`src/mcp_server.py` 当前直接 `with Database() as db:`，并不会自动执行 `db.init()`。这意味着提案里新增 `interventions` 表之后，如果没有明确的 schema bootstrap 路径，现有数据库未必会自动得到新表；即使表建出来了，运行时连接也未必真的启用了 FK 约束。提案里把 FK 风险评成“低”，我认为这个判断偏乐观，决策里必须补上“每次连接显式开启 FK + 服务启动时确保 schema 已初始化”的要求。

3. `重要` 提案把“是否记录旧标签 ID”当成开放题，但从规格和当前代码现实看，这其实已经是必须补齐的链路。  
   规格书 §4.4/§5.4 要求标签修正后保留历史；但当前 `src/mcp_server.py` 里的 `update_session_labels()` 是把 `corrected_from` 写成固定的 `lab_<session_id>`，这只在“永远只有第一次修正”时才勉强成立。一旦同一会话被修正多次，当前链路就不能准确回答“这次修正替换了哪个活动标签”。因此，这次实现不能只新增 `interventions` 表和 `list_interventions`，还必须明确：修正时先读取当前活动标签 ID，新标签的 `corrected_from` 指向真实旧标签；`related_label_id` 指向新标签；如需便利查询，可再把 `old_label_id` 冗余写入 `response_payload`。否则 intervention 历史有了，标签历史链仍然是不完整的。

## 隐含范围膨胀或长期维护风险
这次变更最容易出现的风险不是“改太多”，而是“只补了一半”。如果只做“新建 interventions 表 + list_interventions 不再返回空 + update_session_labels 顺手写一条记录”，表面上像是把对象落地了，但实际上会留下三个长期维护坑：

- `get_session_detail` 仍然固定返回 `interventions: []`，人类端和 OpenClaw 读取单会话详情时看不到真实干预历史，读模型会继续分裂。
- 标签历史链和 intervention 历史链会变成两套并不完全对齐的审计轨迹，后面做回顾、解释或 UI 展示时还得补一次“到底信哪条链”的账。
- `response`、`intervention_type` 的语义如果这次不先收敛，后续提醒引擎一落地就容易出现二次迁移。尤其是规格书 §5.5 里已经出现了 `label_correction_prompt`，而 §4.6 的 `intervention_type` 枚举里还没有这一项，建议在决策阶段顺手标记这个规格不一致点。

## 更优替代方案或收敛建议
我建议保留提案的大方向，但把实现收敛成下面这条更稳的路径：

1. 不要把“修正标签 + 写 intervention”的组合逻辑散落在 `mcp_server.py` 控制器里，改为新增一个存储层原子方法，例如 `Database.apply_label_correction(...)`。
2. 在 `Database.connect()` 时显式执行 `PRAGMA foreign_keys = ON`；在服务启动或首次请求前，确保 schema 初始化已经跑过，避免“代码升级了但库还没建新表”的灰状态。
3. `query_interventions(...)` 至少支持 `session_id`、`time_range`、`types` 三类过滤，这样同一个查询实现既能支撑 `list_interventions`，也能顺手补上 `get_session_detail` 的 intervention 读取。
4. 测试不要只落在 `tests/test_storage.py`。除了存储层测试，还应补一个最小的接口层测试，验证 `update_session_labels` 真的会带出新的 intervention，并且失败时不会留下半成功状态。

## 阻塞问题与非阻塞建议
- 阻塞（必须解决才能执行）：
  - 先确定单事务落地方式，不要在现有多个自动提交方法之上“拼一个看起来像事务的流程”。
  - 明确 schema/bootstrap 方案：谁负责让已有数据库拿到 `interventions` 表，谁负责确保每个连接都启用 FK。
  - 明确旧标签追溯链：修正时必须拿到真实当前活动标签 ID，而不是继续使用固定推导值。

- 非阻塞（可以在执行中解决）：
  - `intervention_id` 建议改成“时间前缀 + 随机后缀”或直接 UUID，降低多进程/同微秒冲突风险。
  - 给 `interventions` 表补索引，至少覆盖 `triggered_at`、`session_id`、`intervention_type` 的常见查询路径。
  - `get_session_detail` 建议同步返回真实 `interventions`，避免单会话详情与全局列表口径不一致。
  - 决策文档里顺手记录 §4.6 与 §5.5 的 `intervention_type` 枚举不一致问题，避免提醒引擎实现时再返工。

## 针对提案中“希望评审 AI 重点挑战的问题”的回应
1. `事务原子性`  
   必须保证原子性，而且不能停留在“外面套一个 `with conn:`”的口头层面。基于当前代码结构，正确做法是新增单一存储层事务方法，把“读取旧活动标签 → 旧标签失活 → 插入新标签 → 插入 intervention”封成一次提交。否则失败时会出现历史链断裂。

2. `intervention_id 命名冲突风险`  
   当前的 `int_YYYYMMDD_HHMMSS_<micro>` 在单进程、低并发、本地场景下大概率够用，但它不是强唯一方案。我的建议是用“可读时间前缀 + 8 位随机后缀”做折中，例如 `int_20260411_153045_a1b2c3d4`；如果团队更看重稳定唯一性，可以直接用 UUID。

3. `response 字段的初始值`  
   我不建议写成 `"accepted"`。对 `label_correction` 这种“修正动作本身就是主体事件”的记录来说，并不存在一个额外需要被“接受”的上游提示。更合理的默认值是 `null`，把这条记录理解为“发生了一次修正动作”；如果未来要表达“用户回应了某个提醒”，那应该由提示型 intervention 自己持有 `response`。

4. `related_label_id 指向新标签还是旧标签`  
   建议指向新标签，也就是修正后当前生效的那个 `label_id`。因为这条 `InterventionRecord` 记录的是“这次修正动作最终产出了什么结果”。旧标签则通过新标签上的 `corrected_from` 追溯。

5. `是否应该同时记录被替换的旧标签 ID`  
   应该保留这个信息，但优先级排序是：先保证 `SemanticLabel.corrected_from` 写对真实旧标签 ID，再决定是否把 `old_label_id` 冗余放进 `response_payload`。如果只允许保留一处真相，我更倾向于把规范真相放在 `SemanticLabel.corrected_from`；`response_payload.old_label_id` 可以作为查询便利字段，而不是唯一依据。

6. `Phase 0 样本不足是否要先补`  
   需要补，但不应该阻塞 `InterventionRecord` 基础设施落地。它应该阻塞的是“浏览器学习/娱乐分类已经足够可靠”“可以安全进入提醒策略调优”这类结论，而不是阻塞一个本就属于规格必需对象的数据模型实现。更合理的做法是：基础设施先落地，样本补充与 Phase 2/3 策略校准并行推进。
