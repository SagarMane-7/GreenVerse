import json
import io
import uuid
from PIL import Image

from main import app
from routers.auth import get_current_user
from services.store import database


def make_case(client, *, evidence_status='EVIDENCE_APPROVED', with_estimate=True,
              validation_status='VALIDATED', demo_quantity=12.5):
    farm_response = client.post('/api/farms', json={
        'farm_name': 'Sandbox test farm',
        'crop_type': 'Test crop',
        'country': 'India',
        'area_value': 1,
        'area_unit': 'hectares',
    })
    assert farm_response.status_code == 200, farm_response.text
    farm = farm_response.json()['farm']
    audit_id = str(uuid.uuid4())
    methodology_id = str(uuid.uuid4())
    estimate_id = str(uuid.uuid4()) if with_estimate else None
    evidence_code = 'GRV-EVD-2026-009901'

    with database() as conn:
        conn.execute('''INSERT INTO carbon_methodologies
            (id,name,version,crop_type,region,formula_config,source_reference,effective_date,active,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)''', (
                methodology_id,
                'Synthetic test method',
                '1',
                'Test crop',
                'India',
                json.dumps({'family': 'measured_stock_difference'}),
                'https://example.test/test-only',
                '2020-01-01',
                1,
                'test-only',
            ))

        audit = {
            'audit_id': audit_id,
            'evidence_code': evidence_code,
            'project_id': farm['project_id'],
            'status': evidence_status,
            'carbon_status': 'METHODOLOGY_REQUIRED',
            'project': {'owner_id': farm['owner_id'], 'name': farm['farm_name']},
        }
        conn.execute(
            'INSERT INTO mrv_audits VALUES (?,?,?)',
            (audit_id, farm['project_id'], json.dumps(audit)),
        )

        if with_estimate:
            result = {
                'status': 'ESTIMATED_REQUIRES_REVIEW',
                'methodology_id': methodology_id,
                'net_tco2e': demo_quantity,
                'estimated_tco2e': demo_quantity,
                'eligible_for_credit_issuance': False,
                'validation_status': validation_status,
                'inputs': {},
                'methodology_snapshot': {
                    'id': methodology_id,
                    'name': 'Synthetic test method',
                    'version': '1',
                    'crop_type': 'Test crop',
                    'region': 'India',
                    'source_reference': 'https://example.test/test-only',
                    'effective_date': '2020-01-01',
                    'formula_type': 'measured_stock_difference',
                },
            }
            audit['methodology_estimate'] = {'estimate_id': estimate_id, **result}
            conn.execute('''INSERT INTO methodology_estimates
                (id,farm_id,project_id,audit_id,evidence_code,methodology_id,owner_user_id,
                 inputs_json,result_json,status,validation_status,created_at)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)''', (
                    estimate_id,
                    farm['id'],
                    farm['project_id'],
                    audit_id,
                    evidence_code,
                    methodology_id,
                    farm['owner_id'],
                    json.dumps({}),
                    json.dumps(result),
                    'ESTIMATED_REQUIRES_REVIEW',
                    validation_status,
                    'test-only',
                ))
            if validation_status in ('VALIDATED', 'VALIDATION_REJECTED'):
                decision = 'VALIDATED' if validation_status == 'VALIDATED' else 'REJECTED'
                conn.execute('''INSERT INTO methodology_validations
                    (id,methodology_estimate_id,validator_user_id,owner_user_id,decision,rationale,validated_at)
                    VALUES (?,?,?,?,?,?,?)''', (
                        str(uuid.uuid4()),
                        estimate_id,
                        'validator',
                        farm['owner_id'],
                        decision,
                        'Synthetic test validation rationale.',
                        'test-only',
                    ))

    return {
        'farm': farm,
        'audit_id': audit_id,
        'estimate_id': estimate_id,
        'methodology_id': methodology_id,
        'evidence_code': evidence_code,
    }


def as_user(user_id,role):
    app.dependency_overrides[get_current_user]=lambda:{'id':user_id,'role':role}


def upload_image(color):
    buffer=io.BytesIO()
    Image.new('RGB',(64,64),color).save(buffer,format='PNG')
    return buffer.getvalue()


