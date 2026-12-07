import hashlib
import io
import json
import math
import sqlite3
import uuid
import pytest
import numpy as np
from PIL import Image
from services import audit_core as core
from services.science import boundary_check, validate_timestamps, compute_trust_score, CarbonEstimator
from services.store import database
from routers.auth import get_current_user
from main import app

def image_bytes(color='green', size=(64,64)):
    buffer = io.BytesIO()
    Image.new('RGB', size, color).save(buffer, format='PNG')
    return buffer.getvalue()

def images():
    return {'previous_image': ('before.png', image_bytes('brown'), 'image/png'),
            'current_image': ('after.png', image_bytes(), 'image/png')}

def project(client):
    response = client.post('/api/projects', json={'name':'Measured plot', 'project_type':'forest', 'area_hectares':2})
    assert response.status_code == 200, response.text
    return response.json()['project']['project_id']

def analyze(client):
    response = client.post('/api/audit/analyze', data={'project_id':project(client)}, files=images())
    assert response.status_code == 200, response.text
    return response.json()

@pytest.mark.parametrize('ref,expected', [('N',12.5),('S',-12.5),('E',12.5),('W',-12.5),(b'W',-12.5)])
def test_dms(ref, expected):
    assert core._convert_gps_dms_to_decimal(((12,1),(30,1),(0,1)),ref) == expected

def test_invalid_dms():
    with pytest.raises(ValueError): core._convert_gps_dms_to_decimal((1,65,0),'N')
    with pytest.raises(ValueError): core._convert_gps_dms_to_decimal(((1,0),0,0),'N')

def test_haversine():
    assert core.haversine_distance(0,0,0,0) == 0
    assert core.haversine_distance(0,0,0,1) == pytest.approx(111195, abs=2)

def timestamp(value, offset=None):
    return {'timestamp': {'best_timestamp': value, 'timezone_offset': offset}}

def test_timestamps():
    b=timestamp('2025:01:01 12:00:00','+05:30')
    c=timestamp('2025:01:02 06:30:00','+00:00')
    assert validate_timestamps(b,c)['monitoring_interval_days'] == 1
    assert validate_timestamps(c,b)['status'] == 'invalid_order'
    assert validate_timestamps(b,b)['status'] == 'invalid_order'
    assert validate_timestamps(b,timestamp('2025:01:02 12:00:00'))['monitoring_interval_days'] is None
    assert validate_timestamps({}, {})['temporal_order_valid'] is None

def test_real_exif(tmp_path):
    path=tmp_path/'exif.jpg'
    exif=Image.Exif(); exif[36867]='2025:01:02 12:00:00'; exif[36881]='+05:30'; exif[271]='Test camera'
    exif[34853]={1:'S',2:(12.0,30.0,0.0),3:'W',4:(45.0,0.0,0.0)}
    Image.new('RGB',(40,40)).save(path,exif=exif)
    result=core.extract_exif_metadata(str(path))
    assert result['gps']['latitude'] == -12.5
    assert result['gps']['longitude'] == -45
    assert result['timestamp']['best_timestamp'] == '2025:01:02 12:00:00'
    assert result['timestamp']['timezone_offset'] == '+05:30'

def test_gps_axis_reference_must_match_coordinate(tmp_path):
    path=tmp_path/'invalid-gps.jpg'
    exif=Image.Exif(); exif[34853]={1:'E',2:(12.0,30.0,0.0),3:'N',4:(45.0,0.0,0.0)}
    Image.new('RGB',(40,40)).save(path,exif=exif)
    result=core.extract_exif_metadata(str(path))
    assert result['has_exif'] is True
    assert result['gps']['has_gps'] is False
    assert result['gps']['latitude'] is None and result['gps']['longitude'] is None

