import {
  SHORT_SESSION_DEMO_DATE_KEY,
  getShortSessionsDemoData,
  isShortSessionsDemo,
  isShortSessionsDemoRange,
} from "./demo-short-sessions.js";
import { TOKEN_STORAGE_KEY } from "./utils.js";

function clonePayload(value) {
  return JSON.parse(JSON.stringify(value));
}

const DEFAULT_REMINDER_CONFIG = {
  active_level: "standard",
  levels: {
    loose: {
      drift_reminder: { enabled: true, threshold_sec: 3600, cooldown_sec: 3600, target_categories: ["entertainment"] },
      continue_tracking: { enabled: true, threshold_sec: 10800, cooldown_sec: 10800, target_categories: ["work"] },
      project_assign_prompt: { enabled: true, threshold_sec: 7200, cooldown_sec: 86400 },
    },
    standard: {
      drift_reminder: { enabled: true, threshold_sec: 1800, cooldown_sec: 3600, target_categories: ["entertainment"] },
      continue_tracking: { enabled: true, threshold_sec: 7200, cooldown_sec: 7200, target_categories: ["work"] },
      project_assign_prompt: { enabled: true, threshold_sec: 3600, cooldown_sec: 86400 },
    },
    strict: {
      drift_reminder: { enabled: true, threshold_sec: 900, cooldown_sec: 1800, target_categories: ["entertainment"] },
      continue_tracking: { enabled: true, threshold_sec: 3600, cooldown_sec: 3600, target_categories: ["work"] },
      project_assign_prompt: { enabled: true, threshold_sec: 1800, cooldown_sec: 86400 },
    },
  },
};

export class ApiError extends Error {
  constructor(message, { code = "UNKNOWN_ERROR", status = 0, payload = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.payload = payload;
  }
}

export function resolveApiBaseUrl(locationLike = globalThis.location ?? {}) {
  const protocol = locationLike.protocol || "";
  const origin = locationLike.origin || "";

  if (protocol === "file:" || !origin || origin === "null") {
    return "http://127.0.0.1:5000";
  }
  return origin.replace(/\/+$/, "");
}

export function resolveRuntimeMode(locationLike = globalThis.location ?? {}) {
  const demoId = isShortSessionsDemo(locationLike.search || "") ? "short-sessions" : "";
  return {
    isDemo: Boolean(demoId),
    demoId,
    demoDateKey: demoId ? SHORT_SESSION_DEMO_DATE_KEY : "",
  };
}

export class ScreenTrackerApi {
  constructor({
    baseUrl = resolveApiBaseUrl(),
    fetchImpl = (...args) => globalThis.fetch(...args),
    storage = globalThis.localStorage ?? null,
  } = {}) {
    this.baseUrl = baseUrl.replace(/\/+$/, "");
    this.fetchImpl = fetchImpl;
    this.storage = storage;
  }

  getToken() {
    return this.storage?.getItem(TOKEN_STORAGE_KEY) || "";
  }

  setToken(token) {
    const safeToken = String(token || "").trim();
    if (safeToken && this.storage) {
      this.storage.setItem(TOKEN_STORAGE_KEY, safeToken);
    }
    return safeToken;
  }

  clearToken() {
    this.storage?.removeItem(TOKEN_STORAGE_KEY);
  }

  async health() {
    return this.request("/health", { method: "GET" });
  }

  async getCollectorStatus() {
    return this.request("/mcp/collector/status", { method: "GET" });
  }

  async startCollector(startDaemon, token = "") {
    const bearerToken = String(token || this.getToken()).trim();
    if (!bearerToken) {
      throw new ApiError("需要本地 Token 以操作守护进程。", { code: "TOKEN_REQUIRED", status: 401 });
    }
    return this.request("/mcp/collector/start", {
      method: "POST",
      headers: { Authorization: `Bearer ${bearerToken}` },
      body: { options: { start_daemon: startDaemon } }
    });
  }

  async stopCollector(shutdownDaemon, token = "") {
    const bearerToken = String(token || this.getToken()).trim();
    if (!bearerToken) {
      throw new ApiError("需要本地 Token 以操作守护进程。", { code: "TOKEN_REQUIRED", status: 401 });
    }
    return this.request("/mcp/collector/stop", {
      method: "POST",
      headers: { Authorization: `Bearer ${bearerToken}` },
      body: { options: { shutdown_daemon: shutdownDaemon } }
    });
  }

  async listSessions(timeRange) {
    return this.request("/mcp/sessions/list", {
      method: "POST",
      body: { time_range: { start: timeRange.start, end: timeRange.end } },
    });
  }

  async getStats(timeRange, { groupBy = "category", topN = null } = {}) {
    const body = {
      time_range: { start: timeRange.start, end: timeRange.end },
      group_by: groupBy,
    };
    if (topN) {
      body.top_n = topN;
    }
    return this.request("/mcp/stats", { method: "POST", body });
  }

  async getSessionDetail(sessionId) {
    return this.request("/mcp/sessions/detail", {
      method: "POST",
      body: { session_id: sessionId },
    });
  }

