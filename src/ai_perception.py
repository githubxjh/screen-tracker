#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI 感知层授权与预览服务。

V1b 在 V1a 本地边界闭环基础上，锁定 canonical outbound contract v1、
consent 选项式 UI 和 PerceptionSequenceView wire shape，并接入真实云端出站骨架。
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
    version_id="2026-04-25.v1b",
    updated_at="2026-04-25T00:00:00+08:00",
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
    "retention_request_days": 30,
    "retention_aggregate_days": 180,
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
        "status_reason": "V1b 已锁定 canonical outbound contract，真实云端出站接入中。",
    },
    {
        "provider_id": "custom_http",
        "display_name": "第三方 / 自定义 Endpoint",
        "provider_type": "third_party",
        "is_official": False,
        "available": False,
        "enabled": False,
        "max_tier": PerceptionTier.LAYER_2.value,
        "status_reason": "V1b 第三方 provider 继续保留占位与责任边界说明，不进入真实发送路径。",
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
    "no_local_storage",
)

TIER_OPTIONS = [
    {
        "tier": "layer_1",
        "label": "Layer 1 · 基础感知",
        "description": "应用名、活跃状态、场景分类、持续时长",
        "fields": ["app_name", "activity_state", "candidate_scene", "duration_sec"],
        "recommended": False,
    },
    {
        "tier": "layer_2",
        "label": "Layer 2 · 场景理解（推荐）",
        "description": "Layer 1 全部 + 窗口标题、URL",
        "fields": ["app_name", "activity_state", "candidate_scene", "duration_sec", "window_title", "url"],
        "recommended": True,
    },
    {
        "tier": "layer_3",
        "label": "Layer 3 · 深度感知",
        "description": "Layer 2 全部 + 行为序列视图、上下文摘要",
        "fields": ["app_name", "activity_state", "candidate_scene", "duration_sec", "window_title", "url", "PerceptionSequenceView", "context_fragments"],
        "recommended": False,
    },
]

NOTICE_REQUIREMENTS = [
    {
        "id": "no_local_storage",
        "title": "推断完成后本地不保留副本",
        "description": "用户内容负载仅在内存中处理，推断完成或失败后立即释放，不落盘存储。",
    },
]

THIRD_PARTY_BOUNDARIES = [
    "系统必须明确标识“你正在使用第三方 provider，官方不对其数据处理方式负责”。",
    "第三方 endpoint 默认关闭，不得静默启用。",
    "切换或更新 endpoint 时，必须重新展示字段范围并重新确认。",
    "不得因官方 provider 不可用而自动回退到第三方 provider。",
]

OFFICIAL_CONTRACT = {
    "contract_version": "official_ai_perception_v1",
    "user_payload": {
        "layer_1": ["app_name", "activity_state", "candidate_scene", "duration_sec"],
        "layer_2": ["app_name", "activity_state", "candidate_scene", "duration_sec", "window_title", "url"],
        "layer_3": ["app_name", "activity_state", "candidate_scene", "duration_sec", "window_title", "url", "context_fragments", "PerceptionSequenceView"],
    },
    "operational_metadata": [
        "request_id, provider_id, contract_version, consent_version, requested_at",
        "response_status, latency_ms, error_code, client_version",
        "不包含 token_usage / billing_amount（本地 audit 记录）",
        "不包含 session_id / app_name / window_title / url / context",
        "请求级元数据默认保留 30 天，日级聚合默认保留 180 天（用户可配置）",
    ],
    "runtime_boundaries": [
        "fail-close：官方 provider 调用失败时直接返回失败，不自动降级或切换",
        "不落盘：user_payload 只在内存中存在，推断完成或失败后立即释放",
        "不历史补发：consent 生效前的历史会话不补发，失败请求不落盘排队",
        "preview 与 real send 强制复用同一 contract builder",
    ],
}

