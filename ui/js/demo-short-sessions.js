export const SHORT_SESSION_DEMO_ID = "short-sessions";
export const SHORT_SESSION_DEMO_DATE_KEY = "2026-04-11";

const SESSION_FIXTURES = [
  {
    session_id: "ses_demo_001",
    started_at: "2026-04-11T08:00:00+08:00",
    ended_at: "2026-04-11T08:04:00+08:00",
    duration_sec: 240,
    primary_source: "window_tracker",
    apps: ["Code.exe"],
    candidate_scene: "focus_work",
    label: "深度工作",
    category: "code_development",
  },
  {
    session_id: "ses_demo_002",
    started_at: "2026-04-11T08:04:00+08:00",
    ended_at: "2026-04-11T08:06:00+08:00",
    duration_sec: 120,
    primary_source: "window_tracker",
    apps: ["Weixin.exe"],
    candidate_scene: "communication",
    label: "回复消息",
    category: "instant_messaging",
  },
  {
    session_id: "ses_demo_003",
    started_at: "2026-04-11T08:06:00+08:00",
    ended_at: "2026-04-11T08:07:00+08:00",
    duration_sec: 60,
    primary_source: "window_tracker",
    apps: ["Chrome.exe"],
    candidate_scene: "browser",
    label: "临时检索",
    category: "browser",
  },
  {
    session_id: "ses_demo_004",
    started_at: "2026-04-11T08:07:00+08:00",
    ended_at: "2026-04-11T08:55:00+08:00",
    duration_sec: 2880,
    primary_source: "window_tracker",
    apps: ["Code.exe", "WindowsTerminal.exe"],
    candidate_scene: "focus_work",
    label: "代码开发",
    category: "code_development",
  },
  {
    session_id: "ses_demo_005",
    started_at: "2026-04-11T11:30:00+08:00",
    ended_at: "2026-04-11T11:32:00+08:00",
    duration_sec: 120,
    primary_source: "window_tracker",
    apps: ["Chrome.exe"],
    candidate_scene: "browser",
    label: "查资料",
    category: "browser",
  },
  {
    session_id: "ses_demo_006",
    started_at: "2026-04-11T11:32:00+08:00",
    ended_at: "2026-04-11T11:35:00+08:00",
    duration_sec: 180,
    primary_source: "window_tracker",
    apps: ["Chrome.exe"],
    candidate_scene: "focus_work",
    label: "课程学习",
    category: "learning",
  },
  {
    session_id: "ses_demo_007",
    started_at: "2026-04-11T11:35:00+08:00",
    ended_at: "2026-04-11T14:05:00+08:00",
    duration_sec: 9000,
    primary_source: "window_tracker",
    apps: ["Code.exe", "WindowsTerminal.exe"],
    candidate_scene: "focus_work",
    label: "代码开发",
    category: "code_development",
  },
  {
    session_id: "ses_demo_008",
    started_at: "2026-04-11T14:05:00+08:00",
    ended_at: "2026-04-11T14:06:00+08:00",
    duration_sec: 60,
    primary_source: "window_tracker",
    apps: ["Weixin.exe"],
    candidate_scene: "communication",
    label: "消息回复",
    category: "instant_messaging",
  },
  {
    session_id: "ses_demo_009",
    started_at: "2026-04-11T14:06:00+08:00",
    ended_at: "2026-04-11T14:50:00+08:00",
    duration_sec: 2640,
    primary_source: "window_tracker",
    apps: ["Chrome.exe"],
    candidate_scene: "browser",
    label: "资料查阅",
    category: "browser",
  },
];

const STATS_FIXTURES = [
  { group: "code_development", duration_sec: 12120, session_count: 3 },
  { group: "browser", duration_sec: 2820, session_count: 3 },
  { group: "instant_messaging", duration_sec: 180, session_count: 2 },
  { group: "learning", duration_sec: 180, session_count: 1 },
];

