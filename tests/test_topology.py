from copy import deepcopy
import pytest
from test_spatial import data
from changan_engine.incremental import canonical,digest
from changan_engine.topology import audit_topology

E,N=310000,3780000
EXTENT=(E,N,E+400,N+300)

def geom(typ,coords):
    def shift(c):
        if isinstance(c[0],(int,float)):return [c[0]+E,c[1]+N]
        return [shift(x) for x in c]
    return {'type':typ,'coordinates':shift(coords)}

def poly(x,y,w,h):return geom('Polygon',[[[x,y],[x+w,y],[x+w,y+h],[x,y+h],[x,y]]])

def line(*p):return geom('LineString',list(p))

def point(x,y):return geom('Point',[x,y])

def fixture():
    ledger,city=data(); template=city['features'][0];city['features']=[]
    def add(fid,kind,g):city['features'].append({**deepcopy(template),'id':fid,'name':fid,'aliases':[],'kind':kind,'geometry':g})
    add('wall','city_wall',line([0,0],[400,0],[400,300],[0,300],[0,0]))
    add('r1','road',line([200,0],[200,300]));add('r2','road',line([0,150],[400,150]))
    for fid,x,y in [('gn',200,300),('gs',200,0),('gw',0,150),('ge',400,150)]:add(fid,'gate',point(x,y))
    add('w1','ward',poly(20,20,150,110));add('w2','ward',poly(230,20,150,110));add('market','market',poly(20,170,150,110));add('palace','palace',poly(230,170,150,110))
    return ledger,city

def test_clean_graph_and_coverage():
    l,c=fixture();r=audit_topology(l,c,EXTENT)
    assert r['synthetic_topology_passed'] is True and r['publishable_geometry'] is False
    assert r['road_graph']['components']==1 and r['road_graph']['nodes']==5 and r['road_graph']['edges']==4
    assert r['coverage']['area_m2']==pytest.approx(66000) and r['coverage']['window_area_m2']==120000
    assert r['coverage']['sampled_fraction']==pytest.approx(.55)
    assert r['counts']['positioned_wards']==2 and r['counts']['positioned_markets']==1
    assert r['counts']['accepted_historical_wards']==0
    assert not r['issues']

@pytest.mark.parametrize('case,rule',[
 ('overlap','peer_area_overlap'),('containment','peer_area_overlap'),('road_cut','road_inside_area'),('open_wall','wall_not_closed'),('off_wall_gate','gate_off_wall'),('off_road_gate','gate_off_road'),('ungated_crossing','road_wall_without_gate'),('disconnected','road_network_disconnected'),('outside_extent','geometry_outside_window'),('road_polygon_only','road_centerline_missing'),('missing_gate','gate_layer_missing'),('missing_wall','wall_layer_missing'),('missing_road','road_layer_missing')])
def test_anomaly_rules(case,rule):
    l,c=fixture();features={f['id']:f for f in c['features']}
    if case=='overlap':features['w2']['geometry']=poly(100,20,150,110)
    elif case=='containment':features['w2']['geometry']=poly(35,35,10,10)
    elif case=='road_cut':features['r2']['geometry']=line([0,70],[400,70])
    elif case=='open_wall':features['wall']['geometry']=line([0,0],[400,0],[400,300],[0,300])
    elif case=='off_wall_gate':features['gn']['geometry']=point(200,280)
    elif case=='off_road_gate':features['gn']['geometry']=point(220,300)
    elif case=='ungated_crossing':features['r1']['geometry']=line([210,0],[210,300])
    elif case=='disconnected':features['r2']['geometry']=line([0,150],[199,150])
    elif case=='outside_extent':features['w1']['geometry']=poly(-1,20,30,30)
    elif case=='road_polygon_only':features['r1']['geometry']=poly(195,0,10,300);features['r2']['geometry']=poly(0,145,400,10)
    else:c['features']=[f for f in c['features'] if f['kind']!=case.split('_')[1].replace('wall','city_wall')]
    r=audit_topology(l,c,EXTENT);assert not r['synthetic_topology_passed'];assert rule in {i['rule'] for i in r['issues']}

def test_touching_peers_are_not_overlap():
    l,c=fixture();f={x['id']:x for x in c['features']};f['w1']['geometry']=poly(20,20,80,100);f['w2']['geometry']=poly(100,20,80,100)
    assert not any(x['rule']=='peer_area_overlap' for x in audit_topology(l,c,EXTENT)['issues'])

