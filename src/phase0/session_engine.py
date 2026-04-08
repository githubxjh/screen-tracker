#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Phase 0 会话引擎
========================================
功能：
  - 读取 collector 生成的 events_*.jsonl
  - 过滤系统噪音事件（explorer 桌面/托盘）
  - 按规格书 90s/180s 规则切分 BehaviorSession
  - 推断 candidate_scene（focus_work / communication / entertainment / ...）
  - 输出 sessions_*.jsonl

用法：
  python session_engine.py --events logs/events_2026-04-08.jsonl
"""

import json
import datetime
import argparse
from pathlib import Path
from typing import List
from dataclasses import dataclass, field, asdict

# ──────────────────────────────────────────────────────────────
# 配置常量（与规格书对齐）
# ──────────────────────────────────────────────────────────────

CONTINUE_THRESHOLD_SEC = 90     # 事件间隔 <= 此值 → 继续并入当前会话
SPLIT_THRESHOLD_SEC    = 180    # 事件间隔 >= 此值 → 强制切分新会话

# explorer.exe 的系统 UI 噪音标题：这些不代表用户真实行为
EXPLORER_NOISE_TITLES = {
    None,
    "",
    "Program Manager",
    "系统托盘溢出窗口。",
    "任务视图",
    "搜索",
}

# 按 exe_name 推断 candidate_scene
# 每个 scene 对应一组 exe/app 关键字（小写匹配）
SCENE_KEYWORDS = {
    "focus_work": [
        "antigravity", "code", "cursor", "idea", "pycharm",
        "notepad", "sublime", "devenv", "winword", "wps", "excel",
        "powerpnt", "visio",
    ],
    "shell": [
        "powershell", "cmd", "windowsterminal", "conhost",
    ],
    "communication": [
        "weixin", "qq", "dingtalk", "feishu", "lark",
        "teams", "slack", "discord", "outlook", "thunderbird",
    ],
    "ai_tool": [
        "doubao", "chatgpt", "claude", "copilot",
    ],
    "browser": [
        "chrome", "firefox", "msedge", "opera", "brave", "safari",
    ],
    "entertainment": [
        "douyin", "bilibili", "iqiyi", "youku", "steam",
        "epicgameslauncher", "leagueoflegends", "genshin",
    ],
    "file_management": [
        "explorer",
    ],
}

# ──────────────────────────────────────────────────────────────
# 数据结构
# ──────────────────────────────────────────────────────────────

@dataclass
class BehaviorSession:
    session_id:       str
    schema_version:   int   = 1
    started_at:       str   = ""
    ended_at:         str   = ""
    duration_sec:     int   = 0
    primary_source:   str   = "human"
    source_confidence: float = 0.95
    apps:             List[str] = field(default_factory=list)
    raw_event_ids:    List[str] = field(default_factory=list)
    candidate_scene:  str   = "unknown"
    status:           str   = "closed"
    event_count:      int   = 0
    # 用于调试/验证
    _gap_before_sec:  float = 0.0   # 与上一个会话之间的间隔秒数

# ──────────────────────────────────────────────────────────────
# 工具函数
# ──────────────────────────────────────────────────────────────

def load_events(path: Path) -> List[dict]:
    """读取并按时间排序事件"""
    events = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                events.append(json.loads(line))
    events.sort(key=lambda e: e["occurred_at"])
    return events


def is_noise(event: dict) -> bool:
    """判断是否为系统噪音事件，噪音事件不进入会话引擎"""
    exe   = event.get("exe_name") or ""
    title = event.get("window_title")

    # explorer 的桌面/托盘/系统 UI
    if exe.lower() == "explorer.exe" and title in EXPLORER_NOISE_TITLES:
        return True

    return False


def infer_scene(apps: List[str]) -> str:
    """
    根据会话内参与的应用列表推断 candidate_scene。
    多 scene 时取命中关键字最多的那个；平局时优先 focus_work。
    """
    app_lower = [a.lower() for a in apps if a]
    scores = {}

    for scene, keywords in SCENE_KEYWORDS.items():
        score = sum(
            1 for kw in keywords
            if any(kw in a for a in app_lower)
        )
        if score:
            scores[scene] = score

    if not scores:
        return "unknown"

    # 平局时 focus_work 优先
    max_score = max(scores.values())
    candidates = [s for s, sc in scores.items() if sc == max_score]
    if "focus_work" in candidates:
        return "focus_work"
    return candidates[0]


def _build_session(events: List[dict], counter: int,
                   gap_before: float = 0.0) -> BehaviorSession:
    """从一批事件构建一个 BehaviorSession"""
    first = events[0]
    last  = events[-1]

    started = datetime.datetime.fromisoformat(first["occurred_at"])
    ended   = datetime.datetime.fromisoformat(last["occurred_at"])
    duration = max(0, int((ended - started).total_seconds()))

    # 应用列表：保留出现顺序，去重
    seen = set()
    apps = []
    for e in events:
        a = e.get("app_name")
        if a and a not in seen:
            seen.add(a)
            apps.append(a)

    date_str = started.strftime("%Y%m%d")

    return BehaviorSession(
        session_id       = f"ses_{date_str}_{counter:03d}",
        started_at       = first["occurred_at"],
        ended_at         = last["occurred_at"],
        duration_sec     = duration,
        apps             = apps,
        raw_event_ids    = [e["event_id"] for e in events],
        candidate_scene  = infer_scene(apps),
        event_count      = len(events),
        _gap_before_sec  = round(gap_before, 1),
    )


# ──────────────────────────────────────────────────────────────
# 核心切分逻辑
# ──────────────────────────────────────────────────────────────

def segment_sessions(events: List[dict]) -> List[BehaviorSession]:
    """
    按规格书规则切分会话：
      - 事件间隔 >= SPLIT_THRESHOLD_SEC  →  强制切分
      - 否则继续并入当前会话
    返回按时间排序的 BehaviorSession 列表。
    """
    if not events:
        return []

    sessions      = []
    counter       = 0
    current       = [events[0]]
    last_time     = datetime.datetime.fromisoformat(events[0]["occurred_at"])
    gap_before    = 0.0

    for event in events[1:]:
        t = datetime.datetime.fromisoformat(event["occurred_at"])
        gap = (t - last_time).total_seconds()

        if gap >= SPLIT_THRESHOLD_SEC:
            # 切分：提交当前会话
            sessions.append(_build_session(current, counter, gap_before))
            counter    += 1
            gap_before  = gap
            current     = [event]
        else:
            current.append(event)

        last_time = t

    # 提交最后一个会话
    if current:
        sessions.append(_build_session(current, counter, gap_before))

    return sessions


# ──────────────────────────────────────────────────────────────
# 主入口
# ──────────────────────────────────────────────────────────────

def run(events_path: Path) -> Path:
    print("=" * 60)
    print("  Phase 0 会话引擎")
    print("=" * 60)
    print(f"  事件文件 : {events_path}")
    print(f"  续接阈值 : <= {CONTINUE_THRESHOLD_SEC}s")
    print(f"  切分阈值 : >= {SPLIT_THRESHOLD_SEC}s")
    print("=" * 60)

    # 1. 加载
    all_events = load_events(events_path)
    print(f"\n[1/3] 原始事件数   : {len(all_events)}")

    # 2. 过滤噪音
    clean = [e for e in all_events if not is_noise(e)]
    print(f"[2/3] 过滤噪音后   : {len(clean)} 个"
          f"  (移除 {len(all_events) - len(clean)} 个系统 UI 事件)")

    # 3. 切分会话
    sessions = segment_sessions(clean)
    print(f"[3/3] 生成会话数   : {len(sessions)} 个")

    # 输出文件
    date_str = datetime.date.today().strftime("%Y-%m-%d")
    out_path = events_path.parent / f"sessions_{date_str}.jsonl"
    with open(out_path, "w", encoding="utf-8") as f:
        for s in sessions:
            f.write(json.dumps(asdict(s), ensure_ascii=False) + "\n")

    # 打印摘要表
    print()
    print(f"  {'会话ID':<18} {'开始':>8} {'结束':>8} {'时长':>6}  {'场景':<17}  应用")
    print("  " + "-" * 80)
    for s in sessions:
        ts = datetime.datetime.fromisoformat(s.started_at).strftime("%H:%M:%S")
        te = datetime.datetime.fromisoformat(s.ended_at).strftime("%H:%M:%S")
        apps_str = ", ".join(s.apps[:4])
        if len(s.apps) > 4:
            apps_str += f" (+{len(s.apps)-4})"
        gap_note = f"[间隔{s._gap_before_sec}s]" if s._gap_before_sec > 0 else ""
        print(f"  {s.session_id:<18} {ts:>8} {te:>8} {s.duration_sec:>5}s  "
              f"{s.candidate_scene:<17}  {apps_str}  {gap_note}")

    print()
    print(f"[DONE] 会话文件 -> {out_path}")
    return out_path


if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Phase 0 会话引擎")
    parser.add_argument("--events", required=True, help="事件日志路径 (.jsonl)")
    args = parser.parse_args()
    run(Path(args.events))