def test_sandbox_issuance_isolated_admin_gated_and_deduplicated(client):
    case=make_case(client)
    as_user('owner','user')
    denied=client.post('/api/sandbox/issue/'+case['audit_id'])
    assert denied.status_code==403

    as_user('sandbox-admin','admin')
    response=client.post('/api/sandbox/issue/'+case['audit_id'])
    assert response.status_code==200,response.text
    asset=response.json()
    assert asset['is_sandbox'] is True
    assert asset['asset_type']=='SANDBOX_MRV_UNIT'
    assert asset['network']=='SEPOLIA'
    assert asset['certified'] is False
    assert asset['demo_quantity']==12.5
    assert asset['token_batch_reference']==case['estimate_id']
    assert asset['blockchain_status']=='BLOCKCHAIN_NOT_CONFIGURED'
    assert asset['testnet_tx_hash'] is None
    assert asset['contract_address'] is None

    duplicate=client.post('/api/sandbox/issue/'+case['audit_id'])
    assert duplicate.status_code==409
    assert duplicate.json()['error']['code']=='SANDBOX_ALREADY_ISSUED'
    with database() as conn:
        assert conn.execute('SELECT COUNT(*) FROM sandbox_mrv_batches WHERE audit_id=?',
                            (case['audit_id'],)).fetchone()[0]==1
        assert conn.execute('SELECT COUNT(*) FROM credit_batches WHERE audit_id=?',
                            (case['audit_id'],)).fetchone()[0]==0
        assert conn.execute('SELECT COUNT(*) FROM holdings WHERE owner_id=?',('owner',)).fetchone()[0]==0

    as_user('owner','user')
    sandbox_portfolio=client.get('/api/sandbox/portfolio').json()
    assert len(sandbox_portfolio['assets'])==1
    assert sandbox_portfolio['assets'][0]['asset_type']=='SANDBOX_MRV_UNIT'
    assert client.get('/api/credits/portfolio/owner').json()['holdings']==[]
    assert client.get('/api/credits/projects').json()['projects']==[]


def test_sandbox_requires_approved_evidence_estimate_validation_and_positive_demo_quantity(client):
    as_user('sandbox-admin','admin')
    unapproved=make_case(client,evidence_status='NEEDS_REVIEW')
    response=client.post('/api/sandbox/issue/'+unapproved['audit_id'])
    assert response.status_code==409
    assert response.json()['error']['code']=='EVIDENCE_NOT_APPROVED'

    no_estimate=make_case(client,with_estimate=False)
    response=client.post('/api/sandbox/issue/'+no_estimate['audit_id'])
    assert response.status_code==409
    assert response.json()['error']['code']=='ESTIMATE_REQUIRED'

    not_validated=make_case(client,validation_status='VALIDATION_PENDING')
    response=client.post('/api/sandbox/issue/'+not_validated['audit_id'])
    assert response.status_code==409
    assert response.json()['error']['code']=='VALIDATION_REQUIRED'

    rejected_validation=make_case(client,validation_status='VALIDATION_REJECTED')
    response=client.post('/api/sandbox/issue/'+rejected_validation['audit_id'])
    assert response.status_code==200,response.text
    assert response.json()['is_sandbox'] is True
    assert response.json()['certified'] is False

    no_positive_quantity=make_case(client,demo_quantity=0)
    response=client.post('/api/sandbox/issue/'+no_positive_quantity['audit_id'])
    assert response.status_code==409
    assert response.json()['error']['code']=='POSITIVE_ESTIMATE_REQUIRED'


def test_demo_listing_stays_out_of_production_marketplace(client):
    case=make_case(client)
    as_user('sandbox-admin','admin')
    issued=client.post('/api/sandbox/issue/'+case['audit_id'])
    assert issued.status_code==200,issued.text
    batch_id=issued.json()['sandbox_batch_id']

    as_user('owner','user')
    listing=client.post('/api/sandbox/listings',json={
        'sandbox_batch_id':batch_id,'demo_quantity':4,'demo_price':2.5,'demo_currency':'USD'
    })
    assert listing.status_code==200,listing.text
    assert listing.json()['demo_total']==10
    assert listing.json()['price_notice']=='Test price — no real carbon-credit valuation'
    assert client.get('/api/credits/projects').json()['projects']==[]
    demo_feed=client.get('/api/sandbox/marketplace').json()
    assert demo_feed['marketplace_type']=='DEMO MARKETPLACE'
    assert 'TEST ASSETS ONLY' in demo_feed['notice']
    assert len(demo_feed['listings'])==1
    assert demo_feed['listings'][0]['asset_type']=='SANDBOX_MRV_UNIT'
    assert demo_feed['listings'][0]['certified']==0
    assert demo_feed['listings'][0]['network']=='SEPOLIA'

    as_user('other-user','user')
    forbidden=client.post('/api/sandbox/listings',json={
        'sandbox_batch_id':batch_id,'demo_quantity':1,'demo_price':1,'demo_currency':'USD'
    })
    assert forbidden.status_code==403


