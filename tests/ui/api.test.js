import assert from "node:assert/strict";

import { DemoScreenTrackerApi, ScreenTrackerApi, resolveApiBaseUrl } from "../../ui/js/api.js";

function createStorage(initialToken = "") {
  const store = new Map();
  if (initialToken) {
    store.set("screen-tracker.local-token", initialToken);
  }

  return {
    getItem(key) {
      return store.has(key) ? store.get(key) : null;
    },
    setItem(key, value) {
      store.set(key, value);
    },
    removeItem(key) {
      store.delete(key);
    },
  };
}

export function runApiTests() {
  const baseUrl = resolveApiBaseUrl({ protocol: "file:", origin: "null" });
  assert.equal(baseUrl, "http://127.0.0.1:5000");
}

export async function runReminderConfigApiTests() {
  const capturedRequests = [];
  const storage = createStorage("test-token");
  const api = new ScreenTrackerApi({
    baseUrl: "http://127.0.0.1:5000",
    storage,
    fetchImpl: async (url, options) => {
      capturedRequests.push({ url, options });
      return {
        ok: true,
        status: 200,
        json: async () => ({ active_level: "strict", levels: { strict: {} } }),
      };
    },
  });

  const readResult = await api.getReminderConfig();
  assert.equal(readResult.active_level, "strict");
  assert.equal(capturedRequests[0].url, "http://127.0.0.1:5000/mcp/reminders/config");
  assert.equal(capturedRequests[0].options.method, "GET");

  const writeResult = await api.updateReminderConfig("strict");
  assert.equal(writeResult.active_level, "strict");
  assert.equal(capturedRequests[1].url, "http://127.0.0.1:5000/mcp/reminders/config");
  assert.equal(capturedRequests[1].options.method, "POST");
  assert.equal(capturedRequests[1].options.headers.Authorization, "Bearer test-token");
  assert.deepEqual(JSON.parse(capturedRequests[1].options.body), { active_level: "strict" });

  const demoApi = new DemoScreenTrackerApi({ storage });
  const demoConfig = await demoApi.getReminderConfig();
  assert.equal("continue_tracking" in demoConfig.levels.standard, false);
}

export async function runApiMutationTests() {
  let capturedRequest = null;
  const storage = createStorage("test-token");
  const api = new ScreenTrackerApi({
    baseUrl: "http://127.0.0.1:5000",
    storage,
    fetchImpl: async (url, options) => {
      capturedRequest = { url, options };
      return {
        ok: true,
        status: 200,
        json: async () => ({ updated: true }),
      };
    },
  });

  const result = await api.updateSessionLabels("ses_20260411_010", {
    replace_category: "learning",
    replace_label: "学习",
    reason: "用户手动修正",
  });

  assert.deepEqual(result, { updated: true });
  assert.equal(capturedRequest.url, "http://127.0.0.1:5000/mcp/sessions/update_labels");
  assert.equal(capturedRequest.options.method, "POST");
  assert.equal(capturedRequest.options.headers.Authorization, "Bearer test-token");

  const body = JSON.parse(capturedRequest.options.body);
  assert.equal(body.session_id, "ses_20260411_010");
  assert.equal(body.actor, "user");
  assert.equal(body.changes.replace_category, "learning");

  const debugResult = await api.triggerReminderDebug({
    session_id: "ses_20260411_010",
    intervention_type: "drift_reminder",
    trigger_reason: "调试触发：验证轻提醒视觉效果",
    send_toast: true,
  });

  assert.deepEqual(debugResult, { updated: true });
  assert.equal(capturedRequest.url, "http://127.0.0.1:5000/mcp/reminders/debug/trigger");
  assert.equal(capturedRequest.options.method, "POST");
  assert.equal(capturedRequest.options.headers.Authorization, "Bearer test-token");

  const debugBody = JSON.parse(capturedRequest.options.body);
  assert.equal(debugBody.session_id, "ses_20260411_010");
  assert.equal(debugBody.intervention_type, "drift_reminder");
  assert.equal(debugBody.trigger_reason, "调试触发：验证轻提醒视觉效果");
  assert.equal(debugBody.send_toast, true);
}