def test_real_reference_coverage_never_promotes_and_registration_hash():
    l,c=fixture();c['dataset_role']='historical_candidate';reg={'classification':'PRIVATE_RESEARCH_UNQUALIFIED','origin_approved':False,'publishable_geometry':False,'historical_epoch_target':750,'utm_raster':{'extent_m':list(EXTENT)}};c['registration_sha256']=digest(canonical(reg))
    for f in c['features']:f.update(geometry_status='reference',grade='C',method='source_reference')
    with pytest.raises(ValueError):audit_topology(l,c,EXTENT)
    r=audit_topology(l,c,EXTENT,registration=reg)
    assert r['synthetic_topology_passed'] is False and r['historical_topology_passed'] is False and r['publishable_geometry'] is False
    assert r['coverage']['sampled_fraction']==pytest.approx(.55)
    assert r['counts']['accepted_historical_wards']==0
    with pytest.raises(ValueError):audit_topology(l,c,(E,N,E+500,N+300),registration=reg)


def test_count_scenarios_are_not_forced():
    l,c=fixture();l['claims'][0].update(subject='changan',parameter='ward_count',value=108,unit='count');l['claims'][1].update(subject='changan',parameter='ward_count',value=110,unit='count');c['ledger_sha256']=digest(canonical(l));r=audit_topology(l,c,EXTENT)
    assert sorted(x['value'] for x in r['counts']['ward_count_claims'])==[108,110]
    assert r['counts']['chosen_historical_count'] is None and r['counts']['positioned_wards']==2


def test_segmentation_not_mistaken_for_disconnected_wall():
    l,c=fixture();wall=c['features'][0];c['features']=c['features'][1:]
    for i,(a,b) in enumerate(zip([(0,0),(400,0),(400,300),(0,300)],[(400,0),(400,300),(0,300),(0,0)])):
        c['features'].append({**deepcopy(wall),'id':'wall'+str(i),'geometry':line(list(a),list(b))})
    assert audit_topology(l,c,EXTENT)['synthetic_topology_passed']


def full_city_fixture():
    """Generic scale fixture only: 12x9 artificial ward cells, 2 markets, 1 palace."""
    l,c=data();template=c['features'][0];c['features']=[]
    def add(fid,kind,g):c['features'].append({**deepcopy(template),'id':fid,'name':fid,'aliases':[],'kind':kind,'geometry':g})
    add('outer-wall','city_wall',line([0,0],[1200,0],[1200,1000],[0,1000],[0,0]))
    for x in range(100,1200,100):add(f'v{x}','road',line([x,0 if x==600 else 10],[x,1000 if x==600 else 990]))
    for y in range(100,1000,100):add(f'h{y}','road',line([0 if y==500 else 10,y],[1200 if y==500 else 1190,y]))
    for fid,x,y in [('gn',600,1000),('gs',600,0),('gw',0,500),('ge',1200,500)]:add(fid,'gate',point(x,y))
    for x in range(12):
        for y in range(9): add(f'ward-{x}-{y}','ward',poly(x*100+10,y*100+10,80,80))
    add('market-1','market',poly(110,910,80,80));add('market-2','market',poly(210,910,80,80));add('palace','palace',poly(710,910,80,80))
    return l,c,(E,N,E+1200,N+1000)


def test_full_city_grid_scale_not_historical_ward_count():
    l,c,e=full_city_fixture();r=audit_topology(l,c,e)
    assert r['synthetic_topology_passed'] and r['road_graph']['components']==1
    assert r['counts']['positioned_wards']==108 and r['counts']['positioned_markets']==2 and r['counts']['positioned_palaces']==1
    assert len(r['gate_checks'])==4 and all(g['road_attached'] and g['wall_attached'] for g in r['gate_checks'])
    assert r['counts']['chosen_historical_count'] is None and not r['historical_topology_passed']
    assert r['coverage']['area_m2']==710400


def test_reference_network_never_claims_historical_coverage():
    l,c=fixture();c['dataset_role']='historical_candidate';reg={'classification':'PRIVATE_RESEARCH_UNQUALIFIED','origin_approved':False,'publishable_geometry':False,'historical_epoch_target':750,'utm_raster':{'extent_m':list(EXTENT)}};c['registration_sha256']=digest(canonical(reg))
    for f in c['features']:f.update(geometry_status='reference',grade='C',method='source_reference')
    r=audit_topology(l,c,EXTENT,registration=reg)
    assert r['road_graph']['all_positioned_roads_have_centerlines'] is True
    assert r['road_graph']['historical_network_coverage_complete'] is False
    assert 'coverage_complete' not in r['road_graph']


def test_duplicate_road_and_gate_geometry_detected():
    l,c=fixture();fs={f['id']:f for f in c['features']};c['features'] += [{**deepcopy(fs['r1']),'id':'duplicate-road'},{**deepcopy(fs['gn']),'id':'duplicate-gate'}]
    r=audit_topology(l,c,EXTENT);assert not r['synthetic_topology_passed']; pairs=[set(x['feature_ids']) for x in r['issues'] if x['rule']=='duplicate_positioned_geometry']; assert {'r1','duplicate-road'} in pairs and {'gn','duplicate-gate'} in pairs
