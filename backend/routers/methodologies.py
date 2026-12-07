import json
import math
import uuid
from datetime import date
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, ValidationError
from routers.auth import get_current_user
from services.store import database, utcnow, log_action
from services.methodology import evaluate_issuance_eligibility, quantify
router=APIRouter()

PROJECT_REQUIREMENTS = (
    ('crop_type', 'Farm crop type'),
    ('country', 'Farm country / methodology region'),
    ('area_hectares', 'Farm area in hectares'),
)
MEASUREMENT_REQUIREMENTS = (
    ('baseline_carbon_tonnes', 'Baseline measured carbon stock', 'tonnes C'),
    ('current_carbon_tonnes', 'Current measured carbon stock', 'tonnes C'),
    ('project_emissions_tco2e', 'Project emissions', 'tCO2e'),
    ('leakage_tco2e', 'Leakage emissions', 'tCO2e'),
    ('uncertainty_fraction', 'Uncertainty deduction', 'fraction from 0 inclusive to 1 exclusive'),
    ('buffer_fraction', 'Risk buffer deduction', 'fraction from 0 inclusive to 1 exclusive'),
    ('inventory_reference', 'Measured inventory reference', 'traceable source/reference'),
    ('period_start', 'Monitoring period start', 'ISO date'),
    ('period_end', 'Monitoring period end', 'ISO date after start'),
)