def test_farmer_reviewer_methodology_admin_sandbox_demo_marketplace_flow(client):
    as_user('flow-farmer','user')
    farm_response=client.post('/api/farms',json={
        'farm_name':'Full sandbox flow farm','crop_type':'Test crop','country':'India',
        'area_value':1,'area_unit':'hectares',
    })
    assert farm_response.status_code==200,farm_response.text
    farm=farm_response.json()['farm']

    analysis=client.post('/api/audit/analyze',data={'project_id':farm['project_id']},files={
        'previous_image':('before.png',upload_image('brown'),'image/png'),
        'current_image':('after.png',upload_image('green'),'image/png'),
    })
    assert analysis.status_code==200,analysis.text
    audit=analysis.json()
    assert audit['status']=='ANALYSIS_COMPLETE'
    assert audit['carbon_status']=='METHODOLOGY_REQUIRED'
    submitted=client.post(f"/api/audit/{audit['audit_id']}/submit")
    assert submitted.status_code==200,submitted.text
    assert submitted.json()['status']=='NEEDS_REVIEW'

    as_user('flow-reviewer','reviewer')
    queue=client.get('/api/audit/queue')
    assert queue.status_code==200
    assert any(row['audit_id']==audit['audit_id'] for row in queue.json()['audits'])
    approved=client.post(f"/api/audit/{audit['audit_id']}/review",json={
        'decision':'APPROVED','rationale':'Evidence reviewed independently for this sandbox flow.'
    })
    assert approved.status_code==200,approved.text
    assert approved.json()['status']=='EVIDENCE_APPROVED'

    as_user('flow-admin','admin')
    method_response=client.post('/api/methodologies',json={
        'name':'Sandbox test methodology','version':'1','crop_type':'Test crop','region':'India',
        'formula_type':'measured_stock_difference','source_reference':'https://example.test/sandbox-flow',
        'effective_date':'2020-01-01','active':True,
    })
    assert method_response.status_code==200,method_response.text
    methodology_id=method_response.json()['methodology']['id']

    as_user('flow-farmer','user')
    estimate=client.post('/api/methodologies/estimate',json={
        'audit_id':audit['audit_id'],'methodology_id':methodology_id,
        'inputs':{
            'baseline_carbon_tonnes':10,'current_carbon_tonnes':20,
            'project_emissions_tco2e':1,'leakage_tco2e':1,
            'uncertainty_fraction':0.1,'buffer_fraction':0.05,
            'inventory_reference':'synthetic-test-inventory-only',
            'period_start':'2024-01-01','period_end':'2025-01-01',
        },
    })
    assert estimate.status_code==200,estimate.text
    estimate_body=estimate.json()['estimate']
    assert estimate_body['status']=='ESTIMATED_REQUIRES_REVIEW'
    assert estimate_body['eligible_for_credit_issuance'] is False
    assert estimate_body['net_tco2e']>0

    as_user('flow-validator','methodology_validator')
    validator_queue=client.get('/api/methodologies/validation-queue')
    assert validator_queue.status_code==200
    assert any(item['id']==estimate_body['estimate_id'] for item in validator_queue.json()['estimates'])
    validation=client.post(f"/api/methodologies/estimates/{estimate_body['estimate_id']}/validate",json={
        'decision':'VALIDATED','rationale':'Independent validation completed for sandbox demonstration only.'
    })
    assert validation.status_code==200,validation.text
    assert validation.json()['validation_status']=='VALIDATED'
    assert validation.json()['eligible_for_credit_issuance'] is False

    as_user('flow-admin','admin')
    sandbox_candidates=client.get('/api/sandbox/candidates')
    assert sandbox_candidates.status_code==200
    assert any(item['audit_id']==audit['audit_id'] for item in sandbox_candidates.json()['candidates'])
    real_issue=client.post('/api/credits/issue/'+audit['audit_id'])
    assert real_issue.status_code==409
    assert real_issue.json()['error']['code']=='ISSUANCE_INELIGIBLE'
    sandbox_issue=client.post('/api/sandbox/issue/'+audit['audit_id'])
    assert sandbox_issue.status_code==200,sandbox_issue.text
    sandbox=sandbox_issue.json()
    assert sandbox['is_sandbox'] is True
    assert sandbox['asset_type']=='SANDBOX_MRV_UNIT'
    assert sandbox['certified'] is False
    assert sandbox['network']=='SEPOLIA'
    assert sandbox['demo_quantity']==estimate_body['net_tco2e']
    assert sandbox['testnet_tx_hash'] is None

    as_user('flow-farmer','user')
    portfolio=client.get('/api/sandbox/portfolio').json()
    assert any(asset['id']==sandbox['sandbox_batch_id'] for asset in portfolio['assets'])
    assert client.get('/api/credits/portfolio/flow-farmer').json()['holdings']==[]
    assert client.get('/api/credits/projects').json()['projects']==[]
    listing=client.post('/api/sandbox/listings',json={
        'sandbox_batch_id':sandbox['sandbox_batch_id'],'demo_quantity':sandbox['demo_quantity'],
        'demo_price':1,'demo_currency':'USD',
    })
    assert listing.status_code==200,listing.text
    feed=client.get('/api/sandbox/marketplace').json()
    matching=next(item for item in feed['listings'] if item['sandbox_batch_id']==sandbox['sandbox_batch_id'])
    assert matching['asset_type']=='SANDBOX_MRV_UNIT'
    assert matching['certified']==0
    assert matching['network']=='SEPOLIA'
