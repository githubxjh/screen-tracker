import assert from "node:assert/strict";

import { deriveCollectorStatus } from "../../ui/js/backend-status.js";
import { buildLocalTokenDialogCopy, LOCAL_TOKEN_PATH, LOCAL_UI_ENTRY_URL } from "../../ui/js/local-auth.js";

export function runLocalAuthTests() {
  const reminderCopy = buildLocalTokenDialogCopy("reminder_settings");
  assert.equal(reminderCopy.title, "保存提醒设置");
  assert.equal(reminderCopy.submitLabel, "保存并继续");
  assert.ok(reminderCopy.description.includes("首次写入授权"));
  assert.ok(reminderCopy.description.includes(LOCAL_TOKEN_PATH));
  assert.ok(reminderCopy.helpItems.some((item) => item.includes("只需在当前浏览器首次输入一次")));
  assert.ok(reminderCopy.helpItems.some((item) => item.includes(LOCAL_UI_ENTRY_URL)));

  const correctionCopy = buildLocalTokenDialogCopy("label_correction");
  assert.equal(correctionCopy.title, "提交标签修正");
  assert.ok(correctionCopy.description.includes("标签修正"));

  const fallbackCopy = buildLocalTokenDialogCopy("unknown_action");
  assert.equal(fallbackCopy.title, "继续写入操作");
  assert.equal(fallbackCopy.submitLabel, "继续");

  const runningStatus = deriveCollectorStatus({
    latest_event_at: "2026-04-19T10:00:00+08:00",
    server_time: "2026-04-19T10:08:00+08:00",
  });
  assert.equal(runningStatus.kind, "running");
  assert.equal(runningStatus.label, "采集中");

  const idleStatus = deriveCollectorStatus({
    latest_event_at: "2026-04-19T09:00:00+08:00",
    server_time: "2026-04-19T10:08:00+08:00",
  });
  assert.equal(idleStatus.kind, "idle");
  assert.equal(idleStatus.label, "采集未运行");

  const unknownStatus = deriveCollectorStatus({
    latest_event_at: null,
    server_time: "2026-04-19T10:08:00+08:00",
  });
  assert.equal(unknownStatus.kind, "unknown");
  assert.equal(unknownStatus.label, "采集状态未知");
}
