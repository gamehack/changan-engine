from copy import deepcopy
import json, sqlite3, struct
import pytest
from test_history import fixture
from changan_engine.spatial import build_city, validate_city
from changan_engine.incremental import digest,canonical
from shapely import from_wkb


def data():
    ledger=fixture()
    # Synthetic fixtures cannot claim real historical status.
    feature=dict(id='ward-01',kind='ward',name='Test ward',aliases=['Ward A'],valid_from=None,valid_to=None,geometry_status='synthetic',grade='D',method='synthetic',source_crs=32649,geometry={'type':'Polygon','coordinates':[[[310000,3780000],[310100,3780000],[310100,3780100],[310000,3780100],[310000,3780000]]]},evidence=[{'source_id':'S1','locator':'synthetic fixture'}],claim_ids=[],uncertainty_m=None,note='not historical')
    unknown=dict(feature,id='wall-unknown',kind='city_wall',name='Unresolved wall',aliases=[],geometry_status='conflict',grade=None,method='unlocated',geometry=None,source_crs=None,claim_ids=['C1','C2'],evidence=[{'source_id':'S1','locator':'p1'},{'source_id':'S2','locator':'p2'}])
    return ledger,{'schema':'changan-spatial-v1','classification':'PRIVATE_RESEARCH_ONLY','dataset_role':'synthetic_only','epoch':750,'ledger_sha256':digest(canonical(ledger)),'registration_sha256':None,'origin_approved':False,'features':[feature,unknown],'relations':[]}


def test_gpkg_geojson_and_linkage(tmp_path):
    ledger,city=data(); report=build_city(ledger,city,tmp_path/'one')
    assert report['publishable_geometry'] is False and report['geometry_count']==1 and report['feature_count']==2
    ir=json.loads((tmp_path/'one'/'city-ir.json').read_text(encoding='utf-8')); assert ir['crs']==32649
    a=json.loads((tmp_path/'one'/'city.geojson').read_text(encoding='utf-8')); assert 'crs' not in a
    assert a['features'][0]['id']=='ward-01'; assert 108<a['features'][0]['geometry']['coordinates'][0][0][0]<114
    assert a['features'][1]['geometry'] is None
    with sqlite3.connect(tmp_path/'one'/'city.gpkg') as db:
        assert db.execute('pragma application_id').fetchone()==(0x47504B47,)
        assert db.execute('pragma integrity_check').fetchone()==('ok',)
        assert not db.execute('pragma foreign_key_check').fetchall()
        geom=db.execute("select geom from city_features where feature_id='ward-01'").fetchone()[0]
        assert geom[:4]==b'GP\x00\x01' and struct.unpack('<i',geom[4:8])[0]==32649
        assert from_wkb(geom[8:]).area==10000
        assert db.execute('select count(*) from feature_claims').fetchone()==(2,)
        assert db.execute('select count(*) from feature_sources').fetchone()==(3,)
    assert build_city(ledger,city,tmp_path/'two')==report
    assert (tmp_path/'one'/'city-ir.json').read_bytes()==(tmp_path/'two'/'city-ir.json').read_bytes()

