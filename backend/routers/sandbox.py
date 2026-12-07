"""Explicitly non-certified sandbox MRV units and isolated demo listings."""
import json
import math
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from routers.auth import get_current_user
from services.store import database, log_action, utcnow

router = APIRouter()
SANDBOX_ASSET_TYPE = 'SANDBOX_MRV_UNIT'
SEPOLIA_CHAIN_ID = 11155111


def require_admin(user):
    if user.get('role') != 'admin':
        raise HTTPException(403, {'code': 'ADMIN_REQUIRED', 'message': 'Sandbox issuance requires an administrator.'})


@router.get('/candidates')
def sandbox_candidates(user=Depends(get_current_user)):
    require_admin(user)
    with database() as conn:
        rows=conn.execute('''SELECT me.*,p.owner_id,a.data AS audit_data,f.farm_name,f.farm_code,
            m.name AS methodology_name,m.version AS methodology_version
            FROM methodology_estimates me
            JOIN mrv_projects p ON p.id=me.project_id
            JOIN mrv_audits a ON a.id=me.audit_id
            JOIN farms f ON f.id=me.farm_id
            JOIN carbon_methodologies m ON m.id=me.methodology_id
            LEFT JOIN sandbox_mrv_batches b ON b.audit_id=me.audit_id
            JOIN methodology_validations v ON v.methodology_estimate_id=me.id
            WHERE me.status='ESTIMATED_REQUIRES_REVIEW'
              AND me.validation_status IN ('VALIDATED','VALIDATION_REJECTED')
              AND v.decision IN ('VALIDATED','REJECTED') AND b.id IS NULL
            ORDER BY me.created_at DESC''').fetchall()
    candidates=[]
    for row in rows:
        audit=json.loads(row['audit_data'])
        result=json.loads(row['result_json'])
        quantity=result.get('net_tco2e')
        if audit.get('status')!='EVIDENCE_APPROVED' or isinstance(quantity,bool) or not isinstance(quantity,(int,float)) or not math.isfinite(quantity) or quantity<=0:
            continue
        candidates.append({'estimate_id':row['id'],'audit_id':row['audit_id'],
            'project_id':row['project_id'],'farm_id':row['farm_id'],'owner_user_id':row['owner_user_id'],
            'farm_name':row['farm_name'],'farm_code':row['farm_code'],'evidence_code':row['evidence_code'],
            'methodology_id':row['methodology_id'],'methodology_name':row['methodology_name'],
            'methodology_version':row['methodology_version'],'demo_quantity':float(quantity),
            'validation_status':row['validation_status'],
            'eligible_for_credit_issuance':result.get('eligible_for_credit_issuance') is True})
    return {'success':True,'candidates':candidates,
            'notice':'Demo quantity is an estimate used for technical demonstration only.'}


