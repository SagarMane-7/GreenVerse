"""Versioned local MRV storage. No seeded projects or assumed ownership."""
import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

def utcnow():
    return datetime.now(timezone.utc).isoformat()

@contextmanager
def database():
    path = Path(os.getenv('GREENVERSE_DB_PATH', 'data/greenverse.sqlite3'))
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys=ON')
    try:
        conn.executescript('''
        CREATE TABLE IF NOT EXISTS mrv_projects (
          id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, data TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS mrv_audits (
          id TEXT PRIMARY KEY, project_id TEXT NOT NULL REFERENCES mrv_projects(id),
          data TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS audit_project ON mrv_audits(project_id);
        CREATE TABLE IF NOT EXISTS mrv_reviews (
          id INTEGER PRIMARY KEY, audit_id TEXT NOT NULL REFERENCES mrv_audits(id),
          reviewer_id TEXT NOT NULL, decision TEXT NOT NULL, reason TEXT NOT NULL,
          created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS mrv_listings (
          id TEXT PRIMARY KEY, data TEXT NOT NULL);
        ''')
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def project_for_user(project_id, user):
    from fastapi import HTTPException
    with database() as conn:
        row = conn.execute('SELECT * FROM mrv_projects WHERE id=?', (project_id,)).fetchone()
    if not row or (row['owner_id'] != user['id'] and user['role'] not in ('reviewer', 'admin')):
        raise HTTPException(404, {'code': 'PROJECT_NOT_FOUND', 'message': 'Project unavailable.'})
    return json.loads(row['data'])

def update_project_status(project_id, status):
    """Update only the persisted project lifecycle status."""
    with database() as conn:
        row = conn.execute('SELECT data FROM mrv_projects WHERE id=?', (project_id,)).fetchone()
        if not row:
            return False
        project = json.loads(row['data'])
        project['status'] = status
        conn.execute('UPDATE mrv_projects SET data=? WHERE id=?',
                     (json.dumps(project, allow_nan=False), project_id))
    return True

def audit_for_user(audit_id, user):
    from fastapi import HTTPException
    with database() as conn:
        row = conn.execute('SELECT * FROM mrv_audits WHERE id=?', (audit_id,)).fetchone()
    if not row:
        raise HTTPException(404, {'code': 'AUDIT_NOT_FOUND', 'message': 'Audit unavailable.'})
    project_for_user(row['project_id'], user)
    return json.loads(row['data'])
