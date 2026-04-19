#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
daemon.py — 持续采集守护进程
========================================
工作模式：
  采集 CYCLE_MIN 分钟 → 分析（会话+标签）→ 入库 → 重复

特点：
  - 每个采集周期结束后自动分析并入库
  - JSONL 文件按天追加，跨周期不丢失
  - 日志写入 logs/daemon_YYYY-MM-DD.log
  - Ctrl+C 优雅停止（完成当前周期分析后退出）

用法：
  python daemon.py                  # 默认 10 分钟一个周期
  python daemon.py --cycle 5        # 5 分钟一个周期
  python daemon.py --cycle 30       # 30 分钟一个周期
"""

import sys
import json
import signal
import logging
import datetime
import argparse
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "phase0"))

from phase0.collector      import collect
from phase0.session_engine import run as run_sessions
from phase0.label_engine   import run as run_labels
from storage               import Database
from reminder_engine       import evaluate as evaluate_reminders
import collector_control

# ──────────────────────────────────────────────────────────────
# 配置
# ──────────────────────────────────────────────────────────────

LOG_DIR  = Path(__file__).resolve().parent.parent / "logs"
DATA_DIR = Path(__file__).resolve().parent.parent / "data"

_stop_event = threading.Event()   # 收到 Ctrl+C 后设置


def setup_logging(date_str: str) -> logging.Logger:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"daemon_{date_str}.log"

    logger = logging.getLogger("daemon")
    logger.setLevel(logging.INFO)

    # 文件 handler
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    logger.addHandler(fh)

    # 控制台 handler（简洁版）
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(logging.Formatter("%(asctime)s  %(message)s", datefmt="%H:%M:%S"))
    logger.addHandler(ch)

    return logger


# ──────────────────────────────────────────────────────────────
# 核心周期函数
# ──────────────────────────────────────────────────────────────

def run_analysis_cycle(ev_path: Path, ses_path: Path, lab_path: Path,
                       logger: logging.Logger):
    """会话引擎 → 标签引擎 → 入库，静默版（不打印大段表格）"""
    logger.info("开始分析周期...")

    try:
        # 重定向 session/label engine 的 print 到日志文件（抑制终端输出）
        import io
        buf = io.StringIO()
        old_stdout = sys.stdout
        sys.stdout = buf

        run_sessions(ev_path)
        run_labels(sessions_path=ses_path, events_path=ev_path)

        sys.stdout = old_stdout
    except Exception as e:
        sys.stdout = old_stdout
        logger.error(f"分析失败: {e}")
        return

    try:
        with Database() as db:
            db.init()

            events = []
            if ev_path.exists():
                with open(ev_path, encoding="utf-8") as f:
                    events = [json.loads(l) for l in f if l.strip()]
            n_ev = db.insert_events(events)

            n_ses = 0
            if ses_path.exists():
                with open(ses_path, encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            db.insert_session(json.loads(line))
                            n_ses += 1

            n_lab = 0
            if lab_path.exists():
                with open(lab_path, encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            db.insert_label(json.loads(line))
                            n_lab += 1

            logger.info(
                f"入库完成: {n_ev} 事件 / {n_ses} 会话 / {n_lab} 标签  "
                f"| 累计: {db.event_count()} 事件 / {db.session_count()} 会话"
            )

            # Evaluate reminders
            n_reminders = evaluate_reminders(db)
            if n_reminders:
                logger.info(f"生成了 {n_reminders} 条新提醒")

    except Exception as e:
        logger.error(f"入库失败: {e}")


# ──────────────────────────────────────────────────────────────
# 主循环
# ──────────────────────────────────────────────────────────────

def main(cycle_min: int):
    cycle_sec = cycle_min * 60
    date_str  = datetime.date.today().strftime("%Y-%m-%d")
    logger    = setup_logging(date_str)

    # 捕获 Ctrl+C
    def handle_sigint(sig, frame):
        logger.info("收到停止信号，当前周期结束后退出...")
        _stop_event.set()
    signal.signal(signal.SIGINT, handle_sigint)

    logger.info("=" * 50)
    logger.info("  屏幕检测守护进程 启动")
    logger.info(f"  采集周期: {cycle_min} 分钟")
    logger.info(f"  日志目录: {LOG_DIR}")
    logger.info("=" * 50)

    # 启动时重置外部请求的关闭标记，并设定为采集中
    collector_control.update_state({"shutdown_requested": False, "is_collecting": True})

    cycle_num = 0

    while not _stop_event.is_set():
        state = collector_control.get_state()
        if state.get("shutdown_requested"):
            logger.info("检测到网页端 shutdown_requested 信号，系统安全退出。")
            break

        # 可能跨天，每次recalc日期
        date_str = datetime.date.today().strftime("%Y-%m-%d")
        ev_path  = LOG_DIR / f"events_{date_str}.jsonl"
        ses_path = LOG_DIR / f"sessions_{date_str}.jsonl"
        lab_path = LOG_DIR / f"labels_{date_str}.jsonl"

        cycle_num += 1
        logger.info(f"--- 周期 #{cycle_num} 开始 ---")

        # 采集
        collect(duration_sec=cycle_sec)

        if _stop_event.is_set():
            logger.info("停止信号已收到，跳过本周期分析")
            break

        # 分析 + 入库
        run_analysis_cycle(ev_path, ses_path, lab_path, logger)
        logger.info(f"--- 周期 #{cycle_num} 完成 ---\n")

    logger.info("守护进程已停止。")


if __name__ == "__main__":
    # 设置控制台 UTF-8
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="屏幕检测守护进程")
    parser.add_argument(
        "--cycle", type=int, default=10,
        help="每个采集周期的分钟数（默认 10）"
    )
    args = parser.parse_args()
    main(cycle_min=args.cycle)
