#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
storage.py — SQLite 持久化层
========================================
对外暴露：
  - Database.init()        初始化表结构
  - Database.insert_events(...)
  - Database.insert_session(...)
  - Database.insert_label(...)
  - Database.query_sessions(...)
  - Database.get_stats(...)
  - Database.last_event_seq()   用于 event_id 序号续接

数据库文件位置：data/tracker.db
Schema 版本：V1（与规格书 §4 对齐）
"""

import sqlite3
import json
import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "tracker.db"
SCHEMA_VERSION = 1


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
"""


# ──────────────────────────────────────────────────────────────
# 数据库类
# ──────────────────────────────────────────────────────────────

class Database:

    def __init__(self, path: Path = DB_PATH):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn: Optional[sqlite3.Connection] = None

    # ── 连接管理 ──

    def connect(self) -> "Database":
        self._conn = sqlite3.connect(str(self.path))
        self._conn.row_factory = sqlite3.Row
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
        self.conn.execute(
            "INSERT OR IGNORE INTO schema_meta VALUES (?,?)",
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
             app_name, exe_name, window_title, activity_state, idle_seconds, context_json)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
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
        sql = """
            INSERT OR REPLACE INTO semantic_labels
            (label_id, session_id, category_id, label_name, confidence,
             reason, generated_by, corrected, corrected_from, is_active, rule_id)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """
        with self.conn:
            self.conn.execute(sql, (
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
            ))
        return True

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
                s.primary_source, s.candidate_scene, s.apps_json,
                l.category_id, l.label_name, l.confidence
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

    def get_stats(self, start: Optional[str] = None, end: Optional[str] = None) -> List[Dict]:
        """
        按 category 聚合统计（对应规格书接口 §6.3 get_stats）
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

        sql = f"""
            SELECT
                COALESCE(l.category_id, 'unknown') AS category,
                COUNT(s.session_id)                 AS session_count,
                SUM(s.duration_sec)                 AS total_sec
            FROM behavior_sessions s
            LEFT JOIN semantic_labels l
                ON l.session_id = s.session_id AND l.is_active = 1
            {where}
            GROUP BY category
            ORDER BY total_sec DESC
        """
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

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