def test_missing_metadata_hash_and_validation(tmp_path):
    path=tmp_path/'image.png'; data=image_bytes(); path.write_bytes(data)
    assert core.sha256_file(str(path)) == hashlib.sha256(data).hexdigest()
    assert core.validate_image_file(str(path))['valid']
    assert not core.extract_exif_metadata(str(path))['gps']['has_gps']
    path.write_bytes(b'not an image')
    assert not core.validate_image_file(str(path))['valid']

@pytest.mark.parametrize('latitude_ref,longitude_ref', [('E', 'W'), ('N', 'N'), ('W', 'S')])
def test_exif_rejects_wrong_axis_hemispheres(tmp_path, latitude_ref, longitude_ref):
    path = tmp_path / 'invalid-gps.jpg'
    exif = Image.Exif()
    exif[34853] = {1: latitude_ref, 2: (12.0, 30.0, 0.0),
                   3: longitude_ref, 4: (45.0, 0.0, 0.0)}
    Image.new('RGB', (40, 40)).save(path, exif=exif)
    metadata = core.extract_exif_metadata(str(path))
    assert metadata['gps'] == {'latitude': None, 'longitude': None, 'has_gps': False}
    assert core.validate_gps_consistency(metadata, metadata)['same_location'] is None

def test_pixel_limit(tmp_path,monkeypatch):
    path=tmp_path/'image.png'; path.write_bytes(image_bytes())
    monkeypatch.setenv('MAX_IMAGE_PIXELS','100')
    assert not core.validate_image_file(str(path))['valid']

def test_registration_fallback_ssim_and_vegetation(tmp_path):
    b=tmp_path/'before.png';c=tmp_path/'after.png'
    b.write_bytes(image_bytes());c.write_bytes(image_bytes(size=(96,64)))
    assert not core.register_images(str(b),str(c))['success']
    assert core.compute_ssim(str(b),str(c))['ssim_score'] == 1
    result=core.analyze_vegetation(str(b))
    assert result['healthy_vegetation_percent'] == 100
    assert result['total_stress_percent'] == 0

def test_registration_success_and_orientation(tmp_path):
    import cv2
    path=tmp_path/'textured.png'
    image=np.random.default_rng(42).integers(0,256,(300,400,3),dtype=np.uint8)
    cv2.imwrite(str(path),image)
    registered=core.register_images(str(path),str(path))
    assert registered['success']
    assert registered['inlier_ratio'] == 1
    assert core.compute_ssim(str(path),str(path),registered['aligned_current'],registered['aligned_mask'])['ssim_score']==1
    oriented=tmp_path/'oriented.jpg';exif=Image.Exif();exif[274]=6
    Image.new('RGB',(40,80),'green').save(oriented,exif=exif)
    assert core.safe_read_image_cv2(str(oriented)).shape[:2]==(40,80)

def test_masks_exclusive(tmp_path):
    import cv2
    hsv=np.zeros((20,180,3),dtype=np.uint8);hsv[:,:,0]=np.arange(180);hsv[:,:,1:]=200
    path=tmp_path/'hues.png';cv2.imwrite(str(path),cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR))
    result=core.analyze_vegetation(str(path))
    assert result['healthy_vegetation_percent'] + result['total_stress_percent'] <= 100
    assert result['yellow_stress_percent'] == pytest.approx(16/180*100,abs=.02)

def test_evidence_score_and_carbon():
    result=compute_trust_score({})
    assert result['total_score'] == 0
    assert compute_trust_score({'ssim_score':.5,'ela_available':True,'satellite_available':True})['total_score'] == 0
    assert CarbonEstimator().estimate({}, {}, 2)['eligible_for_credit_issuance'] is False
    assert CarbonEstimator().estimate({}, {}, 2)['status'] == 'insufficient_data'

def test_boundary_and_gps():
    b={'gps':{'has_gps':True,'latitude':.5,'longitude':.5}}
    c={'gps':{'has_gps':True,'latitude':2,'longitude':2}}
    assert boundary_check([(0,0),(1,0),(1,1),(0,1),(0,0)],b,c)['current_inside'] is False
    assert core.validate_gps_consistency(b,b)['distance_meters'] == 0
    assert core.validate_gps_consistency(b,c)['same_location'] is False
    assert core.validate_gps_consistency({}, {})['same_location'] is None