  async updateSessionLabels(sessionId, changes, token = "") {
    const bearerToken = String(token || this.getToken()).trim();
    if (!bearerToken) {
      throw new ApiError("需要本地 Token 才能修改标签。请从 data/.local_token 复制后重试。", {
        code: "TOKEN_REQUIRED",
        status: 401,
      });
    }

    return this.request("/mcp/sessions/update_labels", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${bearerToken}`,
      },
      body: {
        session_id: sessionId,
        changes,
        actor: "user",
      },
    });
  }

  async listInterventions(filters = {}) {
    return this.request("/mcp/interventions/list", {
      method: "POST",
      body: { filters },
    });
  }

  async respondToIntervention(interventionId, responseValue, token = "") {
    const bearerToken = String(token || this.getToken()).trim();
    if (!bearerToken) {
      throw new ApiError("需要本地 Token 才能响应提醒。", {
        code: "TOKEN_REQUIRED",
        status: 401,
      });
    }

    return this.request("/mcp/interventions/respond", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${bearerToken}`,
      },
      body: {
        intervention_id: interventionId,
        response: responseValue,
      },
    });
  }

  async getReminderConfig() {
    return this.request("/mcp/reminders/config", {
      method: "GET",
    });
  }

  async updateReminderConfig(activeLevel, token = "") {
    const bearerToken = String(token || this.getToken()).trim();
    if (!bearerToken) {
      throw new ApiError("需要本地 Token 才能修改提醒设置。", {
        code: "TOKEN_REQUIRED",
        status: 401,
      });
    }

    return this.request("/mcp/reminders/config", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${bearerToken}`,
      },
      body: {
        active_level: activeLevel,
      },
    });
  }

  async triggerReminderDebug(payload, token = "") {
    const bearerToken = String(token || this.getToken()).trim();
    if (!bearerToken) {
      throw new ApiError("需要本地 Token 才能触发提醒调试。", {
        code: "TOKEN_REQUIRED",
        status: 401,
      });
    }

    return this.request("/mcp/reminders/debug/trigger", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${bearerToken}`,
      },
      body: payload,
    });
  }

  async request(path, { method = "GET", headers = {}, body } = {}) {
    const requestHeaders = { ...headers };
    if (body !== undefined) {
      requestHeaders["Content-Type"] = "application/json";
    }

    let response;
    try {
      response = await this.fetchImpl(`${this.baseUrl}${path}`, {
        method,
        headers: requestHeaders,
        body: body !== undefined ? JSON.stringify(body) : undefined,
      });
    } catch (error) {
      throw new ApiError(
        "无法连接到本地后端。请先启动 src/mcp_server.py，并通过 http://127.0.0.1:5000/ui/index.html 打开页面。",
        {
          code: "NETWORK_ERROR",
          payload: error,
        },
      );
    }

    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }

    if (!response.ok) {
      if (payload?.error) {
        throw new ApiError(payload.error.message, {
          code: payload.error.code,
          status: response.status,
          payload,
        });
      }
      throw new ApiError(`请求失败 (${response.status})`, {
        code: "HTTP_ERROR",
        status: response.status,
        payload,
      });
    }

    return payload;
  }
}

export class DemoScreenTrackerApi {
  constructor({
    demoData = getShortSessionsDemoData(),
    storage = globalThis.localStorage ?? null,
  } = {}) {
    this.demoData = clonePayload(demoData);
    this.storage = storage;
  }

  getToken() {
    return this.storage?.getItem(TOKEN_STORAGE_KEY) || "";
  }

  setToken(token) {
    const safeToken = String(token || "").trim();
    if (safeToken && this.storage) {
      this.storage.setItem(TOKEN_STORAGE_KEY, safeToken);
    }
    return safeToken;
  }

  clearToken() {
    this.storage?.removeItem(TOKEN_STORAGE_KEY);
  }

  async health() {
    return clonePayload(this.demoData.health);
  }

  async getCollectorStatus() {
    return { daemon_running: false, is_collecting: false, shutdown_requested: false };
  }

  async startCollector() {
    throw new ApiError("演示模式不支持", { status: 403, code: "WRITE_DISABLED" });
  }

  async stopCollector() {
    throw new ApiError("演示模式不支持", { status: 403, code: "WRITE_DISABLED" });
  }

  async listSessions(timeRange) {
    if (!isShortSessionsDemoRange(timeRange)) {
      return { items: [], total: 0 };
    }

    return {
      items: clonePayload(this.demoData.sessions),
      total: this.demoData.sessions.length,
    };
  }

  async getStats(timeRange) {
    if (!isShortSessionsDemoRange(timeRange)) {
      return { items: [], total: 0 };
    }

    return {
      items: clonePayload(this.demoData.stats),
      total: this.demoData.stats.length,
    };
  }

  async getSessionDetail(sessionId) {
    const detail = this.demoData.details?.[sessionId];
    if (!detail) {
      throw new ApiError("演示数据中不存在该会话。", {
        code: "SESSION_NOT_FOUND",
        status: 404,
      });
    }

    return clonePayload(detail);
  }

  async updateSessionLabels() {
    throw new ApiError("演示模式不支持写入标签修正。", {
      code: "WRITE_DISABLED",
      status: 403,
    });
  }

  async listInterventions() {
    return { items: [], total: 0 };
  }

  async respondToIntervention() {
    throw new ApiError("演示模式不支持此操作。", {
      code: "WRITE_DISABLED",
      status: 403,
    });
  }

  async getReminderConfig() {
    return clonePayload(DEFAULT_REMINDER_CONFIG);
  }

  async updateReminderConfig() {
    throw new ApiError("演示模式不支持修改提醒设置。", {
      code: "WRITE_DISABLED",
      status: 403,
    });
  }
  async triggerReminderDebug() {
    throw new ApiError("演示模式不支持调试提醒。", {
      code: "WRITE_DISABLED",
      status: 403,
    });
  }
}

export function createScreenTrackerApi({
  locationLike = globalThis.location ?? {},
  ...options
} = {}) {
  const runtimeMode = resolveRuntimeMode(locationLike);

  if (runtimeMode.isDemo) {
    return new DemoScreenTrackerApi(options);
  }

  return new ScreenTrackerApi({
    ...options,
    baseUrl: options.baseUrl || resolveApiBaseUrl(locationLike),
  });
}
