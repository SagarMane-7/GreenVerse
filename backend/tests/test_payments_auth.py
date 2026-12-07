import hashlib
import hmac
import json
import uuid
import httpx
import pytest
from routers import auth, payments
from services.store import database
from main import app
from routers.auth import get_current_user

def test_payment_signature():
    expected=hmac.new(b'test-secret',b'order_test|pay_test',hashlib.sha256).hexdigest()
    assert payments.verify_signature('order_test','pay_test',expected,'test-secret')
    assert not payments.verify_signature('order_wrong','pay_test',expected,'test-secret')
    assert not payments.verify_signature('order_test','pay_wrong',expected,'test-secret')

def test_payment_order_verification_and_idempotency(client,monkeypatch):
    monkeypatch.setenv('RAZORPAY_KEY_ID','rzp_test_fixture')
    monkeypatch.setenv('RAZORPAY_KEY_SECRET','test-secret')
    monkeypatch.setenv('ENABLE_RAZORPAY_TEST','true')
    batch_id=str(uuid.uuid4()); farm_id=str(uuid.uuid4()); analysis_id=str(uuid.uuid4()); method_id=str(uuid.uuid4())
    with database() as conn:
        conn.execute('INSERT INTO farms(id,owner_id,farm_name,created_at,updated_at,status,farm_code,area_hectares) VALUES (?,?,?,?,?,?,?,?)',(farm_id,'seller','Issued farm','now','now','ACTIVE','GRV-FARM-000091',1))
        conn.execute('INSERT INTO carbon_methodologies(id,name,version,formula_config,created_at) VALUES (?,?,?,?,?)',(method_id,'Registered method','1','{}','now'))
        conn.execute('INSERT INTO analysis_results(id,farm_id,result_json,created_at) VALUES (?,?,?,?)',(analysis_id,farm_id,'{}','now'))
        conn.execute('INSERT INTO credit_batches(id,analysis_id,methodology_id,farm_id,status,created_at) VALUES (?,?,?,?,?,?)',(batch_id,analysis_id,method_id,farm_id,'ISSUED','now'))
        conn.execute('INSERT INTO marketplace_listings(id,credit_batch_id,seller_id,quantity_total,quantity_available,price_usd,status,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?,?)',('listing',batch_id,'seller',5,5,2.5,'ACTIVE','now','now'))
    async def quote(self, price_usd, quantity, target):
        assert (price_usd, quantity, target) == (2.5, 2, 'INR')
        return {'amount_minor':50000}
    monkeypatch.setattr(payments.CurrencyService,'quote',quote)
    calls=[]
    async def provider(method,path,payload=None):
        calls.append((method,path,payload))
        if method == 'POST': return {'id':'order_test','amount':50000,'currency':'INR'}
        return {'order_id':'order_test','amount':50000,'currency':'INR','status':'captured'}
    monkeypatch.setattr(payments,'provider',provider)
    request={'listing_id':'listing','quantity':2,'idempotency_key':str(uuid.uuid4()),'amount':1}
    response=client.post('/api/payments/orders',json=request)
    assert response.status_code==200,response.text
    order=response.json()['order']; assert order['amount']==50000
    assert order['price_usd']==2.5
    assert calls[0][2]['amount']==50000
    assert client.post('/api/payments/orders',json=request).json()['order']['id']==order['id']
    assert len(calls)==1
    assert client.post('/api/payments/orders',json={**request,'quantity':3}).status_code==409
    verification={'order_id':order['id'],'payment_id':'pay_test','signature':'0'*64}
    assert client.post('/api/payments/verify',json=verification).status_code==422
    verification['signature']=hmac.new(b'test-secret',b'order_test|pay_test',hashlib.sha256).hexdigest()
    response=client.post('/api/payments/verify',json=verification)
    assert response.status_code==200,response.text
    assert response.json()['credits_issued'] is False
    assert response.json()['order']['status']=='PAYMENT_VERIFIED_SETTLEMENT_PENDING'
    assert client.post('/api/payments/verify',json=verification).json()==response.json()

def test_payment_disabled_without_config(client,monkeypatch):
    monkeypatch.delenv('RAZORPAY_KEY_ID',raising=False)
    assert client.post('/api/payments/orders',json={'listing_id':'listing','quantity':1,'idempotency_key':str(uuid.uuid4())}).status_code==503

def test_captured_amount_mismatch(client,monkeypatch):
    monkeypatch.setenv('RAZORPAY_KEY_ID','rzp_test_fixture');monkeypatch.setenv('RAZORPAY_KEY_SECRET','secret');monkeypatch.setenv('ENABLE_RAZORPAY_TEST','true')
    id=str(uuid.uuid4())
    with database() as conn:
        payments.payment_schema(conn)
        order={'id':id,'provider_order_id':'order_test','amount':500,'currency':'INR','status':'PENDING'}
        conn.execute('INSERT INTO mrv_orders VALUES (?,?,?,?)',(id,'owner','request',json.dumps(order)))
    async def provider(*args): return {'order_id':'order_test','amount':1,'currency':'INR','status':'captured'}
    monkeypatch.setattr(payments,'provider',provider)
    signature=hmac.new(b'secret',b'order_test|pay_test',hashlib.sha256).hexdigest()
    assert client.post('/api/payments/verify',json={'order_id':id,'payment_id':'pay_test','signature':signature}).status_code==409

def test_auth_uses_provider_app_metadata(client,monkeypatch):
    app.dependency_overrides.clear()
    monkeypatch.setattr(auth,'SUPABASE_URL','https://auth.example.test');monkeypatch.setattr(auth,'SUPABASE_ANON_KEY','test-key')
    original=httpx.AsyncClient
    def handler(request):
        if request.headers.get('authorization')!='Bearer test-valid':
            return httpx.Response(401,json={'error':'invalid'})
        return httpx.Response(200,json={'id':'owner','role':'authenticated','user_metadata':{'role':'admin'},'app_metadata':{'role':'reviewer'}})
    monkeypatch.setattr(auth.httpx,'AsyncClient',lambda **kwargs:original(transport=httpx.MockTransport(handler),**kwargs))
    response=client.get('/api/auth/me',headers={'Authorization':'Bearer test-valid'})
    assert response.status_code==200
    assert response.json()['user']['role']=='reviewer'
    assert client.get('/api/auth/me',headers={'Authorization':'Bearer invalid'}).status_code==401
    assert client.get('/api/auth/me',headers={'Authorization':'Basic test-valid'}).status_code==401
