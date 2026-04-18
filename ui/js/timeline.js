import {
  clamp,
  formatDuration,
  formatTimeRange,
  getCategoryMeta,
  getDisplayLabel,
} from "./utils.js";

export function buildTimelineSegments(sessions = [], dayRange) {
  const dayStart = dayRange.startDate.getTime();
  const dayEnd = dayRange.exclusiveEndDate.getTime();
  const totalDuration = dayEnd - dayStart;

  return sessions
    .map((session) => {
      const sessionStart = new Date(session.started_at).getTime();
      const sessionEnd = new Date(session.ended_at).getTime();
      const clampedStart = clamp(sessionStart, dayStart, dayEnd);
      const clampedEnd = clamp(sessionEnd, dayStart, dayEnd);
      const duration = Math.max(0, clampedEnd - clampedStart);
      const category = session.category || "unknown";
      const meta = getCategoryMeta(category);

      return {
        sessionId: session.session_id,
        category,
        label: getDisplayLabel(session),
        color: meta.accent,
        leftPct: Number((((clampedStart - dayStart) / totalDuration) * 100).toFixed(2)),
        widthPct: Number(((duration / totalDuration) * 100).toFixed(2)),
        tooltip: `${formatTimeRange(session.started_at, session.ended_at)} · ${getDisplayLabel(session)} · ${formatDuration(session.duration_sec)}`,
      };
    })
    .filter((segment) => segment.widthPct >= 0);
}

function createEmptyState(text) {
  const empty = document.createElement("div");
  empty.className = "timeline-empty";
  empty.textContent = text;
  return empty;
}

export function renderTimeline(root, sessions, dayRange, { selectedSessionId = "", onSelect } = {}) {
  root.innerHTML = "";

  if (!sessions.length) {
    root.append(createEmptyState("当前日期还没有会话数据。"));
    return [];
  }

  const segments = buildTimelineSegments(sessions, dayRange);
  const track = document.createElement("div");
  track.className = "timeline-track";

  for (const segment of segments) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "timeline-segment";
    if (segment.sessionId === selectedSessionId) {
      button.classList.add("is-selected");
    }
    button.style.left = `${segment.leftPct}%`;
    button.style.width = `${Math.max(segment.widthPct, 0.9)}%`;
    button.style.background = segment.color;
    button.title = segment.tooltip;
    button.setAttribute("aria-label", segment.tooltip);
    button.addEventListener("click", () => onSelect?.(segment.sessionId));

    const text = document.createElement("span");
    text.className = "timeline-segment-label";
    text.textContent = segment.label;
    button.append(text);

    track.append(button);
  }

  const axis = document.createElement("div");
  axis.className = "timeline-axis";
  for (const time of ["00:00", "06:00", "12:00", "18:00", "24:00"]) {
    const label = document.createElement("span");
    label.textContent = time;
    axis.append(label);
  }

  root.append(track, axis);
  return segments;
}
