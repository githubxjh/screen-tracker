# Antigravity 对《InterventionRecord 正式落地》的独立评审

## 总体判断
支持

## 与项目目标和规格的一致性判断
该提案与规格书、Phase 规划高度一致，完美契合了 §4.6 （对象定义）与 §5.4 第五条（标签修改必须生成 InterventionRecord）的要求。通过该提案能直接解决当前缺失干预记录表阻塞 Phase 2 继续推进的核心问题，并未出现越界引入 Phase 3 (`MatchRule`) 等不一致的杂糅情况。

## 主要问题清单（按严重度排序）
1. **未在底层实现原子事务封装**：提案中 `update_session_labels` 计划在 API 层（`mcp_server.py`）同步生成并调用两次数据插入，未能针对进程崩溃或写入中断提供强事务一致性保护（如果标签写入成功，但干预记录插入失败，依旧会产生破坏数据完整性的"无痕覆盖"问题）。
2. **`intervention_id` 并发冲突隐患**：`<micro>` 的时间精度虽高，但在多 AI Agent 并发操作或批量高频修正期间仍不能绝对防范主键冲突的风险。
3. **缺少专门聚合新老标签更替关系的结构层溯源设计**：若仅将新旧变换放在 `response_payload` JSON blob 中未加规范，在多版次更迭时会增加关联溯源的查询成本。

## 隐含范围膨胀或长期维护风险
此变更非常聚焦目标，不会带来超出预期的复杂度或范围膨胀。长期维护角度可能面临的一个小遗憾是 Phase 0 积累的历史数据不会被回填对应的补写更迭记录（形成断代），但这部分代价正如提案所言"接受此代价"即可，并不影响新基础设施的功能性。

## 更优替代方案或收敛建议
为彻底解决多步骤更新的事务断链风险：
**推荐方案**：放弃在 `mcp_server.py` 里调用多步。改在 `storage.py` 的 `Database` 内部新增一个一体化方法，例如 `Database.update_label_and_record_intervention(label: dict, intervention: dict)`，其内部在一个 `with self.conn:` 块中完成下面三个 SQL 动作：
1) `UPDATE semantic_labels SET is_active=0` (如有旧标签)
2) `INSERT INTO semantic_labels ...` 
3) `INSERT INTO interventions ...` 
这样既保持了存储层的持久化原子性，也极大精简了业务模块 `mcp_server.py` 代码。

## 阻塞问题与非阻塞建议
- **阻塞（必须解决才能执行）**：
  标签更新与生成干预记录两步操作强绑定，**必须**使用跨表的 SQLite 数据库事务包裹（如上所述的合并方法），防范部分提交造成状态撕裂。
- **非阻塞（可以在执行中解决）**：
  针对 `intervention_id` ，建议其生成算法后追加带有一小段随机数后缀（或直接使用 UUIDv4/v7），从根源断绝碰撞风险。

## 针对提案中"希望评审 AI 重点挑战的问题"的回应
1. **事务原子性**：确实必须采用包裹级事务。当前 SQLite 和对应的 Python `sqlite3` driver 支持完整的跨表事务操作（通过同一个 `with conn:` 块处理多条 `execute` 语句），为了安全与维护性考虑，必须将这些写操作移动到并打包在一个 `storage.py` 的单体方法中。
2. **`intervention_id` 命名冲突风险**：有必要改用 UUID 方案或追加随机后缀字符（例如 `int_YYYYMMDD_HHMMSS_<8位随机字串>`），抛弃纯看运气的时间叠加设计。
3. **`response` 字段的初始值**：当前直接通过 `update_session_labels` 产生的记录，其实质上是对"动作已被验证执行了修正"的记录，因此初始状态应当是 `"accepted"` ；而以后由后台异步触发等待人员响应的提醒（如 `drift_reminder`），其记录下落时才应该为 `null` (pending)。
4. **`related_label_id` 指向新标签还是旧标签**：应当指向本次交互活动结束时**新产生的标签 ID（即新写入的生效记录）**。被取消的旧标签能够通过新标签内部本身的 `corrected_from` 以及自身记录反向进行追溯。
5. **是否应该同时记录"被替换"的旧标签 ID**：建议包含在 `response_payload` 里以 JSON 格式做数据冻结备档 `{"replaced_label_id": "lab_xxx", "new_label_id": "lab_yyy"}`。此举可以独立留存最原始的历史变换视图。
6. **Phase 0 验证脚本里的手工标注样本不足**：客观上这确实是个弱项，但它跟本提案无关且不阻断 `InterventionRecord` 作为系统结构层设施的通过。后续在推进 Phase 2 及以上层级进行真正的打标训练验证时，可以专门立项开展收集与标注，现在只需将这点并入下阶段的待验证盲区清单中。
