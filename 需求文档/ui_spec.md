# ScreenTracker UI — 实施规格书

> 本文档是 UI 实施的唯一真相。GPT 负责骨架 + API 层，Gemini 负责视觉设计。
> 两者都应先读本文档再开始工作。

---

## 一、产品定义

**ScreenTracker** 是一个本地网页，用于查看个人电脑使用行为的时间线。
后端已有（Flask MCP 服务器运行在 `http://127.0.0.1:5000`），前端只需要调 API 并渲染。

### 目标用户

个人开发者，Windows 桌面用户，想了解自己每天的时间分配。

### 使用方式

1. 先启动后端：`& "D:\anaconda\envs\screen-tracker\python.exe" src/mcp_server.py`
2. 推荐用浏览器打开后端托管地址：`http://127.0.0.1:5000/ui/index.html`

---

## 二、V1 功能清单

### 必须有

| # | 功能 | 用户操作 | 对应 API |
|---|------|----------|----------|
| 1 | **今日时间线** | 打开即看到今日的活动时间条 | `POST /mcp/sessions/list` |
| 2 | **分类时长统计** | 看各类别占了多少时间 | `POST /mcp/stats` |
| 3 | **会话详情** | 点击时间线某段 → 展开详情 | `POST /mcp/sessions/detail` |
| 4 | **标签修正** | 点编辑 → 选择正确类别 → 确认 | `POST /mcp/sessions/update_labels` |
| 5 | **日期切换** | 左右箭头切换日期 | 同 #1 #2，参数改日期 |

### 明确不做

- ❌ 暗色模式（后续迭代）
- ❌ 实时监控
- ❌ 目标设定 / 提醒
- ❌ 数据导出
- ❌ 周/月统计图表（V1.1）

---

## 三、API 对接规格

后端地址：`http://127.0.0.1:5000`

### 3.1 获取今日会话列表

```
POST /mcp/sessions/list
Content-Type: application/json

{
  "time_range": {
    "start": "2026-04-11T00:00:00",
    "end": "2026-04-11T23:59:59"
  }
}
```

**响应**：
```json
{
  "items": [
    {
      "session_id": "ses_20260411_001",
      "started_at": "2026-04-11T09:15:00",
      "ended_at": "2026-04-11T11:30:00",
      "duration_sec": 8100,
      "primary_source": "human",
      "apps": ["Code.exe", "WindowsTerminal.exe"],
      "candidate_scene": "focus_work",
      "label": "代码开发",
      "category": "code_development"
    }
  ],
  "total": 3
}
```

### 3.2 获取统计数据

```
POST /mcp/stats
Content-Type: application/json

{
  "time_range": {
    "start": "2026-04-11T00:00:00",
    "end": "2026-04-11T23:59:59"
  }
}
```

**响应**：
```json
{
  "items": [
    {"group": "code_development", "duration_sec": 13320, "session_count": 2},
    {"group": "instant_messaging", "duration_sec": 4500, "session_count": 1}
  ]
}
```

### 3.3 获取会话详情

```
POST /mcp/sessions/detail
Content-Type: application/json

{"session_id": "ses_20260411_001"}
```

**响应**：
```json
{
  "session": {
    "session_id": "ses_20260411_001",
    "started_at": "2026-04-11T09:15:00",
    "ended_at": "2026-04-11T11:30:00",
    "duration_sec": 8100,
    "apps": ["Code.exe", "WindowsTerminal.exe"],
    "candidate_scene": "focus_work"
  },
  "labels": [
    {
      "category_id": "code_development",
      "label_name": "代码开发",
      "confidence": 0.85,
      "generated_by": "rule_engine",
      "is_active": true
    }
  ],
  "interventions": []
}
```

### 3.4 修正标签（需要 Token）

```
POST /mcp/sessions/update_labels
Content-Type: application/json
Authorization: Bearer <LOCAL_TOKEN>

{
  "session_id": "ses_20260411_001",
  "changes": {
    "replace_category": "learning",
    "replace_label": "学习",
    "reason": "用户手动修正"
  },
  "actor": "user"
}
```

**Token 位置**：`data/.local_token` 文件内容

### 3.5 采集系统状态控制接口

**查询状态 (`GET /mcp/collector/status`)**:
用于取代老版本 `health` 接口状态中的判断。返回是否 `is_collecting`，守护进程运行状态与最后心跳。

**开始采集 (`POST /mcp/collector/start`)**:
```json
{
  "options": { "start_daemon": true }
}
```
需要 `Authorization: Bearer <LOCAL_TOKEN>` 头。请求体选项中 `start_daemon` 为 true 时拉起进程。

