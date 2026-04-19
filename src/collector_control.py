import json
import datetime
import subprocess
import sys
from pathlib import Path

# 使用固定存在的 data 目录
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
STATE_FILE = DATA_DIR / "collector_state.json"

DEFAULT_STATE = {
    "is_collecting": True,
    "shutdown_requested": False,
    "last_heartbeat_at": None
}

def get_state() -> dict:
    """读取并返回当前的采集状态"""
    if not STATE_FILE.exists():
        return dict(DEFAULT_STATE)
    
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            state = json.load(f)
            # 补齐可能缺失的默认字段
            for k, v in DEFAULT_STATE.items():
                if k not in state:
                    state[k] = v
            return state
    except Exception:
        # 如遇到并发写入产生的损坏等异常，退回默认值
        return dict(DEFAULT_STATE)

def update_state(updates: dict) -> dict:
    """原子更新采集状态并返回更新后的状态"""
    state = get_state()
    state.update(updates)
    
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    
    # 写入过程可以进一步优化为带 temp_file 的原子重命名，
    # 但在 Python 中这种并发非常低的场景直接写入也能满足 V1 需求。
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False)
        
    return state

def update_heartbeat() -> None:
    """更新心跳时间戳"""
    update_state({
        "last_heartbeat_at": datetime.datetime.now().isoformat()
    })

def set_collecting(is_collecting: bool) -> None:
    """开关采集通道（挂起或继续）"""
    update_state({
        "is_collecting": is_collecting,
        "shutdown_requested": False
    })

def request_shutdown() -> None:
    """向守护进程发出优雅关闭请求"""
    update_state({
        "is_collecting": False,
        "shutdown_requested": True
    })

def is_daemon_running() -> bool:
    """
    通过心跳时间来判断守护进程是否依然在运行。
    如果 15 秒内心跳过，说明判定在跑。
    """
    state = get_state()
    hb_str = state.get("last_heartbeat_at")
    if not hb_str:
        return False
        
    try:
        hb_time = datetime.datetime.fromisoformat(hb_str)
        now = datetime.datetime.now()
        # threshold set to 15 seconds (typical heartbeat is every 2 seconds via phase0/collector.py)
        if (now - hb_time).total_seconds() <= 15:
            return True
    except Exception:
        pass
        
    return False

def start_daemon() -> None:
    """
    启动被剥离的 daemon 进程实例
    """
    # 只有判定没在跑才能启动
    if is_daemon_running():
        # 这里顺带恢复进行时的采集状态
        set_collecting(True)
        return

    daemon_script = Path(__file__).resolve().parent / "daemon.py"
    
    # 将所需运行状态设置好，预先进入运行态，防止前端在 daemon 刚刚起的阶段去读取而闪烁
    update_state({
        "is_collecting": True,
        "shutdown_requested": False,
        "last_heartbeat_at": datetime.datetime.now().isoformat()
    })
    
    # 隐藏控制台并在新的进程组中启动
    try:
        # 为了不产生依赖的挂死，在 Windows 上使用 CREATE_NO_WINDOW 及 DETACHED PROCESS 标志
        # DETACHED_PROCESS = 0x00000008
        # CREATE_NEW_PROCESS_GROUP = 0x00000200
        # CREATE_NO_WINDOW = 0x08000000
        flags = subprocess.CREATE_NEW_PROCESS_GROUP | 0x08000000 
    except AttributeError:
        flags = 0
        
    subprocess.Popen(
        [sys.executable, str(daemon_script)],
        creationflags=flags,
        close_fds=True,
        cwd=str(Path(__file__).resolve().parent.parent) # 以系统根目录作为 CWD
    )