@pytest.mark.parametrize('bad',['bad_crs','invalid_geometry','unclosed','bad_type','nan','z_coordinate','missing_evidence','invalid_source','dup_id','unknown_geometry','accepted','promote_grade','outside_zone','wrong_hash','false_origin','unknown_claim','unknown_geom_status','bad_alias','bad_date','bad_method','duplicate_evidence','conflict_with_geometry'])
def test_invalid_spatial_inputs_fail_closed(bad,tmp_path):
    ledger,city=data(); f=city['features'][0]; u=city['features'][1]
    if bad=='bad_crs': f['source_crs']=4490
    elif bad=='invalid_geometry': f['geometry']['coordinates']=[[[310000,3780000],[310100,3780100],[310100,3780000],[310000,3780100],[310000,3780000]]]
    elif bad=='unclosed': f['geometry']['coordinates'][0].pop()
    elif bad=='bad_type': f['geometry']={'type':'Point','coordinates':[310000,3780000]}
    elif bad=='nan': f['geometry']['coordinates'][0][0][0]=float('nan')
    elif bad=='z_coordinate': f['geometry']['coordinates'][0][0].append(100)
    elif bad=='missing_evidence': f['evidence']=[]
    elif bad=='invalid_source': f['evidence'][0]['source_id']='missing'
    elif bad=='dup_id': u['id']=f['id']
    elif bad=='unknown_geometry': f['geometry_status']='unknown'
    elif bad=='accepted': f['geometry_status']='accepted'
    elif bad=='promote_grade': f['grade']='A'
    elif bad=='outside_zone': f['geometry']['coordinates'][0][1][0]=1000000
    elif bad=='wrong_hash': city['ledger_sha256']='0'*64
    elif bad=='false_origin': city['origin_approved']=True
    elif bad=='unknown_claim': f['claim_ids']=['absent']
    elif bad=='unknown_geom_status': f['geometry_status']=[]
    elif bad=='bad_alias': f['aliases']=['Ward A','Ward A']
    elif bad=='bad_date': f['valid_from']=800;f['valid_to']=700
    elif bad=='bad_method': f['method']='execute_shell'
    elif bad=='duplicate_evidence': f['evidence'].append(deepcopy(f['evidence'][0]))
    elif bad=='conflict_with_geometry': f['claim_ids']=['C1']
    with pytest.raises(ValueError): build_city(ledger,city,tmp_path/'bad')
    assert not (tmp_path/'bad').exists()


def test_historical_candidate_requires_registration_and_no_synthetic_mix():
    ledger,city=data();city['dataset_role']='historical_candidate';f=city['features'][0];f['geometry_status']='reference';f['grade']='C';f['method']='source_reference'
    with pytest.raises(ValueError): validate_city(ledger,city)
    city['registration_sha256']='a'*64
    assert validate_city(ledger,city)['geometry_count']==1
    f['geometry_status']='synthetic';f['grade']='D';f['method']='synthetic'
    with pytest.raises(ValueError):validate_city(ledger,city)


def test_reference_rectangle_detection_and_missing_boundary():
    import numpy as np
    from changan_engine.spatial import detect_reference_rectangle
    mask=np.zeros((120,160),dtype=bool)
    mask[10:110,12:14]=True; mask[10:110,145:147]=True
    mask[10:12,12:147]=True;mask[108:110,12:147]=True
    # Internal text-like mark and dividing line do not become outer boundary.
    mask[35:45,50:90]=True;mask[10:110,80]=True
    result=detect_reference_rectangle(mask,(0,0,160,120))
    assert result['pixel_edge_centers']==pytest.approx([12.5,10.5,145.5,108.5])
    assert min(result['edge_coverage'])>=.9
    mask[108:110,:]=False
    with pytest.raises(ValueError):detect_reference_rectangle(mask,(0,0,160,120))


def test_reference_relationships_cannot_promote_historical_features(tmp_path):
    ledger,city=data();city['dataset_role']='historical_candidate';city['registration_sha256']='a'*64
    f=city['features'][0];f['geometry_status']='reference';f['grade']='C';f['method']='source_reference'
    relation={'from_id':'ward-01','to_id':'wall-unknown','kind':'reference_for','source_id':'S1','locator':'fixture relation'}
    city['relations']=[relation]
    assert validate_city(ledger,city)['relation_count']==1
    for change in ({'to_id':'missing'},{'to_id':'ward-01'},{'kind':'historical_confirmation'},{'source_id':'missing'},{'from_id':'wall-unknown','to_id':'ward-01'}):
        city['relations']=[{**relation,**change}]
        with pytest.raises(ValueError):validate_city(ledger,city)
    city['relations']=[relation,deepcopy(relation)]
    with pytest.raises(ValueError):validate_city(ledger,city)
