#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
会话引擎单元测试
覆盖：is_noise、infer_scene、segment_sessions 三个核心函数
"""

import sys
from pathlib import Path

# 让测试能找到 src
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from phase0.session_engine import (
    is_noise,
    infer_scene,
    segment_sessions,
    CONTINUE_THRESHOLD_SEC,
    SPLIT_THRESHOLD_SEC,
)


# ──────────────────────────────────────────────
# 辅助：快速构造事件字典
# ──────────────────────────────────────────────

def make_event(occurred_at: str, exe: str = "code.exe",
               app: str = "Code", title: str = "main.py"):
    return {
        "event_id": f"evt_{occurred_at.replace(':', '').replace('-', '').replace('T', '_')[:15]}",
        "occurred_at": occurred_at,
        "exe_name": exe,
        "app_name": app,
        "window_title": title,
    }


# ──────────────────────────────────────────────
# is_noise 测试
# ──────────────────────────────────────────────

class TestIsNoise:
    def test_explorer_program_manager_is_noise(self):
        evt = make_event("2026-04-09T10:00:00", exe="explorer.exe",
                         app="Windows Explorer", title="Program Manager")
        assert is_noise(evt) is True

    def test_explorer_empty_title_is_noise(self):
        evt = make_event("2026-04-09T10:00:00", exe="explorer.exe",
                         app="Windows Explorer", title="")
        assert is_noise(evt) is True

    def test_explorer_none_title_is_noise(self):
        evt = {
            "event_id": "evt_001",
            "occurred_at": "2026-04-09T10:00:00",
            "exe_name": "explorer.exe",
            "app_name": "Windows Explorer",
            "window_title": None,
        }
        assert is_noise(evt) is True

    def test_explorer_real_folder_is_not_noise(self):
        """打开真实文件夹窗口不是噪音"""
        evt = make_event("2026-04-09T10:00:00", exe="explorer.exe",
                         app="Windows Explorer", title="C:\\Users\\xiepro\\Documents")
        assert is_noise(evt) is False

    def test_normal_app_is_not_noise(self):
        evt = make_event("2026-04-09T10:00:00", exe="code.exe",
                         app="Code", title="editor")
        assert is_noise(evt) is False


# ──────────────────────────────────────────────
# infer_scene 测试
# ──────────────────────────────────────────────

class TestInferScene:
    def test_code_editor_infers_focus_work(self):
        assert infer_scene(["Code", "Antigravity"]) == "focus_work"

    def test_browser_infers_browser(self):
        assert infer_scene(["chrome.exe"]) == "browser"

    def test_terminal_infers_shell(self):
        assert infer_scene(["PowerShell"]) == "shell"

    def test_wechat_infers_communication(self):
        assert infer_scene(["WeChat", "WeiXin"]) == "communication"

    def test_unknown_app_infers_unknown(self):
        assert infer_scene(["MyWeirdApp123"]) == "unknown"

    def test_empty_list_infers_unknown(self):
        assert infer_scene([]) == "unknown"

    def test_focus_work_wins_tiebreak(self):
        """code + chrome：focus_work 优先级高于 browser"""
        result = infer_scene(["Code", "chrome"])
        assert result == "focus_work"


# ──────────────────────────────────────────────
# segment_sessions 测试
# ──────────────────────────────────────────────

class TestSegmentSessions:
    def test_empty_events_returns_empty(self):
        assert segment_sessions([]) == []

    def test_single_event_makes_one_session(self):
        events = [make_event("2026-04-09T10:00:00")]
        sessions = segment_sessions(events)
        assert len(sessions) == 1
        assert sessions[0].event_count == 1

    def test_events_within_threshold_merged(self):
        """间隔 60s < 180s，应合并为一个会话"""
        events = [
            make_event("2026-04-09T10:00:00"),
            make_event("2026-04-09T10:01:00"),  # +60s
        ]
        sessions = segment_sessions(events)
        assert len(sessions) == 1
        assert sessions[0].event_count == 2

    def test_events_over_split_threshold_split(self):
        """间隔 200s >= 180s，应切分为两个会话"""
        events = [
            make_event("2026-04-09T10:00:00"),
            make_event("2026-04-09T10:03:20"),  # +200s
        ]
        sessions = segment_sessions(events)
        assert len(sessions) == 2

    def test_session_id_format(self):
        """会话 ID 格式：ses_YYYYMMDD_NNN"""
        events = [make_event("2026-04-09T10:00:00")]
        session = segment_sessions(events)[0]
        assert session.session_id.startswith("ses_20260409_")

    def test_gap_before_recorded(self):
        """第二个会话应记录 _gap_before_sec"""
        events = [
            make_event("2026-04-09T10:00:00"),
            make_event("2026-04-09T10:05:00"),  # +300s，切分
        ]
        sessions = segment_sessions(events)
        assert sessions[0]._gap_before_sec == 0.0
        assert sessions[1]._gap_before_sec == 300.0

    def test_duration_calculated_correctly(self):
        """会话时长 = 最后一个事件 - 第一个事件"""
        events = [
            make_event("2026-04-09T10:00:00"),
            make_event("2026-04-09T10:00:30"),  # +30s（同一会话）
        ]
        session = segment_sessions(events)[0]
        assert session.duration_sec == 30

    def test_apps_deduplicated_in_order(self):
        """同一 app 多次出现只保留一次，且保留首次出现顺序"""
        events = [
            make_event("2026-04-09T10:00:00", app="Code"),
            make_event("2026-04-09T10:00:30", app="Chrome"),
            make_event("2026-04-09T10:01:00", app="Code"),   # 重复
        ]
        session = segment_sessions(events)[0]
        assert session.apps == ["Code", "Chrome"]
