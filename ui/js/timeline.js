import {
  clamp,
  formatDuration,
  formatTimeRange,
  getCompactDisplayLabel,
  getCategoryMeta,
  getDisplayLabel,
} from "./utils.js";

const MARKER_THRESHOLD_PX = 24;
const MARKER_SIZE_PX = 34;
const MARKER_GAP_PX = 10;
const MARKER_TOP_OFFSET_PX = 2;
const MARKER_HEIGHT_PX = 18;
const MARKER_BOTTOM_PADDING_PX = 8;
const SLIVER_MIN_PX = 2;
const FULL_LABEL_PADDING_PX = 20;
const COMPACT_LABEL_PADDING_PX = 12;

export const MEDIUM_SEGMENT_STRATEGIES = {
  lane: "lane",
  compact: "compact",
  hybrid: "hybrid",
};

export const DEFAULT_MEDIUM_SEGMENT_STRATEGY = MEDIUM_SEGMENT_STRATEGIES.lane;

export const MEDIUM_SEGMENT_STRATEGY_OPTIONS = [
  {
    id: MEDIUM_SEGMENT_STRATEGIES.lane,
    label: "上方统一标签",
    description: "全文放不下就上移，主轨只保留完整标签。",
  },
  {
    id: MEDIUM_SEGMENT_STRATEGIES.compact,
    label: "条内短标签",
    description: "中段优先留在条内显示短标签，只有极短段上移。",
  },
  {
    id: MEDIUM_SEGMENT_STRATEGIES.hybrid,
    label: "混合均衡",
    description: "拥挤时上移，孤立中段留在条内显示短标签。",
  },
];

function pxToPct(px, totalPx) {
  if (!totalPx) {
    return 0;
  }
  return Number(((px / totalPx) * 100).toFixed(2));
}

function normalizeMediumSegmentStrategy(strategy) {
  if (MEDIUM_SEGMENT_STRATEGY_OPTIONS.some((option) => option.id === strategy)) {
    return strategy;
  }
  return DEFAULT_MEDIUM_SEGMENT_STRATEGY;
}

function estimateCharacterWidthPx(char) {
  if (/[\u3400-\u9fff]/.test(char)) {
    return 10;
  }
  if (/\s/.test(char)) {
    return 3.5;
  }
  if (/[A-Z]/.test(char)) {
    return 7.5;
  }
  if (/[a-z0-9]/.test(char)) {
    return 6.5;
  }
  return 5.5;
}

function estimateLabelWidthPx(label, { paddingPx = FULL_LABEL_PADDING_PX, charWidthScale = 1 } = {}) {
  const safeLabel = String(label || "").trim();
  if (!safeLabel) {
    return 0;
  }

  const textWidthPx = [...safeLabel].reduce(
    (total, char) => total + (estimateCharacterWidthPx(char) * charWidthScale),
    0,
  );

  return Number((paddingPx + textWidthPx).toFixed(2));
}

function resolveCrowdedSessionIds(
  segments,
  { markerSizePx = MARKER_SIZE_PX, gapPx = MARKER_GAP_PX } = {},
) {
  const sorted = [...segments].sort((a, b) => a.centerPx - b.centerPx);
  const crowdedSessionIds = new Set();
  const proximityThresholdPx = markerSizePx + gapPx;

  for (let index = 1; index < sorted.length; index += 1) {
    const previous = sorted[index - 1];
    const current = sorted[index];
    if ((current.centerPx - previous.centerPx) < proximityThresholdPx) {
      crowdedSessionIds.add(previous.sessionId);
      crowdedSessionIds.add(current.sessionId);
    }
  }

  return crowdedSessionIds;
}

function resolveLabelPlacement(segment, strategy, crowdedSessionIds) {
  if (segment.canFitFullLabel) {
    return {
      labelPlacement: "bar-full",
      displayLabel: segment.label,
    };
  }

  if (strategy === MEDIUM_SEGMENT_STRATEGIES.compact && segment.canFitCompactLabel) {
    return {
      labelPlacement: "bar-compact",
      displayLabel: segment.shortLabel,
    };
  }

  if (
    strategy === MEDIUM_SEGMENT_STRATEGIES.hybrid
    && segment.canFitCompactLabel
    && !crowdedSessionIds.has(segment.sessionId)
  ) {
    return {
      labelPlacement: "bar-compact",
      displayLabel: segment.shortLabel,
    };
  }

  return {
    labelPlacement: "marker",
    displayLabel: segment.shortLabel,
  };
}

