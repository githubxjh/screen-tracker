# 当前交接面板

> 作用：服务跨会话、跨 AI 的"当前交接"，不是长期历史档案。
> 更新原则：当一个阶段结束、任务中断或准备让新的 AI 接手时，覆盖更新本文件。

## 当前任务

**InterventionRecord + 时间线 UI 步骤 1-3 已落地完成**，当前重点是做真实交互验证、视觉打磨和后续提醒逻辑。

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
  - `screen-tracker` 环境下 40 个 pytest 测例通过
  - `tests/verify_phase0.py` 运行通过（当前真实库 intervention 计数为 0，尚无真实修正/提醒写入）
- ✅ 完成 UI 步骤 1-3（`需求文档/ui_spec.md`）：
  - `ui/`：新增 `index.html`、`css/styles.css`、`js/api.js`、`js/app.js`、`js/timeline.js`、`js/utils.js`
  - `src/mcp_server.py`：Flask 托管 `ui/`；`get_session_detail` 改为按 ID 直查并返回 `window_title` / `raw_event_ids`
  - `tests/test_mcp_api.py`：新增 `/ui/index.html` 托管用例和 richer detail 用例
  - `tests/ui/run-tests.js`：前端 API 封装 + 时间线纯逻辑验证通过
- ✅ 最新验证通过：
  - `screen-tracker` 环境下 `pytest tests -v` 40/40 通过
  - `node --experimental-default-type=module tests/ui/run-tests.js` 通过

## 进行中

- 🔶 **等待真实使用数据验证**：需要通过 `/ui/index.html` 或后续提醒功能产生真实 `InterventionRecord`，观察数据形态是否符合预期

## 下一步（按优先级）

1. **【真实验证】** 启动 `src/mcp_server.py` 后访问 `http://127.0.0.1:5000/ui/index.html`，做一次真实标签修正，确认 UI 刷新和数据库写入符合预期
2. **【视觉打磨】** 按 `需求文档/ui_spec.md` 第 4 步继续优化 `ui/css/styles.css`
3. **【下一功能】** 实现提醒触发逻辑（`drift_reminder` / `continue_tracking` / `project_assign_prompt`）
4. **【后续能力】** `MatchRule` 正式生成与存储（Phase 3）

## 关键文件（本轮新增）

| 文件 | 作用 |
|------|------|
| `tests/test_session_engine.py` | 会话引擎单元测试（19个） |
| `tests/test_label_engine.py` | 标签引擎单元测试（13个） |
| `tests/verify_phase0.py` | Phase 0 退出条件验证脚本 |
| `tests/test_storage.py` | InterventionRecord 存储层测试（4个） |
| `tests/test_mcp_api.py` | MCP 接口 + UI 托管集成测试（4个） |
| `tests/ui/run-tests.js` | 前端 API / 时间线纯逻辑脚本测试入口 |
| `ui/index.html` | V1 Web UI 入口 |
| `ui/js/*.js` | UI 功能逻辑、API 封装与工具函数 |
| `ui/css/styles.css` | UI 基础样式（功能可用版） |
| `需求文档/变更评审/2026-04-09_.../00_提案.md` | InterventionRecord 落地提案 |
| `需求文档/变更评审/2026-04-09_.../01_review_*.md` | 外部评审一 |
| `需求文档/变更评审/2026-04-09_.../02_review_*.md` | 外部评审二 |
| `需求文档/变更评审/2026-04-09_.../99_决策.md` | 最终决策与实施边界 |

## 环境快速启动

```powershell
# 激活正确的 Python 环境
conda activate screen-tracker   # Python 3.11.15

# 跑现有测试（screen-tracker 环境，应 40/40 通过）
D:\anaconda\envs\screen-tracker\python.exe -m pytest tests -v

# 跑前端脚本测试
node --experimental-default-type=module tests/ui/run-tests.js

# 启动 MCP 服务并访问 UI
D:\anaconda\envs\screen-tracker\python.exe src/mcp_server.py
# 浏览器打开 http://127.0.0.1:5000/ui/index.html

# 跑 Phase 0 验证
D:\anaconda\envs\screen-tracker\python.exe -X utf8 tests/verify_phase0.py
```

## 风险 / 注意事项

- 标签修正依赖本地 Token；UI 首次提交会提示输入 `data/.local_token`
- `tests/verify_phase0.py` 现在会正确显示 intervention 接口可查；如果真实库仍为 0 条，这是“尚无真实写入”，不是“接口未实现”
- 终端默认 `python` 仍可能指向 3.6，执行测试和脚本时优先使用 `screen-tracker` 环境的绝对路径

## 恢复方式

1. 先读 `AGENTS.md`，确认项目规则和技能入口
2. 读 `STATUS.md`，获取完整实现状态
3. 读本文件，确认当前中断点
4. 去 `需求文档/变更评审/2026-04-09_intervention_record_implementation/` 查看提案、评审与 `99_决策.md`
5. 从“真实 UI 验证 / 视觉打磨 / 提醒逻辑”三条线里挑下一项继续推进
