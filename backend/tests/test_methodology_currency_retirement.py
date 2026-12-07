import asyncio
import json
from datetime import datetime, timezone, timedelta
from uuid import uuid4
import pytest
from services.currency import CurrencyService
from services.methodology import evaluate_issuance_eligibility, quantify
from services.store import database

def test_methodology_requires_real_inventory_and_method():
    farm={'crop_type':'wheat','country':'India','area_hectares':2}
    assert quantify(None,{},farm)['status']=='METHODOLOGY_REQUIRED'
    method={'id':'m','version':'1','crop_type':'wheat','region':'India','active':1,
            'source_reference':'https://example.com/method','effective_date':'2020-01-01',
            'formula_config':json.dumps({'family':'measured_stock_difference'})}
    missing=quantify(method,{},farm)
    assert missing['status']=='METHODOLOGY_REQUIRED' and missing['estimated_tco2e'] is None

def test_methodology_measured_stock_calculation_is_not_issuance():
    method={'id':'m','version':'1','crop_type':'wheat','region':'India','active':1,
            'source_reference':'https://example.com/method','effective_date':'2020-01-01',
            'formula_config':json.dumps({'family':'measured_stock_difference'})}
    inputs={'baseline_carbon_tonnes':10,'current_carbon_tonnes':20,'project_emissions_tco2e':1,
            'leakage_tco2e':1,'uncertainty_fraction':.1,'buffer_fraction':.05,
            'inventory_reference':'field-inventory-1','period_start':'2024-01-01','period_end':'2025-01-01'}
    result=quantify(method,inputs,{'crop_type':'wheat','country':'India','area_hectares':2})
    assert result['status']=='ESTIMATED_REQUIRES_REVIEW'
    assert result['estimated_tco2e']==pytest.approx(29.64)
    assert result['eligible_for_credit_issuance'] is False
    assert quantify(method,{**inputs,'period_end':'2023-01-01'},{'crop_type':'wheat','country':'India','area_hectares':2})['status']=='INVALID_METHODOLOGY_INPUTS'

def test_issuance_eligibility_evaluator_fails_closed_for_generic_method():
    method={'id':'method-id','name':'Generic stock difference','version':'1','crop_type':'Wheat',
            'region':'India','source_reference':'https://example.test/generic','effective_date':'2020-01-01',
            'active':1,'formula_config':json.dumps({'family':'measured_stock_difference'})}
    snapshot={'id':'method-id','name':'Generic stock difference','version':'1','crop_type':'Wheat',
              'region':'India','source_reference':'https://example.test/generic','effective_date':'2020-01-01',
              'formula_type':'measured_stock_difference'}
    complete_result={'status':'ESTIMATED_REQUIRES_REVIEW','methodology_id':'method-id',
                     'methodology_snapshot':snapshot,'net_tco2e':12.5,
                     'eligible_for_credit_issuance':False}

    missing_method=evaluate_issuance_eligibility(None,complete_result,'VALIDATED','EVIDENCE_APPROVED')
    assert missing_method['eligible'] is False
    assert 'Registered methodology record' in missing_method['missing_requirements']

    inactive=evaluate_issuance_eligibility({**method,'active':0},complete_result,'VALIDATED','EVIDENCE_APPROVED')
    assert inactive['eligible'] is False
    assert any('inactive' in reason for reason in inactive['reasons'])

    unvalidated=evaluate_issuance_eligibility(method,complete_result,'VALIDATION_PENDING','EVIDENCE_APPROVED')
    assert unvalidated['eligible'] is False
    assert any('validation is not complete' in reason for reason in unvalidated['reasons'])

    for net in (0,-1):
        non_positive=evaluate_issuance_eligibility(method,{**complete_result,'net_tco2e':net},'VALIDATED','EVIDENCE_APPROVED')
        assert non_positive['eligible'] is False
        assert any('must be positive' in reason for reason in non_positive['reasons'])

    changed_snapshot=evaluate_issuance_eligibility(
        method,{**complete_result,'methodology_snapshot':{**snapshot,'version':'2'}},
        'VALIDATED','EVIDENCE_APPROVED')
    assert changed_snapshot['eligible'] is False
    assert any('differs from the version' in reason for reason in changed_snapshot['reasons'])

    missing_scientific_basis=evaluate_issuance_eligibility(
        method,{**complete_result,'eligible_for_credit_issuance':True},'VALIDATED','EVIDENCE_APPROVED')
    assert missing_scientific_basis['eligible'] is False
    assert any('recognition/approval record' in item for item in missing_scientific_basis['missing_requirements'])
    assert any('version-specific issuance rules' in item for item in missing_scientific_basis['missing_requirements'])
    assert any('generic estimate formula' in reason for reason in missing_scientific_basis['reasons'])

    fully_populated_generic=evaluate_issuance_eligibility(method,complete_result,'VALIDATED','EVIDENCE_APPROVED')
    assert fully_populated_generic['eligible'] is False
    assert fully_populated_generic['methodology_reference']==method['source_reference']
    assert fully_populated_generic['validation_status']=='VALIDATED'

