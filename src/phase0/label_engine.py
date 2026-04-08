#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Phase 0 标签引擎
========================================
功能：
  - 读取 session_engine 输出的 sessions_*.jsonl
  - 可选读取原始事件文件，用于标题模式匹配
  - 对每个会话应用规则集，生成 SemanticLabel
  - 规则优先级：标题模式 > 应用名精确 > 场景兜底
  - 输出 labels_*.jsonl（SemanticLabel 对象）
       + report_*.txt （人类可读摘要）

用法：
  python label_engine.py --sessions logs/sessions_2026-04-08.jsonl
  python label_engine.py --sessions logs/sessions_*.jsonl --events logs/events_*.jsonl
"""

import json
import re
import datetime
import argparse
from pathlib import Path
from typing import List, Dict, Optional
from dataclasses import dataclass, field, asdict

# ──────────────────────────────────────────────────────────────
# 规则集（对齐规格书 §5.4）
# ──────────────────────────────────────────────────────────────

# match_type: "app"          → 匹配 app_name（小写包含）
#             "title_pattern" → 正则匹配 window_title（至少一条原始事件）
#             "scene"        → 匹配 session.candidate_scene
# 规则按列表顺序评估，最终取 confidence 最高的规则
# 同 confidence 时：title_pattern > app > scene

LABEL_RULES = [
    # ── 工作类 ──
    {
        "rule_id":    "rule_dev_001",
        "match_type": "app",
        "match_values": ["antigravity", "code", "cursor", "pycharm", "idea",
                         "devenv", "sublime", "notepad"],
        "category_id": "work",
        "label_name":  "code_development",
        "confidence":  0.88,
    },
    {
        "rule_id":    "rule_office_001",
        "match_type": "app",
        "match_values": ["wps", "winword", "powerpnt", "excel", "visio"],
        "category_id": "work",
        "label_name":  "document_writing",
        "confidence":  0.82,
    },
    {
        "rule_id":    "rule_shell_001",
        "match_type": "app",
        "match_values": ["powershell", "cmd", "windowsterminal", "conhost"],
        "category_id": "work",
        "label_name":  "shell_operation",
        "confidence":  0.75,
    },
    {
        "rule_id":    "rule_design_001",
        "match_type": "app",
        "match_values": ["figma", "photoshop", "illustrator", "premiere",
                         "aftereffects", "davinci"],
        "category_id": "work",
        "label_name":  "creative_production",
        "confidence":  0.85,
    },

    # ── 通讯类 ──
    {
        "rule_id":    "rule_chat_001",
        "match_type": "app",
        "match_values": ["weixin", "qq", "dingtalk", "feishu", "lark",
                         "teams", "slack", "discord", "outlook", "thunderbird"],
        "category_id": "communication",
        "label_name":  "instant_messaging",
        "confidence":  0.87,
    },

    # ── AI 工具类 ──
    {
        "rule_id":    "rule_ai_001",
        "match_type": "app",
        "match_values": ["doubao", "chatgpt", "claude", "copilot", "kimi",
                         "tongyi", "wenxin"],
        "category_id": "work",
        "label_name":  "ai_assisted_work",
        "confidence":  0.70,
    },

    # ── 浏览器（msedge / chrome 等，兜底） ──
    {
        "rule_id":    "rule_browser_001",
        "match_type": "app",
        "match_values": ["chrome", "msedge", "firefox", "opera", "brave"],
        "category_id": "unknown",
        "label_name":  "browser_usage",
        "confidence":  0.45,
    },

    # ── 娱乐类 ──
    {
        "rule_id":    "rule_video_001",
        "match_type": "app",
        "match_values": ["douyin", "bilibili", "iqiyi", "youku", "mango",
                         "netflix", "youtube"],
        "category_id": "entertainment",
        "label_name":  "media_consumption",
        "confidence":  0.88,
    },
    {
        "rule_id":    "rule_game_001",
        "match_type": "app",
        "match_values": ["steam", "epicgameslauncher", "leagueoflegends",
                         "genshin", "wuthering"],
        "category_id": "entertainment",
        "label_name":  "gaming",
        "confidence":  0.92,
    },

    # ── 标题模式：学习覆盖娱乐 ──
    {
        "rule_id":    "rule_learn_title_001",
        "match_type": "title_pattern",
        "pattern":    r"课程|教程|tutorial|lecture|学习|learning|course|mooc|慕课",
        "category_id": "learning",
        "label_name":  "course_learning",
        "confidence":  0.78,
    },
    {
        "rule_id":    "rule_learn_title_002",
        "match_type": "title_pattern",
        "pattern":    r"毕业设计|毕业论文|论文|thesis|dissertation|研究生|博士|三维天地|技术调研",
        "category_id": "learning",
        "label_name":  "academic_work",
        "confidence":  0.82,
    },

    # ── 场景兜底 ──
    {
        "rule_id":    "rule_scene_browser_001",
        "match_type": "scene",
        "match_values": ["browser"],
        "category_id": "unknown",
        "label_name":  "browser_usage",
        "confidence":  0.40,
    },
    {
        "rule_id":    "rule_scene_file_001",
        "match_type": "scene",
        "match_values": ["file_management"],
        "category_id": "unknown",
        "label_name":  "file_management",
        "confidence":  0.45,
    },
]

# ──────────────────────────────────────────────────────────────
# 数据结构
# ──────────────────────────────────────────────────────────────

@dataclass
class SemanticLabel:
    label_id:      str
    session_id:    str
    category_id:   str          # 受控主类
    label_name:    str          # 细粒度描述
    confidence:    float
    reason:        str
    generated_by:  str  = "rule_engine"
    corrected:     bool = False
    corrected_from: Optional[str] = None
    is_active:     bool = True
    rule_id:       str  = ""

# ──────────────────────────────────────────────────────────────
# 工具函数
# ──────────────────────────────────────────────────────────────

def load_sessions(path: Path) -> List[dict]:
    sessions = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                sessions.append(json.loads(line))
    return sessions


def load_events_index(path: Path) -> Dict[str, dict]:
    """构建 event_id → event 的索引，用于标题模式匹配"""
    idx = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                e = json.loads(line)
                idx[e["event_id"]] = e
    return idx


def get_titles_for_session(session: dict, events_idx: Dict[str, dict]) -> List[str]:
    """提取一个会话内所有非空窗口标题"""
    titles = []
    for eid in session.get("raw_event_ids", []):
        e = events_idx.get(eid)
        if e:
            t = e.get("window_title")
            if t and t != "<redacted>":
                titles.append(t)
    return titles


def match_rule(rule: dict, session: dict, titles: List[str]) -> Optional[float]:
    """
    尝试匹配单条规则，返回 confidence 或 None（未命中）。
    """
    apps_lower = [a.lower() for a in session.get("apps", []) if a]
    scene = session.get("candidate_scene", "")
    mt = rule["match_type"]

    if mt == "app":
        keywords = rule["match_values"]
        if any(kw in a for kw in keywords for a in apps_lower):
            return rule["confidence"]

    elif mt == "title_pattern":
        pattern = re.compile(rule["pattern"], re.IGNORECASE)
        if any(pattern.search(t) for t in titles):
            return rule["confidence"]

    elif mt == "scene":
        if scene in rule["match_values"]:
            return rule["confidence"]

    return None


def label_session(session: dict, titles: List[str]) -> SemanticLabel:
    """
    对单个会话应用所有规则，选最高置信度规则生成标签。
    同 confidence 时：title_pattern > app > scene。
    """
    PRIORITY = {"title_pattern": 3, "app": 2, "scene": 1}

    best_rule = None
    best_conf = -1.0
    best_pri  = -1

    for rule in LABEL_RULES:
        conf = match_rule(rule, session, titles)
        if conf is None:
            continue
        pri = PRIORITY.get(rule["match_type"], 0)
        if conf > best_conf or (conf == best_conf and pri > best_pri):
            best_conf = conf
            best_pri  = pri
            best_rule = rule

    session_id = session["session_id"]
    label_id   = f"lab_{session_id}"

    if best_rule:
        return SemanticLabel(
            label_id     = label_id,
            session_id   = session_id,
            category_id  = best_rule["category_id"],
            label_name   = best_rule["label_name"],
            confidence   = round(best_conf, 3),
            reason       = (
                f"规则 {best_rule['rule_id']} 命中"
                f"（{best_rule['match_type']}）"
                f"，apps={session.get('apps', [])[:3]}"
            ),
            rule_id      = best_rule["rule_id"],
        )
    else:
        return SemanticLabel(
            label_id    = label_id,
            session_id  = session_id,
            category_id = "unknown",
            label_name  = "unclassified",
            confidence  = 0.1,
            reason      = "无规则命中，需人工修正",
            rule_id     = "",
        )

# ──────────────────────────────────────────────────────────────
# 主函数
# ──────────────────────────────────────────────────────────────

def run(sessions_path: Path, events_path: Optional[Path] = None) -> Path:
    print("=" * 60)
    print("  Phase 0 标签引擎")
    print("=" * 60)
    print(f"  会话文件 : {sessions_path}")
    print(f"  事件文件 : {events_path or '(未提供，跳过标题匹配)'}")
    print(f"  规则数量 : {len(LABEL_RULES)} 条")
    print("=" * 60)

    sessions = load_sessions(sessions_path)
    print(f"\n[1/3] 加载会话   : {len(sessions)} 个")

    events_idx: Dict[str, dict] = {}
    if events_path:
        events_idx = load_events_index(events_path)
        print(f"[2/3] 加载事件索引: {len(events_idx)} 条")
    else:
        print("[2/3] 跳过事件加载（无标题模式匹配）")

    labels = []
    for session in sessions:
        titles = get_titles_for_session(session, events_idx)
        lbl = label_session(session, titles)
        labels.append(lbl)
    print(f"[3/3] 生成标签   : {len(labels)} 个")

    # 输出 labels.jsonl
    date_str   = datetime.date.today().strftime("%Y-%m-%d")
    out_labels = sessions_path.parent / f"labels_{date_str}.jsonl"
    with open(out_labels, "w", encoding="utf-8") as f:
        for lbl in labels:
            f.write(json.dumps(asdict(lbl), ensure_ascii=False) + "\n")

    # 打印摘要
    CATEGORY_ICON = {
        "work":          "[工作]",
        "learning":      "[学习]",
        "entertainment": "[娱乐]",
        "communication": "[通讯]",
        "unknown":       "[?   ]",
    }

    print()
    print(f"  {'会话ID':<18} {'标签':<25} {'主类':<13} {'置信度':>5}  原因")
    print("  " + "-" * 90)
    for s, lbl in zip(sessions, labels):
        icon    = CATEGORY_ICON.get(lbl.category_id, "[?]")
        ts      = datetime.datetime.fromisoformat(s["started_at"]).strftime("%H:%M")
        te      = datetime.datetime.fromisoformat(s["ended_at"]).strftime("%H:%M")
        dur     = s["duration_sec"]
        apps_s  = ", ".join(s.get("apps", [])[:3])
        print(
            f"  {lbl.session_id:<18} {lbl.label_name:<25} "
            f"{icon} {lbl.confidence:>5.2f}  {ts}-{te} [{dur}s]  [{apps_s}]"
        )

    # 输出人类可读 report
    out_report = sessions_path.parent / f"report_{date_str}.txt"
    with open(out_report, "w", encoding="utf-8") as f:
        f.write(f"行为会话报告 - {date_str}\n")
        f.write("=" * 60 + "\n\n")
        for s, lbl in zip(sessions, labels):
            ts = datetime.datetime.fromisoformat(s["started_at"]).strftime("%H:%M:%S")
            te = datetime.datetime.fromisoformat(s["ended_at"]).strftime("%H:%M:%S")
            f.write(f"会话: {s['session_id']}\n")
            f.write(f"  时间:  {ts} → {te}  ({s['duration_sec']}秒)\n")
            f.write(f"  应用:  {', '.join(s.get('apps', []))}\n")
            f.write(f"  场景:  {s.get('candidate_scene', '?')}\n")
            f.write(f"  标签:  {lbl.label_name}  [{lbl.category_id}]\n")
            f.write(f"  置信:  {lbl.confidence:.2f}\n")
            f.write(f"  原因:  {lbl.reason}\n")
            f.write("\n")

    print()
    print(f"[DONE] 标签文件 -> {out_labels}")
    print(f"       报告文件 -> {out_report}")
    return out_labels


if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Phase 0 标签引擎")
    parser.add_argument("--sessions", required=True, help="会话文件路径 (.jsonl)")
    parser.add_argument("--events",   default=None,  help="事件文件路径 (.jsonl)，用于标题模式匹配")
    args = parser.parse_args()
    run(
        sessions_path = Path(args.sessions),
        events_path   = Path(args.events) if args.events else None,
    )
