#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
标签引擎单元测试
覆盖：match_rule、label_session 两个核心函数
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from phase0.label_engine import match_rule, label_session, LABEL_RULES


# ──────────────────────────────────────────────
# 辅助：快速构造会话字典
# ──────────────────────────────────────────────

def make_session(session_id: str = "ses_20260409_000",
                 apps: list = None,
                 scene: str = "focus_work"):
    return {
        "session_id": session_id,
        "apps": apps or [],
        "candidate_scene": scene,
        "raw_event_ids": [],
    }


def get_rule(rule_id: str) -> dict:
    for r in LABEL_RULES:
        if r["rule_id"] == rule_id:
            return r
    raise KeyError(f"规则 {rule_id} 不存在")


# ──────────────────────────────────────────────
# match_rule 测试
# ──────────────────────────────────────────────

class TestMatchRule:
    def test_app_rule_hits_known_app(self):
        rule = get_rule("rule_dev_001")
        session = make_session(apps=["Code"])
        result = match_rule(rule, session, titles=[])
        assert result == rule["confidence"]

    def test_app_rule_misses_unknown_app(self):
        rule = get_rule("rule_dev_001")
        session = make_session(apps=["WeirdApp"])
        result = match_rule(rule, session, titles=[])
        assert result is None

    def test_title_pattern_rule_hits(self):
        rule = get_rule("rule_learn_title_002")
        session = make_session(apps=["chrome"])
        titles = ["第三章 毕业设计方法论 - Chrome"]
        result = match_rule(rule, session, titles=titles)
        assert result == rule["confidence"]

    def test_title_pattern_rule_misses(self):
        rule = get_rule("rule_learn_title_002")
        session = make_session(apps=["chrome"])
        titles = ["YouTube - 某个视频"]
        result = match_rule(rule, session, titles=titles)
        assert result is None

    def test_scene_rule_hits(self):
        rule = get_rule("rule_scene_browser_001")
        session = make_session(scene="browser")
        result = match_rule(rule, session, titles=[])
        assert result == rule["confidence"]

    def test_scene_rule_misses_wrong_scene(self):
        rule = get_rule("rule_scene_browser_001")
        session = make_session(scene="focus_work")
        result = match_rule(rule, session, titles=[])
        assert result is None


# ──────────────────────────────────────────────
# label_session 测试
# ──────────────────────────────────────────────

class TestLabelSession:
    def test_code_editor_labeled_code_development(self):
        session = make_session(apps=["Code", "Antigravity"], scene="focus_work")
        label = label_session(session, titles=[])
        assert label.label_name == "code_development"
        assert label.category_id == "work"

    def test_wechat_labeled_instant_messaging(self):
        # 规则关键字用 "weixin"，需要 app_name 中包含该字符串
        session = make_session(apps=["WeiXin"], scene="communication")
        label = label_session(session, titles=[])
        assert label.label_name == "instant_messaging"
        assert label.category_id == "communication"

    def test_unknown_app_labeled_unclassified(self):
        session = make_session(apps=["MyWeirdApp999"], scene="unknown")
        label = label_session(session, titles=[])
        assert label.label_name == "unclassified"
        assert label.confidence == 0.1

    def test_title_pattern_overrides_low_confidence_app(self):
        """'论文' 标题命中 rule_learn_title_002（0.82），
        优先级高于 browser_usage app 规则（0.45）"""
        session = make_session(apps=["chrome"], scene="browser")
        titles = ["我的毕业论文 第三章 - Chrome"]
        label = label_session(session, titles=titles)
        assert label.label_name == "academic_work"
        assert label.category_id == "learning"

    def test_label_id_format(self):
        """label_id = lab_<session_id>"""
        session = make_session(session_id="ses_20260409_001", apps=["Code"])
        label = label_session(session, titles=[])
        assert label.label_id == "lab_ses_20260409_001"

    def test_gaming_has_highest_confidence(self):
        session = make_session(apps=["steam"], scene="entertainment")
        label = label_session(session, titles=[])
        assert label.label_name == "gaming"
        assert label.confidence == 0.92
