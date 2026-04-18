import assert from "node:assert/strict";

import { buildTimelineSegments } from "../../ui/js/timeline.js";
import { formatDuration, getDayRange } from "../../ui/js/utils.js";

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
}

export function runUtilsTests() {
  assert.equal(formatDuration(0), "0分");
  assert.equal(formatDuration(3600), "1小时");
  assert.equal(formatDuration(7260), "2小时1分");
}
