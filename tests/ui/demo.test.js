import assert from "node:assert/strict";

import {
  DemoScreenTrackerApi,
  createScreenTrackerApi,
  resolveRuntimeMode,
} from "../../ui/js/api.js";
import {
  SHORT_SESSION_DEMO_DATE_KEY,
  getShortSessionsDemoData,
  isShortSessionsDemo,
} from "../../ui/js/demo-short-sessions.js";

export async function runDemoTests() {
  assert.equal(SHORT_SESSION_DEMO_DATE_KEY, "2026-04-11");
  assert.equal(isShortSessionsDemo("?demo=short-sessions"), true);
  assert.equal(isShortSessionsDemo("?demo=other"), false);

  const runtime = resolveRuntimeMode({ search: "?demo=short-sessions" });
  assert.equal(runtime.isDemo, true);
  assert.equal(runtime.demoId, "short-sessions");

  const demoData = getShortSessionsDemoData();
  assert.ok(demoData.sessions.length >= 8);
  assert.ok(demoData.stats.length >= 3);
  assert.equal(
    demoData.details[demoData.sessions[0].session_id].session.session_id,
    demoData.sessions[0].session_id,
  );

  const api = createScreenTrackerApi({
    locationLike: {
      protocol: "http:",
      origin: "http://127.0.0.1:5003",
      search: "?demo=short-sessions",
    },
  });

  assert.ok(api instanceof DemoScreenTrackerApi);

  const health = await api.health();
  assert.equal(health.status, "demo");

  const sessionsPayload = await api.listSessions({
    start: `${SHORT_SESSION_DEMO_DATE_KEY}T00:00:00`,
    end: `${SHORT_SESSION_DEMO_DATE_KEY}T23:59:59`,
  });
  assert.equal(sessionsPayload.total, demoData.sessions.length);

  const emptyPayload = await api.listSessions({
    start: "2026-04-10T00:00:00",
    end: "2026-04-10T23:59:59",
  });
  assert.equal(emptyPayload.total, 0);

  const detail = await api.getSessionDetail(demoData.sessions[1].session_id);
  assert.equal(detail.session.session_id, demoData.sessions[1].session_id);

  await assert.rejects(
    () => api.updateSessionLabels("ses_demo_000", {}, ""),
    /演示模式/,
  );
}
