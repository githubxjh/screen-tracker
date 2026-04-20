#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import datetime
import json
import logging
import uuid
from pathlib import Path
from typing import Any, Dict

try:
    from plyer import notification
except ImportError:
    notification = None


CONFIG_PATH = Path(__file__).resolve().parent.parent / "data" / "reminder_config.json"
DEBUG_RULE_ID = "debug_manual_trigger"
DEBUG_SUPPORTED_TYPES = ("drift_reminder", "continue_tracking")

DEFAULT_CONFIG = {
    "active_level": "standard",
    "levels": {
        "loose": {
            "drift_reminder": {
                "enabled": True,
                "threshold_sec": 3600,
                "cooldown_sec": 3600,
                "target_categories": ["entertainment"],
            },
            "continue_tracking": {
                "enabled": True,
                "threshold_sec": 10800,
                "cooldown_sec": 10800,
                "target_categories": ["work"],
            },
            "project_assign_prompt": {"enabled": True, "threshold_sec": 7200, "cooldown_sec": 86400},
        },
        "standard": {
            "drift_reminder": {
                "enabled": True,
                "threshold_sec": 1800,
                "cooldown_sec": 3600,
                "target_categories": ["entertainment"],
            },
            "continue_tracking": {
                "enabled": True,
                "threshold_sec": 7200,
                "cooldown_sec": 7200,
                "target_categories": ["work"],
            },
            "project_assign_prompt": {"enabled": True, "threshold_sec": 3600, "cooldown_sec": 86400},
        },
        "strict": {
            "drift_reminder": {
                "enabled": True,
                "threshold_sec": 900,
                "cooldown_sec": 1800,
                "target_categories": ["entertainment"],
            },
            "continue_tracking": {
                "enabled": True,
                "threshold_sec": 3600,
                "cooldown_sec": 3600,
                "target_categories": ["work"],
            },
            "project_assign_prompt": {"enabled": True, "threshold_sec": 1800, "cooldown_sec": 86400},
        },
    },
}

logger = logging.getLogger("daemon.reminder")


def clone_default_config() -> Dict[str, Any]:
    return json.loads(json.dumps(DEFAULT_CONFIG))


def normalize_config(config: Dict[str, Any] | None) -> Dict[str, Any]:
    normalized = clone_default_config()
    if not isinstance(config, dict):
        return normalized

    levels = config.get("levels", {})
    if isinstance(levels, dict):
        for level_name, default_level_config in normalized["levels"].items():
            level_override = levels.get(level_name)
            if not isinstance(level_override, dict):
                continue
            for reminder_type, default_reminder_config in default_level_config.items():
                reminder_override = level_override.get(reminder_type)
                if isinstance(reminder_override, dict):
                    default_reminder_config.update(reminder_override)

    active_level = config.get("active_level", normalized["active_level"])
    if active_level in normalized["levels"]:
        normalized["active_level"] = active_level

    return normalized


def save_config(config: Dict[str, Any]) -> Dict[str, Any]:
    normalized = normalize_config(config)
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(normalized, f, indent=4, ensure_ascii=False)
    return normalized


def get_public_config(config: Dict[str, Any] | None = None) -> Dict[str, Any]:
    return normalize_config(config if config is not None else load_config())


def set_active_level(active_level: str) -> Dict[str, Any]:
    config = load_config()
    levels = config.get("levels", {})
    if active_level not in levels:
        available = ", ".join(levels.keys())
        raise ValueError(f"active_level must be one of: {available}")

    config["active_level"] = active_level
    return save_config(config)


def load_config() -> Dict[str, Any]:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return normalize_config(json.load(f))
        except Exception as e:
            logger.error(f"Failed to load reminder_config.json: {e}")

    return save_config(DEFAULT_CONFIG)


def get_current_level_config(config: Dict[str, Any]) -> Dict[str, Any]:
    active = config.get("active_level", "standard")
    levels = config.get("levels", {})
    return levels.get(active, DEFAULT_CONFIG["levels"]["standard"])