@router.get('/requirements')
def requirements(user=Depends(get_current_user)):
    with database() as conn:
        audit_rows=conn.execute('''SELECT a.data FROM mrv_audits a
            JOIN mrv_projects p ON p.id=a.project_id WHERE p.owner_id=? ORDER BY a.id''', (user['id'],)).fetchall()
        farm_rows=conn.execute('SELECT * FROM farms WHERE owner_id=?', (user['id'],)).fetchall()
        method_rows=conn.execute('SELECT * FROM carbon_methodologies', ()).fetchall()

    farms_by_project={row['project_id']:dict(row) for row in farm_rows}
    methods=[dict(row) for row in method_rows]
    audits=[]
    for row in audit_rows:
        audit=json.loads(row['data'])
        farm=farms_by_project.get(audit.get('project_id'), {})
        project_inputs=[{'key':key,'label':label,'value':farm.get(key),
                         'available':farm.get(key) is not None and farm.get(key) != ''}
                        for key,label in PROJECT_REQUIREMENTS]
        estimate=audit.get('methodology_estimate') or {}
        inputs=estimate.get('inputs') or {}
        measurements=[]
        for key,label,unit in MEASUREMENT_REQUIREMENTS:
            value=inputs.get(key)
            available=value is not None and (not isinstance(value,str) or bool(value.strip()))
            measurements.append({'key':key,'label':label,'unit':unit,'value':value,'available':available})
        selected_method=next((method for method in methods if method['id']==estimate.get('methodology_id')),None)
        def is_compatible(method):
            config=method.get('formula_config')
            if isinstance(config,str):
                try: config=json.loads(config)
                except ValueError: return False
            return (bool(method.get('active'))
                    and method.get('crop_type')==farm.get('crop_type')
                    and method.get('region')==farm.get('country')
                    and bool(method.get('source_reference')) and bool(method.get('effective_date'))
                    and isinstance(config,dict) and config.get('family')=='measured_stock_difference')
        compatible_methods=[method for method in methods if is_compatible(method)]
        methodology_available=bool(selected_method and selected_method in compatible_methods
                                   and selected_method.get('source_reference') and selected_method.get('effective_date'))
        selected_config=selected_method.get('formula_config') if selected_method else None
        if isinstance(selected_config,str):
            try: selected_config=json.loads(selected_config)
            except ValueError: selected_config={}
        current_snapshot=({'id':selected_method['id'],'name':selected_method['name'],
            'version':selected_method['version'],'crop_type':selected_method.get('crop_type'),
            'region':selected_method.get('region'),'source_reference':selected_method.get('source_reference'),
            'effective_date':selected_method.get('effective_date'),
            'formula_type':selected_config.get('family') if isinstance(selected_config,dict) else None}
            if methodology_available else None)
        snapshot_matches=bool(current_snapshot and estimate.get('methodology_snapshot')==current_snapshot)
        validation_status=estimate.get('validation_status','NOT_REQUESTED')
        eligibility=evaluate_issuance_eligibility(selected_method,estimate,validation_status,audit.get('status'))
        estimate_view={**estimate,'issuance_eligibility':eligibility,
                   'eligible_for_credit_issuance':eligibility['eligible']} if estimate else None
        if audit.get('carbon_status')=='CREDIT_ISSUED':
            issuance_status='ISSUED'
        elif eligibility['eligible']:
            issuance_status='READY FOR ISSUANCE'
        else:
            issuance_status='NOT ELIGIBLE'
        missing=[]
        if not all(item['available'] for item in project_inputs):
            missing.extend(item['label'] for item in project_inputs if not item['available'])
        if not methodology_available:
            missing.append('Active registered methodology applicable to this farm, with source reference and effective date')
        missing.extend(item['label'] for item in measurements if not item['available'])
        config=selected_method.get('formula_config') if selected_method else None
        if isinstance(config,str):
            try: config=json.loads(config)
            except ValueError: config={}
        if methodology_available and (not isinstance(config,dict) or config.get('family')!='measured_stock_difference'):
            missing.append('Methodology formula family: measured_stock_difference')
        audits.append({
            'audit_id':audit.get('audit_id'), 'evidence_code':audit.get('evidence_code'),
            'farm_name':farm.get('farm_name') or audit.get('project',{}).get('name'),
            'farm_code':farm.get('farm_code'),
            'evidence_status':audit.get('status'),
            'estimate':estimate_view,
            'validation_status':validation_status,
            'issuance_status':issuance_status,
            'method_snapshot_matches':snapshot_matches,
            'issuance_eligibility':eligibility,
            'carbon_status':audit.get('carbon_status','METHODOLOGY_REQUIRED'),
            'project_inputs':project_inputs,
            'methodology':{'selected':({'id':selected_method['id'],'name':selected_method['name'],
                'version':selected_method['version'],'crop_type':selected_method.get('crop_type'),
                'region':selected_method.get('region'),'source_reference':selected_method.get('source_reference'),
                'effective_date':selected_method.get('effective_date')} if methodology_available else None),
                'compatible_active_methods':[{'id':method['id'],'name':method['name'],'version':method['version'],
                    'crop_type':method.get('crop_type'),'region':method.get('region'),
                    'source_reference':method.get('source_reference'),'effective_date':method.get('effective_date')}
                    for method in compatible_methods]},
            'measurements':measurements,
            'missing_requirements':missing,
            'eligible_for_credit_issuance':eligibility['eligible'],
        })
    return {'success':True,'required_method_registration_fields':[
                'name','version','crop_type','region','source_reference','effective_date',
                'active status','formula family measured_stock_difference'],
            'measurement_convention':'Stock inputs are tonnes of carbon (C); emissions and leakage are tCO2e.',
            'audits':audits}

class MethodInput(BaseModel):
    name:str=Field(min_length=1,max_length=200)
    version:str=Field(min_length=1,max_length=50)
    crop_type:str=Field(min_length=1,max_length=100)
    region:str=Field(min_length=1,max_length=100)
    formula_type:Literal['measured_stock_difference']
    source_reference:HttpUrl
    effective_date:date
    active:bool

def require_admin(user):
    if user['role']!='admin':
        raise HTTPException(403,{'code':'ADMIN_REQUIRED','message':'Methodology governance requires an authorized administrator.'})

def require_validator(user):
    if user['role'] not in ('admin','methodology_validator'):
        raise HTTPException(403,{'code':'METHODOLOGY_VALIDATOR_REQUIRED','message':'Admin or explicitly authorized methodology validator role required.'})

def public_method(value):
    method=dict(value)
    config=method.get('formula_config')
    if isinstance(config,str):
        try: config=json.loads(config)
        except ValueError: config={}
    method['formula_type']=config.get('family') if isinstance(config,dict) else None
    method['active']=bool(method.get('active'))
    return method