@router.post('/issue/{audit_id}')
def issue_sandbox(audit_id: str, user=Depends(get_current_user)):
    require_admin(user)
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        audit_row = conn.execute('''SELECT a.id,a.project_id,a.data,p.owner_id
            FROM mrv_audits a JOIN mrv_projects p ON p.id=a.project_id WHERE a.id=?''',
                                 (audit_id,)).fetchone()
        if not audit_row:
            raise HTTPException(404, {'code': 'AUDIT_NOT_FOUND', 'message': 'Evidence record unavailable.'})
        audit = json.loads(audit_row['data'])
        if audit.get('status') != 'EVIDENCE_APPROVED':
            raise HTTPException(409, {'code': 'EVIDENCE_NOT_APPROVED', 'message': 'Sandbox units require approved evidence.'})
        if conn.execute('SELECT id FROM sandbox_mrv_batches WHERE audit_id=?', (audit_id,)).fetchone():
            raise HTTPException(409, {'code': 'SANDBOX_ALREADY_ISSUED', 'message': 'A sandbox unit already exists for this evidence.'})

        estimate_id = (audit.get('methodology_estimate') or {}).get('estimate_id')
        if not estimate_id:
            estimate_row=conn.execute('''SELECT id FROM methodology_estimates
                WHERE audit_id=? AND owner_user_id=? ORDER BY created_at DESC LIMIT 1''',
                (audit_id,audit_row['owner_id'])).fetchone()
            estimate_id=estimate_row['id'] if estimate_row else None
        if not estimate_id:
            raise HTTPException(409, {'code': 'ESTIMATE_REQUIRED', 'message': 'A persisted methodology estimate is required.'})
        estimate = conn.execute('''SELECT me.*,m.active AS method_active,mv.decision AS validation_decision
            FROM methodology_estimates me
            JOIN carbon_methodologies m ON m.id=me.methodology_id
            LEFT JOIN methodology_validations mv ON mv.methodology_estimate_id=me.id
            WHERE me.id=? AND me.audit_id=? AND me.owner_user_id=?''',
                                (estimate_id, audit_id, audit_row['owner_id'])).fetchone()
        if not estimate:
            raise HTTPException(409, {'code': 'ESTIMATE_REQUIRED', 'message': 'An owner-linked persisted estimate is required.'})
        if estimate['status'] != 'ESTIMATED_REQUIRES_REVIEW':
            raise HTTPException(409, {'code': 'ESTIMATE_INCOMPLETE', 'message': 'A completed methodology estimate is required.'})
        if estimate['validation_status'] not in ('VALIDATED', 'VALIDATION_REJECTED') or estimate['validation_decision'] not in ('VALIDATED', 'REJECTED'):
            raise HTTPException(409, {'code': 'VALIDATION_REQUIRED', 'message': 'Independent methodology validation must be completed first.'})

        result = json.loads(estimate['result_json'])
        demo_quantity = result.get('net_tco2e')
        if isinstance(demo_quantity, bool) or not isinstance(demo_quantity, (int, float)) or not math.isfinite(demo_quantity) or demo_quantity <= 0:
            raise HTTPException(409, {'code': 'POSITIVE_ESTIMATE_REQUIRED', 'message': 'A positive finite net estimate is required for demo quantity.'})
        farm = conn.execute('SELECT id FROM farms WHERE project_id=? AND owner_id=?',
                            (audit_row['project_id'], audit_row['owner_id'])).fetchone()
        if not farm:
            raise HTTPException(409, {'code': 'FARM_REQUIRED', 'message': 'Owned farm record unavailable.'})

        batch_id = str(uuid.uuid4())
        created_at = utcnow()
        conn.execute('''INSERT INTO sandbox_mrv_batches
            (id,audit_id,project_id,farm_id,estimate_id,owner_user_id,issued_by,evidence_code,demo_quantity,
             is_sandbox,asset_type,network,certified,status,blockchain_status,chain_id,contract_address,
             testnet_tx_hash,token_batch_reference,confirmation_status,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,1,'SANDBOX_MRV_UNIT','SEPOLIA',0,'SANDBOX_ISSUED',
                    'BLOCKCHAIN_NOT_CONFIGURED',11155111,NULL,NULL,?, 'NOT_SUBMITTED',?)''',
                     (batch_id, audit_id, audit_row['project_id'], farm['id'], estimate_id,
                      audit_row['owner_id'], user['id'], audit.get('evidence_code'),
                      float(demo_quantity), estimate_id, created_at))
        log_action(conn, user['id'], 'sandbox_mrv_unit_issued', 'sandbox_mrv_batch', batch_id,
                   {'audit_id': audit_id, 'estimate_id': estimate_id, 'demo_quantity': float(demo_quantity)})
    return {'success': True, 'sandbox_batch_id': batch_id, 'audit_id': audit_id,
            'project_id': audit_row['project_id'], 'estimate_id': estimate_id,
            'owner_user_id': audit_row['owner_id'], 'evidence_code': audit.get('evidence_code'),
            'demo_quantity': float(demo_quantity), 'is_sandbox': True,
            'asset_type': SANDBOX_ASSET_TYPE, 'network': 'SEPOLIA', 'certified': False,
            'status': 'SANDBOX_ISSUED', 'blockchain_status': 'BLOCKCHAIN_NOT_CONFIGURED',
            'chain_id': SEPOLIA_CHAIN_ID, 'contract_address': None, 'testnet_tx_hash': None,
            'token_batch_reference': estimate_id, 'confirmation_status': 'NOT_SUBMITTED',
            'created_at': created_at,
            'notice': 'Demo MRV Unit — Not a certified carbon credit. Estimated tCO2e used for technical demonstration only.'}


