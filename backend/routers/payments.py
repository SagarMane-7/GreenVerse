"""Razorpay order verification. A captured payment is not carbon issuance."""
import hashlib
import hmac
import json
import math
import os
import uuid
import httpx
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from routers.auth import get_current_user
from services.currency import CurrencyService
from services.store import database, utcnow

router = APIRouter()

def unavailable():
    raise HTTPException(503, {'code': 'PAYMENT_UNAVAILABLE', 'message': 'Payment provider or settlement is unavailable.'})

def provider_config():
    key, secret = os.getenv('RAZORPAY_KEY_ID', ''), os.getenv('RAZORPAY_KEY_SECRET', '')
    # No live charges until the verified settlement integration is complete.
    if not key.startswith('rzp_test_') or not secret or os.getenv('ENABLE_RAZORPAY_TEST', 'false') != 'true':
        unavailable()
    return key, secret

async def provider(method, path, payload=None):
    key, secret = provider_config()
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.request(method, 'https://api.razorpay.com/v1/' + path,
                                            auth=(key, secret), json=payload)
        if response.status_code not in (200, 201):
            unavailable()
        return response.json()
    except (httpx.HTTPError, ValueError):
        unavailable()

class OrderInput(BaseModel):
    listing_id: str = Field(min_length=1, max_length=100)
    quantity: int = Field(gt=0, le=1000000, strict=True)
    idempotency_key: uuid.UUID

def payment_schema(conn):
    conn.execute('CREATE TABLE IF NOT EXISTS mrv_orders (id TEXT PRIMARY KEY, owner_id TEXT NOT NULL, request_key TEXT NOT NULL, data TEXT NOT NULL, UNIQUE(owner_id, request_key))')

@router.post('/orders')
async def create_order(req: OrderInput, user=Depends(get_current_user)):
    provider_config()
    with database() as conn:
        payment_schema(conn)
        existing = conn.execute('SELECT data FROM mrv_orders WHERE owner_id=? AND request_key=?', (user['id'], str(req.idempotency_key))).fetchone()
        if existing:
            order = json.loads(existing['data'])
            if order['listing_id'] != req.listing_id or order['quantity'] != req.quantity:
                raise HTTPException(409, {'code': 'IDEMPOTENCY_CONFLICT', 'message': 'Request key already used for different order.'})
            return {'success': True, 'order': order}
        row = conn.execute('''SELECT ml.*, cb.status AS batch_status FROM marketplace_listings ml
            JOIN credit_batches cb ON cb.id=ml.credit_batch_id WHERE ml.id=?''', (req.listing_id,)).fetchone()
        if not row:
            raise HTTPException(404, {'code': 'LISTING_NOT_FOUND', 'message': 'Listing unavailable.'})
        listing = dict(row)
        if listing['status'] != 'ACTIVE' or listing['batch_status'] != 'ISSUED':
            raise HTTPException(409, {'code': 'LISTING_INELIGIBLE', 'message': 'Listing must reference an issued credit batch.'})
        price_usd = float(listing['price_usd'])
        if not math.isfinite(price_usd) or price_usd <= 0:
            unavailable()
        if listing['quantity_available'] < req.quantity:
            raise HTTPException(409, {'code': 'INSUFFICIENT_INVENTORY', 'message': 'Requested inventory unavailable.'})
    quote = await CurrencyService().quote(price_usd, req.quantity, 'INR')
    if quote.get('amount_minor') is None:
        unavailable()
    with database() as conn:
        payment_schema(conn)
        conn.execute('BEGIN IMMEDIATE')
        existing = conn.execute('SELECT data FROM mrv_orders WHERE owner_id=? AND request_key=?', (user['id'], str(req.idempotency_key))).fetchone()
        if existing:
            order = json.loads(existing['data'])
            if order['listing_id'] != req.listing_id or order['quantity'] != req.quantity:
                raise HTTPException(409, {'code': 'IDEMPOTENCY_CONFLICT', 'message': 'Request key already used for different order.'})
            return {'success': True, 'order': order}
        latest = conn.execute('''SELECT ml.quantity_available, ml.status, ml.price_usd, cb.status AS batch_status
            FROM marketplace_listings ml JOIN credit_batches cb ON cb.id=ml.credit_batch_id WHERE ml.id=?''',
                              (req.listing_id,)).fetchone()
        if not latest or latest['status'] != 'ACTIVE' or latest['batch_status'] != 'ISSUED':
            raise HTTPException(409, {'code': 'LISTING_INELIGIBLE', 'message': 'Listing must reference an issued credit batch.'})
        if float(latest['price_usd']) != price_usd:
            raise HTTPException(409, {'code': 'PRICE_CHANGED', 'message': 'Listing price changed; request a fresh order quote.'})
        if latest['quantity_available'] < req.quantity:
            raise HTTPException(409, {'code': 'INSUFFICIENT_INVENTORY', 'message': 'Requested inventory unavailable.'})
        amount = quote['amount_minor']
        order = dict(id=str(uuid.uuid4()), listing_id=req.listing_id, quantity=req.quantity,
                     price_usd=price_usd, amount=amount, currency='INR', status='CREATING', created_at=utcnow(), provider_order_id=None)
        conn.execute('UPDATE marketplace_listings SET quantity_available=quantity_available-?, updated_at=? WHERE id=?',
                     (req.quantity, utcnow(), req.listing_id))
        conn.execute('INSERT INTO mrv_orders VALUES (?, ?, ?, ?)', (order['id'], user['id'], str(req.idempotency_key), json.dumps(order)))
    # An ambiguous provider timeout remains reserved and requires reconciliation.
    remote = await provider('POST', 'orders', {'amount': order['amount'], 'currency': 'INR', 'receipt': order['id']})
    if not remote.get('id') or remote.get('amount') != order['amount'] or remote.get('currency') != 'INR':
        unavailable()
    order.update(provider_order_id=remote['id'], status='PENDING')
    with database() as conn:
        conn.execute('UPDATE mrv_orders SET data=? WHERE id=?', (json.dumps(order), order['id']))
    return {'success': True, 'order': order}