@router.post('')
def register(data:MethodInput,user=Depends(get_current_user)):
    require_admin(user)
    fields=data.model_dump(mode='json')
    method=dict(fields,id=str(uuid.uuid4()),vegetation_type='inventory',
                formula_config=json.dumps({'family':fields.pop('formula_type')}),
                active=int(fields['active']),created_at=utcnow())
    with database() as conn:
        conn.execute('INSERT INTO carbon_methodologies(id,name,version,vegetation_type,crop_type,region,formula_config,source_reference,effective_date,active,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)',tuple(method[k] for k in ('id','name','version','vegetation_type','crop_type','region','formula_config','source_reference','effective_date','active','created_at')))
        log_action(conn,user['id'],'methodology_registered','methodology',method['id'])
    return {'success':True,'methodology':public_method(method),'provenance':'HUMAN_REVIEW'}

@router.get('/admin')
def admin_list_methods(user=Depends(get_current_user)):
    require_admin(user)
    with database() as conn:
        rows=conn.execute('SELECT * FROM carbon_methodologies ORDER BY created_at DESC').fetchall()
    return {'success':True,'methodologies':[public_method(row) for row in rows]}

@router.put('/{methodology_id}')
def update_method(methodology_id:str,data:MethodInput,user=Depends(get_current_user)):
    require_admin(user)
    fields=data.model_dump(mode='json')
    formula=json.dumps({'family':fields.pop('formula_type')})
    active=int(fields.pop('active'))
    with database() as conn:
        existing=conn.execute('SELECT id FROM carbon_methodologies WHERE id=?',(methodology_id,)).fetchone()
        if not existing:
            raise HTTPException(404,{'code':'METHODOLOGY_NOT_FOUND','message':'Registered methodology unavailable.'})
        conn.execute('''UPDATE carbon_methodologies SET name=?,version=?,vegetation_type=?,crop_type=?,region=?,
            formula_config=?,source_reference=?,effective_date=?,active=? WHERE id=?''',
            (fields['name'],fields['version'],'inventory',fields['crop_type'],fields['region'],formula,
             fields['source_reference'],fields['effective_date'],active,methodology_id))
        log_action(conn,user['id'],'methodology_updated','methodology',methodology_id,{'active':bool(active)})
        row=conn.execute('SELECT * FROM carbon_methodologies WHERE id=?',(methodology_id,)).fetchone()
    return {'success':True,'methodology':public_method(row)}

@router.delete('/{methodology_id}')
def deactivate_method(methodology_id:str,user=Depends(get_current_user)):
    require_admin(user)
    with database() as conn:
        row=conn.execute('SELECT * FROM carbon_methodologies WHERE id=?',(methodology_id,)).fetchone()
        if not row:
            raise HTTPException(404,{'code':'METHODOLOGY_NOT_FOUND','message':'Registered methodology unavailable.'})
        conn.execute('UPDATE carbon_methodologies SET active=0 WHERE id=?',(methodology_id,))
        log_action(conn,user['id'],'methodology_deactivated','methodology',methodology_id)
        updated=conn.execute('SELECT * FROM carbon_methodologies WHERE id=?',(methodology_id,)).fetchone()
    return {'success':True,'methodology':public_method(updated)}

@router.get('')
def list_methods(user=Depends(get_current_user)):
    with database() as conn: rows=conn.execute('SELECT * FROM carbon_methodologies WHERE active=1').fetchall()
    return {'success':True,'methodologies':[dict(r) for r in rows]}

class ValidationDecision(BaseModel):
    decision:Literal['VALIDATED','REJECTED']
    rationale:str=Field(min_length=10,max_length=3000)

@router.get('/validation-queue')
def validation_queue(user=Depends(get_current_user)):
    require_validator(user)
    with database() as conn:
        rows=conn.execute('''SELECT me.*,p.owner_id,f.farm_name,f.farm_code,m.name AS methodology_name,
            m.version AS methodology_version,m.source_reference
            FROM methodology_estimates me
            JOIN mrv_projects p ON p.id=me.project_id
            JOIN farms f ON f.id=me.farm_id
            JOIN carbon_methodologies m ON m.id=me.methodology_id
            WHERE me.status='ESTIMATED_REQUIRES_REVIEW'
              AND me.validation_status='VALIDATION_PENDING'
              AND m.active=1 AND p.owner_id<>?
            ORDER BY me.created_at''',(user['id'],)).fetchall()
    results=[]
    for row in rows:
        item=dict(row)
        item['result']=json.loads(item.pop('result_json'))
        item.pop('inputs_json',None)
        results.append(item)
    return {'success':True,'estimates':results}

