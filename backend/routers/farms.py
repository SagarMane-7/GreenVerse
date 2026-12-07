"""Owned farms linked to the existing project/audit pipeline."""
import json
import uuid
from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict, model_validator
from routers.auth import get_current_user
from services.store import database, generate_farm_id, log_action, utcnow

router = APIRouter()

class FarmInput(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)
    farm_name: str = Field(min_length=1, max_length=200)
    owner_name: str | None = Field(None, max_length=200)
    crop_type: str = Field(min_length=1, max_length=100)
    crop_variety: str | None = Field(None, max_length=100)
    country: str = Field(min_length=1, max_length=100)
    state: str | None = Field(None, max_length=100)
    district: str | None = Field(None, max_length=100)
    village: str | None = Field(None, max_length=100)
    latitude: float | None = Field(None, ge=-90, le=90, allow_inf_nan=False)
    longitude: float | None = Field(None, ge=-180, le=180, allow_inf_nan=False)
    area_value: float = Field(gt=0, le=1e9, allow_inf_nan=False)
    area_unit: Literal['hectares', 'acres', 'square_meters'] = 'hectares'
    plantation_date: date | None = None
    description: str | None = Field(None, max_length=5000)

    @model_validator(mode='after')
    def coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError('Provide both coordinates or neither.')
        return self

def owned_farm(conn, farm_id, user, review=False):
    row = conn.execute('SELECT * FROM farms WHERE id=?', (farm_id,)).fetchone()
    if not row or (row['owner_id'] != user['id'] and not (review and user['role'] in ('reviewer', 'admin'))):
        raise HTTPException(404, {'code': 'FARM_NOT_FOUND', 'message': 'Farm unavailable.'})
    return dict(row)

def project_data(farm):
    return dict(project_id=farm['project_id'], owner_id=farm['owner_id'], name=farm['farm_name'],
                project_type='farm', farm_id=farm['id'], farm_code=farm['farm_code'],
                location=', '.join(farm[k] for k in ('village','district','state','country') if farm.get(k)),
                latitude=farm['latitude'], longitude=farm['longitude'], area_hectares=farm['area_hectares'],
                species=farm['crop_type'], crop_type_source='USER_PROVIDED', start_date=farm['plantation_date'],
                status=farm['status'], created_at=farm['created_at'])

def fields(data):
    values = data.model_dump(mode='json')
    values['area_hectares'] = values['area_value'] * {'hectares':1, 'acres':0.40468564224, 'square_meters':0.0001}[values['area_unit']]
    values['crop_type_source'] = 'USER_PROVIDED'
    return values

@router.post('')
def create(data: FarmInput, user=Depends(get_current_user)):
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        farm = dict(fields(data), id=str(uuid.uuid4()), farm_code=generate_farm_id(conn), owner_id=user['id'],
                    project_id=str(uuid.uuid4()), created_at=utcnow(), updated_at=utcnow(), status='ACTIVE')
        columns = list(farm)
        conn.execute(f"INSERT INTO farms ({','.join(columns)}) VALUES ({','.join('?' for _ in columns)})", tuple(farm.values()))
        project = project_data(farm)
        conn.execute('INSERT INTO mrv_projects VALUES (?,?,?)', (farm['project_id'],user['id'],json.dumps(project)))
        log_action(conn,user['id'],'farm_created','farm',farm['id'])
    return {'success':True,'farm':farm}

@router.get('')
def list_owned(user=Depends(get_current_user)):
    with database() as conn:
        rows = conn.execute('SELECT * FROM farms WHERE owner_id=? ORDER BY created_at DESC',(user['id'],)).fetchall()
    return {'success':True,'farms':[dict(r) for r in rows]}

@router.get('/{farm_id}')
def get(farm_id: str, user=Depends(get_current_user)):
    with database() as conn:
        return {'success':True,'farm':owned_farm(conn,farm_id,user)}

@router.patch('/{farm_id}')
def update(farm_id: str, patch: dict, user=Depends(get_current_user)):
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        farm = owned_farm(conn,farm_id,user)
        if farm['status']=='ARCHIVED':
            raise HTTPException(409, {'code':'ARCHIVED','message':'Archived farms cannot be modified.'})
        from pydantic import ValidationError
        try:
            data = FarmInput.model_validate({**{k:farm.get(k) for k in FarmInput.model_fields}, **patch})
        except ValidationError:
            raise HTTPException(422, {'code':'INVALID_INPUT','message':'Check farm fields, area and coordinates.'})
        updates = dict(fields(data), updated_at=utcnow())
        conn.execute('UPDATE farms SET '+','.join(k+'=?' for k in updates)+' WHERE id=?', (*updates.values(),farm_id))
        farm.update(updates)
        project = json.loads(conn.execute('SELECT data FROM mrv_projects WHERE id=?',(farm['project_id'],)).fetchone()['data'])
        status = project['status']
        project.update(project_data(farm)); project['status'] = status
        conn.execute('UPDATE mrv_projects SET data=? WHERE id=?',(json.dumps(project),farm['project_id']))
        log_action(conn,user['id'],'farm_updated','farm',farm_id)
    return {'success':True,'farm':farm}

@router.delete('/{farm_id}')
def archive(farm_id: str, user=Depends(get_current_user)):
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        owned_farm(conn,farm_id,user)
        conn.execute("UPDATE farms SET status='ARCHIVED', updated_at=? WHERE id=?",(utcnow(),farm_id))
        log_action(conn,user['id'],'farm_archived','farm',farm_id)
    return {'success':True,'status':'ARCHIVED'}