**停止采集 (`POST /mcp/collector/stop`)**:
```json
{
  "options": { "shutdown_daemon": false }
}
```
需要 `Authorization: Bearer <LOCAL_TOKEN>` 头。`shutdown_daemon` 为 true 时才会关闭进程，为 false 则挂起空转。

### 3.6 健康检查

```
GET /health
```

用于页面初步连通连通性以及系统统计总量判断。其中：
- “后端在线”仅表示 `/health` 可达
- 但具体的“采集中 / 采集已暂停 / 服务未启动”请完全依赖 `GET /mcp/collector/status` 来判断。


---

## 四、页面结构

```
┌───────────────────────────────────────────────────┐
│  🕐 ScreenTracker              ◀ 4月11日 ▶       │
├─────────┬─────────────────────────────────────────┤
│         │                                         │
│  📊     │  今天你使用了 6小时16分                  │
│  今日   │                                         │
│         │  [时间线条]                              │
│  📈     │  ████░░████████░░░███░░                 │
│  统计   │  9:00    12:00    15:00   18:00         │
│         │                                         │
│  ⚙️     │  ┌─────────┐ ┌─────────┐ ┌─────────┐  │
│  设置   │  │🔵 代码   │ │🟣 通讯   │ │🟢 浏览器│  │
│         │  │  3h 42m  │ │  1h 15m  │ │   52m   │  │
│         │  └─────────┘ └─────────┘ └─────────┘  │
│         │                                         │
│         │  ┌── 会话详情（点击展开）───────────┐   │
│         │  │ 应用：Visual Studio Code         │   │
│         │  │ 窗口：storage.py — 屏幕检测系统  │   │
│         │  │ 时长：2小时15分                   │   │
│         │  │ 标签：代码开发 ✅  [修正]         │   │
│         │  └──────────────────────────────────┘   │
└─────────┴─────────────────────────────────────────┘
```

---

## 五、类别颜色映射

| category_id | 中文名 | 颜色 | 用途 |
|-------------|--------|------|------|
| `code_development` | 代码开发 | 蓝色系 | 时间线条 + 卡片图标 |
| `instant_messaging` | 即时通讯 | 紫色系 | 同上 |
| `browser` | 浏览器 | 绿色系 | 同上 |
| `gaming` | 游戏 | 红色系 | 同上 |
| `learning` | 学习 | 青色系 | 同上 |
| `unknown` / 其他 | 未分类 | 灰色系 | 同上 |

---

## 六、展示层中文化与图标兜底

- 本次“图标与中文化”仅属于 **前端展示层优化**，不改数据库、不改 MCP / HTTP 语义、不改隐私采集边界，也不把中文名写回原始记录。
- `category_id` 的中文显示继续以 `CATEGORY_META` 为唯一真相；统计卡片、分类徽标、筛选项都复用这一映射。
- `label_name` 若直接等于 `code_development`、`instant_messaging` 等机器值，或与 `category_id` 同名，前端显示时归一为对应类别中文；若是用户手工修正得到的自然语言标签，则原样显示。
- `apps` 仅在前端渲染时走应用展示映射表；命中常见应用时显示友好名称，未命中时对原始进程名做轻量清洗后展示。
- 应用图标策略默认采用 **统一圆角色块 + 首字母/缩写**；不以 emoji 作为默认图标方案，也不在 V1 引入 Windows 原生 exe 图标提取。
- 应用 chip 采用 **同一应用稳定配色**：已知高频应用使用手工指定的直觉色，长尾应用基于规范化后的应用 key 稳定取色；同一应用在不同日期、刷新后和不同会话中应保持同一颜色。
- 应用色只表达“应用身份”，不替代类别色；时间线段、分类统计卡片和类别徽标仍继续使用 `category_id` 对应颜色。
- `window_title` 保持原样展示，不做翻译、美化或 AI 改写，避免误改用户上下文。

---

## 七、文件结构

```
ui/
├── index.html          # 单页应用入口
├── css/
│   └── styles.css      # 全局样式（CSS 变量做色彩系统）
├── js/
│   ├── api.js          # MCP API 封装（fetch 调用）
│   ├── app.js          # 页面路由 + 初始化
│   ├── timeline.js     # 时间线渲染
│   └── utils.js        # 工具函数（时间格式化、展示层标签/应用归一化等）
└── assets/             # 图标等（可选）
```

---

## 八、技术约束

