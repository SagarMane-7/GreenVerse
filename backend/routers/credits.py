import json
import math
import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from routers.auth import get_current_user
from services.currency import CURRENCIES, CurrencyService
from services.store import database, audit_for_user, log_action, utcnow
router = APIRouter()
CREDITS_PER_TCO2E = 1

class ListingInput(BaseModel):
    credit_batch_id: str = Field(min_length=1, max_length=100)
    quantity: float = Field(gt=0, allow_inf_nan=False)
    price_usd: float = Field(gt=0, allow_inf_nan=False)

@router.post('/issue/{audit_id}')
def issue_batch(audit_id: str, user=Depends(get_current_user)):
    if user['role'] != 'admin':
        raise HTTPException(403, {'code': 'ADMIN_REQUIRED', 'message': 'Authorized issuer role required.'})
    audit_for_user(audit_id, user)
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        audit_row=conn.execute('''SELECT a.data,p.owner_id FROM mrv_audits a
            JOIN mrv_projects p ON p.id=a.project_id WHERE a.id=?''',(audit_id,)).fetchone()
        if not audit_row:
            raise HTTPException(404,{'code':'AUDIT_NOT_FOUND','message':'Evidence record unavailable.'})
        audit=json.loads(audit_row['data'])
        if audit.get('status')!='EVIDENCE_APPROVED':
            raise HTTPException(409,{'code':'EVIDENCE_NOT_APPROVED','message':'Independent evidence approval is required.'})
        owner_id=audit_row['owner_id']
        existing = conn.execute('SELECT id FROM credit_batches WHERE audit_id=? AND status=?', (audit_id,'ISSUED')).fetchone()
        if existing:
            return {'success': True, 'credit_batch_id': existing['id'], 'status': 'ISSUED',
                    'credits_per_tco2e': CREDITS_PER_TCO2E}
        audit_estimate=audit.get('methodology_estimate') or {}
        estimate_id=audit_estimate.get('estimate_id')
        if not estimate_id or not owner_id:
            raise HTTPException(409,{'code':'METHODOLOGY_REQUIRED','message':'A persisted owner-linked methodology estimate is required.'})
        estimate=conn.execute('''SELECT me.*,m.active AS methodology_active,m.name AS method_name,
            m.version AS method_version,m.crop_type AS method_crop_type,m.region AS method_region,
            m.source_reference AS method_reference,m.effective_date AS method_effective_date,
            m.formula_config AS method_formula_config,mv.decision AS validation_decision,
            mv.validator_user_id FROM methodology_estimates me
            JOIN carbon_methodologies m ON m.id=me.methodology_id
            LEFT JOIN methodology_validations mv ON mv.methodology_estimate_id=me.id
            WHERE me.id=? AND me.audit_id=? AND me.owner_user_id=?''',
            (estimate_id,audit_id,owner_id)).fetchone()
        if not estimate:
            raise HTTPException(409,{'code':'METHODOLOGY_REQUIRED','message':'A persisted methodology estimate is required.'})
        if not estimate['methodology_active']:
            raise HTTPException(409,{'code':'METHODOLOGY_INACTIVE','message':'The estimate methodology must still be active.'})
        if estimate['validation_status']!='VALIDATED' or estimate['validation_decision']!='VALIDATED':
            raise HTTPException(409,{'code':'VALIDATION_REQUIRED','message':'Independent methodology validation is required before issuance.'})
        if estimate['validator_user_id']==owner_id:
            raise HTTPException(409,{'code':'SELF_VALIDATION','message':'The farm owner cannot validate an estimate for issuance.'})
        result=json.loads(estimate['result_json'])
        try:
            formula_config=json.loads(estimate['method_formula_config']) if isinstance(estimate['method_formula_config'],str) else estimate['method_formula_config']
        except ValueError:
            formula_config={}
        current_snapshot={'id':estimate['methodology_id'],'name':estimate['method_name'],'version':estimate['method_version'],
            'crop_type':estimate['method_crop_type'],'region':estimate['method_region'],
            'source_reference':estimate['method_reference'],'effective_date':estimate['method_effective_date'],
            'formula_type':formula_config.get('family') if isinstance(formula_config,dict) else None}
        if result.get('methodology_snapshot')!=current_snapshot:
            raise HTTPException(409,{'code':'METHODOLOGY_CHANGED','message':'The registered methodology changed after validation.'})
        amount=result.get('net_tco2e')
        if (result.get('eligible_for_credit_issuance') is not True or isinstance(amount,bool)
            or not isinstance(amount,(int,float)) or not math.isfinite(amount) or amount<=0):
            raise HTTPException(409,{'code':'ISSUANCE_INELIGIBLE','message':'The methodology result is not eligible and positive.'})
        if estimate['evidence_code']!=audit.get('evidence_code') or estimate['methodology_id']!=result.get('methodology_id'):
            raise HTTPException(409,{'code':'ISSUANCE_CONTEXT_REQUIRED','message':'Estimate evidence and methodology references do not match.'})
        project = conn.execute('SELECT * FROM farms WHERE project_id=? AND owner_id=?',
                               (audit['project_id'],owner_id)).fetchone()
        method = conn.execute('SELECT id FROM carbon_methodologies WHERE id=? AND active=1',
                              (estimate['methodology_id'],)).fetchone()
        if not project or not method:
            raise HTTPException(409, {'code': 'ISSUANCE_CONTEXT_REQUIRED', 'message': 'Active farm and methodology records are required.'})
        batch_id = str(uuid.uuid4())
        issued_at = utcnow()
        quantity = float(amount) * CREDITS_PER_TCO2E
        analysis_id = str(uuid.uuid4())
        evidence_quality = audit.get('evidence_quality')
        quality_score = evidence_quality.get('quality_score') if isinstance(evidence_quality, dict) else None
        conn.execute('''INSERT INTO analysis_results
            (id, farm_id, analysis_type, result_json, evidence_quality_score, status, created_at, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                     (analysis_id, project['id'], audit.get('spectral_analysis', {}).get('status', 'UNAVAILABLE'),
                      json.dumps(audit, allow_nan=False), quality_score,
                      'EVIDENCE_APPROVED', audit.get('created_at', issued_at), issued_at))
        conn.execute('''INSERT INTO credit_batches
            (id, analysis_id, methodology_id, farm_id, project_id, audit_id, owner_user_id,
             quantity_tco2e, available_quantity, retired_quantity, estimated_tco2e, approved_tco2e,
             status, approved_by, approved_at, issued_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, 'ISSUED', ?, ?, ?, ?)''',
                     (batch_id, analysis_id, estimate['methodology_id'], project['id'], audit['project_id'], audit_id,
                      owner_id, float(amount), quantity, float(amount), float(amount), user['id'],
                      issued_at, issued_at, issued_at))
        conn.execute('INSERT INTO holdings(owner_id, credit_batch_id, quantity, retired) VALUES (?, ?, ?, 0)',
                 (owner_id, batch_id, quantity))
        audit['carbon_status'] = 'CREDIT_ISSUED'
        audit['credit_batch_id'] = batch_id
        conn.execute('UPDATE mrv_audits SET data=? WHERE id=?', (json.dumps(audit, allow_nan=False), audit_id))
        log_action(conn, user['id'], 'credit_batch_issued', 'credit_batch', batch_id,
                   {'audit_id': audit_id, 'quantity_tco2e': float(amount)})
        return {'success': True, 'credit_batch_id': batch_id, 'audit_id': audit_id,
            'project_id': audit['project_id'], 'owner_user_id': owner_id,
            'methodology_id': estimate['methodology_id'], 'quantity_tco2e': float(amount),
            'available_quantity': quantity, 'retired_quantity': 0, 'status': 'ISSUED',
            'issued_at': issued_at, 'credits_per_tco2e': CREDITS_PER_TCO2E}

@router.post('/listings')
def create_listing(data: ListingInput, user=Depends(get_current_user)):
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row = conn.execute('''SELECT cb.id, cb.status, h.quantity, h.retired
            FROM credit_batches cb JOIN holdings h ON h.credit_batch_id=cb.id
            WHERE cb.id=? AND h.owner_id=?''', (data.credit_batch_id, user['id'])).fetchone()
        if not row or row['status'] != 'ISSUED':
            raise HTTPException(409, {'code': 'BATCH_INELIGIBLE', 'message': 'Only an owned issued credit batch can be listed.'})
        available = float(row['quantity'] - row['retired'])
        if data.quantity > available:
            raise HTTPException(409, {'code': 'INSUFFICIENT_INVENTORY', 'message': 'Listing quantity exceeds available owned credits.'})
        already_listed = conn.execute('''SELECT COALESCE(SUM(quantity_total), 0) AS quantity
            FROM marketplace_listings WHERE credit_batch_id=? AND status='ACTIVE' ''',
                                      (data.credit_batch_id,)).fetchone()['quantity']
        if data.quantity > available - float(already_listed):
            raise HTTPException(409, {'code': 'INSUFFICIENT_INVENTORY', 'message': 'Credits are already reserved by another active listing.'})
        listing_id = str(uuid.uuid4())
        created_at = utcnow()
        conn.execute('''INSERT INTO marketplace_listings
            (id, credit_batch_id, seller_id, quantity_total, quantity_available, price_usd, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE', ?, ?)''',
                     (listing_id, data.credit_batch_id, user['id'], data.quantity, data.quantity,
                      data.price_usd, created_at, created_at))
        log_action(conn, user['id'], 'credit_batch_listed', 'marketplace_listing', listing_id,
                   {'credit_batch_id': data.credit_batch_id, 'price_usd': data.price_usd})
    return {'success': True, 'listing_id': listing_id, 'credit_batch_id': data.credit_batch_id,
            'quantity': data.quantity, 'price_usd': data.price_usd, 'currency': 'USD', 'status': 'ACTIVE'}

@router.get('/projects')
def listings():
    with database() as conn:
        rows = conn.execute('''SELECT ml.*, cb.methodology_id, cb.issued_at, cb.quantity_tco2e,
            cb.status AS batch_status, f.farm_name, f.crop_type, f.country, f.state, f.district, f.village
            FROM marketplace_listings ml
            JOIN credit_batches cb ON cb.id=ml.credit_batch_id
            JOIN farms f ON f.id=cb.farm_id
            WHERE ml.status='ACTIVE' AND ml.quantity_available>0 AND cb.status='ISSUED'
            ORDER BY ml.created_at DESC''').fetchall()
    projects = []
    for row in rows:
        location = ', '.join(str(row[key]) for key in ('village', 'district', 'state', 'country') if row[key])
        projects.append(dict(id=row['id'], credit_batch_id=row['credit_batch_id'], name=row['farm_name'],
                             project_type=row['crop_type'] or 'Farm', location=location,
                             methodology=row['methodology_id'], vintage=row['issued_at'],
                             price_usd=row['price_usd'], currency='USD',
                             available_quantity=row['quantity_available'], status='ISSUED'))
    return {'success': True, 'projects': projects}

@router.get('/portfolio/{user_id}')
async def portfolio(user_id: str, currency: str = Query('INR'), user=Depends(get_current_user)):
    if user_id != user['id']:
        raise HTTPException(403, {'code': 'FORBIDDEN', 'message': 'Own portfolio only.'})
    currency = currency.upper()
    if currency not in CURRENCIES:
        raise HTTPException(422, {'code': 'INVALID_CURRENCY', 'message': 'Unsupported portfolio currency.'})
    with database() as conn:
        rows = conn.execute('''SELECT h.owner_id, h.credit_batch_id, h.quantity, h.retired,
            cb.project_id, cb.audit_id, cb.methodology_id, cb.quantity_tco2e, cb.issued_at,
            f.farm_name, f.farm_code
            FROM holdings h
            JOIN credit_batches cb ON cb.id=h.credit_batch_id
            JOIN farms f ON f.id=cb.farm_id
            WHERE h.owner_id=? AND h.quantity>h.retired AND cb.status='ISSUED' ''', (user_id,)).fetchall()
        retired=[dict(r) for r in conn.execute('SELECT * FROM retirements WHERE owner_id=? ORDER BY retired_at DESC',(user_id,)).fetchall()]
        holdings = []
        for row in rows:
            listing = conn.execute('''SELECT price_usd FROM marketplace_listings
                WHERE credit_batch_id=? AND status='ACTIVE' AND quantity_available>0 ORDER BY updated_at DESC LIMIT 1''',
                                   (row['credit_batch_id'],)).fetchone()
            available = float(row['quantity'] - row['retired'])
            price = float(listing['price_usd']) if listing else None
            holdings.append(dict(**dict(row), available_quantity=available, price_usd=price,
                                  value_usd=available * price if price is not None else None,
                                  currency='USD', status='ISSUED'))

    if not holdings:
        valuation = dict(status='SUCCESS', currency=currency, value=0, source='NO_ISSUED_CREDITS')
    elif any(item['price_usd'] is None or not math.isfinite(item['price_usd']) or item['price_usd'] <= 0 for item in holdings):
        valuation = dict(status='UNAVAILABLE', currency=currency, value=None, message='No authoritative active listing price is available.')
    else:
        rate = await CurrencyService().rate(currency)
        if not rate.get('data'):
            valuation = dict(status='FX_UNAVAILABLE', currency=currency, value=None, message='No current verified FX rate is available.')
        else:
            value_usd = sum(item['value_usd'] for item in holdings)
            valuation = dict(status='SUCCESS', currency=currency,
                             value=value_usd * float(rate['data']['rate']),
                             source='ACTIVE_LISTING_PRICE', fx_source=rate['data']['provider'])
    return {'success': True, 'holdings': holdings, 'retired': retired, 'valuation': valuation,
            'status': 'available' if holdings else 'no_issued_credits',
            'message': 'No issued carbon credits yet.' if not holdings else None}

@router.get('/trades/{user_id}')
def trades(user_id: str, user=Depends(get_current_user)):
    if user_id != user['id']:
        raise HTTPException(403, {'code': 'FORBIDDEN', 'message': 'Own trades only.'})
    return {'success': False, 'trades': [], 'status': 'settlement_unavailable'}

@router.post('/trade')
def trade(user=Depends(get_current_user)):
    raise HTTPException(503, {'code': 'SETTLEMENT_UNAVAILABLE', 'message': 'Verified payment, ownership and settlement integration required.'})

@router.post('/mint/{audit_id}')
def authorize_mint(audit_id: str, user=Depends(get_current_user)):
    audit_for_user(audit_id, user)
    if user['role'] != 'admin':
        raise HTTPException(403, {'code': 'ADMIN_REQUIRED', 'message': 'Authorized issuer required.'})
    with database() as conn:
        batch = conn.execute('SELECT id FROM credit_batches WHERE audit_id=? AND status=?', (audit_id, 'ISSUED')).fetchone()
    if not batch:
        raise HTTPException(409, {'code': 'ISSUANCE_REQUIRED', 'message': 'Blockchain can only represent an already-issued database credit batch.'})
    if not (os.getenv('BLOCKCHAIN_RPC_URL') and os.getenv('CARBON_CONTRACT_ADDRESS')):
        raise HTTPException(503, {'code': 'BLOCKCHAIN_NOT_CONFIGURED', 'message': 'Blockchain representation is not configured.'})
    if os.getenv('CHAIN_ID') != '11155111':
        raise HTTPException(503, {'code': 'CHAIN_NOT_ALLOWED', 'message': 'Testing mint representation is restricted to Sepolia.'})
    raise HTTPException(503, {'code': 'BLOCKCHAIN_NOT_CONFIGURED', 'message': 'A Sepolia mint adapter is not configured.'})