def test_methodology_registry_is_admin_only_and_deactivates(client):
    payload={'name':'Test registered methodology','version':'1','crop_type':'Wheat','region':'India',
             'formula_type':'measured_stock_difference','source_reference':'https://example.test/source',
             'effective_date':'2020-01-01','active':True}
    assert client.post('/api/methodologies',json=payload).status_code==403
    assert client.get('/api/methodologies/admin').status_code==403
    from main import app
    from routers.auth import get_current_user
    app.dependency_overrides[get_current_user]=lambda:{'id':'registry-admin','role':'admin'}
    created=client.post('/api/methodologies',json=payload)
    assert created.status_code==200,created.text
    method_id=created.json()['methodology']['id']
    assert created.json()['methodology']['formula_type']=='measured_stock_difference'
    assert any(item['id']==method_id for item in client.get('/api/methodologies/admin').json()['methodologies'])
    updated=client.put('/api/methodologies/'+method_id,json={**payload,'name':'Edited registered methodology','version':'2'})
    assert updated.status_code==200,updated.text
    assert updated.json()['methodology']['name']=='Edited registered methodology'
    deactivated=client.delete('/api/methodologies/'+method_id)
    assert deactivated.status_code==200 and deactivated.json()['methodology']['active'] is False
    assert all(item['id']!=method_id for item in client.get('/api/methodologies').json()['methodologies'])
    assert any(item['id']==method_id and not item['active'] for item in client.get('/api/methodologies/admin').json()['methodologies'])
    farm=client.post('/api/farms',json={'farm_name':'Inactive method test farm','crop_type':'Wheat',
                                       'country':'India','area_value':1,'area_unit':'hectares'}).json()['farm']
    audit_id=str(uuid4())
    with database() as conn:
        audit={'audit_id':audit_id,'evidence_code':'GRV-EVD-2026-000903','project_id':farm['project_id'],
               'status':'EVIDENCE_APPROVED','project':{'owner_id':'registry-admin','name':farm['farm_name']}}
        conn.execute('INSERT INTO mrv_audits VALUES (?,?,?)',(audit_id,farm['project_id'],json.dumps(audit)))
    inactive_estimate=client.post('/api/methodologies/estimate',json={
        'audit_id':audit_id,'methodology_id':method_id,'inputs':{}
    })
    assert inactive_estimate.status_code==422
    assert inactive_estimate.json()['error']['code']=='METHODOLOGY_REQUIRED'
    app.dependency_overrides[get_current_user]=lambda:{'id':'owner','role':'user'}
    assert client.put('/api/methodologies/'+method_id,json=payload).status_code==403
    assert client.delete('/api/methodologies/'+method_id).status_code==403

