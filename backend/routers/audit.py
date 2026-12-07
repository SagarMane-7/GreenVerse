"""Authenticated evidence analysis and persisted review workflow."""
import json
import os
import uuid
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from starlette.concurrency import run_in_threadpool
from pydantic import AliasChoices, BaseModel, Field
from routers.auth import get_current_user
from services.audit_core import perform_audit, validate_image_file, generate_audit_pdf, TEMP_DIR
from services.store import database, project_for_user, audit_for_user, update_project_status, utcnow, generate_evidence_id, log_action
from services.evidence_storage import persist_assets, hydrate_assets

router = APIRouter()
ROOT = Path(TEMP_DIR).resolve()
ROOT.mkdir(parents=True, exist_ok=True)
MAX_BYTES = int(os.getenv('MAX_UPLOAD_BYTES') or str(20 * 1024 * 1024))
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
    import math
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    if isinstance(value, dict):
        return {k: public_result(v) for k, v in value.items()
                if not k.endswith('_path') and k not in ('path', 'storage_objects', 'baseline_path', 'current_path', 'heatmap_path', 'ela_path', 'report_error', '_exif_error', 'error')}
    if isinstance(value, list):
        return [public_result(v) for v in value]
    return value

@router.post('/analyze')
async def analyze_project(previous_image: UploadFile = File(...), current_image: UploadFile = File(...),
                          project_id: str = Form(...), user=Depends(get_current_user),
                          baseline_nir: UploadFile | None = File(None), current_nir: UploadFile | None = File(None),
                          baseline_mask: UploadFile | None = File(None), current_mask: UploadFile | None = File(None),
                          red_band: int | None = Form(None), nir_band: int | None = Form(None),
                          co_registered: bool = Form(False), dataset_source: str = Form('user_upload')):
    project = project_for_user(project_id, user)
    if project['owner_id'] != user['id']:
        raise HTTPException(403, {'code': 'OWNER_REQUIRED', 'message': 'Only the project owner can submit evidence.'})
    paths = []
    extras = {}
    submission = None
    try:
        paths.append(await save_upload(previous_image))
        paths.append(await save_upload(current_image))
        for key,upload in [('baseline_nir',baseline_nir),('current_nir',current_nir),('baseline_field',baseline_mask),('current_field',current_mask)]:
            if upload:
                extras[key+'_path']=await save_upload(upload)
        from services.spectral import analyze as spectral_analyze
        try:
            spectra={side:spectral_analyze(paths[index],extras.get(side+'_nir_path'),extras.get(side+'_field_path'),red_band,nir_band,co_registered) for index,side in enumerate(('baseline','current'))}
        except (ValueError, ImportError):
            raise HTTPException(422, {'code':'INVALID_SPECTRAL_INPUT','message':'Check band indices, single-band NIR/masks, dimensions, common units and co-registration declaration.'})
        submission = dict(audit_id=str(uuid.uuid4()), project_id=project_id, project=project,
                          status='SUBMITTED', created_at=utcnow(), completed_at=None,
                          baseline_path=paths[0], current_path=paths[1], reviewer_decision='pending', success=False)
        project['status'] = 'SUBMITTED'
        update_project_status(project_id, 'SUBMITTED')
        with database() as conn:
            conn.execute('BEGIN IMMEDIATE')
            submission['evidence_code']=generate_evidence_id(conn)
            farm=conn.execute('SELECT * FROM farms WHERE project_id=?',(project_id,)).fetchone()
            if farm and farm['status']=='ARCHIVED':
                raise HTTPException(409, {'code':'ARCHIVED','message':'Archived farms cannot receive new evidence.'})
            conn.execute('INSERT INTO mrv_audits VALUES (?, ?, ?)', (submission['audit_id'], project_id, json.dumps(submission)))
            log_action(conn,user['id'],'analysis_started','audit',submission['audit_id'])
        result = await run_in_threadpool(perform_audit, *paths, project_id, project.get('area_hectares'), submission['audit_id'], submission['created_at'])
        if not result.get('success'):
            raise HTTPException(422, result['error'])
        from services.science import boundary_check
        project['status'] = 'ANALYSIS_COMPLETE'
        update_project_status(project_id, 'ANALYSIS_COMPLETE')
        result['project'] = project
        result['evidence_code']=submission['evidence_code']
        result.update(extras)
        result['dataset']={'label':dataset_source[:200],'source':'USER_PROVIDED'}
        result['spectral_analysis']={**spectra, 'status':'SUCCESS' if all(v['analysis_type']=='NDVI_ANALYSIS' for v in spectra.values()) else 'FALLBACK',
                                   'source':'COMPUTED','fallback_used':any(v['analysis_type']=='RGB_BASED_ANALYSIS' for v in spectra.values()),
                                   'message':'NDVI requires real declared bands; otherwise RGB indices are used.'}
        if farm: result['farm']=dict(farm)
        result['boundary_validation'] = boundary_check(project.get('boundary'), result.get('baseline_metadata', {}), result.get('current_metadata', {}))
        result['status'] = 'ANALYSIS_COMPLETE'
        result['carbon_status'] = 'METHODOLOGY_REQUIRED'
        result['completed_at'] = utcnow()
        result['history'] = [
            {'status': 'DRAFT', 'at': project.get('created_at')},
            {'status': 'SUBMITTED', 'at': result['created_at']},
            {'status': 'ANALYSIS_COMPLETE', 'at': result['completed_at']},
            {'status': 'NEEDS_REVIEW', 'at': result['completed_at']},
        ]
        result['baseline_path'], result['current_path'] = paths
        result['report_path'] = result['audit_id'] + '_report.pdf'
        await run_in_threadpool(persist_assets,result,user['id'])
        with database() as conn:
            conn.execute('BEGIN IMMEDIATE')
            conn.execute('UPDATE mrv_audits SET data=? WHERE id=?',
                         (json.dumps(result, allow_nan=False), result['audit_id']))
            if farm:
                conn.execute('INSERT INTO evidence_submissions VALUES (?,?,?,?,?,?,?)',
                    (str(uuid.uuid4()),result['evidence_code'],farm['id'],result['audit_id'],user['id'],json.dumps(public_result(result),allow_nan=False),utcnow()))
                for i,side in enumerate(('baseline','current')):
                    from services.image_evidence import perceptual_hash
                    evidence_id=str(uuid.uuid4())
                    conn.execute('INSERT INTO farm_evidence(id,farm_id,owner_id,evidence_type,role,stored_path,sha256,perceptual_hash,metadata_json,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)',
                      (evidence_id,farm['id'],user['id'],'IMAGE',side.upper(),result.get('storage_objects',{}).get(paths[i],paths[i]),result[side+'_hash'],perceptual_hash(paths[i]),json.dumps(result[side+'_metadata']),utcnow()))
            log_action(conn,user['id'],'analysis_completed','audit',result['audit_id'],{'evidence_code':result['evidence_code']})
        return dict(public_result(result), report_path=result['report_path'])
    except Exception:
        if submission:
            submission['status'] = 'NEEDS_REVIEW'
            submission['analysis_error'] = 'Analysis did not complete; resubmit evidence for a new audit.'
            with database() as conn:
                conn.execute('UPDATE mrv_audits SET data=? WHERE id=?', (json.dumps(submission), submission['audit_id']))
        else:
            for path in paths + list(extras.values()):
                Path(path).unlink(missing_ok=True)
        raise

