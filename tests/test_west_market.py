import importlib
import pytest

def test_geometry_and_evidence_not_equal_thirds():
    mod = importlib.import_module("changan_engine.west_market")
    p = mod.evidence_plan()
    assert p["bounds"] == [0,0,927,1031]
    assert p["axes_x"] == [325,634] and p["axes_z"] == [336,663]
    assert p["road_width"] == 16 and p["wall_base"] == 4 and p["ring_width"] == 14
    assert len(p["districts"]) == 9 and len(p["gates"]) == 8
    assert p["sample_bounds"] == [570,272,698,400]
    assert p["absolute_origin"] is None and p["historical_ready"] is False

def test_uncertainty_never_becomes_historical_geometry():
    mod = importlib.import_module("changan_engine.west_market")
    p = mod.evidence_plan()
    assert p["unresolved"]["north_cross_distance_m"] == [305,309]
    assert p["unresolved"]["channel_width_m"] == [3.4,34]
    assert p["unresolved"]["pool_shape"] is None
    assert p["unresolved"]["gate_elevation"] is None
    assert p["unresolved"]["office_position"] is None
    assert p["chronology"]["750"]["gutter"] == "early_timber_candidate"
    assert "late_brick" in p["chronology"]["excluded"]
    assert all(c["sources"] and c["grade"] in "ABCD" and c["qualification"] for c in p["claims"])
    assert all(c["source"] in p["sources"] for c in p["reference_assets"])

def test_sample_is_full_street_scene_with_accessible_varied_shops():
    from changan_engine.west_market import sample_scene
    import numpy as np
    vox,palette,manifest = sample_scene()
    assert vox.shape == (32,128,128)
    assert np.array_equal(vox,sample_scene()[0])
    assert len(manifest["shops"]) == 32
    assert len({s["kind"] for s in manifest["shops"]}) >= 8
    assert len({s["signature"] for s in manifest["shops"]}) >= 20
    assert all(4 <= s["width"] <= 10 for s in manifest["shops"])
    for s in manifest["shops"]:
        assert len(s["route"]) >= 9
        for x,z in s["route"]:
            assert vox[9,z,x] == vox[10,z,x] == 0
            assert vox[8,z,x] != 0
    # Both excavation-based streets remain unobstructed for a pedestrian.
    assert not vox[9:11,:,56:72].any()
    assert not vox[9:11,56:72,:].any()
    assert any("stairs[" in v for v in palette)
    assert any("slab[" in v for v in palette)
    assert len(manifest["shops"]) == len({s["id"] for s in manifest["shops"]})
    assert manifest["historical_ready"] is False and manifest["absolute_origin"] is None

def test_stateful_palette_uses_nbt_compounds_not_bracket_resources():
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path("integration/paper").resolve()))
    from verify_anvil import parse
    from changan_engine.west_market import encode_state_chunk
    import numpy as np
    a=np.zeros((384,16,16),np.uint8)
    a[0]=1;a[130,1,1]=2
    palette=("minecraft:air","minecraft:bedrock","minecraft:deepslate_tile_stairs[facing=north,half=bottom,shape=straight,waterlogged=false]")
    ch=parse(encode_state_chunk(0,0,a,palette))
    s=next(b for b in ch["sections"] if b["Y"]==4)
    entries=s["block_states"]["palette"]
    assert entries[0]=={"":"minecraft:air"}
    assert entries[1]=={"id":"minecraft:deepslate_tile_stairs","properties":{"facing":"north","half":"bottom","shape":"straight","waterlogged":"false"}}


def test_market_sample_back_network_and_distinct_courts():
    from changan_engine.west_market import sample_scene
    import numpy as np
    a,pal,m=sample_scene()
    assert len(m["service_courts"])==4
    assert len({c["program"] for c in m["service_courts"]})==4
    assert all(c["signature"] for c in m["service_courts"])
    assert len({c["signature"] for c in m["service_courts"]})==4
    assert np.count_nonzero(a[9:,2:32,2:32])>100
    for s in m["shops"]:
        assert len(s["service_route"])>=2
        path=s["route"]+s["service_route"]
        for x,z in path:
            assert a[8,z,x]!=0 and a[9,z,x]==a[10,z,x]==0
        assert all(abs(x-X)+abs(z-Z)==1 for (x,z),(X,Z) in zip(path,path[1:]))
    for c in m["service_courts"]:
        for x,z in c["walk_path"]:
            assert a[8,z,x]!=0 and a[9,z,x]==a[10,z,x]==0

def test_sample_roof_forms_supported_and_corner_frontage_varied():
    from changan_engine.west_market import sample_scene
    import numpy as np
    a,pal,m=sample_scene()
    assert set(s["roof_orientation"] for s in m["shops"])=={"parallel","perpendicular"}
    assert len(m["corner_stations"])==4
    for s in m["corner_stations"]:
        assert s["grade"]=="D"
        x0,z0,x1,z1=s["bounds"]
        assert not (x0<72 and x1>56) and not (z0<72 and z1>56)
        assert a[9:13,z0:z1,x0:x1].any()
    assert a[8,64,64]==pal.index("minecraft:packed_mud")
    for s in m["shops"]:
        assert s["roof_orientation"]=="parallel" or s["width"]>=8
        for x,z in s["route"]+s["service_route"]:
            assert a[9,z,x]==a[10,z,x]==0

