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
    project = dict(data.model_dump(), project_id=str(uuid.uuid4()), owner_id=user['id'],
                   status='DRAFT', created_at=utcnow())
    with database() as conn:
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
