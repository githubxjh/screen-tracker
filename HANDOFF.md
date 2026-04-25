# 当前交接面板

> 作用：服务跨会话、跨 AI 的"当前交接"，不是长期历史档案。
> 更新原则：当一个阶段结束、任务中断或准备让新的 AI 接手时，覆盖更新本文件。

## 当前任务

**UI 视觉重设计已完成（2026-04-18）**，设计规范已对齐，下一步是做真实数据验证与下一功能迭代。

---

## 已完成（本轮工作，2026-04-19）

- ✅ **实现轻提醒系统 (Light Reminder System)**
  - 以后端 `daemon.py` + `reminder_engine.py` 驱动，支持 Windows Toast 和页面 UI 混合提醒机制。
  - 完成前端 `index.html` `app.js` 加入轮询未读提醒并使用 Amber 琥珀色调设计的右侧/顶部弹出 UI 卡片。
  - 用户可以反馈"知道"或"忽略"，并自动持久化写入 SQLite。
- ✅ 确认 UI 自动测试路径：AI 可通过 `browser_subagent` 工具自动点击/验证，无需人工全程干预
- ✅ 讨论并确定了 UI 设计方向：**轻色卡片风**（对标 GND Leads + Purity UI 参考图）
- ✅ **完全重写 `ui/css/styles.css`**：
  - 引入 Google Fonts（Inter），提升字体现代感
  - 背景改为 `#F7F9FC` 纯净浅灰，移除蓝色渐变
  - 统计卡片改为软色色块（薄荷绿/浅蓝/浅紫/浅粉），通过 `[data-category]` CSS 选择器驱动
  - 侧边栏：白底 + 青绿高亮活跃项，去掉厚重阴影
  - 按钮：青绿主色（`#4ECDC4`），hover 有上浮微动画
  - 整体增加 transition 微动效，现代感明显提升
- ✅ **更新 `ui/js/app.js`**：`renderStats()` 改用 `data-category` 属性，与 CSS 令牌对齐（移除旧的内联 style 颜色覆盖）
- ✅ **更新 `ui/index.html`**：加入 Google Fonts preconnect，按钮文案优化
- ✅ **更新 `AGENTS.md`**：将 `需求文档/ui_spec.md` 路径加入核心文档列表

---

## UI 设计决策（已定，下一个 AI 须遵守）

| 决策 | 具体值 |
|------|--------|
| **字体** | Inter（Google Fonts），回退 -apple-system / Microsoft YaHei |
| **页面背景** | `#F7F9FC` |
| **卡片背景** | `#FFFFFF`，边框 `#E2E8F0` |
| **主强调色** | `#4ECDC4`（青绿） |
| **悬停强调色** | `#38B2AC` |
| **主文字** | `#1A202C` |
| **次要文字** | `#718096` |
| **圆角** | 卡片 `16px`，按钮 `12px`，标签 `999px` |
| **统计卡片颜色** | 由 `data-category` + CSS 变量驱动，不用内联 style |
| **参考图位置** | `ui设计参考/参考设计图3/`（GND Leads 截图） |
| **设计规范文档** | `需求文档/ui_spec.md`（Section 8 为视觉约束） |

---

## 进行中

- 🔶 **等待真实使用数据验证**：统计卡片、时间线的彩色区块需要有真实会话数据才能全面检验外观

---

## 下一步（按优先级）

1. **【真实验证 UI】** 切换到有历史数据的日期（← 前一天），确认彩色统计卡片、时间线色块正常显示
2. **【修 Bug / 细节打磨】** 根据真实数据暴露的任何视觉问题（卡片截断、颜色偏差），继续调 CSS
3. **【功能：高级干预】** 可选深入探索 `label_correction_prompt` 或者开启 Phase 3 `MatchRule`。
4. **【功能：MatchRule】** 正式生成与存储（Phase 3）
5. **【测试自动化】** 补充浏览器自动化测试（可用 AI `browser_subagent` 替代人工点击）

---

## 关键文件（UI 相关）

| 文件 | 作用 |
|------|------|
| `ui/index.html` | V1 Web UI 入口，已加 Google Fonts preconnect |
| `ui/css/styles.css` | ✅ 2026-04-18 重写，Inter + 软色卡片 + 青绿主色 |
| `ui/js/app.js` | renderStats() 已改用 data-category，其余逻辑不变 |
| `ui/js/timeline.js` | 时间线渲染逻辑（未改动） |
| `ui/js/api.js` | MCP API 封装（未改动） |
| `ui/js/utils.js` | 工具函数 + 颜色 meta（未改动，仍用 meta.soft/meta.accent 控制会话列表徽章） |
| `需求文档/ui_spec.md` | UI 规格书，Section 8 为视觉约束，**任何 AI 改 UI 前必须先读** |
| `ui设计参考/参考设计图3/` | 用户认可的参考设计图（GND Leads 风格） |

