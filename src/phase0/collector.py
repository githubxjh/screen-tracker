#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Phase 0 原始事件采集器
========================================
功能：
  - 采集前台窗口应用名、标题、活跃/空闲状态
  - 每隔 POLL_INTERVAL_SEC 秒采集一次
  - 结果写入 logs/events_YYYY-MM-DD.jsonl（JSON Lines 格式）
  - 有变化时在终端实时打印

用法：
  python collector.py               # 采集 60 秒
  python collector.py --duration 120 # 采集 120 秒
  python collector.py --duration 0   # 持续采集直到 Ctrl+C
"""

import time
import json
import ctypes
import datetime
import argparse
from pathlib import Path

import win32gui
import win32process
import psutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import collector_control

# ──────────────────────────────────────────────────────────────
# 配置常量
# ──────────────────────────────────────────────────────────────

POLL_INTERVAL_SEC = 2       # 采集间隔（秒）
IDLE_THRESHOLD_SEC = 30     # 超过此秒数判定为 idle

# 日志目录：项目根目录 / logs /
LOG_DIR = Path(__file__).resolve().parent.parent.parent / "logs"

# 隐私黑名单：命中这些应用时，窗口标题替换为 <redacted>
TITLE_REDACT_APPS = {
    "KeePass.exe", "1Password.exe", "Bitwarden.exe",
    "chrome.exe",   # 可按需移除
}

# ──────────────────────────────────────────────────────────────
# Win32 工具函数
# ──────────────────────────────────────────────────────────────

class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_uint),
        ("dwTime", ctypes.c_uint),
    ]


def get_idle_seconds() -> float:
    """返回距离上次用户输入已过去的秒数（用 GetLastInputInfo）"""
    lii = LASTINPUTINFO()
    lii.cbSize = ctypes.sizeof(lii)
    if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(lii)):
        tick_now = ctypes.windll.kernel32.GetTickCount()
        elapsed = (tick_now - lii.dwTime) & 0xFFFFFFFF  # 处理溢出
        return elapsed / 1000.0
    return 0.0


def get_foreground_info() -> dict:
    """获取当前前台窗口的应用名、进程名、标题、PID"""
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd:
        return {"app_name": None, "exe_name": None, "window_title": None, "pid": None}

    title = win32gui.GetWindowText(hwnd) or None

    app_name = None
    exe_name = None
    pid = None

    try:
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        proc = psutil.Process(pid)
        exe_name = proc.name()                      # e.g. "chrome.exe"
        app_name = proc.name().replace(".exe", "")  # e.g. "chrome"
    except Exception:
        pass

    # 隐私保护：黑名单应用隐藏标题
    if exe_name and exe_name in TITLE_REDACT_APPS:
        title = "<redacted>"

    return {
        "app_name": app_name,
        "exe_name": exe_name,
        "window_title": title,
        "pid": pid,
    }


# ──────────────────────────────────────────────────────────────
# 主采集循环
# ──────────────────────────────────────────────────────────────

def collect(duration_sec: int = 60):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().strftime("%Y-%m-%d")
    log_path = LOG_DIR / f"events_{today}.jsonl"

    print("=" * 60)
    print("  Phase 0 行为事件采集器")
    print("=" * 60)
    print(f"  采集时长 : {'持续运行（Ctrl+C 停止）' if duration_sec == 0 else f'{duration_sec} 秒'}")
    print(f"  空闲阈值 : {IDLE_THRESHOLD_SEC} 秒")
    print(f"  采集间隔 : {POLL_INTERVAL_SEC} 秒")
    print(f"  日志路径 : {log_path}")
    print("=" * 60)
    print()

    start_time = time.time()
    event_count = 0
    prev_display_key = None

    try:
        last_heartbeat_time = 0
        with open(log_path, "a", encoding="utf-8") as f:
            while True:
                # 时长控制
                if duration_sec > 0 and (time.time() - start_time) >= duration_sec:
                    break
                    
                now_ts = time.time()
                if now_ts - last_heartbeat_time >= 1.5:
                    collector_control.update_heartbeat()
                    last_heartbeat_time = now_ts
                    
                state = collector_control.get_state()
                if state.get("shutdown_requested"):
                    print("\n[收到外界停止挂起请求]，退出当次采集...")
                    break
                    
                if not state.get("is_collecting", True):
                    # 假采集，实质在空转
                    time.sleep(POLL_INTERVAL_SEC)
                    continue

                now = datetime.datetime.now()
                idle_sec = get_idle_seconds()
                activity_state = "idle" if idle_sec >= IDLE_THRESHOLD_SEC else "active"

                fg = get_foreground_info()

                event = {
                    "event_id": f"evt_{now.strftime('%Y%m%d_%H%M%S')}_{now.microsecond:06d}",
                    "event_type": "app_focus",
                    "occurred_at": now.isoformat(),
                    "source": "human",
                    "source_confidence": 0.95,
                    "app_name": fg["app_name"],
                    "exe_name": fg["exe_name"],
                    "window_title": fg["window_title"],
                    "activity_state": activity_state,
                    "idle_seconds": round(idle_sec, 1),
                    "context": {},
                }

                f.write(json.dumps(event, ensure_ascii=False) + "\n")
                f.flush()
                event_count += 1

                # 有变化时才打印，减少刷屏
                display_key = (fg["exe_name"], activity_state)
                if display_key != prev_display_key:
                    state_mark = "[IDLE]  " if activity_state == "idle" else "[ACTIVE]"
                    title_display = (fg["window_title"] or "-")[:70]
                    print(
                        f"{state_mark}  {now.strftime('%H:%M:%S')}  "
                        f"{str(fg['app_name'] or '?'):<20}  "
                        f"{title_display}"
                    )
                    prev_display_key = display_key

                time.sleep(POLL_INTERVAL_SEC)

    except KeyboardInterrupt:
        print("\n[已手动停止]")

    print()
    print(f"[DONE] 采集完成：共记录 {event_count} 个事件")
    print(f"       日志文件：{log_path}")
    return log_path


# ──────────────────────────────────────────────────────────────
# 入口
# ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Phase 0 行为事件采集器")
    parser.add_argument(
        "--duration",
        type=int,
        default=60,
        help="采集持续秒数，0 表示持续运行直到 Ctrl+C（默认：60）",
    )
    args = parser.parse_args()
    collect(duration_sec=args.duration)
