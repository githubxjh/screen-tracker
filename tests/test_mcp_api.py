#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MCP 接口 InterventionRecord 集成测试
覆盖：
1. update_session_labels 会同步写 intervention
2. list_interventions 返回真实数据
3. get_session_detail 返回单会话 interventions
"""

import json
import shutil
import sys
import uuid
from pathlib import Path

import pytest
from flask import Flask

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# 兼容旧版 Flask（当前测试环境无 app.get / app.post 快捷装饰器）
if not hasattr(Flask, "get"):
    Flask.get = lambda self, rule, **options: self.route(rule, methods=["GET"], **options)
if not hasattr(Flask, "post"):
    Flask.post = lambda self, rule, **options: self.route(rule, methods=["POST"], **options)

import mcp_server
from storage import Database


def make_session(session_id: str = "ses_20260411_010") -> dict:
    return {
        "session_id": session_id,
        "schema_version": 1,
        "started_at": "2026-04-11T09:00:00+08:00",
        "ended_at": "2026-04-11T09:45:00+08:00",
        "duration_sec": 2700,
        "primary_source": "human",
        "source_confidence": 0.95,
        "apps": ["Chrome"],
        "raw_event_ids": ["evt_010"],
        "candidate_scene": "browser",
        "status": "closed",
        "event_count": 1,
    }


def make_label(session_id: str) -> dict:
    return {
        "label_id": f"lab_{session_id}",
        "session_id": session_id,
        "category_id": "entertainment",
        "label_name": "media_consumption",
        "confidence": 0.45,
        "reason": "浏览器兜底规则",
        "generated_by": "rule_engine",
        "corrected": False,
        "corrected_from": None,
        "is_active": True,
        "rule_id": "",
    }


def make_events() -> list[dict]:
    return [
        {
            "event_id": "evt_010",
            "event_type": "app_focus",
            "occurred_at": "2026-04-11T09:00:00+08:00",
            "source": "human",
            "source_confidence": 0.95,
            "app_name": "Chrome",
            "window_title": "OpenClaw 兼容行为会话记录层实现规格书 - Google Chrome",
            "activity_state": "active",
            "idle_seconds": 0,
            "context": {},
        }
    ]


def make_future_session(session_id: str, raw_event_ids: list[str]) -> dict:
    return {
        "session_id": session_id,
        "schema_version": 1,
        "started_at": "2030-04-20T09:00:00+08:00",
        "ended_at": "2030-04-20T09:45:00+08:00",
        "duration_sec": 2700,
        "primary_source": "human",
        "source_confidence": 0.95,
        "apps": ["Cursor"],
        "raw_event_ids": raw_event_ids,
        "candidate_scene": "focus_work",
        "status": "closed",
        "event_count": len(raw_event_ids),
    }


def make_future_events(session_id: str) -> list[dict]:
    return [
        {
            "event_id": f"evt_{session_id}_001",
            "event_type": "app_focus",
            "occurred_at": "2030-04-20T09:00:00+08:00",
            "source": "human",
            "source_confidence": 0.95,
            "app_name": "Cursor",
            "exe_name": "Cursor.exe",
            "window_title": "Screen Tracker Plan - Cursor",
            "activity_state": "active",
            "idle_seconds": 0,
            "url": "https://docs.example.com/spec",
            "context": {"page_title": "Screen Tracker Plan", "workspace": "spec-review"},
        },
        {
            "event_id": f"evt_{session_id}_002",
            "event_type": "activity_state",
            "occurred_at": "2030-04-20T09:00:12+08:00",
            "source": "human",
            "source_confidence": 0.95,
            "app_name": "Cursor",
            "exe_name": "Cursor.exe",
            "window_title": "Screen Tracker Plan - Cursor",
            "activity_state": "idle",
            "idle_seconds": 12,
            "url": "https://docs.example.com/spec",
            "context": {"selection": "draft-v1"},
        },
    ]


def make_blacklisted_session(session_id: str, raw_event_ids: list[str]) -> dict:
    return {
        "session_id": session_id,
        "schema_version": 1,
        "started_at": "2030-04-20T11:00:00+08:00",
        "ended_at": "2030-04-20T11:05:00+08:00",
        "duration_sec": 300,
        "primary_source": "human",
        "source_confidence": 0.95,
        "apps": ["KeePass"],
        "raw_event_ids": raw_event_ids,
        "candidate_scene": "sensitive_auth",
        "status": "closed",
        "event_count": len(raw_event_ids),
    }


def make_blacklisted_events(session_id: str) -> list[dict]:
    return [
        {
            "event_id": f"evt_{session_id}_001",
            "event_type": "app_focus",
            "occurred_at": "2030-04-20T11:00:00+08:00",
            "source": "human",
            "source_confidence": 0.95,
            "app_name": "KeePass",
            "exe_name": "KeePass.exe",
            "window_title": "<redacted>",
            "activity_state": "active",
            "idle_seconds": 0,
            "context": {"vault": "personal"},
        }
    ]


@pytest.fixture
def workspace_tmpdir():
    base_dir = Path(__file__).parent / "_tmp_pytest"
    temp_dir = base_dir / uuid.uuid4().hex
    temp_dir.mkdir(parents=True, exist_ok=False)
    try:
        yield temp_dir
    finally:
        shutil.rmtree(str(temp_dir), ignore_errors=True)


@pytest.fixture
def client(workspace_tmpdir, monkeypatch):
    db_path = workspace_tmpdir / "tracker.db"

    def database_factory():
        return Database(db_path)

    monkeypatch.setattr(mcp_server, "Database", database_factory)

    with Database(db_path) as db:
        db.init()
        session = make_session()
        db.insert_session(session)
        db.insert_label(make_label(session["session_id"]))
        db.insert_events(make_events())

    with mcp_server.app.test_client() as test_client:
        yield test_client


def auth_headers() -> dict:
    return {"Authorization": f"Bearer {mcp_server.LOCAL_TOKEN}"}


class TestHealthApi:
    def test_health_returns_latest_event_timestamp(self, client):
        response = client.get("/health")

        assert response.status_code == 200

        payload = response.get_json()
        assert payload["status"] == "ok"
        assert payload["event_count"] == 1
        assert payload["session_count"] == 1
        assert payload["latest_event_at"] == "2026-04-11T09:00:00+08:00"


class TestUpdateSessionLabelsApi:
    def test_update_session_labels_creates_intervention(self, client):
        response = client.post(
            "/mcp/sessions/update_labels",
            json={
                "session_id": "ses_20260411_010",
                "changes": {
                    "replace_category": "learning",
                    "replace_label": "course_learning",
                    "reason": "这是课程回放",
                },
                "actor": "user",
            },
            headers=auth_headers(),
        )

        assert response.status_code == 200
        payload = response.get_json()
        assert payload["updated"] is True
        assert payload["active_label"] == "course_learning"

        interventions_response = client.post(
            "/mcp/interventions/list",
            json={
                "filters": {
                    "types": ["label_correction"],
                    "session_id": "ses_20260411_010",
                },
            },
        )
        interventions_payload = interventions_response.get_json()

        assert interventions_response.status_code == 200
        assert interventions_payload["total"] == 1
        assert interventions_payload["items"][0]["actor"] == "user"
        assert interventions_payload["items"][0]["response"] is None
        assert interventions_payload["items"][0]["response_payload"]["replace_category"] == "learning"

    def test_get_session_detail_returns_interventions(self, client):
        client.post(
            "/mcp/sessions/update_labels",
            json={
                "session_id": "ses_20260411_010",
                "changes": {
                    "replace_category": "learning",
                    "replace_label": "course_learning",
                    "reason": "这是课程回放",
                },
                "actor": "user",
            },
            headers=auth_headers(),
        )

        response = client.post(
            "/mcp/sessions/detail",
            json={"session_id": "ses_20260411_010"},
        )

        assert response.status_code == 200
        payload = response.get_json()
        assert len(payload["interventions"]) == 1
        assert payload["interventions"][0]["intervention_type"] == "label_correction"

    def test_get_session_detail_returns_window_title_and_raw_event_ids(self, client):
        response = client.post(
            "/mcp/sessions/detail",
            json={"session_id": "ses_20260411_010"},
        )

        assert response.status_code == 200
        payload = response.get_json()
        assert payload["session"]["window_title"] == "OpenClaw 兼容行为会话记录层实现规格书 - Google Chrome"
        assert payload["raw_event_ids"] == ["evt_010"]

    def test_respond_intervention(self, client):
        # Create an intervention first via update_labels
        client.post(
            "/mcp/sessions/update_labels",
            json={
                "session_id": "ses_20260411_010",
                "changes": {
                    "replace_category": "learning",
                    "replace_label": "course_learning",
                    "reason": "这是课程回放",
                },
                "actor": "user",
            },
            headers=auth_headers(),
        )

        res_list = client.post(
            "/mcp/interventions/list",
            json={"filters": {"pending_only": True}},
        )
        payload_list = res_list.get_json()
        assert payload_list["total"] == 1
        i_id = payload_list["items"][0]["intervention_id"]

        # respond to it
        res_respond = client.post(
            "/mcp/interventions/respond",
            json={"intervention_id": i_id, "response": "accepted"},
            headers=auth_headers()
        )
        assert res_respond.status_code == 200

        # now pending_only should be 0
        res_list2 = client.post(
            "/mcp/interventions/list",
            json={"filters": {"pending_only": True}},
        )
        assert res_list2.get_json()["total"] == 0


class TestUiHosting:
    def test_ui_index_is_served(self, client):
        response = client.get("/ui/index.html")

        assert response.status_code == 200
        assert "ScreenTracker".encode("utf-8") in response.data

    def test_ui_index_contains_reminder_debug_lab(self, client):
        response = client.get("/ui/index.html")

        assert response.status_code == 200
        assert b"reminderDebugLab" in response.data
        assert b"triggerReminderDebugButton" in response.data
        assert b"refreshReminderListButton" in response.data

    def test_ui_index_contains_ai_perception_controls(self, client):
        response = client.get("/ui/index.html")

        assert response.status_code == 200
        assert b"aiPerceptionSection" in response.data
        assert b"aiPerceptionProviderHint" in response.data
        assert b"saveAiPerceptionSettingsButton" in response.data
        assert b"submitAiPerceptionConsentButton" in response.data
        assert b"previewAiPerceptionButton" in response.data


class TestReminderConfigApi:
    def test_get_reminder_config_returns_default_levels(self, client, workspace_tmpdir, monkeypatch):
        config_path = workspace_tmpdir / "reminder_config.json"
        monkeypatch.setattr(mcp_server.reminder_engine, "CONFIG_PATH", config_path)

        response = client.get("/mcp/reminders/config")

        assert response.status_code == 200
        payload = response.get_json()
        assert payload["active_level"] == "standard"
        assert set(payload["levels"]) == {"loose", "standard", "strict"}
        assert payload["levels"]["strict"]["drift_reminder"]["threshold_sec"] == 900
        assert "continue_tracking" not in payload["levels"]["standard"]
        assert config_path.exists()

    def test_update_reminder_config_persists_active_level(self, client, workspace_tmpdir, monkeypatch):
        config_path = workspace_tmpdir / "reminder_config.json"
        monkeypatch.setattr(mcp_server.reminder_engine, "CONFIG_PATH", config_path)

        response = client.post(
            "/mcp/reminders/config",
            json={"active_level": "strict"},
            headers=auth_headers(),
        )

        assert response.status_code == 200
        payload = response.get_json()
        assert payload["active_level"] == "strict"

        saved = json.loads(config_path.read_text(encoding="utf-8"))
        assert saved["active_level"] == "strict"

    def test_update_reminder_config_requires_auth(self, client):
        response = client.post("/mcp/reminders/config", json={"active_level": "strict"})

        assert response.status_code == 401
        assert response.get_json()["error"]["code"] == "UNAUTHORIZED_CALLER"

    def test_update_reminder_config_rejects_unknown_level(self, client, workspace_tmpdir, monkeypatch):
        config_path = workspace_tmpdir / "reminder_config.json"
        monkeypatch.setattr(mcp_server.reminder_engine, "CONFIG_PATH", config_path)

        response = client.post(
            "/mcp/reminders/config",
            json={"active_level": "hyper"},
            headers=auth_headers(),
        )

        assert response.status_code == 400
        assert response.get_json()["error"]["code"] == "INVALID_ARGUMENT"


class TestReminderDebugTriggerApi:
    def test_trigger_debug_drift_reminder_creates_pending_intervention(self, client):
        response = client.post(
            "/mcp/reminders/debug/trigger",
            json={
                "session_id": "ses_20260411_010",
                "intervention_type": "drift_reminder",
                "trigger_reason": "调试触发：验证轻提醒视觉效果",
                "send_toast": True,
            },
            headers=auth_headers(),
        )

        assert response.status_code == 201
        payload = response.get_json()
        assert payload["created"] is True
        assert payload["debug"] is True
        assert payload["intervention_type"] == "drift_reminder"
        assert payload["session_id"] == "ses_20260411_010"

        pending = client.post(
            "/mcp/interventions/list",
            json={"filters": {"pending_only": True, "types": ["drift_reminder"]}},
        )
        pending_payload = pending.get_json()

        assert pending.status_code == 200
        assert pending_payload["total"] == 1
        assert pending_payload["items"][0]["generated_rule_id"] == "debug_manual_trigger"
        assert pending_payload["items"][0]["response_payload"]["debug"] is True
        assert pending_payload["items"][0]["response"] is None

    def test_trigger_debug_requires_auth(self, client):
        response = client.post(
            "/mcp/reminders/debug/trigger",
            json={
                "session_id": "ses_20260411_010",
                "intervention_type": "drift_reminder",
            },
        )

        assert response.status_code == 401
        assert response.get_json()["error"]["code"] == "UNAUTHORIZED_CALLER"

    def test_trigger_debug_rejects_unknown_session(self, client):
        response = client.post(
            "/mcp/reminders/debug/trigger",
            json={
                "session_id": "ses_missing",
                "intervention_type": "drift_reminder",
            },
            headers=auth_headers(),
        )

        assert response.status_code == 404
        assert response.get_json()["error"]["code"] == "SESSION_NOT_FOUND"

    def test_trigger_debug_rejects_removed_continue_tracking_intervention_type(self, client):
        response = client.post(
            "/mcp/reminders/debug/trigger",
            json={
                "session_id": "ses_20260411_010",
                "intervention_type": "continue_tracking",
            },
            headers=auth_headers(),
        )

        assert response.status_code == 400
        assert response.get_json()["error"]["code"] == "INVALID_ARGUMENT"

    def test_triggered_debug_intervention_can_be_responded_and_removed_from_pending(self, client):
        created = client.post(
            "/mcp/reminders/debug/trigger",
            json={
                "session_id": "ses_20260411_010",
                "intervention_type": "drift_reminder",
                "send_toast": True,
            },
            headers=auth_headers(),
        )
        created_payload = created.get_json()

        pending_before = client.post(
            "/mcp/interventions/list",
            json={"filters": {"pending_only": True, "types": ["drift_reminder"]}},
        )
        assert pending_before.get_json()["total"] == 1

        responded = client.post(
            "/mcp/interventions/respond",
            json={
                "intervention_id": created_payload["intervention_id"],
                "response": "dismissed",
            },
            headers=auth_headers(),
        )

        assert responded.status_code == 200

        pending_after = client.post(
            "/mcp/interventions/list",
            json={"filters": {"pending_only": True, "types": ["drift_reminder"]}},
        )
        assert pending_after.get_json()["total"] == 0


class TestAiPerceptionApi:
    def test_get_ai_perception_settings_returns_seeded_provider_registry(self, client):
        response = client.get("/mcp/ai-perception/settings")

        assert response.status_code == 200
        payload = response.get_json()
        assert payload["cloud_enabled"] is False
        assert payload["selected_provider_id"] == "official_cloud"
        assert payload["selected_tier"] == "layer_1"

        providers = {item["provider_id"]: item for item in payload["providers"]}
        assert providers["official_cloud"]["is_official"] is True
        assert providers["official_cloud"]["available"] is True
        assert providers["custom_http"]["is_official"] is False
        assert providers["custom_http"]["available"] is False

    def test_update_ai_perception_settings_requires_auth(self, client):
        response = client.post(
            "/mcp/ai-perception/settings",
            json={
                "cloud_enabled": True,
                "selected_provider_id": "official_cloud",
                "selected_tier": "layer_3",
                "context_enabled": True,
            },
        )

        assert response.status_code == 401
        assert response.get_json()["error"]["code"] == "UNAUTHORIZED_CALLER"

    def test_update_ai_perception_settings_marks_consent_required(self, client):
        response = client.post(
            "/mcp/ai-perception/settings",
            json={
                "cloud_enabled": True,
                "selected_provider_id": "official_cloud",
                "selected_tier": "layer_3",
                "context_enabled": True,
            },
            headers=auth_headers(),
        )

        assert response.status_code == 200
        payload = response.get_json()
        assert payload["updated"] is True
        assert payload["consent_required"] is True
        assert payload["settings"]["cloud_enabled"] is True
        assert payload["settings"]["selected_tier"] == "layer_3"
        assert payload["settings"]["context_enabled"] is True

    def test_submit_consent_then_preview_returns_layer_three_view(self, client, workspace_tmpdir):
        session = make_future_session(
            "ses_20300420_preview",
            ["evt_ses_20300420_preview_001", "evt_ses_20300420_preview_002"],
        )
        with Database(workspace_tmpdir / "tracker.db") as db:
            db.insert_session(session)
            db.insert_events(make_future_events("ses_20300420_preview"))

        settings_response = client.post(
            "/mcp/ai-perception/settings",
            json={
                "cloud_enabled": True,
                "selected_provider_id": "official_cloud",
                "selected_tier": "layer_3",
                "context_enabled": True,
            },
            headers=auth_headers(),
        )
        assert settings_response.status_code == 200

        consent_response = client.post(
            "/mcp/ai-perception/consent",
            json={
                "provider_id": "official_cloud",
                "tier": "layer_3",
                "context_enabled": True,
                "confirmations": {
                    "field_scope": True,
                    "provider_boundary": True,
                    "retention_boundary": True,
                },
            },
            headers=auth_headers(),
        )

        assert consent_response.status_code == 201
        assert consent_response.get_json()["accepted"] is True

        preview_response = client.post(
            "/mcp/ai-perception/preview",
            json={"session_id": "ses_20300420_preview"},
            headers=auth_headers(),
        )

        assert preview_response.status_code == 200
        preview_payload = preview_response.get_json()
        assert preview_payload["allowed"] is True
        assert preview_payload["block_reason"] is None
        assert preview_payload["user_payload"]["behavior_session"]["candidate_scene"] == "focus_work"
        assert preview_payload["user_payload"]["behavior_session"]["window_title"] == "Screen Tracker Plan - Cursor"
        assert preview_payload["user_payload"]["behavior_session"]["url"] == "https://docs.example.com/spec"
        assert preview_payload["user_payload"]["context"]["workspace"] == "spec-review"
        assert preview_payload["user_payload"]["perception_sequence_view"]["event_count"] == 2
        assert preview_payload["user_payload"]["perception_sequence_view"]["events"][0]["relative_offset_sec"] == 0
        assert preview_payload["user_payload"]["perception_sequence_view"]["events"][1]["relative_offset_sec"] == 12
        assert "context" not in preview_payload["user_payload"]["perception_sequence_view"]["events"][0]
        assert "window_title" not in preview_payload["user_payload"]["perception_sequence_view"]["events"][0]
        assert preview_payload["operational_metadata"]["provider_id"] == "official_cloud"

    def test_submit_consent_requires_all_confirmation_items(self, client):
        client.post(
            "/mcp/ai-perception/settings",
            json={
                "cloud_enabled": True,
                "selected_provider_id": "official_cloud",
                "selected_tier": "layer_1",
                "context_enabled": False,
            },
            headers=auth_headers(),
        )

        consent_response = client.post(
            "/mcp/ai-perception/consent",
            json={
                "provider_id": "official_cloud",
                "tier": "layer_1",
                "context_enabled": False,
                "confirmations": {
                    "field_scope": True,
                    "provider_boundary": True,
                },
            },
            headers=auth_headers(),
        )

        assert consent_response.status_code == 400
        assert consent_response.get_json()["error"]["code"] == "INVALID_ARGUMENT"

    def test_preview_blocks_blacklisted_session_and_records_audit(self, client, workspace_tmpdir):
        session = make_blacklisted_session("ses_20300420_blacklisted", ["evt_ses_20300420_blacklisted_001"])
        with Database(workspace_tmpdir / "tracker.db") as db:
            db.insert_session(session)
            db.insert_events(make_blacklisted_events("ses_20300420_blacklisted"))

        client.post(
            "/mcp/ai-perception/settings",
            json={
                "cloud_enabled": True,
                "selected_provider_id": "official_cloud",
                "selected_tier": "layer_1",
                "context_enabled": False,
            },
            headers=auth_headers(),
        )
        client.post(
            "/mcp/ai-perception/consent",
            json={
                "provider_id": "official_cloud",
                "tier": "layer_1",
                "context_enabled": False,
                "confirmations": {
                    "field_scope": True,
                    "provider_boundary": True,
                    "retention_boundary": True,
                },
            },
            headers=auth_headers(),
        )

        preview_response = client.post(
            "/mcp/ai-perception/preview",
            json={"session_id": "ses_20300420_blacklisted"},
            headers=auth_headers(),
        )

        assert preview_response.status_code == 200
        preview_payload = preview_response.get_json()
        assert preview_payload["allowed"] is False
        assert preview_payload["block_reason"] == "blacklisted_app_segment"

        audit_response = client.get("/mcp/ai-perception/audit")
        assert audit_response.status_code == 200
        audit_payload = audit_response.get_json()
        assert audit_payload["total"] >= 1
        assert audit_payload["items"][0]["matched_blacklist"] is True
        assert audit_payload["items"][0]["block_reason"] == "blacklisted_app_segment"

    def test_changing_tier_invalidates_existing_consent(self, client):
        client.post(
            "/mcp/ai-perception/settings",
            json={
                "cloud_enabled": True,
                "selected_provider_id": "official_cloud",
                "selected_tier": "layer_2",
                "context_enabled": False,
            },
            headers=auth_headers(),
        )
        client.post(
            "/mcp/ai-perception/consent",
            json={
                "provider_id": "official_cloud",
                "tier": "layer_2",
                "context_enabled": False,
                "confirmations": {
                    "field_scope": True,
                    "provider_boundary": True,
                    "retention_boundary": True,
                },
            },
            headers=auth_headers(),
        )

        update_response = client.post(
            "/mcp/ai-perception/settings",
            json={
                "cloud_enabled": True,
                "selected_provider_id": "official_cloud",
                "selected_tier": "layer_3",
                "context_enabled": False,
            },
            headers=auth_headers(),
        )

        assert update_response.status_code == 200
        assert update_response.get_json()["consent_required"] is True

        consents_response = client.get("/mcp/ai-perception/consents")
        assert consents_response.status_code == 200
        consents_payload = consents_response.get_json()
        assert consents_payload["total"] >= 1
        assert consents_payload["items"][0]["invalidated_reason"] == "tier_changed"