---

## 环境快速启动

```powershell
# 启动 MCP 后端（必须先启动才能看到 UI 数据）
& "D:\anaconda\envs\screen-tracker\python.exe" src/mcp_server.py

# 浏览器访问
# http://127.0.0.1:5000/ui/index.html

# 跑后端测试
& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/ -v
```

---

## 风险 / 注意事项

- `ui/css/styles.css` 的 stat-card 颜色**完全由 CSS `[data-category]` 控制**，JS 不再覆盖颜色；不要在 JS 里重新加 `style.color` 或 `style.background`
- Session list 的徽章颜色仍由 `utils.js` 里的 `getCategoryMeta().soft` / `.accent` 控制（行内 style），和 stat-card 不同，这是有意设计
- 终端默认 `python` 仍可能指向 3.6，执行测试和脚本时优先使用绝对路径

---

## 恢复方式

1. 先读 `AGENTS.md`，确认项目规则（包括核心文档路径）
2. 读 `STATUS.md`，获取完整实现状态
3. 读本文件，确认当前中断点
4. 读 `需求文档/ui_spec.md`，了解 UI 设计约束
5. 从"真实 UI 验证 / 提醒逻辑 / MatchRule"三条线里挑下一项推进
## 2026-04-19 补充交接：提醒设置页

- 已完成：
  - 左侧“设置”按钮已接成真实页面，不再是 mock 占位
  - 浏览器可读取当前提醒档位，并保存 `loose / standard / strict` 三档切换
  - 后端新增提醒配置读写接口，并已通过认证/持久化测试
  - 按 `99_决策.md` 收敛后，保留 Bearer token 写入边界，不引入 reminder-only `unlock + Cookie`
  - 首次写入授权已从原始 `window.prompt` 改为站内弹层，说明文案同步强调“只需在当前浏览器首次输入一次”
  - 设置页新增统一推荐入口说明：固定使用 `http://127.0.0.1:5000/ui/index.html`
- 若下一位 AI 继续这块：
  - 先读 `需求文档/ui_spec.md` 中 `2026-04-19 补充：提醒设置页`
  - 再读 `需求文档/变更评审/2026-04-19_local_write_unlock_for_reminder_settings/99_决策.md`，不要误把自动授权方案当成已采纳结论
  - 再确认 `src/reminder_engine.py` 中 `project_assign_prompt` 仍未真正触发，不要把设置页误描述成“全部提醒都已生效”
- 本轮关键验证：
  - `& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/test_mcp_api.py tests/test_reminder_engine.py tests/test_ui_js.py -v`
  - `node tests/ui/run-tests.js`

## 2026-04-19 补充交接：顶部状态拆分

- 已完成：
  - UI 顶部状态已从单一“后端在线”拆成两层：
    - `后端在线 / 后端未连接`
    - `采集中 / 采集未运行 / 采集状态未知`
  - `/health` 现在返回 `latest_event_at`
  - 前端用 `latest_event_at` 相对 `server_time` 的时间差来推导采集状态
- 当前约束：
  - 这不是 daemon 进程级探测，而是“最近是否有新事件入库”的启发式判断
  - 当前阈值固定为 15 分钟，默认对齐 `daemon.py` 的 10 分钟周期
- 若下一位 AI 继续这块：
  - 若要把“采集中”升级为真正的进程检测，需要重新设计 daemon 与 mcp_server 之间的共享状态，不要直接把当前启发式判断描述成“已精确检测后台进程”
## 2026-04-20 补充交接：轻提醒实验台与调试触发链路

- 已完成：
  - 设置页已新增“提醒实验台”，仅在非 demo 模式显示，不污染“今日”主视图。
  - 后端已新增 `POST /mcp/reminders/debug/trigger`，可手动生成真实 pending reminder，并继续复用现有 `/mcp/interventions/respond` 响应链路。
  - 当前调试触发只保留 `drift_reminder`；会同时尝试系统 toast + 页面卡片。
  - 手动触发后会立即刷新提醒区，不需要再等“今日”页默认 60 秒轮询；设置页也额外提供了显式“刷新提醒”入口。
  - `tests/test_collector_control.py` / `tests/test_mcp_collector.py` 的 Windows 临时目录权限假红已通过 `tests/conftest.py` 中的仓库内临时目录 fixture 收敛，`pyproject.toml` 同时关闭了 `cacheprovider` 噪音。

- 若下一位 AI 继续这块：
  - 不要把调试触发做成新的 intervention type；当前只保留 `drift_reminder`，后续若扩展也应继续复用真实 reminder type，而不是新开调试专用类型。
  - 若要补“清理调试提醒”能力，优先基于现有 debug 标记和现有响应流做轻量清理，不要新建调试表。
  - 若要做更强的 UI 可视化验证，优先沿着现有设置页实验台扩展，不要把调试按钮塞回“今日”主流程。