@router.get('/portfolio')
def sandbox_portfolio(user=Depends(get_current_user)):
    with database() as conn:
        rows = conn.execute('''SELECT * FROM sandbox_mrv_batches WHERE owner_user_id=? ORDER BY created_at DESC''',
                            (user['id'],)).fetchall()
    return {'success': True, 'assets': [dict(row) for row in rows],
            'notice': 'Sandbox assets are for demonstration only and have no certified environmental or monetary value.'}


class DemoListingInput(BaseModel):
    sandbox_batch_id: str = Field(min_length=1, max_length=100)
    demo_quantity: float = Field(gt=0, allow_inf_nan=False)
    demo_price: float = Field(ge=0, allow_inf_nan=False)
    demo_currency: str = Field(pattern=r'^(USD|INR)$')


@router.post('/listings')
def create_demo_listing(data: DemoListingInput, user=Depends(get_current_user)):
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        batch = conn.execute('SELECT * FROM sandbox_mrv_batches WHERE id=?', (data.sandbox_batch_id,)).fetchone()
        if not batch:
            raise HTTPException(404, {'code': 'SANDBOX_BATCH_NOT_FOUND', 'message': 'Sandbox batch unavailable.'})
        if user['role'] != 'admin' and user['id'] != batch['owner_user_id']:
            raise HTTPException(403, {'code': 'SANDBOX_OWNER_REQUIRED', 'message': 'Only the batch owner or an administrator can create a demo listing.'})
        already_listed = conn.execute('''SELECT COALESCE(SUM(demo_quantity),0) AS quantity
            FROM sandbox_marketplace_listings WHERE sandbox_batch_id=? AND status='ACTIVE' ''',
                                      (data.sandbox_batch_id,)).fetchone()['quantity']
        remaining = float(batch['demo_quantity']) - float(already_listed)
        if data.demo_quantity > remaining:
            raise HTTPException(409, {'code': 'INSUFFICIENT_SANDBOX_QUANTITY', 'message': 'Demo listing exceeds unlisted demo quantity.'})
        listing_id = str(uuid.uuid4())
        created_at = utcnow()
        conn.execute('''INSERT INTO sandbox_marketplace_listings
            (id,sandbox_batch_id,created_by,demo_quantity,demo_quantity_available,demo_price,demo_currency,status,created_at)
            VALUES (?,?,?,?,?,?,?,'ACTIVE',?)''',
                     (listing_id, data.sandbox_batch_id, user['id'], data.demo_quantity,
                      data.demo_quantity, data.demo_price, data.demo_currency, created_at))
        log_action(conn, user['id'], 'sandbox_demo_listing_created', 'sandbox_marketplace_listing', listing_id,
                   {'sandbox_batch_id': data.sandbox_batch_id, 'demo_price': data.demo_price,
                    'demo_currency': data.demo_currency, 'demo_quantity': data.demo_quantity})
    return {'success': True, 'listing_id': listing_id, 'sandbox_batch_id': data.sandbox_batch_id,
            'demo_quantity': data.demo_quantity, 'demo_price': data.demo_price,
            'demo_currency': data.demo_currency, 'demo_total': data.demo_price * data.demo_quantity,
            'price_notice': 'Test price — no real carbon-credit valuation', 'status': 'ACTIVE'}


@router.get('/marketplace')
def demo_marketplace():
    with database() as conn:
        rows = conn.execute('''SELECT l.*,b.asset_type,b.is_sandbox,b.certified,b.network,b.evidence_code,
            b.blockchain_status,b.testnet_tx_hash,b.confirmation_status,b.status AS batch_status
            FROM sandbox_marketplace_listings l
            JOIN sandbox_mrv_batches b ON b.id=l.sandbox_batch_id
            WHERE l.status='ACTIVE' AND l.demo_quantity_available>0
              AND b.is_sandbox=1 AND b.certified=0 AND b.asset_type='SANDBOX_MRV_UNIT'
            ORDER BY l.created_at DESC''').fetchall()
    return {'success': True, 'marketplace_type': 'DEMO MARKETPLACE',
            'notice': 'TEST ASSETS ONLY. Sandbox assets are not certified and have no real carbon-credit value.',
            'listings': [dict(row) for row in rows]}