AI_PERCEPTION_DDL = """
CREATE TABLE IF NOT EXISTS ai_perception_settings (
    settings_id            INTEGER PRIMARY KEY CHECK (settings_id = 1),
    cloud_enabled          INTEGER NOT NULL DEFAULT 0,
    selected_provider_id   TEXT NOT NULL DEFAULT 'official_cloud',
    selected_tier          TEXT NOT NULL DEFAULT 'layer_1',
    context_enabled        INTEGER NOT NULL DEFAULT 0,
    retention_request_days INTEGER NOT NULL DEFAULT 30,
    retention_aggregate_days INTEGER NOT NULL DEFAULT 180,
    updated_at             TEXT NOT NULL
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
    """构造 canonical outbound DTO v1（脱敏序列视图），不暴露完整 RawEvent 原始流。"""

    def build(self, events: List[dict]) -> dict:
        if not events:
            return {"version": "v1", "event_count": 0, "events": []}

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
                    "offset_sec": int((occurred_at - base_time).total_seconds()),
                }
            )

        return {
            "version": "v1",
            "event_count": len(payload_events),
            "events": payload_events,
        }


CONTEXT_FRAGMENT_MAX_TEXT = 512
CONTEXT_FRAGMENT_MAX_TOTAL = 1024
CONTEXT_FRAGMENT_MAX_COUNT = 3


def build_canonical_envelope_v1(
    *,
    tier: str,
    behavior_session: dict,
    perception_sequence_view: Optional[dict],
    context_fragments: Optional[List[dict]],
    provider_id: str,
    consent_version: str,
    client_version: str = "0.1.0",
) -> dict:
    """构造 official_ai_perception_v1 出站 envelope（preview 与 real send 共用）。"""
    user_payload: Dict[str, Any] = {
        "tier": tier,
        "behavior_session": behavior_session,
    }
    if perception_sequence_view is not None:
        user_payload["perception_sequence_view"] = perception_sequence_view
    if context_fragments is not None:
        user_payload["context_fragments"] = context_fragments

    return {
        "contract_version": "official_ai_perception_v1",
        "user_payload": user_payload,
        "operational_metadata": {
            "request_id": _generate_request_id(),
            "provider_id": provider_id,
            "contract_version": "official_ai_perception_v1",
            "consent_version": consent_version,
            "requested_at": now_iso(),
            "response_status": None,
            "latency_ms": None,
            "error_code": None,
            "client_version": client_version,
        },
    }


def _generate_request_id() -> str:
    return f"req_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}_{secrets.token_hex(6)}"


def build_context_fragments(context: Optional[dict]) -> Optional[List[dict]]:
    """将自由形态 context dict 转为受控 context_fragments 列表。

    规则（V1 保守默认值，后续可根据实际效果调整）：
    - 单条 text 最长 512 字符
    - 最多 3 条 fragments
    - text 总长上限 1024 字符
    """
    if not context:
        return None

    fragments: List[dict] = []
    total_chars = 0

    for key, value in context.items():
        if not isinstance(value, (str, int, float, bool)):
            continue
        text = str(value).strip()
        if not text:
            continue
        if len(fragments) >= CONTEXT_FRAGMENT_MAX_COUNT:
            break
        truncated = text[:CONTEXT_FRAGMENT_MAX_TEXT]
        if total_chars + len(truncated) > CONTEXT_FRAGMENT_MAX_TOTAL:
            remaining = CONTEXT_FRAGMENT_MAX_TOTAL - total_chars
            if remaining > 0:
                truncated = truncated[:remaining]
            else:
                break
        fragments.append({"source": "context", "kind": key, "text": truncated})
        total_chars += len(truncated)

    return fragments if fragments else None


class AiPerceptionService:
    def __init__(self):
        self.builder = PerceptionSequenceViewBuilder()

    def ensure_storage(self, db) -> None:
        db.conn.executescript(AI_PERCEPTION_DDL)
        self._migrate_settings_columns(db)
        db.conn.execute(
            """
            INSERT OR IGNORE INTO ai_perception_settings
            (settings_id, cloud_enabled, selected_provider_id, selected_tier, context_enabled,
             retention_request_days, retention_aggregate_days, updated_at)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(DEFAULT_SETTINGS["cloud_enabled"]),
                DEFAULT_SETTINGS["selected_provider_id"],
                DEFAULT_SETTINGS["selected_tier"],
                int(DEFAULT_SETTINGS["context_enabled"]),
                DEFAULT_SETTINGS["retention_request_days"],
                DEFAULT_SETTINGS["retention_aggregate_days"],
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
            "tier_options": TIER_OPTIONS,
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
            SET cloud_enabled = ?, selected_provider_id = ?, selected_tier = ?, context_enabled = ?,
                retention_request_days = ?, retention_aggregate_days = ?, updated_at = ?
            WHERE settings_id = 1
            """,
            (
                int(next_settings["cloud_enabled"]),
                next_settings["selected_provider_id"],
                next_settings["selected_tier"],
                int(next_settings["context_enabled"]),
                next_settings["retention_request_days"],
                next_settings["retention_aggregate_days"],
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
                for key in ("cloud_enabled", "selected_provider_id", "selected_tier", "context_enabled",
                            "retention_request_days", "retention_aggregate_days")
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
            details={
                "confirmations": sorted(confirmations.keys()),
                "tier_label": tier,
            },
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

        provider_type = self._provider_type(settings["providers"], settings["selected_provider_id"])
        preview = {
            "session_id": session_id,
            "allowed": allowed,
            "block_reason": block_reason,
            "matched_blacklist": matched_blacklist,
            "settings": {
                key: settings[key]
                for key in ("cloud_enabled", "selected_provider_id", "selected_tier", "context_enabled")
            },
            "canonical_envelope": None,
            "preview_metadata": {
                "provider_id": settings["selected_provider_id"],
                "provider_type": provider_type,
                "preview_generated_at": now_iso(),
                "preview_only": True,
                "consent_version": CURRENT_CONSENT_VERSION.version_id,
                "fail_close_message": None,
            },
            "stripped_fields": self._stripped_fields(settings["selected_tier"], settings["context_enabled"]),
        }

        if allowed:
            preview["canonical_envelope"] = self._build_user_payload(settings, session, events)
        else:
            preview["preview_metadata"]["fail_close_message"] = self._fail_close_message(block_reason)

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

    @staticmethod
    def _fail_close_message(block_reason: Optional[str]) -> Optional[str]:
        if not block_reason:
            return None
        messages = {
            "cloud_disabled": "云端 AI 感知暂时不可用（云端感知已关闭），本地记录不受影响。",
            "consent_required": "云端 AI 感知暂时不可用（等待授权确认），本地记录不受影响。",
            "history_before_consent": "云端 AI 感知暂时不可用（会话开始于授权之前），本地记录不受影响。",
            "blacklisted_app_segment": "云端 AI 感知暂时不可用（会话包含受保护应用），本地记录不受影响。",
        }
        return messages.get(block_reason, f"云端 AI 感知暂时不可用（{block_reason}），本地记录不受影响。")

    def _validated_settings_payload(self, db, payload: dict, current: dict) -> dict:
        provider_id = payload.get("selected_provider_id", current["selected_provider_id"])
        tier = payload.get("selected_tier", current["selected_tier"])
        cloud_enabled = bool(payload.get("cloud_enabled", current["cloud_enabled"]))
        context_enabled = bool(payload.get("context_enabled", current["context_enabled"]))
        retention_request_days = int(payload.get("retention_request_days", current.get("retention_request_days", 30)))
        retention_aggregate_days = int(payload.get("retention_aggregate_days", current.get("retention_aggregate_days", 180)))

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
            raise ValueError("layer_3 is only available for the official provider in V1b")
        if TIER_ORDER[tier] > TIER_ORDER[provider["max_tier"]]:
            raise ValueError(f"{provider_id} does not support {tier}")

        return {
            "cloud_enabled": cloud_enabled,
            "selected_provider_id": provider_id,
            "selected_tier": tier,
            "context_enabled": context_enabled,
            "retention_request_days": retention_request_days,
            "retention_aggregate_days": retention_aggregate_days,
        }

    def _detect_invalidation_reason(self, current: dict, next_settings: dict) -> Optional[str]:
        if current["selected_provider_id"] != next_settings["selected_provider_id"]:
            return "provider_changed"
        if current["selected_tier"] != next_settings["selected_tier"]:
            return "tier_changed"
        if bool(current["context_enabled"]) != bool(next_settings["context_enabled"]):
            return "context_scope_changed"
        if int(current.get("retention_request_days", 30)) != int(next_settings.get("retention_request_days", 30)):
            return "retention_policy_changed"
        if int(current.get("retention_aggregate_days", 180)) != int(next_settings.get("retention_aggregate_days", 180)):
            return "retention_policy_changed"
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

    @staticmethod
    def _migrate_settings_columns(db) -> None:
        cols = {row[1] for row in db.conn.execute("PRAGMA table_info('ai_perception_settings')").fetchall()}
        if "retention_request_days" not in cols:
            db.conn.execute(
                "ALTER TABLE ai_perception_settings ADD COLUMN retention_request_days INTEGER NOT NULL DEFAULT 30"
            )
        if "retention_aggregate_days" not in cols:
            db.conn.execute(
                "ALTER TABLE ai_perception_settings ADD COLUMN retention_aggregate_days INTEGER NOT NULL DEFAULT 180"
            )

    def _load_settings_row(self, db) -> dict:
        row = db.conn.execute(
            """
            SELECT cloud_enabled, selected_provider_id, selected_tier, context_enabled,
                   retention_request_days, retention_aggregate_days, updated_at
            FROM ai_perception_settings
            WHERE settings_id = 1
            """
        ).fetchone()
        return {
            "cloud_enabled": bool_from_db(row["cloud_enabled"]),
            "selected_provider_id": row["selected_provider_id"],
            "selected_tier": row["selected_tier"],
            "context_enabled": bool_from_db(row["context_enabled"]),
            "retention_request_days": int(row["retention_request_days"]),
            "retention_aggregate_days": int(row["retention_aggregate_days"]),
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
        tier = settings["selected_tier"]
        session_payload = self._build_behavior_session_payload(tier, session, events)

        psv = None
        context_fragments = None
        if tier == PerceptionTier.LAYER_3.value:
            psv = self.builder.build(events)
            if settings["context_enabled"]:
                context_fragments = build_context_fragments(merged_context(events))

        provider_id = settings["selected_provider_id"]
        consented = settings.get("active_consent") or {}
        consent_version = consented.get("consent_version") or CURRENT_CONSENT_VERSION.version_id

        return build_canonical_envelope_v1(
            tier=tier,
            behavior_session=session_payload,
            perception_sequence_view=psv,
            context_fragments=context_fragments,
            provider_id=provider_id,
            consent_version=consent_version,
        )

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
            fields.extend(["window_title", "url", "context_fragments", "PerceptionSequenceView"])
        elif tier == PerceptionTier.LAYER_2.value:
            fields.extend(["context_fragments", "PerceptionSequenceView"])
        elif tier == PerceptionTier.LAYER_3.value and not context_enabled:
            fields.append("context_fragments")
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
