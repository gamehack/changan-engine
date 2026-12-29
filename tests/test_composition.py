import numpy as np
import pytest
from test_modules import module
from changan_engine.composition import plan, apply_layout, compile_chunks, write_chunk_regions, PALETTE

def base():
    h=np.full((64,64),70,dtype=np.int16)
    h[:,20:32]=69
    r=np.zeros_like(h,dtype=np.uint8)
    return h,r

def test_fit_rotated_gate_and_preserve_foundation():
    h,r=base();m=module("ward_gate")
    p=plan(h,r,[(m,16,16,90)])
    assert p[0].shape[1:]==(13,7)
    v=apply_layout(h,r,p,1,1)
    assert v.shape==(384,16,16)
    assert v[0].min()==1 and v[0].max()==1
    assert PALETTE[v[p[0].floor+64,0,0]]=="minecraft:stone"
    assert p[0].fill>0

def test_collision_edge_and_marker():
    h,r=base();m=module("ward_gate")
    with pytest.raises(ValueError,match="collision"):
        plan(h,r,[(m,16,16,0),(m,20,16,90)])
    with pytest.raises(ValueError,match="boundary"):
        plan(h,r,[(m,60,60,0)])
    r[17,17]=3
    with pytest.raises(ValueError,match="marker"):
        plan(h,r,[(m,16,16,0)])

def test_slope_rejected():
    h,r=base();m=module("ward_gate"); h[18,18]=90
    with pytest.raises(ValueError,match="grade"):
        plan(h,r,[(m,16,16,0)])

def test_incremental_add_remove_move_matches_fresh(tmp_path):
    h,r=base();m=module("ward_gate")
    old=plan(h,r,[(m,16,16,0)])
    new=plan(h,r,[(m,32,32,90)])
    c1,s1=compile_chunks(h,r,old,origin=(-2,-2))
    c2,s2=compile_chunks(h,r,new,origin=(-2,-2),previous=c1)
    fresh,s3=compile_chunks(h,r,new,origin=(-2,-2))
    assert c2==fresh and 0<s2["reused"]<16
    assert s1["compiled"]==16 and s3["compiled"]==16
    deleted,s4=compile_chunks(h,r,[],origin=(-2,-2),previous=c2)
    empty,_=compile_chunks(h,r,[],origin=(-2,-2))
    assert deleted==empty
    first=tmp_path/"first";second=tmp_path/"second"
    assert write_chunk_regions(c2,first)==write_chunk_regions(fresh,second)
    assert {x.name:x.read_bytes() for x in first.iterdir()}=={x.name:x.read_bytes() for x in second.iterdir()}
    with pytest.raises(ValueError):write_chunk_regions(fresh,first)

def test_mutated_module_fails_closed():
    h,r=base();m=module("ward_gate");m.scene.voxels[0]=0
    with pytest.raises(ValueError,match="digest"):plan(h,r,[(m,16,16,0)])

def test_auto_placement_deterministic_and_not_over_marker():
    from changan_engine.composition import auto_place
    h,r=base();r[10:13,10:13]=3;m=module("ward_gate")
    a=auto_place(h,r,[(m,4,4,60,60)])
    b=auto_place(h,r,[(m,4,4,60,60)])
    assert a==b
    p=a[0];assert not r[p.z-1:p.z+p.depth+1,p.x-1:p.x+p.width+1].any()
    assert p.cut+p.fill==0

def test_unchanged_columns_and_chunk_cache_checksum():
    h,r=base();m=module("ward_gate");p=plan(h,r,[(m,16,16,90)])
    old,_=compile_chunks(h,r,p)
    faulty=dict(old);k=(0,0);a,b,c=faulty[k];faulty[k]=(a,b,c+b"x")
    replay,stats=compile_chunks(h,r,p,previous=faulty)
    assert replay==old and stats["compiled"]==1
    unchanged=apply_layout(h,r,[],0,0)
    assert np.array_equal(unchanged,apply_layout(h,r,p,0,0))
    assert p[0].cut+p[0].fill>0

def test_marker_and_footprint_access_clearance():
    h,r=base();m=module("ward_gate");r[15,16]=1
    with pytest.raises(ValueError,match="marker"):plan(h,r,[(m,16,16,0)])
    r[15,16]=0;h[15,16]=74
    with pytest.raises(ValueError,match="grade"):plan(h,r,[(m,16,16,0)])

def test_all_rotations_match_original_module():
    h,r=base();m=module("ward_gate")
    from changan_engine.composition import MODULE_MAP
    s=m.scene;original=np.frombuffer(s.voxels,dtype=np.uint8).reshape(s.height,s.length,s.width)
    for angle in (0,90,180,270):
        p=plan(h,r,[(m,16,16,angle)])[0]
        assert np.array_equal(np.frombuffer(p.blocks,dtype=np.uint8).reshape(p.shape),MODULE_MAP[np.rot90(original,-angle//90,axes=(1,2))])
