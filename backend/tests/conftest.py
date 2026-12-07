import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ['ENABLE_PAID_SATELLITE'] = 'false'
os.environ['ENABLE_PROTOTYPE_CARBON_HEURISTIC'] = 'false'
os.environ['APP_ENV'] = 'test'
os.environ['DATASTORE'] = 'sqlite'

import pytest
from fastapi.testclient import TestClient
from main import app
from routers.auth import get_current_user

@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('GREENVERSE_DB_PATH', str(tmp_path / 'test.sqlite3'))
    from routers import audit
    from services import audit_core
    monkeypatch.setattr(audit, 'ROOT', tmp_path)
    monkeypatch.setattr(audit_core, 'TEMP_DIR', str(tmp_path))
    app.dependency_overrides[get_current_user] = lambda: {'id': 'owner', 'role': 'user'}
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client
    app.dependency_overrides.clear()
