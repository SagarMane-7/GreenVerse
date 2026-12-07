"""Persisted retirement ledger. Blockchain retirement remains explicit and unconfigured by default."""
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from routers.auth import get_current_user
from services.store import database, utcnow, log_action
router=APIRouter()

class RetirementInput(BaseModel):
    credit_batch_id: uuid.UUID
    quantity: float = Field(gt=0, allow_inf_nan=False)
    beneficiary: str | None = Field(None, max_length=200)
    reason: str | None = Field(None, max_length=2000)
    idempotency_key: uuid.UUID

@router.post('')
def retire(data: RetirementInput,user=Depends(get_current_user)):
    batch_id=str(data.credit_batch_id); key=str(data.idempotency_key)
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        existing=conn.execute('SELECT * FROM retirements WHERE owner_id=? AND credit_batch_id=? AND idempotency_key=?',(user['id'],batch_id,key)).fetchone()
        if existing: return {'success':True,'retirement':dict(existing)}
        batch=conn.execute('SELECT * FROM credit_batches WHERE id=?',(batch_id,)).fetchone()
        if not batch or batch['status'] != 'ISSUED':
            raise HTTPException(409,{'code':'BATCH_NOT_RETIRABLE','message':'Only an issued credit batch may be retired.'})
        holding=conn.execute('SELECT * FROM holdings WHERE owner_id=? AND credit_batch_id=?',(user['id'],batch_id)).fetchone()
        if not holding or data.quantity > float(holding['quantity'])-float(holding['retired']):
            raise HTTPException(409,{'code':'INSUFFICIENT_OWNERSHIP','message':'Retirement quantity exceeds available ownership.'})
        retirement=dict(id=str(uuid.uuid4()),credit_batch_id=batch_id,owner_id=user['id'],quantity=data.quantity,
                        beneficiary=data.beneficiary,reason=data.reason,blockchain_tx_id=None,retired_at=utcnow(),
                        created_at=utcnow(),blockchain_status='NOT_CONFIGURED',status='RETIRED_OFFCHAIN',idempotency_key=key)
        conn.execute('UPDATE holdings SET retired=retired+? WHERE owner_id=? AND credit_batch_id=?',(data.quantity,user['id'],batch_id))
        conn.execute('UPDATE credit_batches SET retired_quantity=retired_quantity+?, available_quantity=available_quantity-? WHERE id=?',
                 (data.quantity,data.quantity,batch_id))
        conn.execute('INSERT INTO retirements(id,credit_batch_id,owner_id,quantity,beneficiary,reason,blockchain_tx_id,retired_at,created_at,blockchain_status,status,idempotency_key) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',tuple(retirement.values()))
        log_action(conn,user['id'],'retirement','credit_batch',batch_id,{'retirement_id':retirement['id'],'quantity':data.quantity})
    return {'success':True,'retirement':retirement,'message':'Retirement persisted off-chain; blockchain is not configured.'}

@router.get('')
def list_retirements(user=Depends(get_current_user)):
    with database() as conn: rows=conn.execute('SELECT * FROM retirements WHERE owner_id=? ORDER BY retired_at DESC',(user['id'],)).fetchall()
    return {'success':True,'retirements':[dict(r) for r in rows]}

@router.get('/{retirement_id}')
def get_retirement(retirement_id:str,user=Depends(get_current_user)):
    with database() as conn: row=conn.execute('SELECT * FROM retirements WHERE id=? AND owner_id=?',(retirement_id,user['id'])).fetchone()
    if not row: raise HTTPException(404,{'code':'RETIREMENT_NOT_FOUND','message':'Retirement unavailable.'})
    return {'success':True,'retirement':dict(row)}
