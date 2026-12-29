import numpy as np
import pytest
from test_modules import module
from changan_engine.composition import plan,compile_chunks,apply_layout,PALETTE
from changan_engine.roads import route_network

def terrain():
    h=np.full((64,64),70,dtype=np.int16)
    r=np.zeros_like(h,dtype=np.uint8)
    return h,r

def test_two_gate_faces_connected_with_three_wide_approach():
    h,r=terrain();m=module("ward_gate")
    p=plan(h,r,[(m,24,24,0)])[0]
    n=route_network(h,r,[p],(10,10),{p.id:("north","south")})
    assert len(n.entrances)==2
    assert {e.face for e in n.entrances}=={"north","south"}
    for e in n.entrances:
        assert e.path[0]==(10,10) and e.path[-1]==e.port
        x,z=e.port
        assert n.mask[z-1:z+2,x-1:x+2].all()
        assert all(abs(a[0]-b[0])+abs(a[1]-b[1])==1 for a,b in zip(e.path,e.path[1:]))
        assert len(e.apron)==3
    assert not n.mask[p.z:p.z+p.depth,p.x:p.x+p.width].any()

def test_marker_barrier_route_around_preserve_and_determinism():
    h,r=terrain();r[0:42,30]=3;m=module("ward_gate")
    p=plan(h,r,[(m,43,10,0)])[0]
    n=route_network(h,r,[p],(10,10),{p.id:("north",)})
    assert not n.mask[r>0].any()
    assert max(z for x,z in n.entrances[0].path)>=43
    n2=route_network(h,r,[p],(10,10),{p.id:("north",)})
    assert n.entrances==n2.entrances and np.array_equal(n.mask,n2.mask)
    r[:,30]=3
    with pytest.raises(ValueError,match="reachable"):route_network(h,r,[p],(10,10),{p.id:("north",)})

def test_steep_cliff_is_not_routed_across():
    h,r=terrain();h[:,32:]=75;m=module("ward_gate")
    p=plan(h,r,[(m,44,20,0)])[0]
    with pytest.raises(ValueError,match="reachable"):route_network(h,r,[p],(10,10),{p.id:("north",)})

def test_rotated_gate_use_actual_opening_and_block_invalid_face():
    h,r=terrain();m=module("ward_gate");p=plan(h,r,[(m,24,24,90)])[0]
    n=route_network(h,r,[p],(10,10),{p.id:("west","east")})
    assert {e.face for e in n.entrances}=={"west","east"}
    with pytest.raises(ValueError,match="reachable"):route_network(h,r,[p],(10,10),{p.id:("north",)})

def test_roads_surface_only_and_incremental_remove():
    h,r=terrain();p=plan(h,r,[(module("ward_gate"),24,24,0)])
    n=route_network(h,r,p,(10,10),{p[0].id:("south",)})
    old,_=compile_chunks(h,r,p)
    new,stats=compile_chunks(h,r,p,previous=old,roads=n.mask)
    full,_=compile_chunks(h,r,p,roads=n.mask)
    assert new==full and 0<stats["reused"]<16
    restored,_=compile_chunks(h,r,p,previous=new)
    assert restored==old
    for cz,cx in np.ndindex(4,4):
        orig=apply_layout(h,r,p,cx,cz)
        actual=apply_layout(h,r,p,cx,cz,roads=n.mask)
        mask=n.mask[cz*16:cz*16+16,cx*16:cx*16+16]
        assert (orig!=actual).sum()==mask.sum()
        assert np.array_equal(orig[:,~mask],actual[:,~mask])
        assert np.all(actual[134,mask]==PALETTE.index("minecraft:gravel"))

def test_compiler_rejects_protected_road_or_building():
    h,r=terrain();p=plan(h,r,[(module("ward_gate"),24,24,0)])
    mask=np.zeros(h.shape,dtype=bool);mask[25,25]=True
    with pytest.raises(ValueError,match="road"):compile_chunks(h,r,p,roads=mask)
    mask[25,25]=False;mask[5,5]=True;r[5,5]=1
    with pytest.raises(ValueError,match="road"):compile_chunks(h,r,p,roads=mask)

def test_invalid_endpoint_or_unlisted_request():
    h,r=terrain();p=plan(h,r,[(module("ward_gate"),24,24,0)])
    with pytest.raises(ValueError,match="root"):route_network(h,r,p,(0,0))
    with pytest.raises(ValueError,match="Unknown"):route_network(h,r,p,(10,10),{"missing":("north",)})

def test_assembly_paired_gate_faces_share_open_lane_full_depth():
    from changan_engine.modules import compose_wall_gate
    h=np.full((128,128),70,dtype=np.int16);r=np.zeros_like(h,dtype=np.uint8)
    p=plan(h,r,[(compose_wall_gate(module("ward_wall"),module("ward_gate")),8,48,0)])[0]
    net=route_network(h,r,[p],(64,24),{p.id:("north","south")})
    a,b=net.entrances
    assert a.edge[0]==b.edge[0]
    center=a.edge[0]
    vox=np.frombuffer(p.blocks,dtype=np.uint8).reshape(p.shape)
    assert not vox[1:3,:,center-p.x-1:center-p.x+2].any()
    assert len(a.inside)==3*p.depth

def test_direct_road_render_cannot_overwrite_marker():
    h,r=terrain();r[5,5]=1;mask=np.zeros(h.shape,dtype=bool);mask[5,5]=True
    with pytest.raises(ValueError,match="road"):apply_layout(h,r,[],0,0,roads=mask)