def test_satellite_unavailable(tmp_path):
    result=core.fetch_satellite_reference(0,0,str(tmp_path/'sat.png'))
    assert not result['available']
    assert result['visual_match'] == 'not_evaluated'

def test_full_audit_persist_pdf(client):
    result=analyze(client)
    assert result['status'] == 'ANALYSIS_COMPLETE'
    assert result['project']['status'] == 'ANALYSIS_COMPLETE'
    assert result['vegetation_change']['current_vegetation_percent'] == 100
    assert result['timestamp_validation']['monitoring_interval'] is None
    assert result['carbon_estimation']['estimated_tco2'] is None
    assert 'baseline_path' not in result
    assert 'path' not in result['ela']
    saved=client.get('/api/audit/'+result['audit_id'])
    assert saved.json() == result
    report=client.get('/api/audit/report/'+result['report_path'])
    assert report.status_code == 200,report.text
    assert report.content.startswith(b'%PDF')
    assert len(report.content)>5000
    assert client.get('/api/audit/'+result['audit_id']+'/assets/ela').status_code == 200
    assert client.get('/api/audit/'+result['audit_id']+'/assets/current_mask').status_code == 200
    assert client.get('/api/audit/'+result['audit_id']+'/assets/current_overlay').status_code == 200

def test_ownership_and_review(client):
    result=analyze(client); id=result['audit_id']
    assert result['status'] == 'ANALYSIS_COMPLETE'
    assert client.post('/api/audit/'+id+'/review',json={'decision':'APPROVED','reason':'Reviewed all evidence.'}).status_code == 403
    submitted=client.post('/api/audit/'+id+'/submit')
    assert submitted.status_code == 200, submitted.text
    assert submitted.json()['status'] == 'NEEDS_REVIEW'
    app.dependency_overrides[get_current_user]=lambda:{'id':'owner','role':'reviewer'}
    assert all(audit['audit_id'] != id for audit in client.get('/api/audit/queue').json()['audits'])
    self_review=client.post('/api/audit/'+id+'/review',json={'decision':'APPROVED','rationale':'A sufficiently long self-review rationale.'})
    assert self_review.status_code == 403
    app.dependency_overrides[get_current_user]=lambda:{'id':'stranger','role':'user'}
    assert client.get('/api/audit/'+id).status_code == 404
    assert client.get('/api/audit/report/'+result['report_path']).status_code == 404
    app.dependency_overrides[get_current_user]=lambda:{'id':'reviewer','role':'reviewer'}
    response=client.post('/api/audit/'+id+'/review',json={'decision':'APPROVED','reason':'Reviewed supporting evidence.'})
    assert response.status_code == 200
    assert response.json()['status'] == 'EVIDENCE_APPROVED'
    assert response.json()['project']['status'] == 'EVIDENCE_APPROVED'
    assert response.json()['reviewer_decision']['reviewer_user_id'] == 'reviewer'
    assert response.json()['reviewer_decision']['rationale'] == 'Reviewed supporting evidence.'
    assert response.json()['carbon_status'] == 'METHODOLOGY_REQUIRED'
    assert response.json()['carbon_estimation']['eligible_for_credit_issuance'] is False
    reread=client.get('/api/audit/'+id).json()
    assert reread['status'] == 'EVIDENCE_APPROVED'
    with database() as conn:
        review=conn.execute('SELECT reviewer_user_id, decision, rationale, reviewed_at FROM mrv_reviews WHERE audit_id=?',(id,)).fetchone()
    assert review['reviewer_user_id'] == 'reviewer'
    assert review['decision'] == 'APPROVED'
    assert review['rationale'] == 'Reviewed supporting evidence.'
    assert review['reviewed_at']
    assert client.post('/api/audit/'+id+'/review',json={'decision':'REJECTED','reason':'Second decision rejected.'}).status_code == 409
    app.dependency_overrides[get_current_user]=lambda:{'id':'admin','role':'admin'}
    assert client.post('/api/credits/mint/'+id).status_code == 409
    issuance=client.post('/api/credits/issue/'+id)
    assert issuance.status_code == 409
    assert issuance.json()['error']['code'] == 'METHODOLOGY_REQUIRED'

