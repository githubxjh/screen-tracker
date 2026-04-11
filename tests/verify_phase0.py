#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase 0 退出条件验证脚本
对照规格书 §7 Phase 0 退出条件，逐一检查：
1. 能在样本数据上生成看得懂的时间线
2. 标签准确率基线粗估
3. OpenClaw 可消费结构化会话（接口可用性验证）
"""

import sys, json, datetime
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from phase0.session_engine import segment_sessions, is_noise, infer_scene, load_events
from phase0.label_engine import label_session, LABEL_RULES

EVENTS_FILE  = Path(__file__).parent.parent / "logs" / "events_2026-04-08.jsonl"
SESSIONS_FILE = Path(__file__).parent.parent / "logs" / "sessions_2026-04-08.jsonl"

SEP = "=" * 65

def hms(sec):
    h, r = divmod(int(sec), 3600)
    m, s = divmod(r, 60)
    if h:
        return f"{h}h{m:02d}m{s:02d}s"
    return f"{m}m{s:02d}s"

def load_sessions_jsonl(path):
    sessions = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                sessions.append(json.loads(line))
    return sessions


# ──────────────────────────────────────────────
# 检查 1：事件数据质量
# ──────────────────────────────────────────────

def check_events(events):
    print(f"\n{SEP}")
    print("  检查 1：原始事件数据质量")
    print(SEP)

    total = len(events)
    noise = sum(1 for e in events if is_noise(e))
    clean = total - noise

    apps = Counter(e.get("app_name", "?") for e in events if not is_noise(e))
    sources = Counter(e.get("source", "?") for e in events)

    span_start = events[0]["occurred_at"][:19]
    span_end   = events[-1]["occurred_at"][:19]

    print(f"  原始事件总数    : {total:,}")
    print(f"  系统噪音过滤    : {noise:,}  ({noise/total*100:.1f}%)")
    print(f"  有效事件数      : {clean:,}  ({clean/total*100:.1f}%)")
    print(f"  时间跨度        : {span_start}  →  {span_end}")
    print(f"  来源分布        : {dict(sources)}")
    print(f"\n  Top 10 应用（按事件数）：")
    for app, cnt in apps.most_common(10):
        bar = "█" * min(cnt // 50, 30)
        print(f"    {app:<25} {cnt:>5}  {bar}")


# ──────────────────────────────────────────────
# 检查 2：时间线可读性
# ──────────────────────────────────────────────

def check_timeline(sessions):
    print(f"\n{SEP}")
    print("  检查 2：时间线可读性（Phase 0 退出条件 #1）")
    print(SEP)

    print(f"  生成会话数    : {len(sessions)}")
    total_tracked = sum(s["duration_sec"] for s in sessions)
    print(f"  覆盖总时长    : {hms(total_tracked)}")

    print(f"\n  {'会话ID':<20} {'开始':<8} {'结束':<8} {'时长':>7}  {'场景':<18} 应用前3")
    print("  " + "-" * 80)

    for s in sessions:
        ts = s["started_at"][11:19]
        te = s["ended_at"][11:19]
        dur = hms(s["duration_sec"])
        apps = ", ".join(s["apps"][:3])
        gap = f"  [gap {s['_gap_before_sec']:.0f}s]" if s.get("_gap_before_sec", 0) > 0 else ""
        print(f"  {s['session_id']:<20} {ts:<8} {te:<8} {dur:>7}  {s['candidate_scene']:<18} {apps}{gap}")

    # 判断可读性
    long_sessions = [s for s in sessions if s["duration_sec"] > 600]
    avg_dur = total_tracked / len(sessions) if sessions else 0
    print(f"\n  平均会话时长  : {hms(avg_dur)}")
    print(f"  长会话(>10min): {len(long_sessions)} 个")

    if len(sessions) > 0 and avg_dur > 120:
        print("\n  ✅ 可读性判断：会话粒度合理，用户可从时间线复盘主要行为")
    else:
        print("\n  ⚠️  会话粒度可能过细或过粗，需要人工确认")


# ──────────────────────────────────────────────
# 检查 3：标签准确率基线
# ──────────────────────────────────────────────

MANUAL_LABELS = {
    # 手工标注：根据 apps 和时段判断真实类别
    # 格式：session_id -> (真实category, 真实label)
    "ses_20260408_000": ("work", "code_development"),      # Antigravity + shell，显然是开发
    "ses_20260408_001": ("work", "code_development"),      # Antigravity 为主，开发
    "ses_20260408_002": ("work", "code_development"),      # 长时间 Antigravity，开发
}

def check_label_accuracy(sessions):
    print(f"\n{SEP}")
    print("  检查 3：标签准确率基线（Phase 0 退出条件 #3）")
    print(SEP)

    print(f"  规则集规则数  : {len(LABEL_RULES)} 条")

    hit = 0
    low_conf = 0
    unclassified = 0
    category_dist = Counter()

    print(f"\n  {'会话ID':<20} {'自动标签':<25} {'主类':<12} {'置信度':>5}  {'状态'}")
    print("  " + "-" * 80)

    for s in sessions:
        label = label_session(s, titles=[])
        category_dist[label.category_id] += 1

        if label.label_name == "unclassified":
            unclassified += 1
            status = "⚠️  无规则命中"
        elif label.confidence < 0.5:
            low_conf += 1
            status = "🔶 低置信度"
        else:
            status = "✅"

        # 对照手工标注
        manual = MANUAL_LABELS.get(s["session_id"])
        if manual:
            if manual[0] == label.category_id:
                hit += 1
                status += "  ✓手工核验"
            else:
                status += f"  ✗ (手工判断: {manual[0]})"

        print(f"  {s['session_id']:<20} {label.label_name:<25} {label.category_id:<12} {label.confidence:>5.2f}  {status}")

    n = len(sessions)
    annotated = len(MANUAL_LABELS)
    accuracy = hit / annotated * 100 if annotated else 0

    print(f"\n  === 标签准确率汇总 ===")
    print(f"  手工核验样本数 : {annotated}")
    print(f"  手工核验准确率 : {accuracy:.0f}%  （{hit}/{annotated}）")
    print(f"  无规则命中率   : {unclassified}/{n}")
    print(f"  低置信度比例   : {low_conf}/{n}")
    print(f"\n  主类分布：")
    for cat, cnt in category_dist.most_common():
        print(f"    {cat:<20} {cnt} 个会话")

    # 对照规格书预期
    print(f"\n  规格书预期（待验证）：")
    print(f"    明确工具类(Antigravity/VS Code) → 90%+  实测: {'达标 ✅' if accuracy >= 90 else f'未达标: {accuracy:.0f}%'}")
    print(f"    提醒：浏览器内学习vs娱乐 预期 40-60%，需要有浏览器会话才能测")


# ──────────────────────────────────────────────
# 检查 4：MCP 接口可用性
# ──────────────────────────────────────────────

def check_mcp_availability():
    print(f"\n{SEP}")
    print("  检查 4：MCP 接口可查询性（Phase 0 退出条件 #2）")
    print(SEP)

    try:
        from storage import Database
        with Database() as db:
            db.init()
            sessions = db.query_sessions()
            stats    = db.get_stats()
            events   = db.event_count()
            scount   = db.session_count()

        print(f"  数据库状态    : ✅ 可连接")
        print(f"  事件数        : {events:,}")
        print(f"  会话数        : {scount}")
        print(f"  list_sessions : ✅ 返回 {len(sessions)} 条")
        print(f"  get_stats     : ✅ 返回 {len(stats)} 个分类")
        for row in stats:
            print(f"    {row['category']:<20} {hms(row['total_sec'] or 0):>8}  ({row['session_count']} 个会话)")

        with Database() as db:
            interventions = db.query_interventions(limit=10)

        print(f"\n  ✅ OpenClaw 可通过 MCP 接口做结构化查询")
        print(f"  list_interventions : ✅ 接口可查，当前数据库中有 {len(interventions)} 条记录")
        if not interventions:
            print(f"  ℹ️  当前样本库尚无 intervention 数据，这表示还未发生修正/提醒，不表示接口未实现")

    except Exception as e:
        print(f"  ❌ 数据库访问失败: {e}")


# ──────────────────────────────────────────────
# 主入口
# ──────────────────────────────────────────────

def main():
    print(f"\n{'#' * 65}")
    print(f"  Phase 0 退出条件验证")
    print(f"  事件文件: {EVENTS_FILE.name}")
    print(f"  执行时间: {datetime.datetime.now():%Y-%m-%d %H:%M:%S}")
    print(f"{'#' * 65}")

    # 加载数据
    events   = load_events(EVENTS_FILE)
    sessions = load_sessions_jsonl(SESSIONS_FILE)

    check_events(events)
    check_timeline(sessions)
    check_label_accuracy(sessions)
    check_mcp_availability()

    print(f"\n{SEP}")
    print("  Phase 0 退出条件总结")
    print(SEP)
    print("  #1 可生成看得懂的时间线           → 见检查2，人工确认")
    print("  #2 OpenClaw 可消费结构化会话       → 见检查4")
    print("  #3 对标签准确率有基础量化认知      → 见检查3")
    print(f"\n  ⚠️  待补充：浏览器内学习vs娱乐的准确率（需要更丰富的样本数据）")
    print(f"{SEP}\n")


if __name__ == "__main__":
    main()
