#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 感知层授权与预览服务。

V1a 目标是把授权边界、本地 consent 状态机和 dry-run preview 落地，
不做真实云端调用。
"""

from __future__ import annotations

import datetime
import json
import secrets
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Iterable, List, Optional


class PerceptionTier(str, Enum):
    LAYER_1 = "layer_1"
    LAYER_2 = "layer_2"
    LAYER_3 = "layer_3"


@dataclass(frozen=True)
class ConsentVersion:
    version_id: str
    updated_at: str


CURRENT_CONSENT_VERSION = ConsentVersion(
    version_id="2026-04-20.v1a",
    updated_at="2026-04-20T00:00:00+08:00",
)

TIER_ORDER = {
    PerceptionTier.LAYER_1.value: 1,
    PerceptionTier.LAYER_2.value: 2,
    PerceptionTier.LAYER_3.value: 3,
}

DEFAULT_SETTINGS = {
    "cloud_enabled": False,
    "selected_provider_id": "official_cloud",
    "selected_tier": PerceptionTier.LAYER_1.value,
    "context_enabled": False,
}

DEFAULT_PROVIDER_PROFILES = [
    {
        "provider_id": "official_cloud",
        "display_name": "官方云端",
        "provider_type": "official",
        "is_official": True,
        "available": True,
        "enabled": False,
        "max_tier": PerceptionTier.LAYER_3.value,
        "status_reason": "V1a 仅提供本地边界验证，不发起真实云端请求。",
    },
    {
        "provider_id": "custom_http",
        "display_name": "第三方 / 自定义 Endpoint",
        "provider_type": "third_party",
        "is_official": False,
        "available": False,
        "enabled": False,
        "max_tier": PerceptionTier.LAYER_2.value,
        "status_reason": "V1a 暂不开放第三方 provider，当前仅保留占位与责任边界说明。",
    },
]

DEFAULT_BLACKLIST_APPS = {
    "keepass",
    "keepass.exe",
    "1password",
    "1password.exe",
    "bitwarden",
    "bitwarden.exe",
}

CONSENT_CONFIRMATION_KEYS = (
    "field_scope",
    "provider_boundary",
    "retention_boundary",
)

NOTICE_REQUIREMENTS = [
    {
        "id": "field_scope",
        "title": "当前授权层级与字段范围",
        "description": "你将确认当前 tier 下哪些字段允许出站，以及哪些字段仍然保留在本地。",
    },
    {
        "id": "provider_boundary",
        "title": "服务提供方边界",
        "description": "官方云端与第三方 provider 必须明确区分，第三方的数据处理方式不由官方背书。",
    },
    {
        "id": "retention_boundary",
        "title": "官方云端保留边界",
        "description": "User Payload 仅用于当次推断；Operational Metadata 仅保留最小必要范围，具体时长待后续实现规范锁定。",
    },
]

THIRD_PARTY_BOUNDARIES = [
    "系统必须明确标识“你正在使用第三方 provider，官方不对其数据处理方式负责”。",
    "第三方 endpoint 默认关闭，不得静默启用。",
    "切换或更新 endpoint 时，必须重新展示字段范围并重新确认。",
    "不得因官方 provider 不可用而自动回退到第三方 provider。",
]

OFFICIAL_CONTRACT = {
    "user_payload": [
        "PerceptionSequenceView、context、BehaviorSession 等用户行为数据",
        "用于当次推断，不用于模型训练",
        "推断完成后应按最小原则即时丢弃",
    ],
    "operational_metadata": [
        "请求时间戳、调用量、错误码、账单记录等最小运营元数据",
        "可短期保留，但具体期限不在 V1a 代码中锁定",
    ],
}

AI_PERCEPTION_DDL = """
CREATE TABLE IF NOT EXISTS ai_perception_settings (
    settings_id         INTEGER PRIMARY KEY CHECK (settings_id = 1),
    cloud_enabled       INTEGER NOT NULL DEFAULT 0,
    selected_provider_id TEXT NOT NULL DEFAULT 'official_cloud',
    selected_tier       TEXT NOT NULL DEFAULT 'layer_1',
    context_enabled     INTEGER NOT NULL DEFAULT 0,
    updated_at          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_provider_profiles (
    provider_id    TEXT PRIMARY KEY,
    display_name   TEXT NOT NULL,
    provider_type  TEXT NOT NULL,
    is_official    INTEGER NOT NULL DEFAULT 0,
    available      INTEGER NOT NULL DEFAULT 0,
    enabled        INTEGER NOT NULL DEFAULT 0,
    max_tier       TEXT NOT NULL,
    status_reason  TEXT,
    updated_at     TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ai_consent_records (
    consent_id          TEXT PRIMARY KEY,
    provider_id         TEXT NOT NULL REFERENCES ai_provider_profiles(provider_id),
    tier                TEXT NOT NULL,
    context_enabled     INTEGER NOT NULL DEFAULT 0,
    consent_version     TEXT NOT NULL,
    consented_at        TEXT NOT NULL,
    invalidated_at      TEXT,
    invalidated_reason  TEXT
);
CREATE INDEX IF NOT EXISTS idx_ai_consent_provider
    ON ai_consent_records(provider_id, tier, consented_at DESC);

CREATE TABLE IF NOT EXISTS ai_export_audit (
    audit_id            TEXT PRIMARY KEY,
    action_type         TEXT NOT NULL,
    session_id          TEXT,
    provider_id         TEXT,
    tier                TEXT,
    context_enabled     INTEGER NOT NULL DEFAULT 0,
    allowed             INTEGER NOT NULL DEFAULT 0,
    block_reason        TEXT,
    matched_blacklist   INTEGER NOT NULL DEFAULT 0,
    preview_only        INTEGER NOT NULL DEFAULT 1,
    consent_id          TEXT,
    details_json        TEXT NOT NULL DEFAULT '{}',
    recorded_at         TEXT NOT NULL,
    FOREIGN KEY(consent_id) REFERENCES ai_consent_records(consent_id)
);
CREATE INDEX IF NOT EXISTS idx_ai_export_audit_recorded
    ON ai_export_audit(recorded_at DESC);
"""


def now_iso() -> str:
    return datetime.datetime.now().astimezone().isoformat()


def parse_iso(value: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(value)


def bool_from_db(value: Any) -> bool:
    return bool(int(value)) if value is not None else False


def tier_at_least(current_tier: str, expected_tier: str) -> bool:
    return TIER_ORDER[current_tier] >= TIER_ORDER[expected_tier]


def merged_context(events: Iterable[dict]) -> dict:
    merged: dict[str, Any] = {}
    for event in events:
        context = event.get("context") or {}
        if not isinstance(context, dict):
            continue
        for key, value in context.items():
            if key == "url":
                continue
            merged[key] = value
    return merged


def latest_non_empty(values: Iterable[Any]) -> Any:
    for value in reversed(list(values)):
        if value not in (None, "", []):
            return value
    return None


class PerceptionSequenceViewBuilder:
    """构造内部标准 DTO，不暴露完整 RawEvent 原始流。"""

    def build(self, events: List[dict]) -> dict:
        if not events:
            return {"version": "v1a", "event_count": 0, "events": []}

        ordered_events = sorted(events, key=lambda item: item["occurred_at"])
        base_time = parse_iso(ordered_events[0]["occurred_at"])
        payload_events = []
        for event in ordered_events:
            occurred_at = parse_iso(event["occurred_at"])
            payload_events.append(
                {
                    "event_type": event.get("event_type") or "unknown",
                    "app_name": event.get("app_name"),
                    "activity_state": event.get("activity_state"),
                    "relative_offset_sec": int((occurred_at - base_time).total_seconds()),
                }
            )

        return {
            "version": "v1a",
            "event_count": len(payload_events),
            "events": payload_events,
        }


class AiPerceptionService:
    def __init__(self):
        self.builder = PerceptionSequenceViewBuilder()

    def ensure_storage(self, db) -> None:
        db.conn.executescript(AI_PERCEPTION_DDL)
        db.conn.execute(
            """
            INSERT OR IGNORE INTO ai_perception_settings
            (settings_id, cloud_enabled, selected_provider_id, selected_tier, context_enabled, updated_at)
            VALUES (1, ?, ?, ?, ?, ?)
            """,
            (
                int(DEFAULT_SETTINGS["cloud_enabled"]),
                DEFAULT_SETTINGS["selected_provider_id"],
                DEFAULT_SETTINGS["selected_tier"],
                int(DEFAULT_SETTINGS["context_enabled"]),
                now_iso(),
            ),
        )

        for profile in DEFAULT_PROVIDER_PROFILES:
            db.conn.execute(
                """
                INSERT INTO ai_provider_profiles
                (provider_id, display_name, provider_type, is_official, available, enabled, max_tier, status_reason, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(provider_id) DO UPDATE SET
                    display_name = excluded.display_name,
                    provider_type = excluded.provider_type,
                    is_official = excluded.is_official,
                    available = excluded.available,
                    max_tier = excluded.max_tier,
                    status_reason = excluded.status_reason,
                    updated_at = excluded.updated_at
                """,
                (
                    profile["provider_id"],
                    profile["display_name"],
                    profile["provider_type"],
                    int(profile["is_official"]),
                    int(profile["available"]),
                    int(profile["enabled"]),
                    profile["max_tier"],
                    profile["status_reason"],
                    now_iso(),
                ),
            )

        self._invalidate_outdated_consents(db)
        db.conn.commit()

    def get_settings(self, db) -> dict:
        self.ensure_storage(db)
        settings = self._load_settings_row(db)
        providers = self._list_provider_profiles(db)
        latest_consent = self._latest_consent(db)
        active_consent = self._active_consent(
            db,
            settings["selected_provider_id"],
            settings["selected_tier"],
            settings["context_enabled"],
        )
        consent_required = bool(settings["cloud_enabled"]) and active_consent is None

        return {
            **settings,
            "providers": providers,
            "active_consent": active_consent,
            "latest_consent": latest_consent,
            "consent_required": consent_required,
            "consent_version": CURRENT_CONSENT_VERSION.version_id,
            "notice_requirements": NOTICE_REQUIREMENTS,
            "third_party_boundaries": THIRD_PARTY_BOUNDARIES,
            "official_contract": OFFICIAL_CONTRACT,
        }

    def update_settings(self, db, payload: dict) -> dict:
        self.ensure_storage(db)
        current = self._load_settings_row(db)
        next_settings = self._validated_settings_payload(db, payload, current)

        invalidated_reason = self._detect_invalidation_reason(current, next_settings)
        if invalidated_reason:
            self._invalidate_active_consents(db, invalidated_reason)

        db.conn.execute(
            """
            UPDATE ai_perception_settings
            SET cloud_enabled = ?, selected_provider_id = ?, selected_tier = ?, context_enabled = ?, updated_at = ?
            WHERE settings_id = 1
            """,
            (
                int(next_settings["cloud_enabled"]),
                next_settings["selected_provider_id"],
                next_settings["selected_tier"],
                int(next_settings["context_enabled"]),
                now_iso(),
            ),
        )

        db.conn.execute("UPDATE ai_provider_profiles SET enabled = 0")
        if next_settings["cloud_enabled"]:
            db.conn.execute(
                "UPDATE ai_provider_profiles SET enabled = 1 WHERE provider_id = ?",
                (next_settings["selected_provider_id"],),
            )

        bundle = self.get_settings(db)
        self._insert_audit(
            db,
            action_type="settings_updated",
            session_id=None,
            provider_id=next_settings["selected_provider_id"],
            tier=next_settings["selected_tier"],
            context_enabled=next_settings["context_enabled"],
            allowed=not bundle["consent_required"],
            block_reason="consent_required" if bundle["consent_required"] else None,
            matched_blacklist=False,
            preview_only=False,
            consent_id=bundle["active_consent"]["consent_id"] if bundle["active_consent"] else None,
            details={
                "cloud_enabled": next_settings["cloud_enabled"],
                "invalidated_reason": invalidated_reason,
            },
        )
        db.conn.commit()
        return {
            "updated": True,
            "settings": {
                key: bundle[key]
                for key in ("cloud_enabled", "selected_provider_id", "selected_tier", "context_enabled")
            },
            "consent_required": bundle["consent_required"],
            "active_consent": bundle["active_consent"],
        }

    def list_consents(self, db, limit: int = 20) -> dict:
        self.ensure_storage(db)
        rows = db.conn.execute(
            """
            SELECT consent_id, provider_id, tier, context_enabled, consent_version,
                   consented_at, invalidated_at, invalidated_reason
            FROM ai_consent_records
            ORDER BY consented_at DESC, consent_id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        items = [self._consent_row_to_dict(row) for row in rows]
        return {"items": items, "total": len(items)}

    def submit_consent(self, db, payload: dict) -> dict:
        self.ensure_storage(db)
        settings = self.get_settings(db)
        if not settings["cloud_enabled"]:
            raise ValueError("Cloud AI perception must be enabled before submitting consent.")

        provider_id = payload.get("provider_id")
        tier = payload.get("tier")
        context_enabled = bool(payload.get("context_enabled", False))
        confirmations = payload.get("confirmations") or {}

        if provider_id != settings["selected_provider_id"] or tier != settings["selected_tier"]:
            raise ValueError("Consent payload must match the currently selected provider and tier.")
        if context_enabled != settings["context_enabled"]:
            raise ValueError("Consent payload must match the current context authorization setting.")
        missing = [key for key in CONSENT_CONFIRMATION_KEYS if not confirmations.get(key)]
        if missing:
            raise ValueError(f"Missing consent confirmations: {', '.join(missing)}")

        consent_id = self._generate_id("consent")
        consented_at = now_iso()
        db.conn.execute(
            """
            INSERT INTO ai_consent_records
            (consent_id, provider_id, tier, context_enabled, consent_version, consented_at, invalidated_at, invalidated_reason)
            VALUES (?, ?, ?, ?, ?, ?, NULL, NULL)
            """,
            (
                consent_id,
                provider_id,
                tier,
                int(context_enabled),
                CURRENT_CONSENT_VERSION.version_id,
                consented_at,
            ),
        )
        self._insert_audit(
            db,
            action_type="consent_submitted",
            session_id=None,
            provider_id=provider_id,
            tier=tier,
            context_enabled=context_enabled,
            allowed=True,
            block_reason=None,
            matched_blacklist=False,
            preview_only=False,
            consent_id=consent_id,
            details={"confirmations": sorted(confirmations.keys())},
        )
        db.conn.commit()

        consent = self._active_consent(db, provider_id, tier, context_enabled)
        return {"accepted": True, "consent": consent}

    def list_audit(self, db, limit: int = 20) -> dict:
        self.ensure_storage(db)
        rows = db.conn.execute(
            """
            SELECT audit_id, action_type, session_id, provider_id, tier, context_enabled,
                   allowed, block_reason, matched_blacklist, preview_only, consent_id,
                   details_json, recorded_at
            FROM ai_export_audit
            ORDER BY recorded_at DESC, audit_id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        items = [self._audit_row_to_dict(row) for row in rows]
        return {"items": items, "total": len(items)}

    def preview_session(self, db, session_id: str) -> dict:
        self.ensure_storage(db)
        settings = self.get_settings(db)
        session = self._load_session(db, session_id)
        if not session:
            raise LookupError("session_not_found")

        events = self._load_raw_events(db, session["raw_event_ids"])
        matched_blacklist = self._matches_blacklist(session, events)
        active_consent = settings["active_consent"]
        block_reason = self._resolve_block_reason(settings, active_consent, session, matched_blacklist)
        allowed = block_reason is None
        consent_id = active_consent["consent_id"] if active_consent else None

        preview = {
            "session_id": session_id,
            "allowed": allowed,
            "block_reason": block_reason,
            "matched_blacklist": matched_blacklist,
            "settings": {
                key: settings[key]
                for key in ("cloud_enabled", "selected_provider_id", "selected_tier", "context_enabled")
            },
            "user_payload": None,
            "operational_metadata": {
                "provider_id": settings["selected_provider_id"],
                "provider_type": self._provider_type(settings["providers"], settings["selected_provider_id"]),
                "preview_generated_at": now_iso(),
                "preview_only": True,
                "consent_version": CURRENT_CONSENT_VERSION.version_id,
            },
            "stripped_fields": self._stripped_fields(settings["selected_tier"], settings["context_enabled"]),
        }

        if allowed:
            preview["user_payload"] = self._build_user_payload(settings, session, events)

        self._insert_audit(
            db,
            action_type="preview_evaluated",
            session_id=session_id,
            provider_id=settings["selected_provider_id"],
            tier=settings["selected_tier"],
            context_enabled=settings["context_enabled"],
            allowed=allowed,
            block_reason=block_reason,
            matched_blacklist=matched_blacklist,
            preview_only=True,
            consent_id=consent_id,
            details={"stripped_fields": preview["stripped_fields"]},
        )
        db.conn.commit()
        return preview

    def _validated_settings_payload(self, db, payload: dict, current: dict) -> dict:
        provider_id = payload.get("selected_provider_id", current["selected_provider_id"])
        tier = payload.get("selected_tier", current["selected_tier"])
        cloud_enabled = bool(payload.get("cloud_enabled", current["cloud_enabled"]))
        context_enabled = bool(payload.get("context_enabled", current["context_enabled"]))

        if tier not in TIER_ORDER:
            raise ValueError("selected_tier must be one of: layer_1, layer_2, layer_3")
        if tier != PerceptionTier.LAYER_3.value and context_enabled:
            raise ValueError("context_enabled can only be true when selected_tier is layer_3")

        provider = self._provider_profile(db, provider_id)
        if not provider:
            raise ValueError(f"Unknown provider: {provider_id}")
        if not provider["available"]:
            raise ValueError(provider["status_reason"] or "Selected provider is not available.")
        if tier_at_least(tier, PerceptionTier.LAYER_3.value) and not provider["is_official"]:
            raise ValueError("layer_3 is only available for the official provider in V1a")
        if TIER_ORDER[tier] > TIER_ORDER[provider["max_tier"]]:
            raise ValueError(f"{provider_id} does not support {tier}")

        return {
            "cloud_enabled": cloud_enabled,
            "selected_provider_id": provider_id,
            "selected_tier": tier,
            "context_enabled": context_enabled,
        }

    def _detect_invalidation_reason(self, current: dict, next_settings: dict) -> Optional[str]:
        if current["selected_provider_id"] != next_settings["selected_provider_id"]:
            return "provider_changed"
        if current["selected_tier"] != next_settings["selected_tier"]:
            return "tier_changed"
        if bool(current["context_enabled"]) != bool(next_settings["context_enabled"]):
            return "context_scope_changed"
        return None

    def _invalidate_outdated_consents(self, db) -> None:
        db.conn.execute(
            """
            UPDATE ai_consent_records
            SET invalidated_at = ?, invalidated_reason = 'consent_version_changed'
            WHERE invalidated_at IS NULL AND consent_version != ?
            """,
            (now_iso(), CURRENT_CONSENT_VERSION.version_id),
        )

    def _invalidate_active_consents(self, db, reason: str) -> None:
        db.conn.execute(
            """
            UPDATE ai_consent_records
            SET invalidated_at = ?, invalidated_reason = ?
            WHERE invalidated_at IS NULL
            """,
            (now_iso(), reason),
        )

    def _load_settings_row(self, db) -> dict:
        row = db.conn.execute(
            """
            SELECT cloud_enabled, selected_provider_id, selected_tier, context_enabled, updated_at
            FROM ai_perception_settings
            WHERE settings_id = 1
            """
        ).fetchone()
        return {
            "cloud_enabled": bool_from_db(row["cloud_enabled"]),
            "selected_provider_id": row["selected_provider_id"],
            "selected_tier": row["selected_tier"],
            "context_enabled": bool_from_db(row["context_enabled"]),
            "updated_at": row["updated_at"],
        }

    def _provider_profile(self, db, provider_id: str) -> Optional[dict]:
        row = db.conn.execute(
            """
            SELECT provider_id, display_name, provider_type, is_official, available,
                   enabled, max_tier, status_reason, updated_at
            FROM ai_provider_profiles
            WHERE provider_id = ?
            LIMIT 1
            """,
            (provider_id,),
        ).fetchone()
        return self._provider_row_to_dict(row) if row else None

    def _list_provider_profiles(self, db) -> List[dict]:
        rows = db.conn.execute(
            """
            SELECT provider_id, display_name, provider_type, is_official, available,
                   enabled, max_tier, status_reason, updated_at
            FROM ai_provider_profiles
            ORDER BY is_official DESC, provider_id ASC
            """
        ).fetchall()
        return [self._provider_row_to_dict(row) for row in rows]

    def _active_consent(self, db, provider_id: str, tier: str, context_enabled: bool) -> Optional[dict]:
        row = db.conn.execute(
            """
            SELECT consent_id, provider_id, tier, context_enabled, consent_version,
                   consented_at, invalidated_at, invalidated_reason
            FROM ai_consent_records
            WHERE provider_id = ?
              AND tier = ?
              AND context_enabled = ?
              AND consent_version = ?
              AND invalidated_at IS NULL
            ORDER BY consented_at DESC, consent_id DESC
            LIMIT 1
            """,
            (
                provider_id,
                tier,
                int(context_enabled),
                CURRENT_CONSENT_VERSION.version_id,
            ),
        ).fetchone()
        return self._consent_row_to_dict(row) if row else None

    def _latest_consent(self, db) -> Optional[dict]:
        row = db.conn.execute(
            """
            SELECT consent_id, provider_id, tier, context_enabled, consent_version,
                   consented_at, invalidated_at, invalidated_reason
            FROM ai_consent_records
            ORDER BY consented_at DESC, consent_id DESC
            LIMIT 1
            """
        ).fetchone()
        return self._consent_row_to_dict(row) if row else None

    def _load_session(self, db, session_id: str) -> Optional[dict]:
        row = db.conn.execute(
            """
            SELECT session_id, started_at, ended_at, duration_sec, apps_json,
                   raw_event_ids_json, candidate_scene, primary_source
            FROM behavior_sessions
            WHERE session_id = ?
            LIMIT 1
            """,
            (session_id,),
        ).fetchone()
        if not row:
            return None
        payload = dict(row)
        payload["apps"] = json.loads(payload.pop("apps_json") or "[]")
        payload["raw_event_ids"] = json.loads(payload.pop("raw_event_ids_json") or "[]")
        return payload

    def _load_raw_events(self, db, raw_event_ids: List[str]) -> List[dict]:
        if not raw_event_ids:
            return []
        placeholders = ",".join("?" for _ in raw_event_ids)
        rows = db.conn.execute(
            f"""
            SELECT event_id, event_type, occurred_at, source, source_confidence,
                   app_name, exe_name, window_title, url, activity_state, idle_seconds, context_json
            FROM raw_events
            WHERE event_id IN ({placeholders})
            ORDER BY occurred_at ASC, event_id ASC
            """,
            raw_event_ids,
        ).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["context"] = json.loads(item.pop("context_json") or "{}")
            items.append(item)
        return items

    def _matches_blacklist(self, session: dict, events: List[dict]) -> bool:
        session_apps = {str(app).lower() for app in session.get("apps", []) if app}
        for app_name in session_apps:
            if app_name in DEFAULT_BLACKLIST_APPS:
                return True

        for event in events:
            candidates = [event.get("app_name"), event.get("exe_name")]
            for candidate in candidates:
                if candidate and str(candidate).lower() in DEFAULT_BLACKLIST_APPS:
                    return True
        return False

    def _resolve_block_reason(
        self,
        settings: dict,
        active_consent: Optional[dict],
        session: dict,
        matched_blacklist: bool,
    ) -> Optional[str]:
        if not settings["cloud_enabled"]:
            return "cloud_disabled"
        if not active_consent or settings["consent_required"]:
            return "consent_required"
        if parse_iso(session["started_at"]) < parse_iso(active_consent["consented_at"]):
            return "history_before_consent"
        if matched_blacklist:
            return "blacklisted_app_segment"
        return None

    def _build_user_payload(self, settings: dict, session: dict, events: List[dict]) -> dict:
        session_payload = self._build_behavior_session_payload(settings["selected_tier"], session, events)
        payload = {
            "behavior_session": session_payload,
            "context": None,
            "perception_sequence_view": None,
        }
        if settings["selected_tier"] == PerceptionTier.LAYER_3.value and settings["context_enabled"]:
            payload["context"] = merged_context(events) or None
        if settings["selected_tier"] == PerceptionTier.LAYER_3.value:
            payload["perception_sequence_view"] = self.builder.build(events)
        return payload

    def _build_behavior_session_payload(self, tier: str, session: dict, events: List[dict]) -> dict:
        latest_title = latest_non_empty(
            [event.get("window_title") for event in events if event.get("window_title") != "<redacted>"]
        )
        latest_url = latest_non_empty(
            [
                event.get("url") or (event.get("context") or {}).get("url")
                for event in events
            ]
        )
        latest_activity_state = latest_non_empty([event.get("activity_state") for event in events])
        primary_app = (session.get("apps") or [None])[0]

        payload = {
            "app_name": primary_app,
            "activity_state": latest_activity_state,
            "candidate_scene": session.get("candidate_scene"),
            "duration_sec": session.get("duration_sec"),
        }
        if tier_at_least(tier, PerceptionTier.LAYER_2.value):
            payload["window_title"] = latest_title
            payload["url"] = latest_url
        return payload

    def _stripped_fields(self, tier: str, context_enabled: bool) -> List[str]:
        fields = [
            "clipboard_content",
            "screenshot",
            "screen_recording",
            "ocr_result",
            "raw_keyboard_input",
            "full_raw_event_stream",
        ]
        if tier == PerceptionTier.LAYER_1.value:
            fields.extend(["window_title", "url", "context", "PerceptionSequenceView"])
        elif tier == PerceptionTier.LAYER_2.value:
            fields.extend(["context", "PerceptionSequenceView"])
        elif tier == PerceptionTier.LAYER_3.value and not context_enabled:
            fields.append("context")
        return fields

    def _insert_audit(
        self,
        db,
        *,
        action_type: str,
        session_id: Optional[str],
        provider_id: Optional[str],
        tier: Optional[str],
        context_enabled: bool,
        allowed: bool,
        block_reason: Optional[str],
        matched_blacklist: bool,
        preview_only: bool,
        consent_id: Optional[str],
        details: dict,
    ) -> None:
        db.conn.execute(
            """
            INSERT INTO ai_export_audit
            (audit_id, action_type, session_id, provider_id, tier, context_enabled,
             allowed, block_reason, matched_blacklist, preview_only, consent_id,
             details_json, recorded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                self._generate_id("audit"),
                action_type,
                session_id,
                provider_id,
                tier,
                int(context_enabled),
                int(allowed),
                block_reason,
                int(matched_blacklist),
                int(preview_only),
                consent_id,
                json.dumps(details, ensure_ascii=False),
                now_iso(),
            ),
        )

    def _generate_id(self, prefix: str) -> str:
        return f"{prefix}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(4)}"

    def _provider_type(self, providers: List[dict], provider_id: str) -> Optional[str]:
        for provider in providers:
            if provider["provider_id"] == provider_id:
                return provider["provider_type"]
        return None

    def _provider_row_to_dict(self, row) -> dict:
        return {
            "provider_id": row["provider_id"],
            "display_name": row["display_name"],
            "provider_type": row["provider_type"],
            "is_official": bool_from_db(row["is_official"]),
            "available": bool_from_db(row["available"]),
            "enabled": bool_from_db(row["enabled"]),
            "max_tier": row["max_tier"],
            "status_reason": row["status_reason"],
            "updated_at": row["updated_at"],
        }

    def _consent_row_to_dict(self, row) -> dict:
        return {
            "consent_id": row["consent_id"],
            "provider_id": row["provider_id"],
            "tier": row["tier"],
            "context_enabled": bool_from_db(row["context_enabled"]),
            "consent_version": row["consent_version"],
            "consented_at": row["consented_at"],
            "invalidated_at": row["invalidated_at"],
            "invalidated_reason": row["invalidated_reason"],
            "active": row["invalidated_at"] is None and row["consent_version"] == CURRENT_CONSENT_VERSION.version_id,
        }

    def _audit_row_to_dict(self, row) -> dict:
        return {
            "audit_id": row["audit_id"],
            "action_type": row["action_type"],
            "session_id": row["session_id"],
            "provider_id": row["provider_id"],
            "tier": row["tier"],
            "context_enabled": bool_from_db(row["context_enabled"]),
            "allowed": bool_from_db(row["allowed"]),
            "block_reason": row["block_reason"],
            "matched_blacklist": bool_from_db(row["matched_blacklist"]),
            "preview_only": bool_from_db(row["preview_only"]),
            "consent_id": row["consent_id"],
            "details": json.loads(row["details_json"] or "{}"),
            "recorded_at": row["recorded_at"],
        }


AI_PERCEPTION_SERVICE = AiPerceptionService()