def test_farmer_to_reviewer_to_portfolio_flow(client):
    farm_response=client.post('/api/farms',json={
        'farm_name':'Dongarsoni Farm','crop_type':'Agroforestry','country':'India',
        'area_value':2,'area_unit':'hectares'
    })
    assert farm_response.status_code == 200, farm_response.text
    farm=farm_response.json()['farm']
    result=client.post('/api/audit/analyze',data={'project_id':farm['project_id']},files=images())
    assert result.status_code == 200, result.text
    evidence=result.json()
    assert evidence['status'] == 'ANALYSIS_COMPLETE'
    assert evidence['evidence_code'].startswith('GRV-EVD-')
    assert evidence['carbon_status'] == 'METHODOLOGY_REQUIRED'
    assert client.get('/api/audit/queue').status_code == 403

    submit=client.post(f"/api/audit/{evidence['audit_id']}/submit")
    assert submit.status_code == 200, submit.text
    assert submit.json()['status'] == 'NEEDS_REVIEW'
    assert submit.json()['submitted_at']
    project_data=client.get('/api/projects').json()['projects'][0]
    assert project_data['farm_code'] == farm['farm_code']
    saved_evidence=next(a for a in client.get('/api/audit').json()['audits'] if a['audit_id']==evidence['audit_id'])
    assert saved_evidence['evidence_code'] == evidence['evidence_code']
    assert saved_evidence['status'] == 'NEEDS_REVIEW'
    assert saved_evidence['submitted_at']
    assert saved_evidence['vegetation_change']['baseline_vegetation_percent'] is not None
    assert saved_evidence['vegetation_change']['current_vegetation_percent'] is not None
    assert saved_evidence['carbon_status'] == 'METHODOLOGY_REQUIRED'
    app.dependency_overrides[get_current_user]=lambda:{'id':'reviewer-test','role':'reviewer'}
    queue=client.get('/api/audit/queue')
    assert queue.status_code == 200
    assert any(row['audit_id']==evidence['audit_id'] for row in queue.json()['audits'])
    approved=client.post(f"/api/audit/{evidence['audit_id']}/review",json={
        'decision':'APPROVED','rationale':'Evidence reviewed independently and meets submission checks.'
    })
    assert approved.status_code == 200, approved.text
    assert approved.json()['status'] == 'EVIDENCE_APPROVED'
    app.dependency_overrides[get_current_user]=lambda:{'id':'owner','role':'user'}
    methodology_id=str(uuid.uuid4())
    with database() as conn:
        conn.execute('''INSERT INTO carbon_methodologies
            (id,name,version,crop_type,region,formula_config,source_reference,effective_date,active,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?)''',
                     (methodology_id,'Test measured-stock method','1','Agroforestry','India',
                      json.dumps({'family':'measured_stock_difference'}),
                      'https://example.test/measured-stock','2020-01-01',1,'now'))
    estimate=client.post('/api/methodologies/estimate',json={
        'audit_id':evidence['audit_id'],'methodology_id':methodology_id,
        'inputs':{'baseline_carbon_tonnes':10,'current_carbon_tonnes':20,
                  'project_emissions_tco2e':1,'leakage_tco2e':1,
                  'uncertainty_fraction':0.1,'buffer_fraction':0.05,
                  'inventory_reference':'test-only-inventory','period_start':'2024-01-01',
                  'period_end':'2025-01-01'}
    })
    assert estimate.status_code == 200, estimate.text
    assert estimate.json()['estimate']['status'] == 'ESTIMATED_REQUIRES_REVIEW'
    assert estimate.json()['estimate']['eligible_for_credit_issuance'] is False
    refreshed=client.get('/api/audit/'+evidence['audit_id']).json()
    assert refreshed['status'] == 'EVIDENCE_APPROVED'
    assert refreshed['carbon_status'] == 'METHODOLOGY_REQUIRED'
    assert refreshed['methodology_estimate']['status'] == 'ESTIMATED_REQUIRES_REVIEW'
    portfolio=client.get('/api/credits/portfolio/owner').json()
    assert portfolio['holdings'] == []
    assert portfolio['valuation'] == {'status':'SUCCESS','currency':'INR','value':0,'source':'NO_ISSUED_CREDITS'}
    assert client.get('/api/credits/projects').json()['projects'] == []