def test_methodology_requirements_report_persisted_and_missing_inputs(client):
    farm_response=client.post('/api/farms',json={
        'farm_name':'Inventory Test Farm','crop_type':'Wheat','country':'India',
        'area_value':2,'area_unit':'hectares'
    })
    assert farm_response.status_code==200,farm_response.text
    farm=farm_response.json()['farm']
    audit_id=str(uuid4())
    with database() as conn:
        audit={'audit_id':audit_id,'evidence_code':'GRV-EVD-2026-000900',
               'project_id':farm['project_id'],'status':'EVIDENCE_APPROVED',
               'carbon_status':'METHODOLOGY_REQUIRED','project':{'owner_id':'owner','name':farm['farm_name']}}
        conn.execute('INSERT INTO mrv_audits VALUES (?,?,?)',(audit_id,farm['project_id'],json.dumps(audit)))
        method_id=str(uuid4())
        conn.execute('''INSERT INTO carbon_methodologies
            (id,name,version,crop_type,region,formula_config,source_reference,effective_date,active,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)''',
                     (method_id,'Measured stock method','1','Wheat','India',
                      json.dumps({'family':'measured_stock_difference'}),
                      'https://example.test/method','2020-01-01',1,'now'))

    requirements=client.get('/api/methodologies/requirements').json()['audits'][0]
    assert requirements['project_inputs'][0]['value']=='Wheat'
    assert requirements['project_inputs'][1]['value']=='India'
    assert requirements['project_inputs'][2]['value']==2
    assert requirements['methodology']['compatible_active_methods'][0]['id']==method_id
    assert len(requirements['measurements'])==9
    assert all(not item['available'] for item in requirements['measurements'])
    assert requirements['eligible_for_credit_issuance'] is False

    estimate=client.post('/api/methodologies/estimate',json={
        'audit_id':audit_id,'methodology_id':method_id,'inputs':{'baseline_carbon_tonnes':12}
    })
    assert estimate.status_code==200,estimate.text
    assert estimate.json()['estimate']['status']=='METHODOLOGY_REQUIRED'
    updated=client.get('/api/methodologies/requirements').json()['audits'][0]
    assert updated['measurements'][0]['value']==12
    assert updated['measurements'][0]['available'] is True
    assert updated['measurements'][1]['available'] is False
    assert updated['eligible_for_credit_issuance'] is False

    complete_inputs={
        'baseline_carbon_tonnes':10,
        'current_carbon_tonnes':20,
        'project_emissions_tco2e':1,
        'leakage_tco2e':1,
        'uncertainty_fraction':0.1,
        'buffer_fraction':0.05,
        'inventory_reference':'test-only-field-inventory-1',
        'period_start':'2024-01-01',
        'period_end':'2025-01-01',
    }
    invalid_dates=client.post('/api/methodologies/estimate',json={
        'audit_id':audit_id,'methodology_id':method_id,
        'inputs':{**complete_inputs,'period_start':'2025-01-01','period_end':'2024-01-01'},
    })
    assert invalid_dates.status_code==422
    negative=client.post('/api/methodologies/estimate',json={
        'audit_id':audit_id,'methodology_id':method_id,
        'inputs':{**complete_inputs,'current_carbon_tonnes':-1},
    })
    assert negative.status_code==422
    before_effective_date=client.post('/api/methodologies/estimate',json={
        'audit_id':audit_id,'methodology_id':method_id,
        'inputs':{**complete_inputs,'period_start':'2019-12-31'},
    })
    assert before_effective_date.status_code==422

    wrong_method_id=str(uuid4())
    with database() as conn:
        conn.execute('''INSERT INTO carbon_methodologies
            (id,name,version,crop_type,region,formula_config,source_reference,effective_date,active,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)''',
                     (wrong_method_id,'Wrong crop method','1','Rice','India',
                      json.dumps({'family':'measured_stock_difference'}),
                      'https://example.test/wrong-method','2020-01-01',1,'now'))
    wrong_method=client.post('/api/methodologies/estimate',json={
        'audit_id':audit_id,'methodology_id':wrong_method_id,'inputs':complete_inputs,
    })
    assert wrong_method.status_code==422
    assert wrong_method.json()['error']['code']=='METHODOLOGY_NOT_APPLICABLE'
    wrong_region_id=str(uuid4())
    with database() as conn:
        conn.execute('''INSERT INTO carbon_methodologies
            (id,name,version,crop_type,region,formula_config,source_reference,effective_date,active,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)''',
                     (wrong_region_id,'Wrong region method','1','Wheat','Nepal',
                      json.dumps({'family':'measured_stock_difference'}),
                      'https://example.test/wrong-region','2020-01-01',1,'now'))
    wrong_region=client.post('/api/methodologies/estimate',json={
        'audit_id':audit_id,'methodology_id':wrong_region_id,'inputs':complete_inputs,
    })
    assert wrong_region.status_code==422
    assert wrong_region.json()['error']['code']=='METHODOLOGY_NOT_APPLICABLE'
    compatible=next(item for item in client.get('/api/methodologies/requirements').json()['audits']
                    if item['audit_id']==audit_id)['methodology']['compatible_active_methods']
    assert [method['id'] for method in compatible]==[method_id]

    unapproved_id=str(uuid4())
    with database() as conn:
        unapproved={'audit_id':unapproved_id,'evidence_code':'GRV-EVD-2026-000901',
                    'project_id':farm['project_id'],'status':'NEEDS_REVIEW',
                    'project':{'owner_id':'owner','name':farm['farm_name']}}
        conn.execute('INSERT INTO mrv_audits VALUES (?,?,?)',(unapproved_id,farm['project_id'],json.dumps(unapproved)))
    unapproved_response=client.post('/api/methodologies/estimate',json={
        'audit_id':unapproved_id,'methodology_id':method_id,'inputs':complete_inputs,
    })
    assert unapproved_response.status_code==409
    assert unapproved_response.json()['error']['code']=='EVIDENCE_NOT_APPROVED'
    rejected_id=str(uuid4())
    with database() as conn:
        rejected={**unapproved,'audit_id':rejected_id,'evidence_code':'GRV-EVD-2026-000902','status':'EVIDENCE_REJECTED'}
        conn.execute('INSERT INTO mrv_audits VALUES (?,?,?)',(rejected_id,farm['project_id'],json.dumps(rejected)))
    rejected_response=client.post('/api/methodologies/estimate',json={
        'audit_id':rejected_id,'methodology_id':method_id,'inputs':complete_inputs,
    })
    assert rejected_response.status_code==409
    assert rejected_response.json()['error']['code']=='EVIDENCE_NOT_APPROVED'

    completed=client.post('/api/methodologies/estimate',json={
        'audit_id':audit_id,'methodology_id':method_id,'inputs':complete_inputs,
    })
    assert completed.status_code==200,completed.text
    estimate_result=completed.json()['estimate']
    assert estimate_result['status']=='ESTIMATED_REQUIRES_REVIEW'
    assert estimate_result['gross_tco2e']==pytest.approx(36.6666666667)
    assert estimate_result['project_emissions_tco2e']==1
    assert estimate_result['leakage_tco2e']==1
    assert estimate_result['uncertainty_deduction_tco2e']==pytest.approx(3.4666666667)
    assert estimate_result['buffer_deduction_tco2e']==pytest.approx(1.56)
    assert estimate_result['net_tco2e']==pytest.approx(29.64)
    assert estimate_result['methodology_reference']=='https://example.test/method'
    assert estimate_result['eligible_for_credit_issuance'] is False
    assert estimate_result['validation_status']=='VALIDATION_PENDING'
    assert estimate_result['issuance_eligibility']['eligible'] is False
    assert any('generic estimate formula' in reason for reason in estimate_result['issuance_eligibility']['reasons'])
    estimate_id=estimate_result['estimate_id']
    persisted=next(item for item in client.get('/api/methodologies/requirements').json()['audits']
                   if item['audit_id']==audit_id)['estimate']
    assert persisted['inputs']==complete_inputs
    with database() as conn:
        saved=conn.execute('''SELECT farm_id,project_id,audit_id,evidence_code,methodology_id,owner_user_id,
            inputs_json,result_json,status FROM methodology_estimates WHERE audit_id=? ORDER BY created_at DESC LIMIT 1''',
                           (audit_id,)).fetchone()
    assert saved['farm_id']==farm['id']
    assert saved['project_id']==farm['project_id']
    assert saved['audit_id']==audit_id
    assert saved['evidence_code']=='GRV-EVD-2026-000900'
    assert saved['methodology_id']==method_id
    assert saved['owner_user_id']=='owner'
    assert json.loads(saved['result_json'])['eligible_for_credit_issuance'] is False
    assert client.get('/api/credits/portfolio/owner').json()['holdings']==[]

    from main import app
    from routers.auth import get_current_user
    app.dependency_overrides[get_current_user]=lambda:{'id':'unrelated-reviewer','role':'reviewer'}
    assert client.get('/api/methodologies/validation-queue').status_code==403
    assert client.post(f'/api/methodologies/estimates/{estimate_id}/validate',json={
        'decision':'VALIDATED','rationale':'An unrelated reviewer must not bypass validator authorization.'
    }).status_code==403
    app.dependency_overrides[get_current_user]=lambda:{'id':'owner','role':'admin'}
    self_validation=client.post(f'/api/methodologies/estimates/{estimate_id}/validate',json={
        'decision':'VALIDATED','rationale':'The owner cannot independently validate this estimate.'
    })
    assert self_validation.status_code==403
    assert self_validation.json()['error']['code']=='SELF_VALIDATION'
    app.dependency_overrides[get_current_user]=lambda:{'id':'independent-validator','role':'methodology_validator'}
    queued=client.get('/api/methodologies/validation-queue')
    assert queued.status_code==200
    assert any(item['id']==estimate_id for item in queued.json()['estimates'])
    app.dependency_overrides[get_current_user]=lambda:{'id':'authorized-admin','role':'admin'}
    unvalidated_issue=client.post('/api/credits/issue/'+audit_id)
    assert unvalidated_issue.status_code==409
    assert unvalidated_issue.json()['error']['code']=='VALIDATION_REQUIRED'
    app.dependency_overrides[get_current_user]=lambda:{'id':'independent-validator','role':'methodology_validator'}
    short_rationale=client.post(f'/api/methodologies/estimates/{estimate_id}/validate',json={
        'decision':'VALIDATED','rationale':'short'
    })
    assert short_rationale.status_code==422
    validation=client.post(f'/api/methodologies/estimates/{estimate_id}/validate',json={
        'decision':'VALIDATED','rationale':'Independent validation of the recorded methodology calculation.'
    })
    assert validation.status_code==200,validation.text
    assert validation.json()['validation_status']=='VALIDATED'
    assert validation.json()['eligible_for_credit_issuance'] is False
    assert validation.json()['issuance_eligibility']['eligible'] is False
    with database() as conn:
        validation_row=conn.execute('''SELECT validator_user_id,owner_user_id,decision,rationale,validated_at
            FROM methodology_validations WHERE methodology_estimate_id=?''',(estimate_id,)).fetchone()
        assert conn.execute('SELECT validation_status FROM methodology_estimates WHERE id=?',(estimate_id,)).fetchone()['validation_status']=='VALIDATED'
    assert validation_row['validator_user_id']=='independent-validator'
    assert validation_row['owner_user_id']=='owner'
    assert validation_row['decision']=='VALIDATED'
    assert validation_row['rationale']=='Independent validation of the recorded methodology calculation.'
    assert validation_row['validated_at']
    app.dependency_overrides[get_current_user]=lambda:{'id':'authorized-admin','role':'admin'}
    ineligible_issue=client.post('/api/credits/issue/'+audit_id)
    repeated_issue=client.post('/api/credits/issue/'+audit_id)
    assert ineligible_issue.status_code==409 and ineligible_issue.json()['error']['code']=='ISSUANCE_INELIGIBLE'
    assert repeated_issue.status_code==409
    with database() as conn:
        assert conn.execute('SELECT COUNT(*) FROM credit_batches WHERE audit_id=?',(audit_id,)).fetchone()[0]==0

    app.dependency_overrides[get_current_user]=lambda:{'id':'owner','role':'user'}
    rejected_audit_id=str(uuid4())
    with database() as conn:
        rejected_audit={'audit_id':rejected_audit_id,'evidence_code':'GRV-EVD-2026-000904',
                        'project_id':farm['project_id'],'status':'EVIDENCE_APPROVED',
                        'project':{'owner_id':'owner','name':farm['farm_name']}}
        conn.execute('INSERT INTO mrv_audits VALUES (?,?,?)',
                     (rejected_audit_id,farm['project_id'],json.dumps(rejected_audit)))
    rejected_estimate=client.post('/api/methodologies/estimate',json={
        'audit_id':rejected_audit_id,'methodology_id':method_id,'inputs':complete_inputs,
    })
    assert rejected_estimate.status_code==200,rejected_estimate.text
    rejected_estimate_id=rejected_estimate.json()['estimate']['estimate_id']
    app.dependency_overrides[get_current_user]=lambda:{'id':'independent-validator','role':'methodology_validator'}
    rejected_validation=client.post(f'/api/methodologies/estimates/{rejected_estimate_id}/validate',json={
        'decision':'REJECTED','rationale':'The inventory reference does not support this calculation.'
    })
    assert rejected_validation.status_code==200,rejected_validation.text
    assert rejected_validation.json()['validation_status']=='VALIDATION_REJECTED'
    app.dependency_overrides[get_current_user]=lambda:{'id':'other-user','role':'user'}
    forbidden=client.post('/api/methodologies/estimate',json={
        'audit_id':audit_id,'methodology_id':method_id,'inputs':complete_inputs,
    })
    assert forbidden.status_code==403

