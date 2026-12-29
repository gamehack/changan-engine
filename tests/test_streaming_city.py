from copy import deepcopy
import pytest
from changan_engine.streaming_city import make_ward_tile, audit_seams, compile_region, region_positions
from changan_engine.district_generator import generate_district
def spec(**kw):
    return dict(dict(classification="D_SYNTHETIC_FIXTURE",rows=4,cols=4,seed_base=241,arterial_width=9,ward_overrides={}),**kw)
def test_two_by_two_exact_previous_geometry():
    old=generate_district(dict(classification="D_SYNTHETIC_FIXTURE",seeds=[241,242,243,244],arterial_width=9,ward_overrides={}))
    a=spec(rows=2,cols=2)
    for i in range(2):
        for j in range(2):
            s,m=make_ward_tile(a,i,j)
            assert s.voxels==old.scene.extract(j*256,i*256,256,256).voxels
            assert m["protected_unchanged"]
def test_all_16_tiles_and_verified_halo_graph():
    audits={}
    for i in range(4):
        for j in range(4):
            s,m=make_ward_tile(spec(),i,j)
            assert (s.width,s.height,s.length)==(256,32,256)
            assert m["court_count"]==16 and len(m["targets"])==20 and m["protected_unchanged"]
            audits[i,j]=m
    a=audit_seams(spec(),audits)
    assert a["ward_count"]==16 and a["adjacent_pairs"]==24 and a["reachable_targets"]==320
    assert a["verified_halo_columns"]>0 and a["seam_crossings"]>24
    broken=deepcopy(audits);target=broken[0,0]["halo_requirements"][0]
    x,z=target;key=(z//256,x//256);lx,lz=x%256,z%256
    broken[key]["edge_clear"].remove([lx,lz])
    with pytest.raises(ValueError):audit_seams(spec(),broken)
def test_region_cache_coordinates_and_delta():
    a=spec(rows=1,cols=1)
    base,m=compile_region(a,0,0)
    assert m["encoded"]==256 and len(base)==256
    delta,d=compile_region(spec(rows=1,cols=1,ward_overrides={"W00":{"P00":999}}),0,0,base)
    assert d["encoded"]==9 and d["reused"]==247
    restored,r=compile_region(a,0,0,delta)
    assert restored==base and r["encoded"]==9
    assert region_positions(spec(rows=3,cols=5))==[(x,z) for z in range(2) for x in range(3)]
    outer,om=compile_region(spec(rows=1,cols=3),1,0)
    assert len(outer)==256 and min(x for x,z in outer)==32 and max(x for x,z in outer)==47
@pytest.mark.parametrize("kw",[dict(rows=0),dict(cols=13),dict(rows=True),dict(seed_base=-1),dict(seed_base=2**32-1),dict(arterial_width=4),dict(classification="HISTORICAL"),dict(ward_overrides={"W99":{}})])
def test_invalid_spec(kw):
    with pytest.raises(ValueError):region_positions(spec(**kw))