@router.post('/estimates/{estimate_id}/validate')
def validate_estimate(estimate_id:str,data:ValidationDecision,user=Depends(get_current_user)):
    require_validator(user)
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        row=conn.execute('''SELECT me.*,p.owner_id,m.active AS methodology_active,m.name AS method_name,
            m.version AS method_version,m.crop_type AS method_crop_type,m.region AS method_region,
            m.source_reference AS method_reference,m.effective_date AS method_effective_date,
            m.formula_config AS method_formula_config,a.data AS audit_data
            FROM methodology_estimates me
            JOIN mrv_projects p ON p.id=me.project_id
            JOIN carbon_methodologies m ON m.id=me.methodology_id
            JOIN mrv_audits a ON a.id=me.audit_id
            WHERE me.id=?''',(estimate_id,)).fetchone()
        if not row:
            raise HTTPException(404,{'code':'ESTIMATE_NOT_FOUND','message':'Methodology estimate unavailable.'})
        if row['owner_id']==user['id']:
            raise HTTPException(403,{'code':'SELF_VALIDATION','message':'The farm owner cannot validate their own methodology result.'})
        if json.loads(row['audit_data']).get('status')!='EVIDENCE_APPROVED':
            raise HTTPException(409,{'code':'EVIDENCE_NOT_APPROVED','message':'Methodology validation requires EVIDENCE_APPROVED evidence.'})
        if row['status']!='ESTIMATED_REQUIRES_REVIEW' or row['validation_status']!='VALIDATION_PENDING':
            raise HTTPException(409,{'code':'VALIDATION_NOT_PENDING','message':'Only a pending completed estimate can be validated.'})
        if not row['methodology_active']:
            raise HTTPException(409,{'code':'METHODOLOGY_INACTIVE','message':'An inactive methodology cannot be validated.'})
        result=json.loads(row['result_json'])
        snapshot=result.get('methodology_snapshot') or {}
        try:
            formula_config=json.loads(row['method_formula_config']) if isinstance(row['method_formula_config'],str) else row['method_formula_config']
        except ValueError:
            formula_config={}
        current_snapshot={'id':row['methodology_id'],'name':row['method_name'],'version':row['method_version'],
            'crop_type':row['method_crop_type'],'region':row['method_region'],
            'source_reference':row['method_reference'],'effective_date':row['method_effective_date'],
            'formula_type':formula_config.get('family') if isinstance(formula_config,dict) else None}
        if snapshot!=current_snapshot:
            raise HTTPException(409,{'code':'METHODOLOGY_CHANGED','message':'The registered methodology changed after this estimate; recalculate before validation.'})
        rationale=data.rationale.strip()
        if len(rationale)<10:
            raise HTTPException(422,{'code':'RATIONALE_REQUIRED','message':'Validation rationale must contain at least 10 characters.'})
        validated_at=utcnow()
        validation_status='VALIDATED' if data.decision=='VALIDATED' else 'VALIDATION_REJECTED'
        conn.execute('''INSERT INTO methodology_validations
            (id,methodology_estimate_id,validator_user_id,owner_user_id,decision,rationale,validated_at)
            VALUES (?,?,?,?,?,?,?)''',
            (str(uuid.uuid4()),estimate_id,user['id'],row['owner_id'],data.decision,rationale,validated_at))
        result['validation_status']=validation_status
        result['validation']={'validator_user_id':user['id'],'decision':data.decision,
                             'rationale':rationale,'validated_at':validated_at}
        method_for_evaluation={
            'id':row['methodology_id'],'name':row['method_name'],'version':row['method_version'],
            'crop_type':row['method_crop_type'],'region':row['method_region'],
            'source_reference':row['method_reference'],'effective_date':row['method_effective_date'],
            'formula_config':row['method_formula_config'],'active':row['methodology_active'],
        }
        eligibility=evaluate_issuance_eligibility(
            method_for_evaluation,result,validation_status,json.loads(row['audit_data']).get('status'))
        result['issuance_eligibility']=eligibility
        result['eligible_for_credit_issuance']=eligibility['eligible']
        conn.execute('UPDATE methodology_estimates SET validation_status=?,result_json=? WHERE id=?',
                     (validation_status,json.dumps(result,allow_nan=False),estimate_id))
        audit_row=conn.execute('SELECT data FROM mrv_audits WHERE id=?',(row['audit_id'],)).fetchone()
        audit=json.loads(audit_row['data'])
        audit_estimate=audit.get('methodology_estimate') or {}
        audit_estimate.update(validation_status=validation_status,validation=result['validation'])
        audit['methodology_estimate']=audit_estimate
        conn.execute('UPDATE mrv_audits SET data=? WHERE id=?',(json.dumps(audit,allow_nan=False),row['audit_id']))
        log_action(conn,user['id'],'methodology_validation','methodology_estimate',estimate_id,
                   {'decision':data.decision})
    return {'success':True,'estimate_id':estimate_id,'validation_status':validation_status,
            'validator_user_id':user['id'],'decision':data.decision,'rationale':rationale,
            'validated_at':validated_at,'eligible_for_credit_issuance':eligibility['eligible'],
            'issuance_eligibility':eligibility}

