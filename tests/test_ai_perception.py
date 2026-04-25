#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 感知层核心单元测试
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from ai_perception import (
    PerceptionSequenceViewBuilder,
    build_canonical_envelope_v1,
    build_context_fragments,
)


class TestPerceptionSequenceViewBuilder:
    def test_build_keeps_only_allowed_fields_and_offset_sec(self):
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

        assert view["version"] == "v1"
        assert view["event_count"] == 2
        assert view["events"][0] == {
            "event_type": "app_focus",
            "app_name": "Cursor",
            "activity_state": "active",
            "offset_sec": 0,
        }
        assert view["events"][1] == {
            "event_type": "activity_state",
            "app_name": "Cursor",
            "activity_state": "idle",
            "offset_sec": 12,
        }
        assert "window_title" not in view["events"][0]
        assert "context" not in view["events"][0]

    def test_empty_events_returns_v1_skeleton(self):
        builder = PerceptionSequenceViewBuilder()
        view = builder.build([])
        assert view["version"] == "v1"
        assert view["event_count"] == 0
        assert view["events"] == []


class TestBuildCanonicalEnvelopeV1:
    def test_envelope_structure(self):
        envelope = build_canonical_envelope_v1(
            tier="layer_2",
            behavior_session={
                "app_name": "Cursor",
                "activity_state": "active",
                "candidate_scene": "focus_work",
                "duration_sec": 120,
                "window_title": "Plan Doc",
                "url": "https://example.com",
            },
            perception_sequence_view=None,
            context_fragments=None,
            provider_id="official_cloud",
            consent_version="2026-04-25.v1b",
        )

        assert envelope["contract_version"] == "official_ai_perception_v1"
        assert envelope["user_payload"]["tier"] == "layer_2"
        assert envelope["user_payload"]["behavior_session"]["app_name"] == "Cursor"
        assert "perception_sequence_view" not in envelope["user_payload"]
        assert "context_fragments" not in envelope["user_payload"]
        assert envelope["operational_metadata"]["provider_id"] == "official_cloud"
        assert envelope["operational_metadata"]["contract_version"] == "official_ai_perception_v1"
        assert "token_usage" not in envelope["operational_metadata"]
        assert "billing_amount" not in envelope["operational_metadata"]
        assert "request_id" in envelope["operational_metadata"]

    def test_envelope_with_layer_3_includes_psv_and_context(self):
        envelope = build_canonical_envelope_v1(
            tier="layer_3",
            behavior_session={"app_name": "Cursor", "activity_state": "active",
                              "candidate_scene": "focus_work", "duration_sec": 60},
            perception_sequence_view={"version": "v1", "event_count": 1, "events": []},
            context_fragments=[{"source": "context", "kind": "summary", "text": "test"}],
            provider_id="official_cloud",
            consent_version="2026-04-25.v1b",
        )

        assert envelope["user_payload"]["perception_sequence_view"] is not None
        assert envelope["user_payload"]["context_fragments"] is not None

    def test_operational_metadata_excludes_billing_fields(self):
        envelope = build_canonical_envelope_v1(
            tier="layer_1",
            behavior_session={"app_name": "A", "activity_state": "active",
                              "candidate_scene": "browsing", "duration_sec": 10},
            perception_sequence_view=None,
            context_fragments=None,
            provider_id="official_cloud",
            consent_version="2026-04-25.v1b",
        )

        meta = envelope["operational_metadata"]
        assert "token_usage" not in meta
        assert "billing_amount" not in meta
        allowed_keys = {"request_id", "provider_id", "contract_version", "consent_version",
                        "requested_at", "response_status", "latency_ms", "error_code", "client_version"}
        assert set(meta.keys()) == allowed_keys


class TestBuildContextFragments:
    def test_converts_dict_to_fragments(self):
        fragments = build_context_fragments({"workspace": "spec-review", "page": "PR #42"})
        assert fragments is not None
        assert len(fragments) == 2
        assert fragments[0] == {"source": "context", "kind": "workspace", "text": "spec-review"}
        assert fragments[1] == {"source": "context", "kind": "page", "text": "PR #42"}

    def test_returns_none_for_empty_context(self):
        assert build_context_fragments({}) is None
        assert build_context_fragments(None) is None

    def test_skips_non_string_values(self):
        fragments = build_context_fragments({"count": 42, "nested": {"a": 1}})
        # count=42 is int, OK; nested dict is skipped
        assert fragments is not None
        assert len(fragments) == 1
        assert fragments[0]["text"] == "42"

    def test_truncates_long_text(self):
        long_text = "x" * 600
        fragments = build_context_fragments({"data": long_text})
        assert fragments is not None
        assert len(fragments[0]["text"]) == 512

    def test_enforces_total_length_cap(self):
        fragments = build_context_fragments({
            "a": "x" * 600,
            "b": "y" * 600,
        })
        assert fragments is not None
        total = sum(len(f["text"]) for f in fragments)
        assert total <= 1024

    def test_enforces_fragment_count_cap(self):
        fragments = build_context_fragments({
            "a": "1", "b": "2", "c": "3", "d": "4", "e": "5",
        })
        assert fragments is not None
        assert len(fragments) <= 3
