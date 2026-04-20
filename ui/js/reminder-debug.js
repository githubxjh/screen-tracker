import { formatDuration, formatTimeRange, getDisplayLabel } from "./utils.js";

export const REMINDER_DEBUG_TYPES = [
  {
    id: "drift_reminder",
    label: "娱乐偏航提醒",
    description: "会同时尝试触发系统 Toast 和页面提醒卡片。",
    defaultSendToast: true,
  },
];

export function shouldShowReminderDebugLab(runtimeMode = {}) {
  return !Boolean(runtimeMode?.isDemo);
}

export function getReminderDebugTypeOptions() {
  return REMINDER_DEBUG_TYPES.map((item) => ({ ...item }));
}

export function buildReminderDebugSessionOptions(sessions = []) {
  return sessions.map((session) => ({
    value: session.session_id,
    label: `${getDisplayLabel(session)} · ${formatTimeRange(session.started_at, session.ended_at)} · ${formatDuration(session.duration_sec)}`,
  }));
}

export function buildReminderDebugRequest({
  sessionId,
  interventionType,
  triggerReason = "",
  sendToast = false,
} = {}) {
  return {
    session_id: sessionId,
    intervention_type: interventionType,
    trigger_reason: String(triggerReason || "").trim(),
    send_toast: Boolean(sendToast),
  };
}