const DETAIL_FIXTURES = {
  ses_demo_001: {
    session: {
      session_id: "ses_demo_001",
      started_at: "2026-04-11T08:00:00+08:00",
      ended_at: "2026-04-11T08:04:00+08:00",
      duration_sec: 240,
      primary_source: "window_tracker",
      source_confidence: 0.94,
      candidate_scene: "focus_work",
      project_ref: "proj_demo_compare",
      apps: ["Code.exe"],
      window_title: "timeline.js - VS Code",
    },
    labels: [
      {
        category_id: "code_development",
        label_name: "深度工作",
        confidence: 0.88,
        generated_by: "demo_fixture",
        is_active: true,
      },
    ],
    interventions: [],
    raw_event_ids: ["evt_demo_001", "evt_demo_002"],
  },
  ses_demo_002: {
    session: {
      session_id: "ses_demo_002",
      started_at: "2026-04-11T08:04:00+08:00",
      ended_at: "2026-04-11T08:06:00+08:00",
      duration_sec: 120,
      primary_source: "window_tracker",
      source_confidence: 0.91,
      candidate_scene: "communication",
      project_ref: "proj_demo_compare",
      apps: ["Weixin.exe"],
      window_title: "与产品讨论短消息 - 微信",
    },
    labels: [
      {
        category_id: "instant_messaging",
        label_name: "回复消息",
        confidence: 0.83,
        generated_by: "demo_fixture",
        is_active: true,
      },
    ],
    interventions: [],
    raw_event_ids: ["evt_demo_003"],
  },
  ses_demo_003: {
    session: {
      session_id: "ses_demo_003",
      started_at: "2026-04-11T08:06:00+08:00",
      ended_at: "2026-04-11T08:07:00+08:00",
      duration_sec: 60,
      primary_source: "window_tracker",
      source_confidence: 0.9,
      candidate_scene: "browser",
      project_ref: "proj_demo_compare",
      apps: ["Chrome.exe"],
      window_title: "查一个接口字段 - Chrome",
    },
    labels: [
      {
        category_id: "browser",
        label_name: "临时检索",
        confidence: 0.78,
        generated_by: "demo_fixture",
        is_active: true,
      },
    ],
    interventions: [],
    raw_event_ids: ["evt_demo_004"],
  },
  ses_demo_004: {
    session: {
      session_id: "ses_demo_004",
      started_at: "2026-04-11T08:07:00+08:00",
      ended_at: "2026-04-11T08:55:00+08:00",
      duration_sec: 2880,
      primary_source: "window_tracker",
      source_confidence: 0.96,
      candidate_scene: "focus_work",
      project_ref: "proj_demo_compare",
      apps: ["Code.exe", "WindowsTerminal.exe"],
      window_title: "实现 demo 模式支撑 - VS Code",
    },
    labels: [
      {
        category_id: "code_development",
        label_name: "代码开发",
        confidence: 0.95,
        generated_by: "demo_fixture",
        is_active: true,
      },
    ],
    interventions: [],
    raw_event_ids: ["evt_demo_005", "evt_demo_006", "evt_demo_007"],
  },
  ses_demo_005: {
    session: {
      session_id: "ses_demo_005",
      started_at: "2026-04-11T11:30:00+08:00",
      ended_at: "2026-04-11T11:32:00+08:00",
      duration_sec: 120,
      primary_source: "window_tracker",
      source_confidence: 0.89,
      candidate_scene: "browser",
      project_ref: "proj_demo_compare",
      apps: ["Chrome.exe"],
      window_title: "搜索 SQL 边界条件 - Chrome",
    },
    labels: [
      {
        category_id: "browser",
        label_name: "查资料",
        confidence: 0.8,
        generated_by: "demo_fixture",
        is_active: true,
      },
    ],
    interventions: [],
    raw_event_ids: ["evt_demo_008"],
  },
  ses_demo_006: {
    session: {
      session_id: "ses_demo_006",
      started_at: "2026-04-11T11:32:00+08:00",
      ended_at: "2026-04-11T11:35:00+08:00",
      duration_sec: 180,
      primary_source: "window_tracker",
      source_confidence: 0.92,
      candidate_scene: "focus_work",
      project_ref: "proj_demo_compare",
      apps: ["Chrome.exe"],
      window_title: "课程回放 - Chrome",
    },
    labels: [
      {
        category_id: "learning",
        label_name: "课程学习",
        confidence: 0.87,
        generated_by: "demo_fixture",
        is_active: true,
      },
    ],
    interventions: [
      {
        intervention_id: "int_demo_001",
        intervention_type: "label_correction",
        actor: "user",
        triggered_at: "2026-04-11T11:36:00+08:00",
        trigger_reason: "从临时浏览改为学习",
        response: null,
        response_payload: {
          replaced_label_id: "lab_demo_006_prev",
        },
      },
    ],
    raw_event_ids: ["evt_demo_009", "evt_demo_010"],
  },
  ses_demo_007: {
    session: {
      session_id: "ses_demo_007",
      started_at: "2026-04-11T11:35:00+08:00",
      ended_at: "2026-04-11T14:05:00+08:00",
      duration_sec: 9000,
      primary_source: "window_tracker",
      source_confidence: 0.97,
      candidate_scene: "focus_work",
      project_ref: "proj_demo_compare",
      apps: ["Code.exe", "WindowsTerminal.exe"],
      window_title: "处理长时段开发任务 - VS Code",
    },
    labels: [
      {
        category_id: "code_development",
        label_name: "代码开发",
        confidence: 0.96,
        generated_by: "demo_fixture",
        is_active: true,
      },
    ],
    interventions: [],
    raw_event_ids: ["evt_demo_011", "evt_demo_012", "evt_demo_013"],
  },
  ses_demo_008: {
    session: {
      session_id: "ses_demo_008",
      started_at: "2026-04-11T14:05:00+08:00",
      ended_at: "2026-04-11T14:06:00+08:00",
      duration_sec: 60,
      primary_source: "window_tracker",
      source_confidence: 0.88,
      candidate_scene: "communication",
      project_ref: "proj_demo_compare",
      apps: ["Weixin.exe"],
      window_title: "确认一下刚发的链接 - 微信",
    },
    labels: [
      {
        category_id: "instant_messaging",
        label_name: "消息回复",
        confidence: 0.79,
        generated_by: "demo_fixture",
        is_active: true,
      },
    ],
    interventions: [],
    raw_event_ids: ["evt_demo_014"],
  },
  ses_demo_009: {
    session: {
      session_id: "ses_demo_009",
      started_at: "2026-04-11T14:06:00+08:00",
      ended_at: "2026-04-11T14:50:00+08:00",
      duration_sec: 2640,
      primary_source: "window_tracker",
      source_confidence: 0.93,
      candidate_scene: "browser",
      project_ref: "proj_demo_compare",
      apps: ["Chrome.exe"],
      window_title: "浏览文档与回顾输出 - Chrome",
    },
    labels: [
      {
        category_id: "browser",
        label_name: "资料查阅",
        confidence: 0.86,
        generated_by: "demo_fixture",
        is_active: true,
      },
    ],
    interventions: [],
    raw_event_ids: ["evt_demo_015", "evt_demo_016"],
  },
};

