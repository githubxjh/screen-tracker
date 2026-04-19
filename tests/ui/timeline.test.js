import assert from "node:assert/strict";

import {
  buildMarkerLaneLayout,
  resolveMarkerLaneHeightPx,
  buildTimelineSegments,
} from "../../ui/js/timeline.js";
import {
  formatDuration,
  getCompactDisplayLabel,
  getAppDisplayMeta,
  getDayRange,
  getDisplayLabel,
  normalizeDisplayLabel,
} from "../../ui/js/utils.js";

export function runTimelineTests() {
  const dayRange = getDayRange("2026-04-11");
  const segments = buildTimelineSegments(
    [
      {
        session_id: "ses_1",
        started_at: "2026-04-11T06:00:00",
        ended_at: "2026-04-11T09:00:00",
        duration_sec: 10800,
        category: "learning",
        label: "学习",
      },
      {
        session_id: "ses_2",
        started_at: "2026-04-11T12:00:00",
        ended_at: "2026-04-11T13:30:00",
        duration_sec: 5400,
        category: null,
        label: null,
      },
    ],
    dayRange,
  );

  assert.equal(segments.length, 2);
  assert.equal(segments[0].leftPct, 25);
  assert.equal(segments[0].widthPct, 12.5);
  assert.equal(segments[0].category, "learning");
  assert.equal(segments[1].category, "unknown");
  assert.equal(segments[1].widthPct, 6.25);

  const markers = buildMarkerLaneLayout(
    [
      { sessionId: "a", leftPct: 10, widthPct: 0.2, label: "短会话A" },
      { sessionId: "b", leftPct: 10.9, widthPct: 0.2, label: "短会话B" },
      { sessionId: "c", leftPct: 11.6, widthPct: 0.2, label: "短会话C" },
      { sessionId: "d", leftPct: 20, widthPct: 0.2, label: "短会话D" },
      { sessionId: "e", leftPct: 30, widthPct: 5, label: "长会话" },
    ],
    1000,
  );

  assert.deepEqual(
    markers.map((item) => [item.sessionId, item.row]),
    [["a", 0], ["b", 1], ["c", 2], ["d", 0]],
  );
  assert.equal(markers[0].shortLabel, "短会");
  assert.ok(resolveMarkerLaneHeightPx(markers) > 70);

  const fullFitSegments = buildTimelineSegments(
    [
      {
        session_id: "ses_full",
        started_at: "2026-04-11T09:00:00",
        ended_at: "2026-04-11T12:00:00",
        duration_sec: 10800,
        category: "code_development",
        label: "代码开发",
      },
    ],
    dayRange,
    { trackWidthPx: 1000, mediumSegmentStrategy: "lane" },
  );
  assert.equal(fullFitSegments[0].labelPlacement, "bar-full");
  assert.equal(fullFitSegments[0].displayLabel, "代码开发");

  const laneSegments = buildTimelineSegments(
    [
      {
        session_id: "ses_lane",
        started_at: "2026-04-11T07:00:00",
        ended_at: "2026-04-11T07:50:00",
        duration_sec: 3000,
        category: "code_development",
        label: "代码开发",
      },
    ],
    dayRange,
    { trackWidthPx: 1000, mediumSegmentStrategy: "lane" },
  );
  assert.equal(laneSegments[0].labelPlacement, "marker");
  assert.equal(laneSegments[0].displayLabel, "代码");
  assert.equal(buildMarkerLaneLayout(laneSegments, 1000).length, 1);

  const compactSegments = buildTimelineSegments(
    [
      {
        session_id: "ses_compact",
        started_at: "2026-04-11T10:00:00",
        ended_at: "2026-04-11T10:50:00",
        duration_sec: 3000,
        category: "code_development",
        label: "代码开发",
      },
    ],
    dayRange,
    { trackWidthPx: 1000, mediumSegmentStrategy: "compact" },
  );
  assert.equal(compactSegments[0].labelPlacement, "bar-compact");
  assert.equal(compactSegments[0].displayLabel, "代码");
  assert.equal(buildMarkerLaneLayout(compactSegments, 1000).length, 0);

  const hybridCrowdedSegments = buildTimelineSegments(
    [
      {
        session_id: "ses_hybrid_a",
        started_at: "2026-04-11T13:00:00",
        ended_at: "2026-04-11T13:50:00",
        duration_sec: 3000,
        category: "code_development",
        label: "代码开发",
      },
      {
        session_id: "ses_hybrid_b",
        started_at: "2026-04-11T13:55:00",
        ended_at: "2026-04-11T14:45:00",
        duration_sec: 3000,
        category: "browser",
        label: "资料查阅",
      },
    ],
    dayRange,
    { trackWidthPx: 1000, mediumSegmentStrategy: "hybrid" },
  );
  assert.deepEqual(
    hybridCrowdedSegments.map((item) => item.labelPlacement),
    ["marker", "marker"],
  );
  assert.equal(buildMarkerLaneLayout(hybridCrowdedSegments, 1000).length, 2);

  const hybridIsolatedSegments = buildTimelineSegments(
    [
      {
        session_id: "ses_hybrid_c",
        started_at: "2026-04-11T16:00:00",
        ended_at: "2026-04-11T16:50:00",
        duration_sec: 3000,
        category: "browser",
        label: "资料查阅",
      },
    ],
    dayRange,
    { trackWidthPx: 1000, mediumSegmentStrategy: "hybrid" },
  );
  assert.equal(hybridIsolatedSegments[0].labelPlacement, "bar-compact");
  assert.equal(hybridIsolatedSegments[0].displayLabel, "资料");
}