- **纯前端**：HTML + CSS + JS，不用 Node.js、不用框架、不用打包工具
- **CSS 变量**：所有颜色用 CSS 自定义属性，方便后续加暗色模式
- **无外部依赖**：不引入 CDN 库（Chart.js 等），时间线用 CSS/SVG 手绘
- **API 调用**：用原生 `fetch()`
- **CORS**：后端 Flask 需要加 CORS 支持（或 UI 由后端托管）
- **响应式**：不需要移动端适配，只需支持 1280px+ 桌面分辨率

---

## 九、设计约束（给 Gemini 的）

> 参考图在 `ui设计参考/` 目录

```
1. 色调：浅色主题（白底 + 浅灰卡片），不做暗色
2. 圆角：大圆角（12-16px），温润友好
3. 留白：充足，内容宽松不拥挤
4. 字体：系统字体（-apple-system, "Microsoft YaHei", sans-serif）
5. 重点数据：大号数字 + 对应类别彩色
6. 布局：左侧窄边栏 + 右侧主内容
7. 整体气质：清爽、简洁、友好 — 像个人助手，不像监控工具
8. 时间线：用 CSS 色块，hover 有反馈，点击展开详情
9. 卡片：有轻微阴影或边框，悬浮有微动画
10. 参考风格：腾讯电脑管家的清爽感和圆润感
```

---

## 十、CORS 处理

当前 MCP 后端不支持 CORS。有两种解决方案：

### 方案 A：后端托管 UI（推荐）

在 `mcp_server.py` 中加一行，让 Flask 托管 `ui/` 目录：
```python
app = Flask(__name__, static_folder='../ui', static_url_path='/ui')
```
用户通过 `http://127.0.0.1:5000/ui/index.html` 访问。

### 方案 B：加 CORS Header

```python
from flask_cors import CORS
CORS(app)  # 或手动加 header
```

**决策**：使用方案 A，不引入额外依赖。

---

## 十一、实施顺序

| 步骤 | 谁做 | 做什么 |
|------|------|--------|
| 1 | **GPT** | 搭建 `ui/` 文件骨架，实现 `api.js` 对接全部 API |
| 2 | **GPT** | 实现功能逻辑：时间线渲染、日期切换、会话详情、标签修正 |
| 3 | **GPT** | `mcp_server.py` 加 UI 托管（方案 A） |
| 4 | **Gemini** | 按设计约束打磨 `styles.css`，实现清爽圆润的视觉效果 |
| 5 | **Claude** | 验收：检查功能正确性、API 对接、UI 渲染 |

---

## 十二、验收标准

1. ✅ 启动后端 → 浏览器打开 → 看到今日时间线
2. ✅ 时间线颜色正确对应分类
3. ✅ 点击时间线段 → 看到会话详情（应用、窗口标题、时长）
4. ✅ 点修正标签 → 选新类别 → 提交成功 → 时间线刷新
5. ✅ 日期切换 → 数据正确更新
6. ✅ 无后端时显示友好错误提示
7. ✅ 机器标签在列表、时间线和详情中显示为中文；应用名在前端显示层命中映射或走统一字母徽标兜底
---

## 2026-04-19 补充：提醒设置页

### 新增视图
- 左侧导航新增“设置”入口，作为与“今日”“统计”并列的第三视图。
- 设置页当前只负责“提醒档位”切换，不承载自由秒数编辑。

### 新增接口
- `GET /mcp/reminders/config`
  - 返回当前 `active_level` 与三档预设 `levels`
- `POST /mcp/reminders/config`
  - 需要 `Authorization: Bearer <LOCAL_TOKEN>`
  - 请求体：`{ "active_level": "loose|standard|strict" }`
  - 只允许切换预设档位，不允许前端直接覆写阈值秒数

### 设置页交互约束
- 页面需展示 `Loose / Standard / Strict` 三档的说明与阈值对比。
- 保存前允许用户先切换选择，但只有点击“保存设置”后才真正写回后端。
- 若本地未保存 Token，点击保存时弹出站内“本地写入授权”弹层，提示用户从 `data/.local_token` 复制 Token。
- 该授权仍然是显式手工输入，不改变后端 Bearer token 鉴权语义；同一浏览器首次输入后可复用。
- 设置页需明确说明：档位会持久化保存，推荐固定通过 `http://127.0.0.1:5000/ui/index.html` 访问，避免与 `localhost` 被浏览器视为两个站点。
- 演示模式允许查看预设，但不允许保存修改。

### 当前能力边界
- 已实际生效：`drift_reminder`
- 历史 `continue_tracking` 记录保留用于审计查询，但前端不再把它当作可配置或可触发的现役提醒类型
- 预设保留但暂未真正触发：`project_assign_prompt`