export async function runAiPerceptionApiTests() {
  const capturedRequests = [];
  const storage = createStorage("test-token");
  const api = new ScreenTrackerApi({
    baseUrl: "http://127.0.0.1:5000",
    storage,
    fetchImpl: async (url, options) => {
      capturedRequests.push({ url, options });

      if (url.endsWith("/mcp/ai-perception/settings") && options.method === "GET") {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            cloud_enabled: false,
            selected_provider_id: "official_cloud",
            selected_tier: "layer_1",
            providers: [{ provider_id: "official_cloud", is_official: true, available: true }],
          }),
        };
      }

      if (url.endsWith("/mcp/ai-perception/consents")) {
        return {
          ok: true,
          status: 200,
          json: async () => ({ items: [], total: 0 }),
        };
      }

      if (url.endsWith("/mcp/ai-perception/audit")) {
        return {
          ok: true,
          status: 200,
          json: async () => ({ items: [], total: 0 }),
        };
      }

      return {
        ok: true,
        status: 200,
        json: async () => ({ updated: true, accepted: true, allowed: true }),
      };
    },
  });

  const settings = await api.getAiPerceptionSettings();
  assert.equal(settings.selected_provider_id, "official_cloud");
  assert.equal(capturedRequests[0].url, "http://127.0.0.1:5000/mcp/ai-perception/settings");
  assert.equal(capturedRequests[0].options.method, "GET");

  const updated = await api.updateAiPerceptionSettings({
    cloud_enabled: true,
    selected_provider_id: "official_cloud",
    selected_tier: "layer_3",
    context_enabled: true,
  });
  assert.equal(updated.updated, true);
  assert.equal(capturedRequests[1].url, "http://127.0.0.1:5000/mcp/ai-perception/settings");
  assert.equal(capturedRequests[1].options.method, "POST");
  assert.equal(capturedRequests[1].options.headers.Authorization, "Bearer test-token");

  const settingsBody = JSON.parse(capturedRequests[1].options.body);
  assert.equal(settingsBody.selected_provider_id, "official_cloud");
  assert.equal(settingsBody.selected_tier, "layer_3");
  assert.equal(settingsBody.context_enabled, true);

  const consent = await api.submitAiPerceptionConsent({
    provider_id: "official_cloud",
    tier: "layer_3",
    context_enabled: true,
    confirmations: {
      field_scope: true,
      provider_boundary: true,
      retention_boundary: true,
    },
  });
  assert.equal(consent.accepted, true);
  assert.equal(capturedRequests[2].url, "http://127.0.0.1:5000/mcp/ai-perception/consent");

  const consentBody = JSON.parse(capturedRequests[2].options.body);
  assert.equal(consentBody.provider_id, "official_cloud");
  assert.equal(consentBody.tier, "layer_3");
  assert.equal(consentBody.context_enabled, true);

  const preview = await api.previewAiPerception("ses_20300420_preview");
  assert.equal(preview.allowed, true);
  assert.equal(capturedRequests[3].url, "http://127.0.0.1:5000/mcp/ai-perception/preview");
  assert.equal(capturedRequests[3].options.headers.Authorization, "Bearer test-token");

  const previewBody = JSON.parse(capturedRequests[3].options.body);
  assert.equal(previewBody.session_id, "ses_20300420_preview");

  const consents = await api.getAiPerceptionConsents();
  assert.deepEqual(consents, { items: [], total: 0 });
  assert.equal(capturedRequests[4].url, "http://127.0.0.1:5000/mcp/ai-perception/consents");
  assert.equal(capturedRequests[4].options.method, "GET");

  const audit = await api.getAiPerceptionAudit();
  assert.deepEqual(audit, { items: [], total: 0 });
  assert.equal(capturedRequests[5].url, "http://127.0.0.1:5000/mcp/ai-perception/audit");

  const demoApi = new DemoScreenTrackerApi({ storage });
  const demoSettings = await demoApi.getAiPerceptionSettings();
  assert.equal(demoSettings.selected_provider_id, "official_cloud");
}