- 本轮关键验证：
  - `node tests/ui/run-tests.js`
  - `& "D:\anaconda\envs\screen-tracker\python.exe" -m pytest tests/test_mcp_api.py tests/test_reminder_engine.py tests/test_collector_control.py tests/test_mcp_collector.py -v`
## 2026-04-20 补充交接：ContinueTracking 决策已执行

- 已完成：
  - 已按 `需求文档/变更评审/2026-04-20_continue_tracking_direction/99_决策.md` 删除 `continue_tracking`
  - 后端提醒引擎、设置页、提醒实验台、提醒列表过滤和相关测试都已同步清理
  - 主规格书与 `ui_spec.md` 已同步为“历史兼容但不再新触发”

- 下一位 AI 如果继续这块：
  - 若要理解为什么删掉，先读 `需求文档/变更评审/2026-04-20_continue_tracking_direction/99_决策.md`
  - 不要再把 `continue_tracking` 当作当前系统里的可配置或可调试提醒类型
  - 若发现旧库里仍有 `continue_tracking` 记录，把它们视为历史审计数据，不做迁移删除

## 2026-04-24 补充交接：AI 感知层 V1b Provider 出站契约定版

- 已完成：
  - `需求文档/变更评审/2026-04-21_ai_perception_v1b_provider_contract/99_决策.md` 已写入
  - 主规格书 `§ 2.6` 已更新为完整 V1b provider contract 规范（wire shape、envelope、consent 矩阵、adapter 边界、数据保留）
  - 待验证清单中 `Operational Metadata 保留期限` 和 `PerceptionSequenceView 实现规范` 已标记为已锁定
  - `STATUS.md` 已同步

- 关键决策摘要（下一位 AI 必读）：
  - `offset_sec` 是**会话起点绝对偏移**，不是 delta，设计上保留完整节奏信息便于 AI 习惯分析
  - Consent 是**选项式 UI**（用户选 Layer），不是法律文案弹窗
  - Provider Adapter 的**内存释放**是代码建议，不是规格硬约束（收费版升级）
  - `token_usage` / `billing_amount` 移出对外 envelope，作为本地 audit 记录
  - **Preview 与 Real Send 必须复用同一 Contract Builder**（规格硬约束）

- 下一位 AI 如果继续 AI 感知层实现：
  - 先读 `需求文档/变更评审/2026-04-21_ai_perception_v1b_provider_contract/99_决策.md`
  - 再读主规格书 `§ 2.6`（已更新为完整 V1b 规范）
  - 实现顺序建议：canonical envelope builder → PerceptionSequenceView 生成逻辑 → Consent 选项式 UI → provider adapter 骨架
  - 不要把 adapter 内存释放做成规格级约束；代码层 `del payload` 即可
  - 不要在 envelope 里包含 `token_usage` / `billing_amount`

- 已完成：
  - 已按 `需求文档/变更评审/2026-04-20_cloud_labeling_api_privacy/99_决策.md` 完成文档同步链
  - `需求文档/第二轮收敛/OpenClaw兼容行为会话记录层实现规格书.md` 已新增 `§ 2.6 AI 感知层数据授权框架`
  - 主规格已明确：
    - 授权框架建立在 `§ 2.2` 隐私红线之内
    - 层级 3 使用 `PerceptionSequenceView`，不是完整 `RawEvent` 原始流
    - 官方契约拆分为 `User Payload` / `Operational Metadata`
    - 黑名单命中后强制切段、单独形成不可出站会话
    - Tier 重大变化需撤销存量 consent 并要求重新确认
    - 层级 3 在 `V1b` 阶段仅官方 provider 可用，第三方暂限层级 1/2
  - 风险报告与待验证清单也已同步，不再只有评审包里有结论

- 当前现实边界：
  - 这轮**只完成文档真相同步**，没有实现云端 AI 感知代码
  - 当前代码中仍不存在：
    - provider 管理
    - consent 记录与撤销流程
    - `PerceptionSequenceView` 生成逻辑
    - 官方 / 第三方 provider 的运行时分流

- 下一位 AI 如果继续这块：
  - 先读 `需求文档/变更评审/2026-04-20_cloud_labeling_api_privacy/99_决策.md`
  - 再读主规格书 `§ 2.2`、`§ 2.5`、`§ 2.6`
  - 再读风险报告新增的“AI 感知层数据出站授权与 provider 边界”结论
  - 最后读待验证清单中关于 `Operational Metadata`、完整 `RawEvent` 原始流、层级 3 第三方开放条件、`PerceptionSequenceView` 实现规范的未决项
  - 不要误把 `§ 2.6` 里的 provider / consent / 脱敏序列规则当成“代码已实现”
  - 若要继续推进，应把它当作**新的独立实现任务**，而不是在现有提醒或 UI 任务上顺手补几行文案