def test_currency_unconfigured_and_usd_identity(monkeypatch,tmp_path):
    monkeypatch.setenv('GREENVERSE_DB_PATH',str(tmp_path/'currency.db'))
    monkeypatch.delenv('FX_API_URL',raising=False)
    usd=asyncio.run(CurrencyService().rate('USD'))
    assert usd['data']['rate']==1 and usd['source']=='COMPUTED'
    unavailable=asyncio.run(CurrencyService().rate('INR'))
    assert unavailable['status']=='NOT_CONFIGURED' and unavailable['data'] is None

def test_currency_cache_fallback(monkeypatch,tmp_path):
    monkeypatch.setenv('GREENVERSE_DB_PATH',str(tmp_path/'currency.db'))
    monkeypatch.setenv('FX_API_URL','https://provider.invalid/latest')
    now=datetime.now(timezone.utc)
    with database() as conn:
        conn.execute('INSERT INTO fx_cache VALUES (?,?,?,?,?,?)',('USD','INR',83.1,'test',now.isoformat(),(now+timedelta(hours=1)).isoformat()))
    result=asyncio.run(CurrencyService().rate('INR'))
    assert result['status']=='FALLBACK' and result['data']['rate']==83.1
    with database() as conn:
        conn.execute('UPDATE fx_cache SET expires_at=?',((now-timedelta(seconds=1)).isoformat(),))
    assert asyncio.run(CurrencyService().rate('INR'))['status']=='UNAVAILABLE'

