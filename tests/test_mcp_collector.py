import json
import sys
from pathlib import Path
import pytest
from flask import Flask

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

# 兼容旧版 Flask
if not hasattr(Flask, "get"):
    Flask.get = lambda self, rule, **options: self.route(rule, methods=["GET"], **options)
if not hasattr(Flask, "post"):
    Flask.post = lambda self, rule, **options: self.route(rule, methods=["POST"], **options)

import mcp_server
from storage import Database

@pytest.fixture
def workspace_tmpdir(tmp_path):
    yield tmp_path

@pytest.fixture
def client(workspace_tmpdir, monkeypatch):
    db_path = workspace_tmpdir / "tracker.db"
    state_file = workspace_tmpdir / "collector_state.json"
    
    # Mock Database
    def database_factory():
        return Database(db_path)
    monkeypatch.setattr(mcp_server, "Database", database_factory)
    
    # Mock collector_control paths
    monkeypatch.setattr(mcp_server.collector_control, "DATA_DIR", workspace_tmpdir)
    monkeypatch.setattr(mcp_server.collector_control, "STATE_FILE", state_file)

    with Database(db_path) as db:
        db.init()

    with mcp_server.app.test_client() as test_client:
        yield test_client

def auth_headers():
    return {"Authorization": f"Bearer {mcp_server.LOCAL_TOKEN}"}

class TestCollectorControlApi:
    def test_get_status_default(self, client):
        response = client.get("/mcp/collector/status")
        assert response.status_code == 200
        payload = response.get_json()
        assert payload["daemon_running"] is False
        assert payload["is_collecting"] is True  # DEFAULT_STATE has is_collecting=True
        assert payload["shutdown_requested"] is False

    def test_start_collector_require_auth(self, client):
        response = client.post("/mcp/collector/start", json={})
        assert response.status_code == 401

    def test_start_collector_fail_if_no_daemon(self, client):
        response = client.post(
            "/mcp/collector/start", 
            json={"options": {"start_daemon": False}},
            headers=auth_headers()
        )
        assert response.status_code == 400
        assert "daemon" in response.get_json()["error"]["message"]

    def test_stop_collector_suspend(self, client, monkeypatch):
        # We don't need daemon running to set the flag
        response = client.post(
            "/mcp/collector/stop",
            json={"options": {"shutdown_daemon": False}},
            headers=auth_headers()
        )
        assert response.status_code == 200
        
        status_res = client.get("/mcp/collector/status")
        assert status_res.get_json()["is_collecting"] is False

    def test_stop_collector_shutdown(self, client):
        response = client.post(
            "/mcp/collector/stop",
            json={"options": {"shutdown_daemon": True}},
            headers=auth_headers()
        )
        assert response.status_code == 200
        
        status_res = client.get("/mcp/collector/status")
        assert status_res.get_json()["shutdown_requested"] is True
