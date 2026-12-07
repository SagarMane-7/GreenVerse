import io
import json
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pytest
from PIL import Image
from main import app
from routers.auth import get_current_user
from services.store import database, generate_farm_id
from services.image_evidence import rgb_metrics, ndvi_metrics, quality, duplicates

def farm_data():
    return dict(farm_name='Test farm',crop_type='User declared wheat',country='India',area_value=2,area_unit='acres')

def image(color, mode='RGB'):
    b=io.BytesIO(); Image.new(mode,(64,64),color).save(b,format='PNG'); return b.getvalue()

def test_farm_crud_ownership(client):
    created=client.post('/api/farms',json=farm_data())
    assert created.status_code==200,created.text
    farm=created.json()['farm']; id=farm['id']
    assert farm['farm_code']=='GRV-FARM-000001'
    assert farm['area_hectares']==pytest.approx(0.80937128448)
    assert farm['crop_type_source']=='USER_PROVIDED'
    assert client.patch('/api/farms/'+id,json={'farm_name':'Revised'}).json()['farm']['farm_name']=='Revised'
    assert client.patch('/api/farms/'+id,json={'owner_id':'attacker'}).status_code==422
    app.dependency_overrides[get_current_user]=lambda:{'id':'other','role':'user'}
    assert client.get('/api/farms/'+id).status_code==404
    assert client.patch('/api/farms/'+id,json={'farm_name':'Stolen'}).status_code==404
    assert client.delete('/api/farms/'+id).status_code==404
    assert client.get('/api/farms').json()['farms']==[]
    app.dependency_overrides[get_current_user]=lambda:{'id':'owner','role':'user'}
    assert client.delete('/api/farms/'+id).json()['status']=='ARCHIVED'

@pytest.mark.parametrize('change',[{'area_value':0},{'area_value':-2},{'latitude':91,'longitude':0},{'latitude':1},{'longitude':181,'latitude':1}])
def test_invalid_farm(client,change):
    assert client.post('/api/farms',json={**farm_data(),**change}).status_code==422

def test_sequences_concurrent(client):
    with database(): pass
    def create(_):
        with database() as conn: return generate_farm_id(conn)
    with ThreadPoolExecutor(max_workers=4) as pool: values=list(pool.map(create,range(20)))
    assert len(set(values))==20

def test_farm_evidence_report(client):
    farm=client.post('/api/farms',json=farm_data()).json()['farm']
    files={'previous_image':('before.png',image('brown'),'image/png'),'current_image':('after.png',image('green'),'image/png')}
    response=client.post('/api/audit/analyze',data={'project_id':farm['project_id']},files=files)
    assert response.status_code==200,response.text
    audit=response.json()
    assert audit['evidence_code'].startswith('GRV-EVD-')
    assert audit['farm']['id']==farm['id']
    assert audit['spectral_analysis']['baseline']['analysis_type']=='RGB_BASED_ANALYSIS'
    assert audit['evidence_quality']['completeness_percent']<100
    assert audit['heatmap']['status']=='UNAVAILABLE'
    assert client.get('/api/audit/report/'+audit['report_path']).content.startswith(b'%PDF')
    with database() as conn:
        assert len(conn.execute('SELECT * FROM farm_evidence').fetchall())==2
        assert conn.execute('SELECT * FROM evidence_submissions').fetchone()['evidence_code']==audit['evidence_code']
    app.dependency_overrides[get_current_user]=lambda:{'id':'other','role':'user'}
    assert client.get('/api/audit/'+audit['audit_id']).status_code==404
    assert client.get('/api/audit/report/'+audit['report_path']).status_code==404

def test_nir_endpoint(client):
    farm=client.post('/api/farms',json=farm_data()).json()['farm']
    files={'previous_image':('before.png',image((50,100,30)),'image/png'),'current_image':('after.png',image((50,120,30)),'image/png'),
           'baseline_nir':('nir.png',image(150,'L'),'image/png'),'current_nir':('nir.png',image(200,'L'),'image/png')}
    assert client.post('/api/audit/analyze',data={'project_id':farm['project_id']},files=files).status_code==422
    result=client.post('/api/audit/analyze',data={'project_id':farm['project_id'],'co_registered':'true'},files=files)
    assert result.status_code==200,result.text
    assert result.json()['spectral_analysis']['baseline']['ndvi']['mean']==pytest.approx(.5)

@pytest.mark.parametrize('color',[(0,0,0),(255,255,255),(0,255,0)])
def test_rgb_extremes(color):
    rgb=np.full((32,32,3),color,dtype=np.uint8)
    result=rgb_metrics(rgb)
    json.dumps(result,allow_nan=False)
    assert result['analysis_type']=='RGB_BASED_ANALYSIS'
    assert result['vegetation_coverage']==(None if color==(0,0,0) else 100 if color==(0,255,0) else 0)

def test_ndvi_invalid_and_boundary():
    red=np.array([[0,1],[np.nan,1.]])
    nir=np.array([[0,3],[1,np.inf]])
    result=ndvi_metrics(red,nir)
    assert result['ndvi']['mean']==.5
    assert result['ndvi']['count']==1
    assert ndvi_metrics(red,nir,np.zeros((2,2)))['ndvi']['mean'] is None
    with pytest.raises(ValueError): ndvi_metrics(red,np.ones((3,3)))
    with pytest.raises(ValueError): rgb_metrics(np.ones((2,2,3)),np.ones((3,3)))

def test_quality_and_duplicates(tmp_path):
    a,b=tmp_path/'a.png',tmp_path/'b.png'
    a.write_bytes(image('black')); b.write_bytes(image('white'))
    assert quality(a)['classification']=='POOR'
    assert quality(b)['brightness']==255
    assert duplicates(a,a,'same','same')['status']=='EXACT_DUPLICATE'
    assert duplicates(a,b,'a','b')['status']=='POSSIBLE_DUPLICATE'

def test_production_never_sqlite(monkeypatch):
    monkeypatch.setenv('APP_ENV','production'); monkeypatch.setenv('DATASTORE','sqlite')
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        with database(): pass
    assert exc.value.status_code==503

def test_test_database_isolation(tmp_path,monkeypatch):
    for i in range(2):
        monkeypatch.setenv('GREENVERSE_DB_PATH',str(tmp_path/f'{i}.sqlite3'))
        with database() as conn: assert generate_farm_id(conn)=='GRV-FARM-000001'