export function runUtilsTests() {
  assert.equal(formatDuration(0), "0分");
  assert.equal(formatDuration(3600), "1小时");
  assert.equal(formatDuration(7260), "2小时1分");
  assert.equal(normalizeDisplayLabel("code_development", "code_development"), "代码开发");
  assert.equal(getDisplayLabel({ label_name: "instant_messaging", category_id: "instant_messaging" }), "即时通讯");
  assert.equal(getDisplayLabel({ label_name: "深度工作", category_id: "code_development" }), "深度工作");
  assert.equal(getCompactDisplayLabel("资料查阅"), "资料");
  assert.equal(getCompactDisplayLabel("Browser"), "BRO");

  const weixin = getAppDisplayMeta("Weixin");
  assert.equal(weixin.label, "微信");
  assert.equal(weixin.badge, "微");

  const vscode = getAppDisplayMeta("Code.exe");
  assert.equal(vscode.label, "VS Code");
  assert.equal(vscode.badge, "VS");

  const fallback = getAppDisplayMeta("my_weird_app.exe");
  assert.equal(fallback.label, "My Weird App");
  assert.equal(fallback.badge, "MW");

  const edgeFromProcess = getAppDisplayMeta("msedge.exe");
  const edgeFromName = getAppDisplayMeta("Microsoft Edge");
  assert.equal(edgeFromProcess.canonicalKey, edgeFromName.canonicalKey);
  assert.equal(edgeFromProcess.chipBg, edgeFromName.chipBg);
  assert.equal(edgeFromProcess.badgeBg, edgeFromName.badgeBg);

  const qqA = getAppDisplayMeta("QQ.exe");
  const qqB = getAppDisplayMeta("qq");
  assert.equal(qqA.canonicalKey, qqB.canonicalKey);
  assert.equal(qqA.chipBorder, qqB.chipBorder);

  const unknownA = getAppDisplayMeta("Search Host.exe");
  const unknownB = getAppDisplayMeta("search_host");
  assert.equal(unknownA.canonicalKey, unknownB.canonicalKey);
  assert.equal(unknownA.chipBg, unknownB.chipBg);
  assert.equal(unknownA.badgeBg, unknownB.badgeBg);
  assert.equal(unknownA.textColor, unknownB.textColor);

  for (const meta of [edgeFromProcess, qqA, unknownA]) {
    assert.ok(meta.chipBg);
    assert.ok(meta.chipBorder);
    assert.ok(meta.badgeBg);
    assert.ok(meta.textColor);
    assert.ok(meta.badgeTextColor);
  }
}
