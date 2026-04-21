#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
storage.py — SQLite 持久化层
========================================
对外暴露：
  - Database.init()                  初始化表结构
  - Database.insert_events(...)
  - Database.insert_session(...)
  - Database.insert_label(...)
  - Database.insert_intervention(...)
  - Database.apply_label_correction(...)
  - Database.query_sessions(...)
  - Database.query_interventions(...)
  - Database.get_stats(...)
  - Database.last_event_seq()        用于 event_id 序号续接

数据库文件位置：data/tracker.db
Schema 版本：V2（V1 基础上补充 AI 感知授权落地所需字段）
"""

import sqlite3
import json
import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "tracker.db"
SCHEMA_VERSION = 2


# ──────────────────────────────────────────────────────────────
# DDL：建表语句
# ──────────────────────────────────────────────────────────────

DDL = """
PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- 版本控制表
CREATE TABLE IF NOT EXISTS schema_meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

-- 原始事件表（对应规格书 §4.2 RawEvent）
CREATE TABLE IF NOT EXISTS raw_events (
    event_id          TEXT PRIMARY KEY,
    event_type        TEXT NOT NULL,
    occurred_at       TEXT NOT NULL,        -- ISO 8601
    source            TEXT NOT NULL DEFAULT 'human',
    source_confidence REAL NOT NULL DEFAULT 0.95,
    app_name          TEXT,
    exe_name          TEXT,
    window_title      TEXT,
    url               TEXT,
    activity_state    TEXT,
    idle_seconds      REAL,
    context_json      TEXT DEFAULT '{}'     -- JSON blob
);
CREATE INDEX IF NOT EXISTS idx_raw_events_occurred
    ON raw_events(occurred_at);
CREATE INDEX IF NOT EXISTS idx_raw_events_app
    ON raw_events(app_name);