def test_wm2_bone_industry_preserves_two_evidence_areas_and_unknown_coordinates():
    from changan_engine.west_market import workshop_evidence
    p=workshop_evidence()
    assert p["target_year"]==750 and p["historical_ready"] is False
    assert len(p["findings"])==2
    assert {x["relative_area"] for x in p["findings"]}=={"north of southern avenue","east of western avenue, middle-south"}
    assert all(x["absolute_coordinate"] is None and x["centroid"] is None for x in p["findings"])
    assert {"raw storage","cutting","grinding","waste sorting","retail"}<=set(p["program_sequence"])
    assert p["sample_placement"]["grade"]=="D"


def test_wm2_workshop_has_connected_evidence_qualified_buildings():
    from changan_engine.west_market import workshop_scene,workshop_evidence
    import numpy as np
    a,p,m=workshop_scene()
    assert a.shape==(32,64,64)
    assert np.array_equal(a,workshop_scene()[0])
    assert m['bounds']==[347,525,411,589] and not m['historical_ready']
    assert m['absolute_origin'] is None
    assert set(s['program'] for s in m['stations'])==set(workshop_evidence()['program_sequence'])
    for s in m['stations']:
        x,z,X,Z=s['bounds']
        assert 0<x<X<64 and 0<z<Z<64 and s['grade']=='D'
        assert np.count_nonzero(a[9:,z:Z,x:X])>12
        for u,v in s['route']:
            assert a[8,v,u]!=0 and a[9,v,u]==a[10,v,u]==0
        assert all(abs(x-X)+abs(z-Z)==1 for (x,z),(X,Z) in zip(s['route'],s['route'][1:]))
        assert s['route'][0]==[0,32]
    assert len([s for s in m['stations'] if s['roofed']])>=3
    assert len({s['signature'] for s in m['stations']})==7
    assert len(m['utilities'])>=3 and all(u['grade']=='D' for u in m['utilities'])
    assert not np.any(a[9:11,30:35,:])
    assert p[a[9,8,8]]!='minecraft:air'


def test_wm3_market_preserves_exact_road_core_and_eight_gate_passages():
    from changan_engine.west_market import market_scene,evidence_plan,sample_scene,workshop_scene
    import numpy as np
    a,p,m=market_scene();plan=evidence_plan()
    assert a.shape==(32,1031,927) and m['bounds']==plan['bounds']
    assert not m['historical_ready'] and m['absolute_origin'] is None
    assert len(m['districts'])==9 and len(m['gates'])==8
    assert len({d['program'] for d in m['districts']})==9
    for lo,hi in plan['xroads']:assert not a[9:11,:,lo:hi].any()
    for lo,hi in plan['zroads']:assert not a[9:11,lo:hi,:].any()
    for gate in m['gates']:
        for x,z in gate['passage']:assert a[8,z,x]!=0 and not a[9:11,z,x].any()
    assert m['pool_shape'] is None and m['office_position'] is None
    assert len(m['complexes'])>=36
    assert len({c['signature'] for c in m['complexes']})>=25
    for c in m['complexes']:
        assert c['grade']=='D' and c['route']
        for x,z in c['route']:
            assert a[8,z,x]!=0 and not a[9:11,z,x].any()
    for key,fn in [('WM1',sample_scene),('WM2',workshop_scene)]:
        src,sp,sm=fn();x,z,X,Z=sm['bounds'];conv=np.array([p.index(n) for n in sp],dtype=np.uint8)
        assert np.array_equal(a[:,z:Z,x:X],conv[src]),key


def test_shop_roof_has_no_exposed_holes_over_interior():
    from changan_engine.west_market import sample_scene
    import numpy as np
    a,p,m=sample_scene()
    for s in m['shops']:
        # Every point from the verandah to the rear wall is sheltered by a continuous lower deck.
        side=s['side'];start,front=s['front'];w=s['width'];depth=s['depth']
        from changan_engine.west_market import _transform,TYPES
        kind=next(i for i,k in enumerate(TYPES) if k[0]==s['kind'])
        house=9 if s['kind']=='warehouse' else 6+kind%3
        variant=int(s['id'].split('-')[-1])-1
        ywall=12+variant%2
        for u in range(w):
            for d in range(house+1):
                x,z=_transform(side,u,d,start,front)
                assert a[ywall,z,x]!=0,(s['id'],u,d)


def test_market_v2_enriches_yards_without_destroying_sample_or_routes():
    from changan_engine.west_market import market_scene,market_scene_v2,evidence_plan
    import numpy as np
    a,p,m=market_scene_v2();old,q,b=market_scene();conv=np.array([p.index(n) for n in q],np.uint8);old=conv[old]
    assert a.shape==old.shape and m['historical_ready'] is False
    assert len(m['yard_features'])>=150 and len(m['street_fronts'])>=30
    assert len({f['program'] for f in m['yard_features']})>=9
    assert len({f['type'] for f in m['yard_features']})>=8
    assert sum(a[9:]!=0).sum()>sum(old[9:]!=0).sum()+15000
    for d in m['complexes']:
        for x,z in d['route']:assert a[8,z,x]!=0 and not a[9:11,z,x].any()
    for x0,x1 in evidence_plan()['xroads']:assert not a[9:11,:,x0:x1].any()
    for z0,z1 in evidence_plan()['zroads']:assert not a[9:11,z0:z1,:].any()
    for f in m['street_fronts']+m['yard_features']:
        assert f['grade']=='D'
        x,z,X,Z=f['bounds'];assert np.any(a[9:,z:Z,x:X])
        for u,v in f['access']:assert a[8,v,u]!=0 and not a[9:11,v,u].any()
