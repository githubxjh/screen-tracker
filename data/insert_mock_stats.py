import sys
import datetime
import random
import uuid
from pathlib import Path

# Add src to path to import storage
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from storage import Database

APPS = ["Code.exe", "Chrome.exe", "Weixin.exe", "WindowsTerminal.exe", "Obsidian.exe", "Spotify.exe", "Figma.exe"]
CATEGORIES = {
    "code_development": ["Code.exe", "WindowsTerminal.exe"],
    "browser": ["Chrome.exe"],
    "instant_messaging": ["Weixin.exe"],
    "learning": ["Obsidian.exe"],
    "entertainment": ["Spotify.exe"],
    "design": ["Figma.exe"]
}

def get_app_for_category(cat):
    return random.choice(CATEGORIES.get(cat, ["Chrome.exe"]))

def make_mock():
    # Insert 30 days of mock data
    now = datetime.datetime.now()
    
    with Database() as db:
        for day in range(30):
            target_date = now - datetime.timedelta(days=day)
            
            # Generate 5-15 sessions per day
            num_sessions = random.randint(5, 15)
            
            current_time = target_date.replace(hour=8, minute=0, second=0, microsecond=0)
            
            for _ in range(num_sessions):
                duration_sec = random.randint(300, 7200) # 5m - 2h
                end_time = current_time + datetime.timedelta(seconds=duration_sec)
                
                cat = random.choice(list(CATEGORIES.keys()))
                app = get_app_for_category(cat)
                
                session_id = f"ses_mock_{uuid.uuid4().hex[:8]}"
                label_id = f"lab_mock_{uuid.uuid4().hex[:8]}"
                
                db.insert_session({
                    "session_id": session_id,
                    "schema_version": 1,
                    "started_at": current_time.isoformat(timespec="seconds"),
                    "ended_at": end_time.isoformat(timespec="seconds"),
                    "duration_sec": duration_sec,
                    "primary_source": "human",
                    "source_confidence": 0.95,
                    "apps": [app],
                    "raw_event_ids": [],
                    "candidate_scene": "mock_scene",
                    "status": "closed",
                    "event_count": random.randint(10, 50)
                })
                
                db.insert_label({
                    "label_id": label_id,
                    "session_id": session_id,
                    "category_id": cat,
                    "label_name": "Mock Label",
                    "confidence": 0.9,
                    "reason": "Mock",
                    "generated_by": "mock_script",
                    "corrected": False,
                    "is_active": True
                })
                
                # Advance time for next session (with a brief gap)
                current_time = end_time + datetime.timedelta(seconds=random.randint(60, 600))

if __name__ == "__main__":
    make_mock()
    print("成功插入 30 天的模拟数据！打开前端统计页面查看效果。")
