import assert from "node:assert/strict";

import {
  buildReminderDebugRequest,
  buildReminderDebugSessionOptions,
  getReminderDebugTypeOptions,
  shouldShowReminderDebugLab,
} from "../../ui/js/reminder-debug.js";

export function runReminderDebugTests() {
  assert.equal(shouldShowReminderDebugLab({ isDemo: false }), true);
  assert.equal(shouldShowReminderDebugLab({ isDemo: true }), false);
  assert.deepEqual(
    getReminderDebugTypeOptions().map((item) => item.id),
    ["drift_reminder"],
  );

  const options = buildReminderDebugSessionOptions([
    {
      session_id: "ses_001",
      started_at: "2026-04-20T09:00:00+08:00",
      ended_at: "2026-04-20T10:00:00+08:00",
      duration_sec: 3600,
      label: "代码开发",
      category: "code_development",
    },
    {
      session_id: "ses_002",
      started_at: "2026-04-20T10:00:00+08:00",
      ended_at: "2026-04-20T10:15:00+08:00",
      duration_sec: 900,
      label: "学习",
      category: "learning",
    },
  ]);

  assert.equal(options.length, 2);
  assert.equal(options[0].value, "ses_001");
  assert.ok(options[0].label.includes("代码开发"));
  assert.ok(options[0].label.includes("09:00 - 10:00"));

  const request = buildReminderDebugRequest({
    sessionId: "ses_001",
    interventionType: "drift_reminder",
    triggerReason: "调试触发：验证轻提醒视觉效果",
    sendToast: true,
  });

  assert.deepEqual(request, {
    session_id: "ses_001",
    intervention_type: "drift_reminder",
    trigger_reason: "调试触发：验证轻提醒视觉效果",
    send_toast: true,
  });
}
