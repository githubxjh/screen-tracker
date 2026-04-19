#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
query.py — 数据库查询工具（供调试 / AI 直接检查数据）
用法：
  python query.py stats               # 今日时间统计
  python query.py stats --date 2026-04-08
  python query.py sessions            # 今日会话列表
  python query.py sessions --category work
  python query.py info                # 数据库概况
"""

import sys
import json
import argparse
import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from storage import Database, DB_PATH


def cmd_info(db: Database, args):
    print("=" * 50)
    print("  数据库概况")
    print("=" * 50)
    print(f"  路径      : {DB_PATH}")
    size = DB_PATH.stat().st_size if DB_PATH.exists() else 0
    print(f"  大小      : {size/1024:.1f} KB")
    print(f"  总事件数  : {db.event_count()}")
    print(f"  总会话数  : {db.session_count()}")
    print()


def cmd_stats(db: Database, args):
    date_str = args.date or datetime.date.today().strftime("%Y-%m-%d")
    start    = f"{date_str}T00:00:00"
    end      = f"{date_str}T23:59:59"

    rows = db.get_stats(start=start, end=end, group_by=args.group_by)

    print("=" * 50)
    print(f"  时间统计 — {date_str}")
    print("=" * 50)

    ICONS = {"work": "[工作]", "learning": "[学习]",
             "entertainment": "[娱乐]", "communication": "[通讯]",
             "unknown": "[?   ]"}

    total_sec = sum(r["total_sec"] or 0 for r in rows)

    def fmt(sec):
        h, rem = divmod(int(sec), 3600)
        m, s   = divmod(rem, 60)
        if h > 0:  return f"{h}h{m:02d}m"
        if m > 0:  return f"{m}m{s:02d}s"
        return f"{s}s"

    for r in rows:
        sec  = r["total_sec"] or 0
        pct  = (sec / total_sec * 100) if total_sec else 0
        icon = ICONS.get(r["category"], "[?]")
        bar  = "█" * int(pct / 5)
        print(
            f"  {icon} {r['category']:<14} "
            f"{fmt(sec):>8}  "
            f"{pct:5.1f}%  {bar}"
        )

    total_fmt = fmt(total_sec)
    print(f"\n  总计: {total_fmt} "
          f"  ({len(rows)} 类别  {sum(r['session_count'] for r in rows)} 会话)")
    print()


def cmd_sessions(db: Database, args):
    date_str = args.date or datetime.date.today().strftime("%Y-%m-%d")
    start    = f"{date_str}T00:00:00"
    end      = f"{date_str}T23:59:59"

    rows = db.query_sessions(
        start=start, end=end,
        category=getattr(args, "category", None),
        min_duration_sec=getattr(args, "min_duration", 0),
    )

    print("=" * 80)
    print(f"  会话列表 — {date_str}  (共 {len(rows)} 个)")
    print("=" * 80)
    print(f"  {'会话ID':<18} {'开始':>8} {'结束':>8} {'时长':>6}  {'标签':<24}  应用")
    print("  " + "-" * 76)

    for r in rows:
        ts    = r["started_at"][11:19]
        te    = r["ended_at"][11:19]
        dur   = r["duration_sec"]
        label = r.get("label_name") or r.get("candidate_scene") or "?"
        apps  = json.loads(r["apps_json"])
        apps_s = ", ".join(apps[:3]) + (f" (+{len(apps)-3})" if len(apps) > 3 else "")
        print(
            f"  {r['session_id']:<18} {ts:>8} {te:>8} {dur:>5}s  "
            f"{label:<24}  {apps_s}"
        )
    print()


def main():
    parser = argparse.ArgumentParser(description="数据库查询工具")
    sub = parser.add_subparsers(dest="cmd")

    p_info = sub.add_parser("info", help="数据库概况")

    p_stats = sub.add_parser("stats", help="时间统计")
    p_stats.add_argument("--date", default=None, help="日期 YYYY-MM-DD（默认今日）")
    p_stats.add_argument("--group-by", default="category", choices=["category", "day", "app"],
                         help="聚合维度（默认 category）")

    p_ses = sub.add_parser("sessions", help="会话列表")
    p_ses.add_argument("--date",         default=None)
    p_ses.add_argument("--category",     default=None, help="过滤主类")
    p_ses.add_argument("--min-duration", type=int, default=0, help="最小时长（秒）")

    args = parser.parse_args()

    if not DB_PATH.exists():
        print(f"[ERROR] 数据库不存在: {DB_PATH}")
        print("  请先运行: python src/import_to_db.py")
        return

    with Database() as db:
        if args.cmd == "info":
            cmd_info(db, args)
        elif args.cmd == "stats":
            cmd_stats(db, args)
        elif args.cmd == "sessions":
            cmd_sessions(db, args)
        else:
            # 默认显示 info + 今日 stats
            cmd_info(db, args)
            args.date = None
            cmd_stats(db, args)


if __name__ == "__main__":
    main()