export function buildMarkerLaneLayout(
  segments,
  trackWidthPx,
  { thresholdPx = MARKER_THRESHOLD_PX, markerSizePx = MARKER_SIZE_PX, gapPx = MARKER_GAP_PX } = {},
) {
  const markers = [];
  const rowAnchors = [];

  const markerCandidates = [...segments]
    .filter((segment) => {
      if (segment.labelPlacement) {
        return segment.labelPlacement === "marker";
      }
      const widthPx = segment.naturalWidthPx ?? ((segment.widthPct / 100) * trackWidthPx);
      return widthPx < thresholdPx;
    })
    .sort((a, b) => a.leftPct - b.leftPct);

  for (const segment of markerCandidates) {
    const centerPx = segment.centerPx ?? (((segment.leftPct + (segment.widthPct / 2)) / 100) * trackWidthPx);
    const centerPct = segment.centerPct ?? Number(((centerPx / trackWidthPx) * 100).toFixed(2));
    if (!Number.isFinite(centerPx)) {
      continue;
    }

    let row = rowAnchors.findIndex((lastCenterPx) => centerPx - lastCenterPx >= markerSizePx + gapPx);
    if (row === -1) {
      row = rowAnchors.length;
    }

    rowAnchors[row] = centerPx;
    markers.push({
      ...segment,
      row,
      shortLabel: segment.displayLabel || segment.shortLabel || getCompactDisplayLabel(segment.label),
      centerPct,
      centerPx: Number(centerPx.toFixed(2)),
    });
  }

  return markers;
}

export function resolveMarkerLaneHeightPx(markers = []) {
  if (!markers.length) {
    return 0;
  }

  const rowCount = Math.max(...markers.map((item) => item.row)) + 1;
  return MARKER_TOP_OFFSET_PX + (rowCount * MARKER_HEIGHT_PX) + ((rowCount - 1) * MARKER_GAP_PX) + MARKER_BOTTOM_PADDING_PX;
}

export function buildTimelineSegments(
  sessions = [],
  dayRange,
  {
    trackWidthPx = 0,
    mediumSegmentStrategy = DEFAULT_MEDIUM_SEGMENT_STRATEGY,
    markerSizePx = MARKER_SIZE_PX,
    gapPx = MARKER_GAP_PX,
  } = {},
) {
  const dayStart = dayRange.startDate.getTime();
  const dayEnd = dayRange.exclusiveEndDate.getTime();
  const totalDuration = dayEnd - dayStart;
  const safeTrackWidthPx = Math.max(Number(trackWidthPx) || 0, 0);
  const strategy = normalizeMediumSegmentStrategy(mediumSegmentStrategy);

  const baseSegments = sessions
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

  const segmentsWithMetrics = baseSegments.map((segment) => {
    const naturalWidthPx = Number((((segment.widthPct / 100) * safeTrackWidthPx)).toFixed(2));
    const shortLabel = getCompactDisplayLabel(segment.label);
    const fullLabelWidthPx = estimateLabelWidthPx(segment.label, {
      paddingPx: FULL_LABEL_PADDING_PX,
      charWidthScale: 1,
    });
    const compactLabelWidthPx = estimateLabelWidthPx(shortLabel, {
      paddingPx: COMPACT_LABEL_PADDING_PX,
      charWidthScale: 0.82,
    });

    return {
      ...segment,
      shortLabel,
      naturalWidthPx,
      centerPct: Number((segment.leftPct + (segment.widthPct / 2)).toFixed(2)),
      centerPx: Number((((segment.leftPct + (segment.widthPct / 2)) / 100) * safeTrackWidthPx).toFixed(2)),
      fullLabelWidthPx,
      compactLabelWidthPx,
      canFitFullLabel: naturalWidthPx >= fullLabelWidthPx,
      canFitCompactLabel: naturalWidthPx >= compactLabelWidthPx,
    };
  });

  const crowdedSessionIds = strategy === MEDIUM_SEGMENT_STRATEGIES.hybrid
    ? resolveCrowdedSessionIds(
      segmentsWithMetrics.filter((segment) => !segment.canFitFullLabel),
      { markerSizePx, gapPx },
    )
    : new Set();

  return segmentsWithMetrics.map((segment) => ({
    ...segment,
    ...resolveLabelPlacement(segment, strategy, crowdedSessionIds),
  }));
}

