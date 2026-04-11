# 当前交接面板

> 作用：服务跨会话、跨 AI 的"当前交接"，不是长期历史档案。
> 更新原则：当一个阶段结束、任务中断或准备让新的 AI 接手时，覆盖更新本文件。

## 当前任务

**InterventionRecord 已按 `99_决策.md` 落地完成**，当前重点是验证真实使用数据、推进提醒逻辑和时间线 UI。

## 已完成（本轮工作，2026-04-11）

- ✅ 确认 Python 环境：`screen-tracker` conda 环境（Python 3.11.15），位于 `D:\anaconda\envs\screen-tracker\`
- ✅ 安装 pytest 9.0.3 + pytest-mock 到 `screen-tracker` 环境
- ✅ 配置 VS Code 解释器指向 `screen-tracker`（`.vscode/settings.json` 已更新）
- ✅ 建立最小测试基线：`tests/test_session_engine.py`（19 个测例）+ `tests/test_label_engine.py`（13 个测例），全部通过
- ✅ Phase 0 退出条件验证（`tests/verify_phase0.py`）：
  - 退出条件 #1（可读时间线）✅ 通过
  - 退出条件 #2（OpenClaw 可消费结构化会话）✅ 通过
  - 退出条件 #3（标签准确率有基线）✅ 工具类 100% 通过，浏览器类待补充样本
- ✅ 发现并记录 Phase 0 关键发现：微信进程名为 `Weixin`（规则关键字匹配正确）；超长会话（6小时不切分）是真实行为
- ✅ 完成 InterventionRecord 评审与决策包：
  - 提案：`需求文档/变更评审/2026-04-09_intervention_record_implementation/00_提案.md`
  - 评审：`01_review_待填写_评审者一.md`、`02_review_待填写_评审者二.md`
  - 决策：`99_决策.md`
- ✅ 完成 InterventionRecord 实现：
  - `src/storage.py`：新增 `interventions` 表、显式 FK、`insert_intervention()`、`query_interventions()`、`apply_label_correction()`
  - `src/mcp_server.py`：`update_session_labels` 原子写入、`list_interventions` 真查询、`get_session_detail` 返回 interventions、启动时 schema init
  - `tests/test_storage.py`（4 个）和 `tests/test_mcp_api.py`（2 个）已新增
- ✅ 验证通过：
  - `screen-tracker` 环境下 38 个 pytest 测例通过
  - `tests/verify_phase0.py` 运行通过（当前真实库 intervention 计数为 0，尚无真实修正/提醒写入）

## 进行中

- 🔶 **等待真实使用数据验证**：需要用户或后续功能产生真实 `InterventionRecord`，观察数据形态是否符合预期

## 下一步（按优先级）

1. **【真实验证】** 通过实际标签修正或后续提醒功能，往真实数据库写入第一批 intervention 数据，确认查询结果符合预期
2. **【下一功能】** 实现提醒触发逻辑（`drift_reminder` / `continue_tracking` / `project_assign_prompt`）
3. **【性能】** 优化 `get_session_detail`，改成按 `session_id` 直查，避免全量扫描
4. **【并行】** 时间线 UI 选型讨论（最轻方案：本地 HTML 页面调 MCP 接口）

## 关键文件（本轮新增）

| 文件 | 作用 |
|------|------|
| `tests/test_session_engine.py` | 会话引擎单元测试（19个） |
| `tests/test_label_engine.py` | 标签引擎单元测试（13个） |
| `tests/verify_phase0.py` | Phase 0 退出条件验证脚本 |
| `tests/test_storage.py` | InterventionRecord 存储层测试（4个） |
| `tests/test_mcp_api.py` | MCP 接口 intervention 集成测试（2个） |
| `需求文档/变更评审/2026-04-09_.../00_提案.md` | InterventionRecord 落地提案 |
| `需求文档/变更评审/2026-04-09_.../01_review_*.md` | 外部评审一 |
| `需求文档/变更评审/2026-04-09_.../02_review_*.md` | 外部评审二 |
| `需求文档/变更评审/2026-04-09_.../99_决策.md` | 最终决策与实施边界 |

## 环境快速启动

```powershell
# 激活正确的 Python 环境
conda activate screen-tracker   # Python 3.11.15

# 跑现有测试（screen-tracker 环境，应 38/38 通过）
D:\anaconda\envs\screen-tracker\Scripts\pytest.exe tests\test_session_engine.py tests\test_label_engine.py tests\test_storage.py tests\test_mcp_api.py

# 跑 Phase 0 验证
D:\anaconda\envs\screen-tracker\python.exe -X utf8 tests/verify_phase0.py
```

## 风险 / 注意事项

- `get_session_detail` 仍是全量查询后过滤，功能正确但有性能隐患
- `tests/verify_phase0.py` 现在会正确显示 intervention 接口可查；如果真实库仍为 0 条，这是“尚无真实写入”，不是“接口未实现”
- 终端默认 `python` 仍可能指向 3.6，执行测试和脚本时优先使用 `screen-tracker` 环境的绝对路径

## 恢复方式

1. 先读 `AGENTS.md`，确认项目规则和技能入口
2. 读 `STATUS.md`，获取完整实现状态
3. 读本文件，确认当前中断点
4. 去 `需求文档/变更评审/2026-04-09_intervention_record_implementation/` 查看提案、评审与 `99_决策.md`
5. 从“真实 intervention 数据验证 / 提醒逻辑 / UI 选型”三条线里挑下一项继续推进
