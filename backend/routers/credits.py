import json
from fastapi import APIRouter, Depends, HTTPException
from routers.auth import get_current_user
from services.store import database, audit_for_user
router = APIRouter()

@router.get('/projects')
def listings():
    with database() as conn:
        rows = conn.execute('SELECT data FROM mrv_listings').fetchall()
    return {'success': True, 'projects': [json.loads(r['data']) for r in rows]}

@router.get('/portfolio/{user_id}')
def portfolio(user_id: str, user=Depends(get_current_user)):
    if user_id != user['id']:
        raise HTTPException(403, {'code': 'FORBIDDEN', 'message': 'Own portfolio only.'})
    return {'success': True, 'holdings': [], 'retired': [], 'status': 'issuance_unavailable',
            'message': 'No supported verified issuance or retirement ledger is configured.'}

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
    audit = audit_for_user(audit_id, user)
    if user['role'] != 'admin':
        raise HTTPException(403, {'code': 'ADMIN_REQUIRED', 'message': 'Authorized issuer required.'})
    if audit['status'] != 'APPROVED' or not audit['carbon_estimation']['eligible_for_credit_issuance']:
        raise HTTPException(409, {'code': 'ISSUANCE_INELIGIBLE', 'message': 'Independent approval and validated carbon methodology required.'})
    raise HTTPException(503, {'code': 'BLOCKCHAIN_UNAVAILABLE', 'message': 'Authorized issuance contract is not configured.'})