def test_review_can_request_more_evidence(client):
    result=analyze(client)
    submitted=client.post('/api/audit/'+result['audit_id']+'/submit')
    assert submitted.status_code == 200
    app.dependency_overrides[get_current_user]=lambda:{'id':'reviewer-test','role':'reviewer'}
    response=client.post('/api/audit/'+result['audit_id']+'/review',json={
        'decision':'REQUEST_MORE_EVIDENCE','rationale':'Please provide a field inventory reference.'
    })
    assert response.status_code == 200, response.text
    assert response.json()['status'] == 'MORE_EVIDENCE_REQUESTED'
    with database() as conn:
        review=conn.execute('SELECT reviewer_user_id, decision, rationale, reviewed_at FROM mrv_reviews WHERE audit_id=?',
                            (result['audit_id'],)).fetchone()
    assert review['reviewer_user_id'] == 'reviewer-test'
    assert review['decision'] == 'REQUEST_MORE_EVIDENCE'
    assert review['rationale'] == 'Please provide a field inventory reference.'
    assert review['reviewed_at']

def test_missing_auth(client):
    app.dependency_overrides.clear()
    assert client.get('/api/projects').status_code == 401
    assert client.post('/api/audit/analyze',data={'project_id':'anything'},files=images()).status_code == 401

def test_upload_type_size_and_path(client,monkeypatch):
    id=project(client)
    files=images(); files['previous_image']=('../../danger.jpg',image_bytes(),'image/jpeg')
    assert client.post('/api/audit/analyze',data={'project_id':id},files=files).status_code == 422
    from routers import audit
    monkeypatch.setattr(audit,'MAX_BYTES',10)
    assert client.post('/api/audit/analyze',data={'project_id':id},files=images()).status_code == 413
    assert client.get('/api/audit/report/not-a-uuid_report.pdf').status_code == 404

def test_no_seed_or_fake_trade(client):
    assert client.get('/api/credits/projects').json()['projects'] == []
    assert client.post('/api/credits/trade',json={'amount':100}).status_code == 503

def test_db_failure_is_not_success(client, monkeypatch):
    from routers import audit
    def broken(): raise sqlite3.OperationalError('private filesystem path')
    id=project(client); monkeypatch.setattr(audit,'database',broken)
    response=client.post('/api/audit/analyze',data={'project_id':id},files=images())
    assert response.status_code == 503
    assert 'private filesystem' not in response.text

def test_delete_project(client):
    id = project(client)
    # Stranger cannot delete
    app.dependency_overrides[get_current_user] = lambda: {'id': 'stranger', 'role': 'user'}
    assert client.delete('/api/projects/' + id).status_code == 403
    # Owner can delete
    app.dependency_overrides[get_current_user] = lambda: {'id': 'owner', 'role': 'user'}
    del_res = client.delete('/api/projects/' + id)
    assert del_res.status_code == 200
    assert del_res.json()['success'] is True
    # Verify 404 once deleted
    assert client.get('/api/projects/' + id).status_code == 404
    assert client.delete('/api/projects/' + id).status_code == 404

