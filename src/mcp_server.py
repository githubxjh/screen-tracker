#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mcp_server.py — 本地 MCP/HTTP 接口服务
========================================
实现规格书 §6 的全部查询接口和写入接口：

  GET  /health                        健康检查
  POST /mcp/sessions/list             §6.1 list_sessions
  POST /mcp/sessions/detail           §6.2 get_session_detail
  POST /mcp/stats                     §6.3 get_stats
  POST /mcp/interventions/list        §6.4 list_interventions
  POST /mcp/events/submit_ai          §6.5 submit_ai_event
  POST /mcp/sessions/update_labels    §6.6 update_session_labels

鉴权：本地静态 token（V1 最小鉴权方案）
      写接口必须在 Authorization 头携带 Bearer <LOCAL_TOKEN>
      读接口本地信任边界内免鉴权

用法：
  python mcp_server.py               # 默认 5000 端口
  python mcp_server.py --port 5001
"""

import sys
import json
import datetime
import argparse
import secrets
import hashlib
from pathlib import Path

from flask import Flask, request, jsonify, abort

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ai_perception import AI_PERCEPTION_SERVICE
import reminder_engine
from storage import Database, DB_PATH
import collector_control

# ──────────────────────────────────────────────────────────────
# 配置
# ──────────────────────────────────────────────────────────────

TOKEN_FILE = Path(__file__).resolve().parent.parent / "data" / ".local_token"
UI_DIR = Path(__file__).resolve().parent.parent / "ui"

def get_or_create_token() -> str:
    """首次启动生成随机 token，持久化到 data/.local_token"""
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text().strip()
    token = secrets.token_hex(32)
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(token)
    return token

LOCAL_TOKEN = get_or_create_token()

# ──────────────────────────────────────────────────────────────
# Flask 应用
# ──────────────────────────────────────────────────────────────

app = Flask(__name__, static_folder=str(UI_DIR), static_url_path="/ui")
app.config["JSON_AS_ASCII"] = False
if not hasattr(app, "get"):
    app.get = lambda rule, **options: app.route(rule, methods=["GET"], **options)
if not hasattr(app, "post"):
    app.post = lambda rule, **options: app.route(rule, methods=["POST"], **options)


@app.route("/ui/")
def ui_index():
    from flask import send_from_directory
    return send_from_directory(str(UI_DIR), "index.html")


def error_resp(code: str, message: str, retryable: bool = False, status: int = 400):
    return jsonify({"error": {"code": code, "message": message, "retryable": retryable}}), status


def require_auth():
    """验证写接口的 Bearer token"""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return error_resp("UNAUTHORIZED_CALLER", "Missing Authorization header", status=401)
    token = auth[7:]
    # 使用固定时间比较防止时序攻击
    if not secrets.compare_digest(
        hashlib.sha256(token.encode()).digest(),
        hashlib.sha256(LOCAL_TOKEN.encode()).digest()
    ):
        return error_resp("UNAUTHORIZED_CALLER", "Invalid token", status=401)
    return None


def initialize_storage():
    """服务启动时确保 schema 已落地"""
    with Database() as db:
        db.init()
        AI_PERCEPTION_SERVICE.ensure_storage(db)


def generate_label_correction_id(session_id: str, now: datetime.datetime) -> str:
    return "lab_{}_corrected_{}_{}".format(
        session_id,
        now.strftime("%H%M%S"),
        "{:06d}".format(now.microsecond),
    )


def generate_intervention_id(now: datetime.datetime) -> str:
    return "int_{}_{}".format(
        now.strftime("%Y%m%d_%H%M%S"),
        secrets.token_hex(4),
    )


# ── §0 健康检查 ──────────────────────────────────────────────

@app.get("/health")
def health():
    with Database() as db:
        return jsonify({
            "status": "ok",
            "db_path": str(DB_PATH),
            "event_count": db.event_count(),
            "session_count": db.session_count(),
            "latest_event_at": db.latest_event_at(),
            "server_time": datetime.datetime.now().isoformat(),
        })

# ── §0.1 采集控制 ─────────────────────────────────────────────

@app.get("/mcp/collector/status")
def get_collector_status():
    state = collector_control.get_state()
    try:
        with Database() as db:
            latest_event = db.latest_event_at()
    except Exception:
        latest_event = None

    return jsonify({
        "daemon_running": collector_control.is_daemon_running(),
        "is_collecting": state.get("is_collecting", False),
        "shutdown_requested": state.get("shutdown_requested", False),
        "last_heartbeat_at": state.get("last_heartbeat_at"),
        "latest_event_at": latest_event,
        "server_time": datetime.datetime.now().isoformat()
    })

@app.post("/mcp/collector/start")
def start_collector():
    err = require_auth()
    if err:
        return err
        
    body = request.get_json(silent=True) or {}
    options = body.get("options", {})
    start_daemon = options.get("start_daemon", False)
    
    if start_daemon:
        collector_control.start_daemon()
    else:
        if not collector_control.is_daemon_running():
            return error_resp("BACKEND_UNAVAILABLE", "daemon 守护程序未运行，无法开始采集。请带上 start_daemon=True 重试。", status=400)
        collector_control.set_collecting(True)
        
    return jsonify({"success": True})

@app.post("/mcp/collector/stop")
def stop_collector():
    err = require_auth()
    if err:
        return err

    body = request.get_json(silent=True) or {}
    options = body.get("options", {})
    shutdown_daemon = options.get("shutdown_daemon", False)

    if shutdown_daemon:
        collector_control.request_shutdown()
    else:
        collector_control.set_collecting(False)
        
    return jsonify({"success": True})


@app.get("/mcp/reminders/config")
def get_reminder_config():
    try:
        config = reminder_engine.get_public_config()
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify(config)


@app.post("/mcp/reminders/config")
def update_reminder_config():
    err = require_auth()
    if err:
        return err

    body = request.get_json(silent=True) or {}
    active_level = body.get("active_level")
    if not active_level:
        return error_resp("INVALID_ARGUMENT", "active_level is required")

    try:
        config = reminder_engine.set_active_level(active_level)
    except ValueError as e:
        return error_resp("INVALID_ARGUMENT", str(e))
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify(reminder_engine.get_public_config(config))


@app.post("/mcp/reminders/debug/trigger")
def trigger_debug_reminder():
    err = require_auth()
    if err:
        return err

    body = request.get_json(silent=True) or {}
    session_id = body.get("session_id")
    intervention_type = body.get("intervention_type")
    trigger_reason = (body.get("trigger_reason") or "").strip()
    send_toast = body.get("send_toast", True)

    if not session_id or not intervention_type:
        return error_resp("INVALID_ARGUMENT", "session_id and intervention_type are required")

    if intervention_type not in reminder_engine.DEBUG_SUPPORTED_TYPES:
        allowed = ", ".join(reminder_engine.DEBUG_SUPPORTED_TYPES)
        return error_resp("INVALID_ARGUMENT", f"intervention_type must be one of: {allowed}")

    try:
        with Database() as db:
            session_row = db.conn.execute(
                """
                SELECT
                    s.session_id,
                    s.duration_sec,
                    l.category_id,
                    l.label_name
                FROM behavior_sessions s
                LEFT JOIN semantic_labels l
                    ON l.session_id = s.session_id AND l.is_active = 1
                WHERE s.session_id = ?
                LIMIT 1
                """,
                (session_id,),
            ).fetchone()

            if not session_row:
                return error_resp("SESSION_NOT_FOUND", f"{session_id} not found", status=404)

            session = dict(session_row)
            now = datetime.datetime.now()
            if not trigger_reason:
                label_name = session.get("label_name") or session.get("category_id") or "unknown"
                if intervention_type == "drift_reminder":
                    trigger_reason = f"调试触发：[{label_name}] 偏航提醒效果预览"
                else:
                    trigger_reason = f"调试触发：[{label_name}] 提醒效果预览"

            should_send_toast = bool(send_toast) and intervention_type == "drift_reminder"
            intervention = reminder_engine.create_debug_intervention(
                session_id=session_id,
                intervention_type=intervention_type,
                trigger_reason=trigger_reason,
                now=now,
                send_toast=should_send_toast,
            )
            db.insert_intervention(intervention)

        if should_send_toast:
            reminder_engine.send_notification(trigger_reason)
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify({
        "created": True,
        "intervention_id": intervention["intervention_id"],
        "intervention_type": intervention["intervention_type"],
        "session_id": intervention["session_id"],
        "triggered_at": intervention["triggered_at"],
        "debug": True,
    }), 201


@app.get("/mcp/ai-perception/settings")
def get_ai_perception_settings():
    try:
        with Database() as db:
            payload = AI_PERCEPTION_SERVICE.get_settings(db)
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify(payload)


@app.post("/mcp/ai-perception/settings")
def update_ai_perception_settings():
    err = require_auth()
    if err:
        return err

    body = request.get_json(silent=True) or {}
    try:
        with Database() as db:
            payload = AI_PERCEPTION_SERVICE.update_settings(db, body)
    except ValueError as e:
        return error_resp("INVALID_ARGUMENT", str(e))
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify(payload)


@app.get("/mcp/ai-perception/consents")
def list_ai_perception_consents():
    try:
        limit = int(request.args.get("limit", 20))
        with Database() as db:
            payload = AI_PERCEPTION_SERVICE.list_consents(db, limit=limit)
    except ValueError as e:
        return error_resp("INVALID_ARGUMENT", str(e))
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify(payload)


@app.post("/mcp/ai-perception/consent")
def submit_ai_perception_consent():
    err = require_auth()
    if err:
        return err

    body = request.get_json(silent=True) or {}
    try:
        with Database() as db:
            payload = AI_PERCEPTION_SERVICE.submit_consent(db, body)
    except ValueError as e:
        return error_resp("INVALID_ARGUMENT", str(e))
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify(payload), 201


@app.get("/mcp/ai-perception/audit")
def list_ai_perception_audit():
    try:
        limit = int(request.args.get("limit", 20))
        with Database() as db:
            payload = AI_PERCEPTION_SERVICE.list_audit(db, limit=limit)
    except ValueError as e:
        return error_resp("INVALID_ARGUMENT", str(e))
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify(payload)


@app.post("/mcp/ai-perception/preview")
def preview_ai_perception():
    err = require_auth()
    if err:
        return err

    body = request.get_json(silent=True) or {}
    session_id = body.get("session_id")
    if not session_id:
        return error_resp("INVALID_ARGUMENT", "session_id is required")

    try:
        with Database() as db:
            payload = AI_PERCEPTION_SERVICE.preview_session(db, session_id)
    except LookupError:
        return error_resp("SESSION_NOT_FOUND", f"{session_id} not found", status=404)
    except ValueError as e:
        return error_resp("INVALID_ARGUMENT", str(e))
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify(payload)


# ── §6.1 list_sessions ───────────────────────────────────────

@app.post("/mcp/sessions/list")
def list_sessions():
    body = request.get_json(silent=True) or {}
    tr   = body.get("time_range", {})
    filt = body.get("filters", {})

    start = tr.get("start")
    end   = tr.get("end")

    # 基本验证
    if start and end and start > end:
        return error_resp("INVALID_TIME_RANGE", "start must be before end")

    try:
        with Database() as db:
            rows = db.query_sessions(
                start=start,
                end=end,
                category=filt.get("labels", [None])[0] if filt.get("labels") else None,
                min_duration_sec=filt.get("min_duration_sec", 0),
            )
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    items = [
        {
            "session_id":     r["session_id"],
            "started_at":     r["started_at"],
            "ended_at":       r["ended_at"],
            "duration_sec":   r["duration_sec"],
            "primary_source": r["primary_source"],
            "apps":           json.loads(r["apps_json"]),
            "candidate_scene": r["candidate_scene"],
            "label":          r.get("label_name"),
            "category":       r.get("category_id"),
        }
        for r in rows
    ]
    return jsonify({"items": items, "total": len(items)})


# ── §6.2 get_session_detail ──────────────────────────────────

@app.post("/mcp/sessions/detail")
def get_session_detail():
    body       = request.get_json(silent=True) or {}
    session_id = body.get("session_id")

    if not session_id:
        return error_resp("INVALID_ARGUMENT", "session_id is required")

    try:
        with Database() as db:
            session_row = db.conn.execute(
                """
                SELECT *
                FROM behavior_sessions
                WHERE session_id = ?
                LIMIT 1
                """,
                (session_id,),
            ).fetchone()
            label_rows = db.conn.execute(
                """
                SELECT
                    category_id,
                    label_name,
                    confidence,
                    generated_by,
                    is_active
                FROM semantic_labels
                WHERE session_id = ?
                ORDER BY is_active DESC, created_at DESC, label_id DESC
                """,
                (session_id,),
            ).fetchall()
            interventions = db.query_interventions(session_id=session_id)
            raw_event_ids = []
            window_title = None
            if session_row:
                raw_event_ids = json.loads(session_row["raw_event_ids_json"] or "[]")
                if raw_event_ids:
                    placeholders = ",".join(["?"] * len(raw_event_ids))
                    title_row = db.conn.execute(
                        """
                        SELECT window_title
                        FROM raw_events
                        WHERE event_id IN ({})
                          AND COALESCE(window_title, '') != ''
                        ORDER BY occurred_at DESC
                        LIMIT 1
                        """.format(placeholders),
                        raw_event_ids,
                    ).fetchone()
                    window_title = title_row["window_title"] if title_row else None
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    if not session_row:
        return error_resp("SESSION_NOT_FOUND", f"{session_id} not found", status=404)

    s = dict(session_row)
    apps = json.loads(s.get("apps_json") or "[]")

    return jsonify({
        "session": {
            "session_id":       s["session_id"],
            "started_at":       s["started_at"],
            "ended_at":         s["ended_at"],
            "duration_sec":     s["duration_sec"],
            "primary_source":   s["primary_source"],
            "source_confidence": s["source_confidence"],
            "candidate_scene":  s["candidate_scene"],
            "project_ref":      s["project_ref"],
            "apps":             apps,
            "window_title":     window_title,
        },
        "labels": [
            {
                "category_id":  row["category_id"],
                "label_name":   row["label_name"],
                "confidence":   row["confidence"],
                "generated_by": row["generated_by"],
                "is_active":    bool(row["is_active"]),
            }
            for row in label_rows
        ],
        "interventions": interventions,
        "raw_event_ids": raw_event_ids,
    })


# ── §6.3 get_stats ───────────────────────────────────────────

@app.post("/mcp/stats")
def get_stats():
    body = request.get_json(silent=True) or {}
    tr   = body.get("time_range", {})
    start = tr.get("start")
    end   = tr.get("end")
    group_by = body.get("group_by", "category")
    top_n = body.get("top_n")

    if start and end and start > end:
        return error_resp("INVALID_TIME_RANGE", "start must be before end")

    if group_by not in ("category", "day", "app"):
        return error_resp("INVALID_ARGUMENT", "group_by must be 'category', 'day', or 'app'")

    if top_n is not None:
        try:
            top_n = int(top_n)
            if top_n < 1:
                raise ValueError
        except (ValueError, TypeError):
            return error_resp("INVALID_ARGUMENT", "top_n must be a positive integer")

    try:
        with Database() as db:
            rows = db.get_stats(start=start, end=end, group_by=group_by, top_n=top_n)
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    items = [
        {
            "group":         r["category"],
            "duration_sec":  r["total_sec"] or 0,
            "session_count": r["session_count"],
        }
        for r in rows
    ]
    return jsonify({"items": items})


# ── §6.4 list_interventions ──────────────────────────────────

@app.post("/mcp/interventions/list")
def list_interventions():
    body = request.get_json(silent=True) or {}
    tr   = body.get("time_range", {})
    filt = body.get("filters", {})

    start = tr.get("start")
    end   = tr.get("end")
    if start and end and start > end:
        return error_resp("INVALID_TIME_RANGE", "start must be before end")

    try:
        with Database() as db:
            rows = db.query_interventions(
                start=start,
                end=end,
                types=filt.get("types"),
                session_id=filt.get("session_id"),
                pending_only=filt.get("pending_only", False),
                limit=filt.get("limit", 100),
            )
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify({"items": rows, "total": len(rows)})


# ── §6.5 submit_ai_event ─────────────────────────────────────

@app.post("/mcp/events/submit_ai")
def submit_ai_event():
    err = require_auth()
    if err:
        return err

    body    = request.get_json(silent=True) or {}
    payload = body.get("payload", {})

    required = ["agent_name", "action_type", "started_at"]
    for f in required:
        if not payload.get(f):
            return error_resp("INVALID_ARGUMENT", f"payload.{f} is required")

    now = datetime.datetime.now()
    event_id = f"evt_{now.strftime('%Y%m%d_%H%M%S')}_{now.microsecond:06d}"

    event = {
        "event_id":          event_id,
        "event_type":        "ai_action",
        "occurred_at":       payload.get("started_at"),
        "source":            "ai",
        "source_confidence": 0.95,
        "app_name":          payload.get("app_name"),
        "exe_name":          None,
        "window_title":      payload.get("summary"),
        "activity_state":    "active",
        "idle_seconds":      0,
        "context":           payload.get("evidence", {}),
    }

    try:
        with Database() as db:
            db.insert_events([event])
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify({
        "accepted":          True,
        "event_id":          event_id,
        "source":            "ai",
        "source_confidence": 0.95,
    }), 201


# ── §6.6 update_session_labels ───────────────────────────────

@app.post("/mcp/sessions/update_labels")
def update_session_labels():
    err = require_auth()
    if err:
        return err

    body       = request.get_json(silent=True) or {}
    session_id = body.get("session_id")
    changes    = body.get("changes", {})
    actor      = body.get("actor", "unknown")

    if not session_id:
        return error_resp("INVALID_ARGUMENT", "session_id is required")
    if not changes:
        return error_resp("INVALID_ARGUMENT", "changes is required")

    new_category = changes.get("replace_category")
    new_label    = changes.get("replace_label")
    reason       = changes.get("reason", f"由 {actor} 修正")

    if not new_category or not new_label:
        return error_resp("INVALID_ARGUMENT", "changes.replace_category and replace_label are required")

    now      = datetime.datetime.now()
    label_id = generate_label_correction_id(session_id, now)
    intervention_id = generate_intervention_id(now)

    label = {
        "label_id":        label_id,
        "session_id":      session_id,
        "category_id":     new_category,
        "label_name":      new_label,
        "confidence":      1.0,
        "reason":          reason,
        "generated_by":    actor,
        "corrected":       True,
        "corrected_from":  None,
        "is_active":       True,
        "rule_id":         "",
    }
    intervention = {
        "intervention_id":   intervention_id,
        "session_id":        session_id,
        "intervention_type": "label_correction",
        "trigger_reason":    reason,
        "triggered_at":      now.isoformat(),
        "actor":             actor,
        "related_label_id":  label_id,
        "generated_rule_id": None,
        "response":          None,
        "response_payload": {
            "replace_category": new_category,
            "replace_label": new_label,
        },
    }

    try:
        with Database() as db:
            db.apply_label_correction(
                session_id=session_id,
                new_label=label,
                intervention=intervention,
                actor=actor,
            )
    except LookupError:
        return error_resp("SESSION_NOT_FOUND", f"{session_id} not found", status=404)
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify({
        "updated":           True,
        "session_id":        session_id,
        "active_label":      new_label,
        "active_category":   new_category,
        "history_preserved": True,
        "generated_rule_id": None,   # Phase 0: MatchRule 未实现
    })

# ── §6.7 respond_to_intervention ──────────────────────────────

@app.post("/mcp/interventions/respond")
def respond_to_intervention():
    err = require_auth()
    if err:
        return err

    body = request.get_json(silent=True) or {}
    intervention_id = body.get("intervention_id")
    response_status = body.get("response")

    if not intervention_id or not response_status:
        return error_resp("INVALID_ARGUMENT", "intervention_id and response are required")

    try:
        with Database() as db:
            db.update_intervention_response(intervention_id, response_status)
    except Exception as e:
        return error_resp("BACKEND_UNAVAILABLE", str(e), retryable=True, status=503)

    return jsonify({"updated": True, "intervention_id": intervention_id, "response": response_status})



# ──────────────────────────────────────────────────────────────
# 启动
# ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MCP 本地接口服务")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    initialize_storage()

    print("=" * 55)
    print("  屏幕检测系统 — MCP 本地接口服务")
    print("=" * 55)
    print(f"  地址  : http://{args.host}:{args.port}")
    print(f"  Token : {LOCAL_TOKEN[:16]}...  (完整 token 见 data/.local_token)")
    print(f"  数据库: {DB_PATH}")
    print()
    print("  接口列表：")
    print("    GET  /health")
    print("    POST /mcp/sessions/list")
    print("    POST /mcp/sessions/detail")
    print("    POST /mcp/stats")
    print("    POST /mcp/interventions/list")
    print("    POST /mcp/events/submit_ai      [需 token]")
    print("    POST /mcp/sessions/update_labels [需 token]")
    print("    POST /mcp/interventions/respond  [需 token]")
    print("=" * 55)

    app.run(host=args.host, port=args.port, debug=False)