def test_retirement_requires_ownership_and_is_idempotent(client):
    batch_id=str(uuid4()); analysis_id=str(uuid4()); method_id=str(uuid4())
    with database() as conn:
        conn.execute('INSERT INTO farms(id,owner_id,farm_name,created_at,updated_at,status,farm_code,area_hectares) VALUES (?,?,?,?,?,?,?,?)',('farm','owner','F','now','now','ACTIVE','GRV-FARM-000001',1))
        conn.execute('INSERT INTO carbon_methodologies(id,name,version,formula_config,created_at) VALUES (?,?,?,?,?)',(method_id,'M','1','{}','now'))
        conn.execute('INSERT INTO analysis_results(id,farm_id,result_json,created_at) VALUES (?,?,?,?)',(analysis_id,'farm','{}','now'))
        conn.execute('INSERT INTO credit_batches(id,analysis_id,methodology_id,farm_id,approved_tco2e,quantity_tco2e,available_quantity,status,issued_at,created_at) VALUES (?,?,?,?,?,?,?,?,?,?)',(batch_id,analysis_id,method_id,'farm',10,10,10,'ISSUED','now','now'))
        conn.execute('INSERT INTO holdings(owner_id,credit_batch_id,quantity,retired) VALUES (?,?,?,?)',('owner',batch_id,10,0))
    payload={'credit_batch_id':batch_id,'quantity':3,'reason':'Climate claim','idempotency_key':str(uuid4())}
    first=client.post('/api/retirements',json=payload)
    assert first.status_code==200,first.text
    second=client.post('/api/retirements',json=payload)
    assert second.status_code==200 and second.json()['retirement']['id']==first.json()['retirement']['id']
    assert second.json()['retirement']['blockchain_status']=='NOT_CONFIGURED'
    assert client.post('/api/retirements',json={**payload,'idempotency_key':str(uuid4()),'quantity':8}).status_code==409
    assert client.get('/api/retirements').json()['retirements'][0]['quantity']==3

def test_rewards_database_is_idempotent_and_owner_scoped(client):
    event=str(uuid4())
    first=client.post('/api/rewards/update',json={'type':'calculator_use','amount':2,'entity_id':event})
    assert first.status_code==200 and first.json()['data']['points_earned']==20
    second=client.post('/api/rewards/update',json={'type':'calculator_use','amount':2,'entity_id':event})
    assert second.status_code==200 and second.json()['data']['points_earned']==0
    user=client.get('/api/rewards/user/owner')
    assert user.status_code==200 and user.json()['data']['ecoPoints']==20 and user.json()['data']['source']=='DATABASE'
    assert client.get('/api/rewards/user/other').status_code==403
    with database() as conn:
        assert conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='rewards'").fetchone()