function createEmptyState(text) {
  const empty = document.createElement("div");
  empty.className = "timeline-empty";
  empty.textContent = text;
  return empty;
}

export function renderTimeline(
  root,
  sessions,
  dayRange,
  {
    selectedSessionId = "",
    onSelect,
    mediumSegmentStrategy = DEFAULT_MEDIUM_SEGMENT_STRATEGY,
  } = {},
) {
  root.innerHTML = "";

  if (!sessions.length) {
    root.append(createEmptyState("当前日期还没有会话数据。"));
    return [];
  }

  const trackWidthPx = Math.max(Math.round(root.getBoundingClientRect().width || 0), 320);
  const segments = buildTimelineSegments(sessions, dayRange, {
    trackWidthPx,
    mediumSegmentStrategy,
  });
  const markers = buildMarkerLaneLayout(segments, trackWidthPx);

  if (markers.length) {
    const markerLane = document.createElement("div");
    markerLane.className = "timeline-marker-lane";
    const laneHeightPx = resolveMarkerLaneHeightPx(markers);
    markerLane.style.height = `${laneHeightPx}px`;

    for (const marker of markers) {
      const markerButton = document.createElement("button");
      markerButton.type = "button";
      markerButton.className = "timeline-marker";
      markerButton.style.left = `${marker.centerPct}%`;
      const topPx = MARKER_TOP_OFFSET_PX + (marker.row * (MARKER_HEIGHT_PX + MARKER_GAP_PX));
      markerButton.style.top = `${topPx}px`;
      markerButton.style.setProperty("--connector-height", `${Math.max(laneHeightPx - topPx - MARKER_HEIGHT_PX, 8)}px`);
      markerButton.style.background = marker.color;
      markerButton.title = marker.tooltip;
      markerButton.setAttribute("aria-label", marker.tooltip);
      markerButton.addEventListener("click", () => onSelect?.(marker.sessionId));
      if (marker.sessionId === selectedSessionId) {
        markerButton.classList.add("is-selected");
      }

      const markerText = document.createElement("span");
      markerText.textContent = marker.shortLabel;
      markerButton.append(markerText);
      markerLane.append(markerButton);
    }

    root.append(markerLane);
  }

  const track = document.createElement("div");
  track.className = "timeline-track";

  for (const segment of segments) {
    const isMarkerOnly = segment.labelPlacement === "marker";
    const button = document.createElement("button");
    button.type = "button";
    button.className = "timeline-segment";
    button.dataset.labelPlacement = segment.labelPlacement;
    if (segment.sessionId === selectedSessionId) {
      button.classList.add("is-selected");
    }
    if (isMarkerOnly) {
      button.classList.add("is-sliver");
    }
    if (segment.labelPlacement === "bar-compact") {
      button.classList.add("is-compact-label");
    }
    button.style.left = `${segment.leftPct}%`;
    button.style.width = `${Math.max(segment.widthPct, pxToPct(isMarkerOnly ? SLIVER_MIN_PX : segment.naturalWidthPx, trackWidthPx))}%`;
    button.style.background = segment.color;
    button.title = segment.tooltip;
    button.setAttribute("aria-label", segment.tooltip);
    button.addEventListener("click", () => onSelect?.(segment.sessionId));

    const text = document.createElement("span");
    text.className = "timeline-segment-label";
    text.textContent = isMarkerOnly ? "" : segment.displayLabel;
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
