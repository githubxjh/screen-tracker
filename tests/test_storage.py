#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
InterventionRecord 存储层测试
覆盖：
1. interventions 写入与过滤查询
2. 标签修正原子写入
3. 写入失败时的事务回滚
4. SQLite 外键约束已启用
"""

import sqlite3
import shutil
import sys
import uuid
from pathlib import Path
from typing import Optional

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from storage import Database


def make_session(session_id: str = "ses_20260411_001") -> dict:
    return {
        "session_id": session_id,
        "schema_version": 1,
        "started_at": "2026-04-11T10:00:00+08:00",
        "ended_at": "2026-04-11T10:30:00+08:00",
        "duration_sec": 1800,
        "primary_source": "human",
        "source_confidence": 0.95,
        "apps": ["Code"],
        "raw_event_ids": ["evt_001"],
        "candidate_scene": "focus_work",
        "status": "closed",
        "event_count": 1,
    }


def make_label(
    session_id: str,
    label_id: str = "lab_ses_20260411_001",
    category_id: str = "work",
    label_name: str = "code_development",
    corrected: bool = False,
    corrected_from: Optional[str] = None,
    is_active: bool = True,
) -> dict:
    return {
        "label_id": label_id,
        "session_id": session_id,
        "category_id": category_id,
        "label_name": label_name,
        "confidence": 0.88,
        "reason": "初始标签",
        "generated_by": "rule_engine",
        "corrected": corrected,
        "corrected_from": corrected_from,
        "is_active": is_active,
        "rule_id": "",
    }


def make_intervention(
    session_id: str,
    intervention_id: str = "int_20260411_153045_a1b2c3d4",
    triggered_at: str = "2026-04-11T15:30:45+08:00",
    intervention_type: str = "label_correction",
) -> dict:
    return {
        "intervention_id": intervention_id,
        "session_id": session_id,
        "intervention_type": intervention_type,
        "trigger_reason": "用户修正标签",
        "triggered_at": triggered_at,
        "actor": "user",
        "related_label_id": "lab_new",
        "generated_rule_id": None,
        "response": None,
        "response_payload": {
            "replaced_label_id": "lab_old",
            "new_label_id": "lab_new",
        },
    }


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
def db(workspace_tmpdir):
    db_path = workspace_tmpdir / "tracker.db"
    with Database(db_path) as database:
        database.init()
        yield database


class TestInterventionStorage:
    def test_insert_intervention_and_query_with_filters(self, db: Database):
        session = make_session()
        db.insert_session(session)
        first = make_intervention(session["session_id"])
        second = make_intervention(
            session["session_id"],
            intervention_id="int_20260411_160000_deadbeef",
            triggered_at="2026-04-11T16:00:00+08:00",
            intervention_type="drift_reminder",
        )

        db.insert_intervention(first)
        db.insert_intervention(second)

        rows = db.query_interventions(
            start="2026-04-11T15:45:00+08:00",
            end="2026-04-11T16:30:00+08:00",
            types=["drift_reminder"],
            session_id=session["session_id"],
        )

        assert len(rows) == 1
        assert rows[0]["intervention_id"] == second["intervention_id"]
        assert rows[0]["intervention_type"] == "drift_reminder"
        assert rows[0]["response_payload"]["new_label_id"] == "lab_new"

    def test_insert_intervention_enforces_session_foreign_key(self, db: Database):
        with pytest.raises(sqlite3.IntegrityError):
            db.insert_intervention(make_intervention("ses_missing"))


class TestApplyLabelCorrection:
    def test_apply_label_correction_writes_new_label_and_intervention(self, db: Database):
        session = make_session()
        old_label = make_label(session["session_id"], label_id="lab_original")
        new_label = make_label(
            session["session_id"],
            label_id="lab_corrected",
            category_id="learning",
            label_name="course_learning",
            corrected=True,
        )
        intervention = make_intervention(
            session["session_id"],
            intervention_id="int_20260411_170000_1a2b3c4d",
        )

        db.insert_session(session)
        db.insert_label(old_label)

        result = db.apply_label_correction(
            session_id=session["session_id"],
            new_label=new_label,
            intervention=intervention,
            actor="user",
        )

        labels = db.conn.execute(
            """
                SELECT label_id, corrected_from, is_active
                FROM semantic_labels
                WHERE session_id = ?
                """,
            (session["session_id"],),
        ).fetchall()
        interventions = db.query_interventions(session_id=session["session_id"])
        labels_by_id = {row["label_id"]: row for row in labels}

        assert result["old_label_id"] == "lab_original"
        assert len(labels) == 2
        assert labels_by_id["lab_original"]["corrected_from"] is None
        assert labels_by_id["lab_original"]["is_active"] == 0
        assert labels_by_id["lab_corrected"]["corrected_from"] == "lab_original"
        assert labels_by_id["lab_corrected"]["is_active"] == 1
        assert len(interventions) == 1
        assert interventions[0]["related_label_id"] == "lab_corrected"
        assert interventions[0]["response_payload"]["replaced_label_id"] == "lab_original"

    def test_apply_label_correction_rolls_back_when_intervention_insert_fails(self, db: Database):
        session = make_session()
        old_label = make_label(session["session_id"], label_id="lab_original")
        existing_intervention = make_intervention(
            session["session_id"],
            intervention_id="int_20260411_180000_conflict",
        )
        new_label = make_label(
            session["session_id"],
            label_id="lab_corrected",
            category_id="learning",
            label_name="course_learning",
            corrected=True,
        )
        conflicting_intervention = make_intervention(
            session["session_id"],
            intervention_id=existing_intervention["intervention_id"],
        )

        db.insert_session(session)
        db.insert_label(old_label)
        db.insert_intervention(existing_intervention)

        with pytest.raises(sqlite3.IntegrityError):
            db.apply_label_correction(
                session_id=session["session_id"],
                new_label=new_label,
                intervention=conflicting_intervention,
                actor="user",
            )

        labels = db.conn.execute(
            """
            SELECT label_id, corrected_from, is_active
            FROM semantic_labels
            WHERE session_id = ?
            """,
            (session["session_id"],),
        ).fetchall()
        interventions = db.query_interventions(session_id=session["session_id"])

        assert len(labels) == 1
        assert labels[0]["label_id"] == "lab_original"
        assert labels[0]["corrected_from"] is None
        assert labels[0]["is_active"] == 1
        assert len(interventions) == 1
        assert interventions[0]["intervention_id"] == existing_intervention["intervention_id"]

class TestGetStatsGroupBy:
    """get_stats group_by 参数扩展测试"""

    def _seed_multi_day(self, db: Database):
        """构造跨天测试数据：3 天、2 个类别、2 个应用"""
        sessions = [
            {**make_session("ses_day1_001"),
             "started_at": "2026-04-10T10:00:00", "ended_at": "2026-04-10T11:00:00",
             "duration_sec": 3600, "apps": ["Code.exe", "Terminal.exe"]},
            {**make_session("ses_day1_002"),
             "started_at": "2026-04-10T14:00:00", "ended_at": "2026-04-10T15:00:00",
             "duration_sec": 3600, "apps": ["Chrome.exe"]},
            {**make_session("ses_day2_001"),
             "started_at": "2026-04-11T09:00:00", "ended_at": "2026-04-11T10:30:00",
             "duration_sec": 5400, "apps": ["Code.exe"]},
            {**make_session("ses_day3_001"),
             "started_at": "2026-04-12T16:00:00", "ended_at": "2026-04-12T17:00:00",
             "duration_sec": 3600, "apps": ["Chrome.exe"]},
        ]
        labels = [
            make_label("ses_day1_001", label_id="lab_d1_1", category_id="code_development"),
            make_label("ses_day1_002", label_id="lab_d1_2", category_id="browser"),
            make_label("ses_day2_001", label_id="lab_d2_1", category_id="code_development"),
            make_label("ses_day3_001", label_id="lab_d3_1", category_id="browser"),
        ]
        for s in sessions:
            db.insert_session(s)
        for l in labels:
            db.insert_label(l)

    def test_group_by_category_default(self, db: Database):
        """默认 group_by='category' 保持向后兼容"""
        self._seed_multi_day(db)
        rows = db.get_stats(start="2026-04-10T00:00:00", end="2026-04-12T23:59:59")
        groups = {r["category"]: r for r in rows}
        assert "code_development" in groups
        assert "browser" in groups
        assert groups["code_development"]["session_count"] == 2
        assert groups["code_development"]["total_sec"] == 9000  # 3600 + 5400

    def test_group_by_day(self, db: Database):
        """group_by='day' 返回 YYYY-MM-DD 格式"""
        self._seed_multi_day(db)
        rows = db.get_stats(
            start="2026-04-10T00:00:00", end="2026-04-12T23:59:59",
            group_by="day",
        )
        groups = {r["category"]: r for r in rows}
        assert "2026-04-10" in groups
        assert "2026-04-11" in groups
        assert "2026-04-12" in groups
        assert groups["2026-04-10"]["session_count"] == 2
        assert groups["2026-04-10"]["total_sec"] == 7200  # 3600 + 3600
        # 无数据的日期 (如 4月9日) 不出现
        assert "2026-04-09" not in groups

    def test_group_by_app(self, db: Database):
        """group_by='app' 取 apps_json 第一个元素"""
        self._seed_multi_day(db)
        rows = db.get_stats(
            start="2026-04-10T00:00:00", end="2026-04-12T23:59:59",
            group_by="app",
        )
        groups = {r["category"]: r for r in rows}
        assert "Code.exe" in groups
        assert "Chrome.exe" in groups
        # ses_day1_001 的 apps 是 ["Code.exe", "Terminal.exe"]，只取第一个
        assert groups["Code.exe"]["session_count"] == 2  # ses_day1_001 + ses_day2_001
        assert groups["Chrome.exe"]["session_count"] == 2  # ses_day1_002 + ses_day3_001

    def test_top_n_with_other(self, db: Database):
        """top_n 限制返回条数，超出部分归为 _other"""
        self._seed_multi_day(db)
        rows = db.get_stats(
            start="2026-04-10T00:00:00", end="2026-04-12T23:59:59",
            group_by="category", top_n=1,
        )
        assert len(rows) == 2  # top 1 + _other
        assert rows[-1]["category"] == "_other"

    def test_label_correction_reflected_in_stats(self, db: Database):
        """标签修正后跨日聚合应反映最新活动标签"""
        self._seed_multi_day(db)
        # 修正 ses_day1_002 从 browser → code_development
        new_label = make_label(
            "ses_day1_002", label_id="lab_d1_2_corrected",
            category_id="code_development", corrected=True, corrected_from="lab_d1_2",
        )
        intervention = make_intervention(
            "ses_day1_002", intervention_id="int_test_correction",
        )
        db.apply_label_correction(
            session_id="ses_day1_002",
            new_label=new_label,
            intervention=intervention,
            actor="user",
        )
        rows = db.get_stats(start="2026-04-10T00:00:00", end="2026-04-12T23:59:59")
        groups = {r["category"]: r for r in rows}
        # 修正后 code_development 应多了一个 session
        assert groups["code_development"]["session_count"] == 3
        assert groups["browser"]["session_count"] == 1

    def test_session_without_label(self, db: Database):
        """无标签 session 归入 unknown"""
        session = make_session("ses_no_label")
        db.insert_session(session)
        rows = db.get_stats(start="2026-04-11T00:00:00", end="2026-04-11T23:59:59")
        groups = {r["category"]: r for r in rows}
        assert "unknown" in groups
        assert groups["unknown"]["session_count"] == 1
