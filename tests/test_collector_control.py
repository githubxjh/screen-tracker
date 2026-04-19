import json
import time
import pytest
from pathlib import Path
from src import collector_control

@pytest.fixture
def clean_state(tmp_path):
    # Mock data directory
    original_data_dir = collector_control.DATA_DIR
    original_state_file = collector_control.STATE_FILE
    
    # Override paths in collector_control for testing
    test_data_dir = tmp_path / "data"
    test_state_file = test_data_dir / "collector_state.json"
    
    collector_control.DATA_DIR = test_data_dir
    collector_control.STATE_FILE = test_state_file
    
    yield test_state_file
    
    # Restore
    collector_control.DATA_DIR = original_data_dir
    collector_control.STATE_FILE = original_state_file

def test_default_state(clean_state):
    state = collector_control.get_state()
    assert state["is_collecting"] is True
    assert state["shutdown_requested"] is False
    assert state["last_heartbeat_at"] is None

def test_set_collecting(clean_state):
    collector_control.set_collecting(False)
    state = collector_control.get_state()
    assert state["is_collecting"] is False
    
    collector_control.set_collecting(True)
    assert collector_control.get_state()["is_collecting"] is True

def test_heartbeat_update(clean_state):
    collector_control.update_heartbeat()
    state = collector_control.get_state()
    assert state["last_heartbeat_at"] is not None
    
    # Test is_daemon_running
    assert collector_control.is_daemon_running() is True

def test_request_shutdown(clean_state):
    collector_control.request_shutdown()
    state = collector_control.get_state()
    assert state["shutdown_requested"] is True
    assert state["is_collecting"] is False

def test_daemon_timeout(clean_state, monkeypatch):
    # Mock heartbeat 20 seconds ago
    from datetime import datetime, timedelta
    old_hb = (datetime.now() - timedelta(seconds=20)).isoformat()
    collector_control.update_state({"last_heartbeat_at": old_hb})
    
    assert collector_control.is_daemon_running() is False
