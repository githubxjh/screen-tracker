# tests/test_reminder_engine.py
import datetime
import json
import shutil
import uuid
from pathlib import Path

import pytest
from src.storage import Database
from src.reminder_engine import evaluate, DEFAULT_CONFIG, CONFIG_PATH

@pytest.fixture
def mock_db():
    with Database(":memory:") as db:
        db.init()
        yield db


@pytest.fixture
def workspace_tmpdir():
    base_dir = Path(__file__).parent / "_tmp_pytest"
    temp_dir = base_dir / uuid.uuid4().hex
    temp_dir.mkdir(parents=True, exist_ok=False)
    try:
        yield temp_dir
    finally:
        shutil.rmtree(str(temp_dir), ignore_errors=True)

def test_evaluate_no_sessions(mock_db, monkeypatch):
    monkeypatch.setattr("src.reminder_engine.load_config", lambda: DEFAULT_CONFIG)
    # mock plyer.notification to prevent popup during tests
    import src.reminder_engine as re
    monkeypatch.setattr(re, "notification", None)
    
    cnt = evaluate(mock_db)
    assert cnt == 0

def test_evaluate_drift_reminder(mock_db, monkeypatch):
    monkeypatch.setattr("src.reminder_engine.load_config", lambda: DEFAULT_CONFIG)
    import src.reminder_engine as re
    monkeypatch.setattr(re, "notification", None)
    
    # insert a session that is entertainment and > 30 minutes (1800s default for standard)
    now = datetime.datetime.now()
    session = {
        "session_id": "ses_test_1",
        "started_at": (now - datetime.timedelta(seconds=1900)).isoformat(),
        "ended_at": now.isoformat(),
        "duration_sec": 1900,
        "candidate_scene": "entertainment",
    }
    label = {
        "label_id": "lab_test_1",
        "session_id": "ses_test_1",
        "category_id": "entertainment",
        "label_name": "gaming",
        "confidence": 0.9,
    }
    
    mock_db.insert_session(session)
    mock_db.insert_label(label)
    
    cnt = evaluate(mock_db)
    assert cnt == 1
    
    # verify cooldown: running again should not produce reminder
    cnt2 = evaluate(mock_db)
    assert cnt2 == 0

def test_evaluate_long_work_session_does_not_create_continue_tracking(mock_db, monkeypatch):
    monkeypatch.setattr("src.reminder_engine.load_config", lambda: DEFAULT_CONFIG)
    import src.reminder_engine as re
    monkeypatch.setattr(re, "notification", None)
    
    now = datetime.datetime.now()
    session = {
        "session_id": "ses_test_2",
        "started_at": (now - datetime.timedelta(seconds=7300)).isoformat(),
        "ended_at": now.isoformat(),
        "duration_sec": 7300,
        "candidate_scene": "work",
    }
    label = {
        "label_id": "lab_test_2",
        "session_id": "ses_test_2",
        "category_id": "work",
        "label_name": "coding",
        "confidence": 0.9,
    }
    mock_db.insert_session(session)
    mock_db.insert_label(label)
    
    cnt = evaluate(mock_db)
    assert cnt == 0

    interventions = mock_db.query_interventions()
    assert interventions == []


def test_load_config_creates_default_file(workspace_tmpdir, monkeypatch):
    import src.reminder_engine as re

    config_path = workspace_tmpdir / "reminder_config.json"
    monkeypatch.setattr(re, "CONFIG_PATH", config_path)

    config = re.load_config()

    assert config["active_level"] == "standard"
    assert config_path.exists()
    assert json.loads(config_path.read_text(encoding="utf-8"))["active_level"] == "standard"


def test_save_config_persists_active_level(workspace_tmpdir, monkeypatch):
    import src.reminder_engine as re

    config_path = workspace_tmpdir / "reminder_config.json"
    monkeypatch.setattr(re, "CONFIG_PATH", config_path)

    config = json.loads(json.dumps(DEFAULT_CONFIG))
    config["active_level"] = "strict"

    re.save_config(config)

    saved = re.load_config()
    assert saved["active_level"] == "strict"


def test_save_config_drops_legacy_continue_tracking_entries(workspace_tmpdir, monkeypatch):
    import src.reminder_engine as re

    config_path = workspace_tmpdir / "reminder_config.json"
    monkeypatch.setattr(re, "CONFIG_PATH", config_path)

    legacy_config = {
        "active_level": "standard",
        "levels": {
            "loose": {
                "continue_tracking": {
                    "enabled": True,
                    "threshold_sec": 9999,
                    "cooldown_sec": 9999,
                    "target_categories": ["work"],
                }
            },
            "standard": {
                "continue_tracking": {
                    "enabled": True,
                    "threshold_sec": 8888,
                    "cooldown_sec": 8888,
                    "target_categories": ["work"],
                }
            },
            "strict": {
                "continue_tracking": {
                    "enabled": True,
                    "threshold_sec": 7777,
                    "cooldown_sec": 7777,
                    "target_categories": ["work"],
                }
            },
        },
    }

    re.save_config(legacy_config)

    saved = json.loads(config_path.read_text(encoding="utf-8"))
    assert "continue_tracking" not in saved["levels"]["loose"]
    assert "continue_tracking" not in saved["levels"]["standard"]
    assert "continue_tracking" not in saved["levels"]["strict"]