-- 行为会话表（对应规格书 §4.3 BehaviorSession）
CREATE TABLE IF NOT EXISTS behavior_sessions (
    session_id        TEXT PRIMARY KEY,
    schema_version    INTEGER NOT NULL DEFAULT 1,
    started_at        TEXT NOT NULL,
    ended_at          TEXT NOT NULL,
    duration_sec      INTEGER NOT NULL,
    primary_source    TEXT NOT NULL DEFAULT 'human',
    source_confidence REAL NOT NULL DEFAULT 0.95,
    apps_json         TEXT NOT NULL DEFAULT '[]',     -- JSON 数组
    raw_event_ids_json TEXT NOT NULL DEFAULT '[]',
    candidate_scene   TEXT NOT NULL DEFAULT 'unknown',
    project_ref       TEXT,
    label_ids_json    TEXT NOT NULL DEFAULT '[]',
    status            TEXT NOT NULL DEFAULT 'closed',
    event_count       INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_sessions_started
    ON behavior_sessions(started_at);
CREATE INDEX IF NOT EXISTS idx_sessions_scene
    ON behavior_sessions(candidate_scene);

-- 语义标签表（对应规格书 §4.4 SemanticLabel）
CREATE TABLE IF NOT EXISTS semantic_labels (
    label_id         TEXT PRIMARY KEY,
    session_id       TEXT NOT NULL REFERENCES behavior_sessions(session_id),
    category_id      TEXT NOT NULL,
    label_name       TEXT NOT NULL,
    confidence       REAL NOT NULL,
    reason           TEXT,
    generated_by     TEXT NOT NULL DEFAULT 'rule_engine',
    corrected        INTEGER NOT NULL DEFAULT 0,    -- BOOLEAN
    corrected_from   TEXT,
    is_active        INTEGER NOT NULL DEFAULT 1,    -- BOOLEAN
    rule_id          TEXT,
    created_at       TEXT NOT NULL DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_labels_session
    ON semantic_labels(session_id);
CREATE INDEX IF NOT EXISTS idx_labels_category
    ON semantic_labels(category_id);

-- 干预记录表（对应规格书 §4.6 InterventionRecord）
CREATE TABLE IF NOT EXISTS interventions (
    intervention_id   TEXT PRIMARY KEY,
    session_id        TEXT NOT NULL REFERENCES behavior_sessions(session_id),
    intervention_type TEXT NOT NULL,
    trigger_reason    TEXT NOT NULL,
    triggered_at      TEXT NOT NULL,
    actor             TEXT NOT NULL,
    related_label_id  TEXT,
    generated_rule_id TEXT,
    response          TEXT,
    response_payload  TEXT NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_interventions_triggered
    ON interventions(triggered_at);
CREATE INDEX IF NOT EXISTS idx_interventions_session
    ON interventions(session_id);
CREATE INDEX IF NOT EXISTS idx_interventions_type
    ON interventions(intervention_type);
CREATE INDEX IF NOT EXISTS idx_labels_session_active
    ON semantic_labels(session_id, is_active);
"""


# ──────────────────────────────────────────────────────────────
# 数据库类
# ──────────────────────────────────────────────────────────────

class Database:

    def __init__(self, path: Optional[Path] = None):
        self.path = Path(path) if path else DB_PATH
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: Optional[sqlite3.Connection] = None

    # ── 连接管理 ──

    def connect(self) -> "Database":
        self._conn = sqlite3.connect(str(self.path))
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        return self

    def close(self):
        if self._conn:
            self._conn.close()
            self._conn = None

    def __enter__(self):
        return self.connect()

    def __exit__(self, *args):
        self.close()

    @property
    def conn(self) -> sqlite3.Connection:
        if not self._conn:
            raise RuntimeError("Database not connected. Use 'with Database() as db:'")
        return self._conn

    # ── 初始化 ──

    def init(self):
        """建表并写入 schema 版本"""
        self.conn.executescript(DDL)
        self._ensure_column("raw_events", "url TEXT")
        self.conn.execute(
            "INSERT OR REPLACE INTO schema_meta VALUES (?,?)",
            ("schema_version", str(SCHEMA_VERSION))
        )
        self.conn.execute(
            "INSERT OR REPLACE INTO schema_meta VALUES (?,?)",
            ("initialized_at", datetime.datetime.now().isoformat())
        )
        self.conn.commit()
        return self

    # ── 写入 ──

    def insert_events(self, events: List[dict]) -> int:
        """批量插入原始事件，已存在则忽略（幂等）"""
        sql = """
            INSERT OR IGNORE INTO raw_events
            (event_id, event_type, occurred_at, source, source_confidence,
             app_name, exe_name, window_title, url, activity_state, idle_seconds, context_json)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """
        rows = [
            (
                e["event_id"],
                e.get("event_type", "app_focus"),
                e["occurred_at"],
                e.get("source", "human"),
                e.get("source_confidence", 0.95),
                e.get("app_name"),
                e.get("exe_name"),
                e.get("window_title"),
                e.get("url"),
                e.get("activity_state"),
                e.get("idle_seconds"),
                json.dumps(e.get("context", {}), ensure_ascii=False),
            )
            for e in events
        ]
        with self.conn:
            self.conn.executemany(sql, rows)
        return len(rows)

    def insert_session(self, session: dict) -> bool:
        """插入或替换一个 BehaviorSession"""
        sql = """
            INSERT OR REPLACE INTO behavior_sessions
            (session_id, schema_version, started_at, ended_at, duration_sec,
             primary_source, source_confidence, apps_json, raw_event_ids_json,
             candidate_scene, status, event_count)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
        """
        with self.conn:
            self.conn.execute(sql, (
                session["session_id"],
                session.get("schema_version", 1),
                session["started_at"],
                session["ended_at"],
                session["duration_sec"],
                session.get("primary_source", "human"),
                session.get("source_confidence", 0.95),
                json.dumps(session.get("apps", []), ensure_ascii=False),
                json.dumps(session.get("raw_event_ids", []), ensure_ascii=False),
                session.get("candidate_scene", "unknown"),
                session.get("status", "closed"),
                session.get("event_count", 0),
            ))
        return True

    def insert_label(self, label: dict) -> bool:
        """插入或替换一个 SemanticLabel"""
        with self.conn:
            self._insert_label(self.conn, label, replace=True)
        return True

    def insert_intervention(self, intervention: dict) -> bool:
        """插入一条 InterventionRecord"""
        with self.conn:
            self._insert_intervention(self.conn, intervention)
        return True

    def apply_label_correction(
        self,
        session_id: str,
        new_label: dict,
        intervention: dict,
        actor: str,
    ) -> Dict[str, Any]:
        """
        原子执行：
        1. 读取当前活动标签
        2. 旧标签失活
        3. 插入新标签
        4. 插入 intervention
        """
        with self.conn:
            session = self.conn.execute(
                "SELECT session_id FROM behavior_sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            if not session:
                raise LookupError("session_not_found")

            old_label = self.conn.execute(
                """
                SELECT label_id
                FROM semantic_labels
                WHERE session_id = ? AND is_active = 1
                ORDER BY created_at DESC, label_id DESC
                LIMIT 1
                """,
                (session_id,),
            ).fetchone()

            old_label_id = old_label["label_id"] if old_label else None
            if old_label_id:
                self.conn.execute(
                    "UPDATE semantic_labels SET is_active = 0 WHERE label_id = ?",
                    (old_label_id,),
                )

            label_record = dict(new_label)
            label_record["session_id"] = session_id
            label_record["generated_by"] = actor
            label_record["corrected"] = True
            label_record["corrected_from"] = old_label_id
            label_record["is_active"] = True
            self._insert_label(self.conn, label_record, replace=False)

            payload = intervention.get("response_payload", {}) or {}
            payload = dict(payload)
            payload["new_label_id"] = label_record["label_id"]
            payload["replaced_label_id"] = old_label_id

            intervention_record = dict(intervention)
            intervention_record["session_id"] = session_id
            intervention_record["actor"] = actor
            intervention_record["related_label_id"] = label_record["label_id"]
            intervention_record["response_payload"] = payload
            self._insert_intervention(self.conn, intervention_record)

        return {
            "session_id": session_id,
            "label_id": label_record["label_id"],
            "old_label_id": old_label_id,
            "intervention_id": intervention_record["intervention_id"],
        }

    # ── 查询 ──

    def query_sessions(
        self,
        start: Optional[str] = None,
        end: Optional[str] = None,
        category: Optional[str] = None,
        min_duration_sec: int = 0,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        查询行为会话列表（对应规格书接口 §6.1 list_sessions）
        """
        conditions = ["s.duration_sec >= ?"]
        params: list = [min_duration_sec]

        if start:
            conditions.append("s.started_at >= ?")
            params.append(start)
        if end:
            conditions.append("s.ended_at <= ?")
            params.append(end)
        if category:
            conditions.append("l.category_id = ?")
            params.append(category)

        where = " AND ".join(conditions)

        sql = f"""
            SELECT
                s.session_id, s.started_at, s.ended_at, s.duration_sec,
                s.primary_source, s.candidate_scene, s.apps_json, s.project_ref,
                l.category_id, l.label_name, l.confidence,
                l.generated_by, l.is_active
            FROM behavior_sessions s
            LEFT JOIN semantic_labels l
                ON l.session_id = s.session_id AND l.is_active = 1
            WHERE {where}
            ORDER BY s.started_at
            LIMIT ?
        """
        params.append(limit)

        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def query_interventions(
        self,
        start: Optional[str] = None,
        end: Optional[str] = None,
        types: Optional[List[str]] = None,
        session_id: Optional[str] = None,
        pending_only: bool = False,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        """
        查询 InterventionRecord（对应规格书接口 §6.4 list_interventions）
        """
        conditions = ["1 = 1"]
        params = []

        if start:
            conditions.append("triggered_at >= ?")
            params.append(start)
        if end:
            conditions.append("triggered_at <= ?")
            params.append(end)
        if session_id:
            conditions.append("session_id = ?")
            params.append(session_id)
        if pending_only:
            conditions.append("response IS NULL")
        if types:
            placeholders = ",".join(["?"] * len(types))
            conditions.append("intervention_type IN ({})".format(placeholders))
            params.extend(types)

        where = " AND ".join(conditions)
        sql = """
            SELECT
                intervention_id,
                session_id,
                intervention_type,
                trigger_reason,
                triggered_at,
                actor,
                related_label_id,
                generated_rule_id,
                response,
                response_payload
            FROM interventions
            WHERE {}
            ORDER BY triggered_at DESC, intervention_id DESC
            LIMIT ?
        """.format(where)
        params.append(limit)

        rows = self.conn.execute(sql, params).fetchall()
        items = []
        for row in rows:
            item = dict(row)
            item["response_payload"] = json.loads(item.get("response_payload") or "{}")
            items.append(item)
        return items

    def update_intervention_response(self, intervention_id: str, response: str) -> None:
        """更新干预记录的用户响应状态"""
        with self.conn:
            self.conn.execute(
                "UPDATE interventions SET response = ? WHERE intervention_id = ?",
                (response, intervention_id)
            )

    def get_stats(
        self,
        start: Optional[str] = None,
        end: Optional[str] = None,
        group_by: str = "category",
        top_n: Optional[int] = None,
    ) -> List[Dict]:
        """
        按 category/day/app 聚合统计（对应规格书接口 §6.3 get_stats）
        - group_by='category': 按主类聚合（默认，即当前行为）
        - group_by='day':      按日期聚合，group 字段格式 YYYY-MM-DD
        - group_by='app':      按主应用聚合，取 apps_json 第一个元素
        - top_n: 若指定，只返回前 N 条，其余合并为 _other
        """
        conditions = []
        params: list = []
        if start:
            conditions.append("s.started_at >= ?")
            params.append(start)
        if end:
            conditions.append("s.ended_at <= ?")
            params.append(end)

        where = ("WHERE " + " AND ".join(conditions)) if conditions else ""

        if group_by == "day":
            group_expr = "date(s.started_at)"
        elif group_by == "app":
            group_expr = "COALESCE(json_extract(s.apps_json, '$[0]'), 'unknown')"
        else:
            group_expr = "COALESCE(l.category_id, 'unknown')"

        # category 模式需要 JOIN semantic_labels，其他模式也 JOIN 以保持一致
        sql = f"""
            SELECT
                {group_expr} AS group_key,
                COUNT(DISTINCT s.session_id) AS session_count,
                SUM(s.duration_sec) AS total_sec
            FROM behavior_sessions s
            LEFT JOIN semantic_labels l
                ON l.session_id = s.session_id AND l.is_active = 1
            {where}
            GROUP BY group_key
            ORDER BY total_sec DESC
        """
        rows = self.conn.execute(sql, params).fetchall()
        items = [{"category": r["group_key"], "total_sec": r["total_sec"] or 0, "session_count": r["session_count"]} for r in rows]

        if top_n and len(items) > top_n:
            top_items = items[:top_n]
            rest = items[top_n:]
            other = {
                "category": "_other",
                "total_sec": sum(r["total_sec"] for r in rest),
                "session_count": sum(r["session_count"] for r in rest),
            }
            items = top_items + [other]

        return items

    def last_event_seq(self, date_str: str) -> int:
        """返回当天已存储的最大事件序号（用于 event_id 续接）"""
        # event_id 格式：evt_YYYYMMDD_HHMMSS_microseconds，不需要全局序号了
        # 保留此接口供未来使用
        return 0

    def session_count(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) FROM behavior_sessions").fetchone()
        return row[0]

    def event_count(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) FROM raw_events").fetchone()
        return row[0]

    def latest_event_at(self) -> str | None:
        row = self.conn.execute(
            """
            SELECT occurred_at
            FROM raw_events
            ORDER BY occurred_at DESC
            LIMIT 1
            """
        ).fetchone()
        return row[0] if row and row[0] else None

    def _ensure_column(self, table_name: str, column_definition: str) -> None:
        column_name = column_definition.split()[0]
        rows = self.conn.execute(f"PRAGMA table_info({table_name})").fetchall()
        existing = {row["name"] for row in rows}
        if column_name not in existing:
            self.conn.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_definition}")

    # ── 内部辅助 ──

    def _insert_label(self, executor, label: dict, replace: bool = False) -> None:
        verb = "INSERT OR REPLACE" if replace else "INSERT"
        executor.execute(
            """
            {} INTO semantic_labels
            (label_id, session_id, category_id, label_name, confidence,
             reason, generated_by, corrected, corrected_from, is_active, rule_id)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """.format(verb),
            (
                label["label_id"],
                label["session_id"],
                label["category_id"],
                label["label_name"],
                label["confidence"],
                label.get("reason", ""),
                label.get("generated_by", "rule_engine"),
                int(label.get("corrected", False)),
                label.get("corrected_from"),
                int(label.get("is_active", True)),
                label.get("rule_id", ""),
            ),
        )

    def _insert_intervention(self, executor, intervention: dict) -> None:
        executor.execute(
            """
            INSERT INTO interventions
            (intervention_id, session_id, intervention_type, trigger_reason,
             triggered_at, actor, related_label_id, generated_rule_id,
             response, response_payload)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            """,
            (
                intervention["intervention_id"],
                intervention["session_id"],
                intervention["intervention_type"],
                intervention.get("trigger_reason", ""),
                intervention["triggered_at"],
                intervention["actor"],
                intervention.get("related_label_id"),
                intervention.get("generated_rule_id"),
                intervention.get("response"),
                json.dumps(intervention.get("response_payload", {}), ensure_ascii=False),
            ),
        )