class EstimateInput(BaseModel):
    audit_id: str
    methodology_id: str
    inputs: dict

class MeasurementInputs(BaseModel):
    model_config=ConfigDict(extra='forbid', str_strip_whitespace=True)
    baseline_carbon_tonnes: float|None=Field(None,ge=0,allow_inf_nan=False,strict=True)
    current_carbon_tonnes: float|None=Field(None,ge=0,allow_inf_nan=False,strict=True)
    project_emissions_tco2e: float|None=Field(None,ge=0,allow_inf_nan=False,strict=True)
    leakage_tco2e: float|None=Field(None,ge=0,allow_inf_nan=False,strict=True)
    uncertainty_fraction: float|None=Field(None,ge=0,lt=1,allow_inf_nan=False,strict=True)
    buffer_fraction: float|None=Field(None,ge=0,lt=1,allow_inf_nan=False,strict=True)
    inventory_reference: str|None=Field(None,min_length=1,max_length=1000)
    period_start: date|None=None
    period_end: date|None=None

@router.post('/estimate')
def estimate(data:EstimateInput,user=Depends(get_current_user)):
    with database() as conn:
        conn.execute('BEGIN IMMEDIATE')
        record=conn.execute('''SELECT a.id,a.project_id,a.data,p.owner_id FROM mrv_audits a
            JOIN mrv_projects p ON p.id=a.project_id WHERE a.id=?''',(str(data.audit_id),)).fetchone()
        if not record:
            raise HTTPException(404,{'code':'AUDIT_NOT_FOUND','message':'Evidence record unavailable.'})
        if record['owner_id']!=user['id']:
            raise HTTPException(403,{'code':'OWNER_REQUIRED','message':'Only the project owner can submit methodology inputs.'})
        audit=json.loads(record['data'])
        if audit.get('status')!='EVIDENCE_APPROVED':
            raise HTTPException(409,{'code':'EVIDENCE_NOT_APPROVED','message':'Methodology estimates require EVIDENCE_APPROVED evidence.'})
        if not audit.get('evidence_code'):
            raise HTTPException(409,{'code':'EVIDENCE_CODE_REQUIRED','message':'Evidence code is required before methodology input can be persisted.'})
        farm=conn.execute('SELECT * FROM farms WHERE project_id=? AND owner_id=?',
                          (record['project_id'],user['id'])).fetchone()
        if not farm:
            raise HTTPException(422,{'code':'FARM_REQUIRED','message':'Register the owned farm before methodology calculation.'})
        farm=dict(farm)
        if (farm.get('area_hectares') is None or not math.isfinite(float(farm['area_hectares']))
            or farm['area_hectares']<=0):
            raise HTTPException(422,{'code':'INVALID_FARM_AREA','message':'Farm area must be greater than zero hectares.'})
        method_row=conn.execute('SELECT * FROM carbon_methodologies WHERE id=? AND active=1',
                                (str(data.methodology_id),)).fetchone()
        if not method_row:
            raise HTTPException(422,{'code':'METHODOLOGY_REQUIRED','message':'Select an active registered methodology.'})
        method=dict(method_row)
        if (method.get('crop_type')!=farm.get('crop_type')
            or method.get('region')!=farm.get('country')):
            raise HTTPException(422,{'code':'METHODOLOGY_NOT_APPLICABLE','message':'Methodology crop and region must match the farm.'})
        try:
            formula_config=json.loads(method['formula_config']) if isinstance(method['formula_config'],str) else method['formula_config']
            effective_date=date.fromisoformat(method['effective_date'])
        except (TypeError,ValueError):
            raise HTTPException(422,{'code':'INVALID_METHODOLOGY','message':'Methodology formula and effective date must be valid.'})
        if (not method.get('source_reference') or not isinstance(formula_config,dict)
            or formula_config.get('family')!='measured_stock_difference'):
            raise HTTPException(422,{'code':'INVALID_METHODOLOGY','message':'An active measured-stock methodology with a cited reference is required.'})

        allowed_inputs={key for key,_,_ in MEASUREMENT_REQUIREMENTS}
        unexpected=set(data.inputs)-allowed_inputs
        if unexpected:
            raise HTTPException(422,{'code':'INVALID_METHODOLOGY_INPUTS','message':'Only registered methodology measurement fields are accepted.'})
        submitted={key:data.inputs[key] for key in allowed_inputs if key in data.inputs}
        try:
            validated=MeasurementInputs.model_validate(submitted)
        except ValidationError:
            raise HTTPException(422,{'code':'INVALID_METHODOLOGY_INPUTS','message':'Check measurement values, fractions, reference, and ISO dates.'})
        if validated.period_start and validated.period_end and validated.period_start>=validated.period_end:
            raise HTTPException(422,{'code':'INVALID_MONITORING_PERIOD','message':'Monitoring start must be earlier than monitoring end.'})
        if validated.period_start and validated.period_start<effective_date:
            raise HTTPException(422,{'code':'METHOD_NOT_EFFECTIVE','message':'Monitoring start must be on or after the methodology effective date.'})
        submitted=validated.model_dump(mode='json',exclude_none=True)
        missing=[key for key,_,_ in MEASUREMENT_REQUIREMENTS if key not in submitted]

        value=quantify(method,submitted,farm)
        value.setdefault('methodology_id',method['id'])
        value.setdefault('methodology_version',method['version'])
        value.setdefault('methodology_reference',method['source_reference'])
        value.setdefault('inputs',submitted)
        value['methodology_snapshot']={'id':method['id'],'name':method['name'],'version':method['version'],
            'crop_type':method['crop_type'],'region':method['region'],'source_reference':method['source_reference'],
            'effective_date':method['effective_date'],'formula_type':formula_config.get('family')}
        if missing:
            value['status']='METHODOLOGY_REQUIRED'
            value['missing_inputs']=missing
        validation_status='VALIDATION_PENDING' if value['status']=='ESTIMATED_REQUIRES_REVIEW' else 'NOT_REQUESTED'
        value['validation_status']=validation_status
        eligibility=evaluate_issuance_eligibility(method,value,validation_status,audit.get('status'))
        value['issuance_eligibility']=eligibility
        value['eligible_for_credit_issuance']=eligibility['eligible']
        estimate_id=str(uuid.uuid4())
        value['estimate_id']=estimate_id
        result_json=json.dumps(value,allow_nan=False)
        inputs_json=json.dumps(submitted,allow_nan=False)
        audit['methodology_estimate']=value
        conn.execute('UPDATE mrv_audits SET data=? WHERE id=?',(json.dumps(audit,allow_nan=False),str(data.audit_id)))
        conn.execute('''INSERT INTO methodology_estimates
            (id,farm_id,project_id,audit_id,evidence_code,methodology_id,owner_user_id,inputs_json,result_json,status,validation_status,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?)''',
                     (estimate_id,farm['id'],record['project_id'],record['id'],audit.get('evidence_code'),
                      method['id'],user['id'],inputs_json,result_json,value['status'],validation_status,utcnow()))
        log_action(conn,user['id'],'carbon_estimated','audit',str(data.audit_id),{'status':value['status']})
    return {'success':True,'estimate':value}
