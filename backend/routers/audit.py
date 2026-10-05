"""Authenticated evidence analysis and persisted review workflow."""
import json
import os
import uuid
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel, Field
from routers.auth import get_current_user
from services.audit_core import perform_audit, validate_image_file, generate_audit_pdf, TEMP_DIR
from services.store import database, project_for_user, audit_for_user, update_project_status, utcnow

router = APIRouter()
ROOT = Path(TEMP_DIR).resolve()
ROOT.mkdir(parents=True, exist_ok=True)
MAX_BYTES = int(os.getenv('MAX_UPLOAD_BYTES', str(20 * 1024 * 1024)))
FORMATS = {'.jpg': ('JPEG', 'image/jpeg'), '.jpeg': ('JPEG', 'image/jpeg'),
           '.png': ('PNG', 'image/png'), '.webp': ('WEBP', 'image/webp'),
           '.tif': ('TIFF', 'image/tiff'), '.tiff': ('TIFF', 'image/tiff')}

async def save_upload(upload):
    ext = Path(upload.filename or '').suffix.lower()
    if ext not in FORMATS or upload.content_type != FORMATS[ext][1]:
        raise HTTPException(422, {'code': 'INVALID_IMAGE_TYPE', 'message': 'Image extension and MIME must agree.'})
    path = ROOT / (str(uuid.uuid4()) + ext)
    try:
        size = 0
        with path.open('xb') as target:
            while chunk := await upload.read(64 * 1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise HTTPException(413, {'code': 'UPLOAD_LIMIT', 'message': 'Image exceeds upload size limit.'})
                target.write(chunk)
        validation = validate_image_file(str(path))
        if not validation['valid'] or validation.get('format') != FORMATS[ext][0]:
            raise HTTPException(422, {'code': 'INVALID_IMAGE', 'message': 'Image is corrupt, oversized, or does not match its declared type.'})
        return str(path)
    except Exception:
        path.unlink(missing_ok=True)
        raise

def public_result(value):
    if isinstance(value, dict):
        return {k: public_result(v) for k, v in value.items()
                if not k.endswith('_path') and k not in ('path', 'baseline_path', 'current_path', 'heatmap_path', 'ela_path', 'report_error', '_exif_error', 'error')}
    if isinstance(value, list):
        return [public_result(v) for v in value]
    return value

@router.post('/analyze')
async def analyze_project(previous_image: UploadFile = File(...), current_image: UploadFile = File(...),
                          project_id: str = Form(...), user=Depends(get_current_user)):
    project = project_for_user(project_id, user)
    if project['owner_id'] != user['id']:
        raise HTTPException(403, {'code': 'OWNER_REQUIRED', 'message': 'Only the project owner can submit evidence.'})
    paths = []
    submission = None
    try:
        paths.append(await save_upload(previous_image))
        paths.append(await save_upload(current_image))
        submission = dict(audit_id=str(uuid.uuid4()), project_id=project_id, project=project,
                          status='SUBMITTED', created_at=utcnow(), completed_at=None,
                          baseline_path=paths[0], current_path=paths[1], reviewer_decision='pending', success=False)
        project['status'] = 'SUBMITTED'
        update_project_status(project_id, 'SUBMITTED')
        with database() as conn:
            conn.execute('INSERT INTO mrv_audits VALUES (?, ?, ?)', (submission['audit_id'], project_id, json.dumps(submission)))
        result = await run_in_threadpool(perform_audit, *paths, project_id, project.get('area_hectares'), submission['audit_id'], submission['created_at'])
        if not result.get('success'):
            raise HTTPException(422, result['error'])
        from services.science import boundary_check
        project['status'] = 'NEEDS_REVIEW'
        update_project_status(project_id, 'NEEDS_REVIEW')
        result['project'] = project
        result['boundary_validation'] = boundary_check(project.get('boundary'), result['baseline_metadata'], result['current_metadata'])
        result['status'] = 'NEEDS_REVIEW'
        result['completed_at'] = utcnow()
        result['history'] = [
            {'status': 'DRAFT', 'at': project.get('created_at')},
            {'status': 'SUBMITTED', 'at': result['created_at']},
            {'status': 'ANALYSIS_COMPLETE', 'at': result['completed_at']},
            {'status': 'NEEDS_REVIEW', 'at': result['completed_at']},
        ]
        result['baseline_path'], result['current_path'] = paths
        result['report_path'] = result['audit_id'] + '_report.pdf'
        with database() as conn:
            conn.execute('UPDATE mrv_audits SET data=? WHERE id=?',
                         (json.dumps(result, allow_nan=False), result['audit_id']))
        return dict(public_result(result), report_path=result['report_path'])
    except Exception:
        if submission:
            submission['status'] = 'NEEDS_REVIEW'
            submission['analysis_error'] = 'Analysis did not complete; resubmit evidence for a new audit.'
            with database() as conn:
                conn.execute('UPDATE mrv_audits SET data=? WHERE id=?', (json.dumps(submission), submission['audit_id']))
        else:
            for path in paths:
                Path(path).unlink(missing_ok=True)
        raise

class Decision(BaseModel):
    decision: Literal['APPROVED', 'REJECTED']
    reason: str = Field(min_length=10, max_length=3000)

@router.get('/queue')
def review_queue(user=Depends(get_current_user)):
    if user['role'] not in ('reviewer', 'admin'):
        raise HTTPException(403, {'code': 'REVIEWER_REQUIRED', 'message': 'Reviewer role required.'})
    with database() as conn:
        audits = [json.loads(row['data']) for row in conn.execute('SELECT data FROM mrv_audits')]
    return {'success': True, 'audits': [public_result(a) for a in audits if a['status'] == 'NEEDS_REVIEW']}

@router.get('/{audit_id}')
def get_audit(audit_id: str, user=Depends(get_current_user)):
    audit = audit_for_user(audit_id, user)
    return dict(public_result(audit), report_path=audit.get('report_path'))

@router.post('/{audit_id}/review')
def review(audit_id: str, decision: Decision, user=Depends(get_current_user)):
    if user['role'] not in ('reviewer', 'admin'):
        raise HTTPException(403, {'code': 'REVIEWER_REQUIRED', 'message': 'Reviewer role required.'})
    audit = audit_for_user(audit_id, user)
    if audit['project']['owner_id'] == user['id']:
        raise HTTPException(403, {'code': 'SELF_REVIEW', 'message': 'Independent review required.'})
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        audit = json.loads(conn.execute('SELECT data FROM mrv_audits WHERE id=?', (audit_id,)).fetchone()['data'])
        if audit['status'] != 'NEEDS_REVIEW' or not audit.get('success'):
            raise HTTPException(409, {'code': 'INVALID_TRANSITION', 'message': 'Audit already reviewed.'})
        audit['status'] = decision.decision
        audit['history'].append({'status': decision.decision, 'at': utcnow(), 'reviewer_id': user['id']})
        project_row = conn.execute('SELECT data FROM mrv_projects WHERE id=?', (audit['project_id'],)).fetchone()
        if project_row:
            project_data = json.loads(project_row['data'])
            project_data['status'] = decision.decision
            conn.execute('UPDATE mrv_projects SET data=? WHERE id=?',
                         (json.dumps(project_data, allow_nan=False), audit['project_id']))
        audit['project']['status'] = decision.decision
        audit['reviewer_decision'] = dict(decision.model_dump(), reviewer_id=user['id'], created_at=utcnow())
        conn.execute('INSERT INTO mrv_reviews(audit_id, reviewer_id, decision, reason, created_at) VALUES (?, ?, ?, ?, ?)',
                     (audit_id, user['id'], decision.decision, decision.reason, utcnow()))
        conn.execute('UPDATE mrv_audits SET data=? WHERE id=?', (json.dumps(audit), audit_id))
    return public_result(audit)

@router.get('/report/{filename}')
def report(filename: str, user=Depends(get_current_user)):
    try:
        audit_id = str(uuid.UUID(filename.removesuffix('_report.pdf')))
    except ValueError:
        raise HTTPException(404, {'code': 'NOT_FOUND', 'message': 'Report unavailable.'})
    audit = audit_for_user(audit_id, user)
    if not audit.get('success'):
        raise HTTPException(409, {'code': 'ANALYSIS_INCOMPLETE', 'message': 'Report requires completed analysis.'})
    output = ROOT / (str(uuid.uuid4()) + '.pdf')
    generate_audit_pdf(audit, str(output))
    from starlette.background import BackgroundTask
    return FileResponse(output, media_type='application/pdf', filename=audit_id + '_report.pdf',
                        background=BackgroundTask(output.unlink, missing_ok=True))

@router.get('/{audit_id}/assets/{kind}')
def asset(audit_id: str, kind: Literal['heatmap', 'ela', 'baseline', 'current', 'satellite', 'baseline_mask', 'current_mask', 'baseline_overlay', 'current_overlay'], user=Depends(get_current_user)):
    audit = audit_for_user(audit_id, user)
    if kind.endswith('_mask'):
        value = audit.get(kind.replace('_mask', '_vegetation'), {}).get('mask_path')
    elif kind.endswith('_overlay'):
        value = audit.get(kind.replace('_overlay', '_vegetation'), {}).get('overlay_path')
    else:
        value = audit.get(kind + '_path') or audit.get(kind, {}).get('path')
    if not value:
        raise HTTPException(404, {'code': 'UNAVAILABLE', 'message': 'Evidence asset unavailable.'})
    path = Path(value).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        raise HTTPException(404, {'code': 'UNAVAILABLE', 'message': 'Evidence asset unavailable.'})
    return FileResponse(path)