@router.post('/{audit_id}/submit')
def submit_for_review(audit_id: str, user=Depends(get_current_user)):
    audit = audit_for_user(audit_id, user)
    if audit.get('project', {}).get('owner_id') != user['id']:
        raise HTTPException(403, {'code': 'OWNER_REQUIRED', 'message': 'Only the project owner can submit evidence.'})
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute('SELECT data FROM mrv_audits WHERE id=?', (audit_id,)).fetchone()
        audit = json.loads(row['data']) if row else None
        if not audit or audit.get('status') != 'ANALYSIS_COMPLETE' or not audit.get('success'):
            raise HTTPException(409, {'code': 'INVALID_TRANSITION', 'message': 'Only completed analysis can be submitted for review.'})
        submitted_at = utcnow()
        audit['status'] = 'NEEDS_REVIEW'
        audit['submitted_at'] = submitted_at
        audit.setdefault('history', []).append({'status': 'NEEDS_REVIEW', 'at': submitted_at})
        audit['project']['status'] = 'NEEDS_REVIEW'
        conn.execute('UPDATE mrv_audits SET data=? WHERE id=?', (json.dumps(audit, allow_nan=False), audit_id))
        project_row = conn.execute('SELECT data FROM mrv_projects WHERE id=?', (audit['project_id'],)).fetchone()
        if project_row:
            project = json.loads(project_row['data'])
            project['status'] = 'NEEDS_REVIEW'
            conn.execute('UPDATE mrv_projects SET data=? WHERE id=?', (json.dumps(project, allow_nan=False), audit['project_id']))
        conn.execute('UPDATE evidence_submissions SET data=? WHERE audit_id=?',
                     (json.dumps(public_result(audit), allow_nan=False), audit_id))
        log_action(conn, user['id'], 'evidence_submitted_for_review', 'audit', audit_id,
                   {'evidence_code': audit.get('evidence_code')})
    return public_result(audit)