class VerificationInput(BaseModel):
    order_id: uuid.UUID
    payment_id: str = Field(pattern=r'^pay_[A-Za-z0-9]+$')
    signature: str = Field(pattern=r'^[a-f0-9]{64}$')

def verify_signature(order_id, payment_id, signature, secret):
    expected = hmac.new(secret.encode(), f'{order_id}|{payment_id}'.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

@router.post('/verify')
async def verify_payment(req: VerificationInput, user=Depends(get_current_user)):
    _, secret = provider_config()
    with database() as conn:
        payment_schema(conn)
        row = conn.execute('SELECT data FROM mrv_orders WHERE id=? AND owner_id=?', (str(req.order_id), user['id'])).fetchone()
    if not row:
        raise HTTPException(404, {'code': 'ORDER_NOT_FOUND', 'message': 'Order unavailable.'})
    order = json.loads(row['data'])
    if not order.get('provider_order_id') or not verify_signature(order['provider_order_id'], req.payment_id, req.signature, secret):
        raise HTTPException(422, {'code': 'INVALID_SIGNATURE', 'message': 'Payment signature verification failed.'})
    remote = await provider('GET', 'payments/' + req.payment_id)
    if (remote.get('order_id') != order['provider_order_id'] or remote.get('status') != 'captured'
        or remote.get('amount') != order['amount'] or remote.get('currency') != order['currency']):
        raise HTTPException(409, {'code': 'PAYMENT_NOT_VERIFIED', 'message': 'Captured payment does not match the stored order.'})
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        latest = json.loads(conn.execute('SELECT data FROM mrv_orders WHERE id=?', (order['id'],)).fetchone()['data'])
        if latest.get('payment_id') and latest['payment_id'] != req.payment_id:
            raise HTTPException(409, {'code': 'PAYMENT_CONFLICT', 'message': 'Order already has a verified payment.'})
        latest.update(payment_id=req.payment_id, status='PAYMENT_VERIFIED_SETTLEMENT_PENDING', verified_at=latest.get('verified_at') or utcnow())
        conn.execute('UPDATE mrv_orders SET data=? WHERE id=?', (json.dumps(latest), order['id']))
    return {'success': True, 'order': latest, 'credits_issued': False}
