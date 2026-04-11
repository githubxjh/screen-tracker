# 当前交接面板

> 作用：服务跨会话、跨 AI 的"当前交接"，不是长期历史档案。
> 更新原则：当一个阶段结束、任务中断或准备让新的 AI 接手时，覆盖更新本文件。

## 当前任务

**等待两份外部 AI 评审**，然后写 `99_决策.md`，再实现 `InterventionRecord`。

## 已完成（本轮工作，2026-04-09）

- ✅ 确认 Python 环境：`screen-tracker` conda 环境（Python 3.11.15），位于 `D:\anaconda\envs\screen-tracker\`
- ✅ 安装 pytest 9.0.3 + pytest-mock 到 `screen-tracker` 环境
- ✅ 配置 VS Code 解释器指向 `screen-tracker`（`.vscode/settings.json` 已更新）
- ✅ 建立最小测试基线：`tests/test_session_engine.py`（19 个测例）+ `tests/test_label_engine.py`（13 个测例），全部通过
- ✅ Phase 0 退出条件验证（`tests/verify_phase0.py`）：
  - 退出条件 #1（可读时间线）✅ 通过
  - 退出条件 #2（OpenClaw 可消费结构化会话）✅ 通过
  - 退出条件 #3（标签准确率有基线）✅ 工具类 100% 通过，浏览器类待补充样本
- ✅ 发现并记录 Phase 0 关键发现：微信进程名为 `Weixin`（规则关键字匹配正确）；超长会话（6小时不切分）是真实行为
- ✅ 完成 InterventionRecord 落地提案（`REVIEW_PROTOCOL.md` 标准格式）：
  - 提案路径：`需求文档/变更评审/2026-04-09_intervention_record_implementation/00_提案.md`
  - 评审模板已创建：`01_review_待填写_评审者一.md`、`02_review_待填写_评审者二.md`

## 进行中

- 🔶 **等待两份外部 AI 独立评审**（提案已准备好，用户将发给其他 AI）

## 下一步（按优先级）

1. **【等待】** 用户把 `00_提案.md` 发给两个外部 AI，收集评审意见填入 `01_review_*.md`、`02_review_*.md`
2. **【主导 AI 写】** 读完两份评审后，写 `99_决策.md`（解决提案中的 6 个挑战问题）
3. **【实现】** 按决策结论实现 InterventionRecord：
   - `storage.py`：新增 `interventions` 表 DDL + `insert_intervention` + `query_interventions`
   - `mcp_server.py`：`update_session_labels` 补写 intervention；`list_interventions` 真实查询
   - `tests/test_storage.py`：新建覆盖写入和查询的测例
4. **【并行】** 时间线 UI 选型讨论（最轻方案：本地 HTML 页面调 MCP 接口）

## 关键文件（本轮新增）

| 文件 | 作用 |
|------|------|
| `tests/test_session_engine.py` | 会话引擎单元测试（19个） |
| `tests/test_label_engine.py` | 标签引擎单元测试（13个） |
| `tests/verify_phase0.py` | Phase 0 退出条件验证脚本 |
| `需求文档/变更评审/2026-04-09_.../00_提案.md` | InterventionRecord 落地提案 |
| `需求文档/变更评审/2026-04-09_.../01_review_*.md` | 待外部 AI 填写（评审者一） |
| `需求文档/变更评审/2026-04-09_.../02_review_*.md` | 待外部 AI 填写（评审者二） |

## 环境快速启动

```powershell
# 激活正确的 Python 环境
conda activate screen-tracker   # Python 3.11.15

# 跑现有测试（应全部通过）
python -m pytest tests/ -v

# 跑 Phase 0 验证
python -X utf8 tests/verify_phase0.py
```

## 风险 / 注意事项

- 提案中的 6 个挑战问题**都需要在 `99_决策.md` 中有明确结论**，才能开始写代码——尤其是**事务原子性**和 **`related_label_id` 语义**这两个问题，直接影响实现方式
- 实现前**不得跳过 `99_决策.md`**，这是 `REVIEW_PROTOCOL.md` 的硬性要求
- `get_session_detail` 目前是全量查询后过滤（性能隐患），可在 InterventionRecord 实现后一并修复

## 恢复方式

1. 先读 `AGENTS.md`，确认项目规则和技能入口
2. 读 `STATUS.md`，获取完整实现状态
3. 读本文件，确认当前中断点
4. 去 `需求文档/变更评审/2026-04-09_intervention_record_implementation/` 确认评审包完成情况
5. 如果两份评审都已填写，直接写 `99_决策.md` 然后开始实现