class Decision(BaseModel):
    decision: Literal['APPROVED', 'REJECTED', 'REQUEST_MORE_EVIDENCE']
    rationale: str = Field(min_length=10, max_length=3000, validation_alias=AliasChoices('rationale', 'reason'))

@router.get('/queue')
def review_queue(user=Depends(get_current_user)):
    if user['role'] not in ('reviewer', 'admin'):
        raise HTTPException(403, {'code': 'REVIEWER_REQUIRED', 'message': 'Reviewer role required.'})
    with database() as conn:
        audits = [json.loads(row['data']) for row in conn.execute('SELECT data FROM mrv_audits')]
    return {'success': True, 'audits': [public_result(a) for a in audits
                                        if a['status'] == 'NEEDS_REVIEW'
                                        and a.get('project', {}).get('owner_id') != user['id']]}

@router.get('')
def owned_audits(user=Depends(get_current_user)):
    """Owner-scoped history for project, dashboard and portfolio surfaces."""
    with database() as conn:
        rows = conn.execute(
            'SELECT a.data FROM mrv_audits a JOIN mrv_projects p ON p.id=a.project_id WHERE p.owner_id=?',
            (user['id'],),
        ).fetchall()
    audits = [public_result(json.loads(row['data'])) for row in rows]
    audits.sort(key=lambda audit: audit.get('created_at', ''), reverse=True)
    return {'success': True, 'audits': audits}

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
        reviewed_at = utcnow()
        status = {'APPROVED': 'EVIDENCE_APPROVED', 'REJECTED': 'EVIDENCE_REJECTED',
              'REQUEST_MORE_EVIDENCE': 'MORE_EVIDENCE_REQUESTED'}[decision.decision]
        audit['status'] = status
        audit['history'].append({'status': status, 'at': reviewed_at, 'reviewer_user_id': user['id']})
        project_row = conn.execute('SELECT data FROM mrv_projects WHERE id=?', (audit['project_id'],)).fetchone()
        if project_row:
            project_data = json.loads(project_row['data'])
            project_data['status'] = status
            conn.execute('UPDATE mrv_projects SET data=? WHERE id=?',
                         (json.dumps(project_data, allow_nan=False), audit['project_id']))
        audit['project']['status'] = status
        audit['reviewer_decision'] = dict(decision.model_dump(), reviewer_user_id=user['id'], reviewed_at=reviewed_at)
        audit['carbon_status'] = 'METHODOLOGY_REQUIRED'
        conn.execute('''INSERT INTO mrv_reviews
            (audit_id, reviewer_id, decision, reason, created_at, reviewer_user_id, rationale, reviewed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                     (audit_id, user['id'], decision.decision, decision.rationale, reviewed_at,
                      user['id'], decision.rationale, reviewed_at))
        conn.execute('UPDATE mrv_audits SET data=? WHERE id=?', (json.dumps(audit), audit_id))
        conn.execute('UPDATE evidence_submissions SET data=? WHERE audit_id=?',
                     (json.dumps(public_result(audit), allow_nan=False), audit_id))
        log_action(conn,user['id'],'review_decision','audit',audit_id,decision.model_dump())
    return public_result(audit)

@router.get('/report/{filename}')
def report(filename: str, user=Depends(get_current_user)):
    try:
        audit_id = filename.removesuffix('_report.pdf')
        if not audit_id: raise ValueError("Empty audit ID")
    except ValueError:
        raise HTTPException(404, {'code': 'NOT_FOUND', 'message': 'Report unavailable.'})
    audit = audit_for_user(audit_id, user)
    if not audit.get('success'):
        raise HTTPException(409, {'code': 'ANALYSIS_INCOMPLETE', 'message': 'Report requires completed analysis.'})
    audit = hydrate_assets(audit, ROOT)
    output = ROOT / (str(uuid.uuid4()) + '.pdf')
    generate_audit_pdf(audit, str(output))
    from starlette.background import BackgroundTask
    return FileResponse(output, media_type='application/pdf', filename=audit_id + '_report.pdf',
                        background=BackgroundTask(output.unlink, missing_ok=True))

@router.get('/{audit_id}/assets/{kind}')
def asset(audit_id: str, kind: Literal['heatmap', 'ela', 'baseline', 'current', 'satellite', 'baseline_mask', 'current_mask', 'baseline_overlay', 'current_overlay'], user=Depends(get_current_user)):
    audit = audit_for_user(audit_id, user)
    audit = hydrate_assets(audit, ROOT)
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
