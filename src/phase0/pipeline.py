#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

"""
Phase 0 一键 Pipeline
========================================
采集 → 会话引擎 → 标签引擎，三步串联自动运行。

用法：
  python pipeline.py                    # 采集 60 秒后分析
  python pipeline.py --duration 300     # 采集 5 分钟
  python pipeline.py --events-only      # 跳过采集，只分析已有日志
  python pipeline.py --duration 0       # 持续采集，Ctrl+C 停止后自动分析
"""

import argparse
import datetime
import json
from pathlib import Path

# 导入三个子模块
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent))
from collector      import collect
from session_engine import run as run_sessions
from label_engine   import run as run_labels
from storage        import Database


LOG_DIR = Path(__file__).resolve().parent.parent.parent / "logs"


def pipeline(duration_sec: int = 60, skip_collect: bool = False):
    today     = datetime.date.today().strftime("%Y-%m-%d")
    ev_path   = LOG_DIR / f"events_{today}.jsonl"
    ses_path  = LOG_DIR / f"sessions_{today}.jsonl"
    lab_path  = LOG_DIR / f"labels_{today}.jsonl"

    print()
    print("╔══════════════════════════════════════════════════╗")
    print("║      屏幕检测系统 — Phase 0 Pipeline             ║")
    print("╚══════════════════════════════════════════════════╝")
    print()

    # ── 步骤 1：采集 ──────────────────────────────────────────
    if not skip_collect:
        print("┌─ [1/4] 采集层 (collector) ─────────────────────────")
        collect(duration_sec=duration_sec)
        print()
    else:
        if not ev_path.exists():
            print(f"[ERROR] 找不到事件文件: {ev_path}")
            return
        print(f"[1/4] 跳过采集，使用已有日志: {ev_path}")
        print()

    # ── 步骤 2：会话引擎 ──────────────────────────────────────
    print("┌─ [2/4] 会话引擎 (session_engine) ──────────────────")
    run_sessions(ev_path)
    print()

    # ── 步骤 3：标签引擎 ──────────────────────────────────────
    print("┌─ [3/4] 标签引擎 (label_engine) ────────────────────")
    run_labels(sessions_path=ses_path, events_path=ev_path)
    print()

    # ── 步骤 4：入库 ──────────────────────────────────────────
    print("┌─ [4/4] 写入数据库 (storage) ───────────────────────")
    with Database() as db:
        db.init()

        # 事件
        events = []
        if ev_path.exists():
            with open(ev_path, encoding="utf-8") as f:
                events = [json.loads(l) for l in f if l.strip()]
        n_ev = db.insert_events(events)

        # 会话
        n_ses = 0
        if ses_path.exists():
            with open(ses_path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        db.insert_session(json.loads(line))
                        n_ses += 1

        # 标签
        n_lab = 0
        if lab_path.exists():
            with open(lab_path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        db.insert_label(json.loads(line))
                        n_lab += 1

        print(f"  写入事件: {n_ev} 条  会话: {n_ses} 条  标签: {n_lab} 条")
        print(f"  数据库总计: {db.event_count()} 事件 / {db.session_count()} 会话")
    print()

    # ── 最终路径汇总 ──────────────────────────────────────────
    report_path = LOG_DIR / f"report_{today}.txt"
    print("╔══════════════════════════════════════════════════╗")
    print("║  Pipeline 完成！                                 ║")
    print("╚══════════════════════════════════════════════════╝")
    print()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Phase 0 一键 Pipeline")
    parser.add_argument(
        "--duration", type=int, default=60,
        help="采集秒数，0=持续运行直到 Ctrl+C（默认 60）"
    )
    parser.add_argument(
        "--events-only", action="store_true",
        help="跳过采集步骤，仅对今日已有事件文件重新分析"
    )
    args = parser.parse_args()

    pipeline(
        duration_sec  = args.duration,
        skip_collect  = args.events_only,
    )
