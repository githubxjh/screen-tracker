#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 感知层核心单元测试
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ai_perception import PerceptionSequenceViewBuilder


class TestPerceptionSequenceViewBuilder:
    def test_build_keeps_only_allowed_fields_and_relative_offsets(self):
        builder = PerceptionSequenceViewBuilder()

        view = builder.build(
            [
                {
                    "event_id": "evt_001",
                    "event_type": "app_focus",
                    "occurred_at": "2030-04-20T09:00:00+08:00",
                    "app_name": "Cursor",
                    "window_title": "Secret Project - Cursor",
                    "activity_state": "active",
                    "context": {"page_title": "Secret Project"},
                },
                {
                    "event_id": "evt_002",
                    "event_type": "activity_state",
                    "occurred_at": "2030-04-20T09:00:12+08:00",
                    "app_name": "Cursor",
                    "window_title": "Another Title",
                    "activity_state": "idle",
                    "context": {"page_title": "Another Title"},
                },
            ]
        )

        assert view["version"] == "v1a"
        assert view["event_count"] == 2
        assert view["events"][0] == {
            "event_type": "app_focus",
            "app_name": "Cursor",
            "activity_state": "active",
            "relative_offset_sec": 0,
        }
        assert view["events"][1] == {
            "event_type": "activity_state",
            "app_name": "Cursor",
            "activity_state": "idle",
            "relative_offset_sec": 12,
        }
        assert "window_title" not in view["events"][0]
        assert "context" not in view["events"][0]