def has_recent_reminder(db, session_id: str, reminder_type: str, cooldown_sec: int, now: datetime.datetime) -> bool:
    recent = db.query_interventions(session_id=session_id, types=[reminder_type], limit=1)
    if not recent:
        return False
    last_time = datetime.datetime.fromisoformat(recent[0]["triggered_at"])
    return (now - last_time).total_seconds() < cooldown_sec


def send_notification(message: str, title: str = "ScreenTracker 提醒", timeout: int = 10) -> bool:
    if not notification:
        return False

    try:
        notification.notify(
            title=title,
            message=message,
            timeout=timeout,
            app_icon=None,
        )
        return True
    except Exception as e:
        logger.error(f"Failed to send toast notification: {e}")
        return False


def make_intervention(session_id: str, itype: str, reason: str, now: datetime.datetime) -> Dict[str, Any]:
    return {
        "intervention_id": f"int_{now.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}",
        "session_id": session_id,
        "intervention_type": itype,
        "trigger_reason": reason,
        "triggered_at": now.isoformat(timespec="seconds"),
        "actor": "system",
        "related_label_id": None,
        "generated_rule_id": None,
        "response": None,
        "response_payload": {},
    }


def create_debug_intervention(
    session_id: str,
    intervention_type: str,
    trigger_reason: str,
    now: datetime.datetime | None = None,
    *,
    send_toast: bool = False,
) -> Dict[str, Any]:
    safe_now = now or datetime.datetime.now()
    intervention = make_intervention(session_id, intervention_type, trigger_reason, safe_now)
    intervention["generated_rule_id"] = DEBUG_RULE_ID
    intervention["response_payload"] = {
        "debug": True,
        "debug_source": "manual_trigger",
        "send_toast": bool(send_toast),
    }
    return intervention


def evaluate(db) -> int:
    try:
        config = load_config()
        level_cfg = get_current_level_config(config)
    except Exception as e:
        logger.error(f"Config error in reminder_engine: {e}")
        return 0

    now = datetime.datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    today_start = f"{today_str}T00:00:00"
    today_end = f"{today_str}T23:59:59"

    sessions = db.query_sessions(start=today_start, end=today_end)
    new_interventions = []

    for session in sessions:
        cat = session.get("category_id") or "unknown"
        dur = session.get("duration_sec", 0)
        session_id = session["session_id"]

        cfg_drift = level_cfg.get("drift_reminder", {})
        if cfg_drift.get("enabled", True) and cat in cfg_drift.get("target_categories", []):
            if dur >= cfg_drift.get("threshold_sec", 1800):
                if not has_recent_reminder(db, session_id, "drift_reminder", cfg_drift.get("cooldown_sec", 3600), now):
                    reason = f"你已连续处于分类 [{cat}] 中 {dur // 60} 分钟，是否需要休息？"
                    new_interventions.append(make_intervention(session_id, "drift_reminder", reason, now))
                    send_notification(reason)

        cfg_continue = level_cfg.get("continue_tracking", {})
        if cfg_continue.get("enabled", True) and cat in cfg_continue.get("target_categories", []):
            if dur >= cfg_continue.get("threshold_sec", 7200):
                if not has_recent_reminder(
                    db, session_id, "continue_tracking", cfg_continue.get("cooldown_sec", 7200), now
                ):
                    reason = f"你已连续在分类 [{cat}] 中工作了 {dur // 60} 分钟，是否继续记录？"
                    new_interventions.append(make_intervention(session_id, "continue_tracking", reason, now))

        cfg_proj = level_cfg.get("project_assign_prompt", {})
        if cfg_proj.get("enabled", True) and cat == "work":
            # project_ref is not available in the current query path yet.
            pass

    for inter in new_interventions:
        try:
            db.insert_intervention(inter)
        except Exception as e:
            logger.error(f"Failed to insert intervention {inter['intervention_id']}: {e}")

    return len(new_interventions)
