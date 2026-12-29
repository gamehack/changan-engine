from copy import deepcopy
import pytest
from test_court_topology import evidence,IDS,spec
from test_court_fixture import spec as hall
from changan_engine.walkable_court_block import build_walkable_block
from changan_engine.voxel import AIR,ROAD,STONE,WALL

def inputs():
    return evidence(),IDS,[spec(),spec(15,20,13,8)],"DA",[hall(),dict(hall(),hall_width=11,hall_depth=7,wall_height=3)],{"L2":5,"L1":9}

def test_two_courts_join_single_wall_and_keep_dimensions():
    f=build_walkable_block(*inputs());m=f.manifest;s=f.scene
    assert m["historical_ready"] is False and not m["publishable_geometry"]
    assert all(v is None for v in m["unknown_historical_geometry"].values())
    a,b=m["courts"];x,z,X,Z=a["box"];y,t,Y,T=b["box"]
    assert [X-x,Z-z]==[17,19] and [Y-y,T-t]==[24,22]
    assert X==y
    lo,hi=max(z,t),min(Z,T)
    for zz in range(lo,hi):
        assert s.get(X,1,zz)==WALL and s.get(X-1,1,zz)==AIR
    assert m["shared_contact_length"]==hi-lo and m["shared_wall_is_synthetic"]

def test_every_route_has_three_wide_clearance_and_joins_spawn():
    f=build_walkable_block(*inputs());m=f.manifest;s=f.scene
    assert (s.width,s.height,s.length)==(256,32,256)
    assert set(m["paths"])=={"L1_north","L1_south","L2_north","L2_south","court1","court2"}
    for route in m["paths"].values():
        assert route[0]==m["spawn"][::2]
        assert all(abs(a[0]-b[0])+abs(a[1]-b[1])==1 for a,b in zip(route,route[1:]))
        for x,z in route:
            for dz in (-1,0,1):
                for dx in (-1,0,1):
                    assert s.get(x+dx,0,z+dz)!=AIR
                    assert s.get(x+dx,1,z+dz)==s.get(x+dx,2,z+dz)==AIR
    for c in m["courts"]:
        x,z,X,Z=c["box"];gx,gz=c["entrance"]
        assert m["paths"][c["label"]][-1]==c["interior_target"]
        assert [gx,gz] in m["paths"][c["label"]]
        for dx in (-1,0,1):
            assert s.get(gx+dx,0,gz)==STONE and s.get(gx+dx,1,gz)==AIR
    assert m["street_widths"]=={"L2":5,"L1":9}

def test_reproducible_and_other_layout():
    a=build_walkable_block(*inputs());b=build_walkable_block(*inputs())
    assert a.manifest==b.manifest and a.scene.voxels==b.scene.voxels
    args=list(inputs());args[3]="DB";args[4]=[hall(),dict(hall(),hall_width=7,hall_depth=5)]
    with pytest.raises(ValueError,match="exceeds envelope"):build_walkable_block(*args)
    args[2]=[spec(),spec(15,20,14,8)]
    c=build_walkable_block(*args)
    assert c.scene.sha256()!=a.scene.sha256()

@pytest.mark.parametrize("case",["unknown_layout","east_opening","double_wall","historical","wide_street","even_street","missing_street","invalid_hall"])
def test_fail_closed(case):
    args=list(inputs())
    if case=="unknown_layout":args[3]="C"
    elif case=="east_opening":args[4][0]["opening_side"]="east"
    elif case=="double_wall":args[4][1]["wall_thickness"]=2
    elif case=="historical":args[4][0]["classification"]="HISTORICAL"
    elif case=="wide_street":args[5]["L2"]=17
    elif case=="even_street":args[5]["L1"]=4
    elif case=="missing_street":del args[5]["L1"]
    elif case=="invalid_hall":args[4][0]["hall_depth"]=17
    with pytest.raises(ValueError):build_walkable_block(*args)
