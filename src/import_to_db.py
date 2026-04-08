#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
import_to_db.py — 将 Phase 0 JSONL 文件导入 SQLite 数据库
用法：
  python import_to_db.py                       # 导入今日文件
  python import_to_db.py --date 2026-04-08     # 导入指定日期
  python import_to_db.py --all                 # 导入 logs/ 下所有日期
"""

import json
import sys
import argparse
import datetime
from pathlib import Path
from dataclasses import asdict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from storage import Database, DB_PATH

LOG_DIR = Path(__file__).resolve().parent.parent / "logs"


def import_date(date_str: str, db: Database) -> dict:
    ev_path  = LOG_DIR / f"events_{date_str}.jsonl"
    ses_path = LOG_DIR / f"sessions_{date_str}.jsonl"
    lab_path = LOG_DIR / f"labels_{date_str}.jsonl"

    result = {"events": 0, "sessions": 0, "labels": 0, "date": date_str}

    # ── 事件 ──
    if ev_path.exists():
        events = []
        with open(ev_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    events.append(json.loads(line))
        result["events"] = db.insert_events(events)
        print(f"  [{date_str}] events  : {result['events']} 条")
    else:
        print(f"  [{date_str}] events  : 文件不存在，跳过")

    # ── 会话 ──
    if ses_path.exists():
        with open(ses_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    db.insert_session(json.loads(line))
                    result["sessions"] += 1
        print(f"  [{date_str}] sessions: {result['sessions']} 条")
    else:
        print(f"  [{date_str}] sessions: 文件不存在，跳过")

    # ── 标签 ──
    if lab_path.exists():
        with open(lab_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    db.insert_label(json.loads(line))
                    result["labels"] += 1
        print(f"  [{date_str}] labels  : {result['labels']} 条")
    else:
        print(f"  [{date_str}] labels  : 文件不存在，跳过")

    return result


def main():
    parser = argparse.ArgumentParser(description="将 JSONL 日志导入 SQLite")
    parser.add_argument("--date", default=None, help="指定日期 YYYY-MM-DD（默认今日）")
    parser.add_argument("--all", action="store_true", help="导入 logs/ 下所有日期文件")
    args = parser.parse_args()

    print(f"数据库路径: {DB_PATH}")

    with Database() as db:
        db.init()
        print(f"数据库初始化完成\n")

        if args.all:
            # 找出所有 events_*.jsonl 的日期
            dates = sorted(set(
                p.stem.replace("events_", "")
                for p in LOG_DIR.glob("events_*.jsonl")
            ))
            if not dates:
                print("logs/ 目录下没有找到任何事件文件。")
                return
            print(f"发现 {len(dates)} 个日期：{dates}\n")
            for d in dates:
                import_date(d, db)
                print()
        else:
            date_str = args.date or datetime.date.today().strftime("%Y-%m-%d")
            import_date(date_str, db)
            print()

        # 汇总
        print("=" * 40)
        print(f"数据库汇总：")
        print(f"  总事件数  : {db.event_count()}")
        print(f"  总会话数  : {db.session_count()}")
        print("=" * 40)


if __name__ == "__main__":
    main()
