import json
import uuid
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from routers.auth import get_current_user
from services.store import database, project_for_user, utcnow

router = APIRouter()

class ProjectInput(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    location: str | None = Field(default=None, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    area_hectares: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    project_type: str = Field(min_length=1, max_length=100)
    species: str | None = Field(default=None, max_length=500)
    start_date: str | None = None
    methodology: str | None = Field(default=None, max_length=500)
    boundary: list[tuple[float, float]] | None = None

    @model_validator(mode='after')
    def validate_boundary(self):
        if self.boundary is not None:
            if len(self.boundary) < 4 or len(self.boundary) > 10000 or self.boundary[0] != self.boundary[-1]:
                raise ValueError('Boundary must be a closed ring of longitude/latitude pairs.')
            if any(not (-180 <= lon <= 180 and -90 <= lat <= 90) for lon, lat in self.boundary):
                raise ValueError('Invalid boundary coordinates.')
        if self.start_date:
            from datetime import date
            date.fromisoformat(self.start_date)
        return self

@router.post('')
def create_project(data: ProjectInput, user=Depends(get_current_user)):
    from datetime import datetime
    import random
    
    with database() as conn:
        # Prevent duplicate projects by name for the same owner
        rows = conn.execute('SELECT data FROM mrv_projects WHERE owner_id=?', (user['id'],)).fetchall()
        for row in rows:
            existing = json.loads(row['data'])
            if existing.get('name') == data.name:
                return {'success': True, 'project': existing}
                
        farm_code = f"GRV-FARM-{random.randint(10000, 999999):06d}"
        project = dict(data.model_dump(), project_id=str(uuid.uuid4()), owner_id=user['id'],
                       project_code=farm_code, status='DRAFT', created_at=utcnow())
                       
        conn.execute('INSERT INTO mrv_projects VALUES (?, ?, ?)',
                     (project['project_id'], user['id'], json.dumps(project, allow_nan=False)))
                     
    return {'success': True, 'project': project}

@router.get('')
def list_projects(user=Depends(get_current_user)):
    with database() as conn:
        rows = conn.execute('SELECT data FROM mrv_projects WHERE owner_id=?', (user['id'],)).fetchall()
    return {'success': True, 'projects': [json.loads(row['data']) for row in rows]}

@router.get('/{project_id}')
def get_project(project_id: str, user=Depends(get_current_user)):
    return {'success': True, 'project': project_for_user(project_id, user)}

@router.delete('/{project_id}')
def delete_project(project_id: str, user=Depends(get_current_user)):
    from services.store import log_action
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute('SELECT * FROM mrv_projects WHERE id=?', (project_id,)).fetchone()
        if not row:
            raise HTTPException(404, {'code': 'PROJECT_NOT_FOUND', 'message': 'Project not found.'})
        if row['owner_id'] != user['id'] and user['role'] != 'admin':
            raise HTTPException(403, {'code': 'FORBIDDEN', 'message': 'Cannot delete projects owned by another account.'})

        # Audits referencing this project
        audit_rows = conn.execute('SELECT id FROM mrv_audits WHERE project_id=?', (project_id,)).fetchall()
        for a_row in audit_rows:
            aid = a_row['id']
            conn.execute('DELETE FROM mrv_reviews WHERE audit_id=?', (aid,))
            conn.execute('DELETE FROM evidence_submissions WHERE audit_id=?', (aid,))
        conn.execute('DELETE FROM mrv_audits WHERE project_id=?', (project_id,))

        # Farms referencing this project
        farm_rows = conn.execute('SELECT id FROM farms WHERE project_id=?', (project_id,)).fetchall()
        for f_row in farm_rows:
            fid = f_row['id']
            cb_rows = conn.execute('SELECT id FROM credit_batches WHERE farm_id=?', (fid,)).fetchall()
            for cb in cb_rows:
                cb_id = cb['id']
                conn.execute('DELETE FROM retirements WHERE credit_batch_id=?', (cb_id,))
                conn.execute('DELETE FROM blockchain_transactions WHERE credit_batch_id=?', (cb_id,))
                ml_rows = conn.execute('SELECT id FROM marketplace_listings WHERE credit_batch_id=?', (cb_id,)).fetchall()
                for ml in ml_rows:
                    conn.execute('DELETE FROM orders WHERE listing_id=?', (ml['id'],))
                conn.execute('DELETE FROM marketplace_listings WHERE credit_batch_id=?', (cb_id,))
            conn.execute('DELETE FROM credit_batches WHERE farm_id=?', (fid,))

            ar_rows = conn.execute('SELECT id FROM analysis_results WHERE farm_id=?', (fid,)).fetchall()
            for ar in ar_rows:
                conn.execute('DELETE FROM reviews WHERE analysis_id=?', (ar['id'],))
            conn.execute('DELETE FROM analysis_results WHERE farm_id=?', (fid,))
            conn.execute('DELETE FROM farm_evidence WHERE farm_id=?', (fid,))
            conn.execute('DELETE FROM evidence_submissions WHERE farm_id=?', (fid,))
            conn.execute('DELETE FROM farms WHERE id=?', (fid,))

        conn.execute('DELETE FROM mrv_projects WHERE id=?', (project_id,))
        log_action(conn, user['id'], 'project_deleted', 'project', project_id)

    return {'success': True, 'project_id': project_id}
