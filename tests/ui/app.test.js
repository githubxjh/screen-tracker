import assert from "node:assert/strict";

import { deriveCollectorStatus } from "../../ui/js/backend-status.js";
import {
  buildLocalTokenDialogCopy,
  LOCAL_TOKEN_PATH,
  LOCAL_UI_ENTRY_URL,
} from "../../ui/js/local-auth.js";

export function runLocalAuthTests() {
  const reminderSettingsCopy = buildLocalTokenDialogCopy("reminder_settings");
  assert.equal(reminderSettingsCopy.title, "保存提醒设置");
  assert.equal(reminderSettingsCopy.submitLabel, "保存并继续");
  assert.ok(reminderSettingsCopy.description.includes(LOCAL_TOKEN_PATH));
  assert.ok(
    reminderSettingsCopy.helpItems.some((item) => item.includes("只需在当前浏览器首次输入一次")),
  );
  assert.ok(
    reminderSettingsCopy.helpItems.some((item) => item.includes(LOCAL_UI_ENTRY_URL)),
  );

  const labelCorrectionCopy = buildLocalTokenDialogCopy("label_correction");
  assert.equal(labelCorrectionCopy.title, "提交标签修正");
  assert.equal(labelCorrectionCopy.submitLabel, "提交并继续");

  const reminderDebugCopy = buildLocalTokenDialogCopy("reminder_debug");
  assert.equal(reminderDebugCopy.title, "触发调试提醒");
  assert.equal(reminderDebugCopy.submitLabel, "触发并继续");
  assert.ok(reminderDebugCopy.description.includes(LOCAL_TOKEN_PATH));

  const aiSettingsCopy = buildLocalTokenDialogCopy("ai_perception_settings");
  assert.equal(aiSettingsCopy.title, "保存 AI 感知设置");
  assert.equal(aiSettingsCopy.submitLabel, "保存并继续");
  assert.ok(aiSettingsCopy.description.includes(LOCAL_TOKEN_PATH));

  const aiConsentCopy = buildLocalTokenDialogCopy("ai_perception_consent");
  assert.equal(aiConsentCopy.title, "确认云端 AI 授权");
  assert.equal(aiConsentCopy.submitLabel, "确认并继续");
  assert.ok(aiConsentCopy.description.includes(LOCAL_TOKEN_PATH));

  const aiPreviewCopy = buildLocalTokenDialogCopy("ai_perception_preview");
  assert.equal(aiPreviewCopy.title, "预览 AI 感知出站");
  assert.equal(aiPreviewCopy.submitLabel, "预览并继续");
  assert.ok(aiPreviewCopy.description.includes(LOCAL_TOKEN_PATH));

  const fallbackCopy = buildLocalTokenDialogCopy("unknown_action");
  assert.equal(fallbackCopy.title, "继续写入操作");
  assert.equal(fallbackCopy.submitLabel, "继续");
  assert.ok(fallbackCopy.description.includes(LOCAL_TOKEN_PATH));
  assert.equal(fallbackCopy.fieldLabel, "本地 Token");

  const unknownStatus = deriveCollectorStatus(null);
  assert.equal(unknownStatus.kind, "unknown");
  assert.equal(unknownStatus.className, "status-pill is-unknown");

  const idleStatus = deriveCollectorStatus({ daemon_running: false });
  assert.equal(idleStatus.kind, "idle");
  assert.equal(idleStatus.className, "status-pill is-idle");

  const runningStatus = deriveCollectorStatus({
    daemon_running: true,
    is_collecting: true,
    shutdown_requested: false,
  });
  assert.equal(runningStatus.kind, "running");
  assert.equal(runningStatus.className, "status-pill is-running");

  const pausedStatus = deriveCollectorStatus({
    daemon_running: true,
    is_collecting: false,
    shutdown_requested: false,
  });
  assert.equal(pausedStatus.kind, "paused");
  assert.equal(pausedStatus.className, "status-pill is-idle");

  const shuttingDownStatus = deriveCollectorStatus({
    daemon_running: true,
    is_collecting: false,
    shutdown_requested: true,
  });
  assert.equal(shuttingDownStatus.kind, "unknown");
  assert.equal(shuttingDownStatus.className, "status-pill is-unknown");
}