const HEALTH_FIXTURE = {
  status: "demo",
  db_path: "demo://short-sessions",
  event_count: 16,
  session_count: 9,
  latest_event_at: "2026-04-11T14:50:00+08:00",
  server_time: "2026-04-11T14:50:00+08:00",
};

function cloneDemoValue(value) {
  return JSON.parse(JSON.stringify(value));
}

function matchesDateKey(value) {
  return String(value || "").slice(0, 10) === SHORT_SESSION_DEMO_DATE_KEY;
}

export function isShortSessionsDemo(search = globalThis.location?.search ?? "") {
  const params = new URLSearchParams(String(search || "").replace(/^\?/, ""));
  return params.get("demo") === SHORT_SESSION_DEMO_ID;
}

export function isShortSessionsDemoRange(timeRange = {}) {
  const start = timeRange?.start || "";
  const end = timeRange?.end || "";

  if (!start && !end) {
    return true;
  }

  return (!start || matchesDateKey(start)) && (!end || matchesDateKey(end));
}

export function getShortSessionsDemoData() {
  return cloneDemoValue({
    id: SHORT_SESSION_DEMO_ID,
    dateKey: SHORT_SESSION_DEMO_DATE_KEY,
    sessions: SESSION_FIXTURES,
    stats: STATS_FIXTURES,
    details: DETAIL_FIXTURES,
    health: HEALTH_FIXTURE,
  });
}
