from collections import deque
from copy import deepcopy
import pytest
from changan_engine.ward_generator import generate_ward
from changan_engine.voxel import AIR,ROAD,WALL,STONE,GATE

def spec(**kw):
    return dict(dict(classification="D_SYNTHETIC_FIXTURE",size=224,grid=4,street_width=5,wall_height=4,seed=241,plot_overrides={}),**kw)

def test_full_ward_structures_and_enclosed_boundary():
    f=generate_ward(spec());m=f.manifest;s=f.scene
    assert (s.width,s.height,s.length)==(256,32,256)
    assert len(m["courts"])==16 and len(m["gates"])==4
    assert m["historical_ready"] is False and m["publishable_geometry"] is False
    assert all(v is None for v in m["unknown_historical_geometry"].values())
    lo,hi=m["ward_bounds"]
    for x in range(lo,hi):
        for z in (lo,hi-1):
            assert (s.get(x,1,z)==AIR)==(abs(x-128)<=2)
    for z in range(lo,hi):
        for x in (lo,hi-1):
            assert (s.get(x,1,z)==AIR)==(abs(z-128)<=2)
    for i,c in enumerate(m["courts"]):
        x,z,X,Z=c["box"];a,b,A,B=c["plot"]
        assert a<=x<X<=A and b<=z<Z<=B
        for q in m["courts"][:i]:
            x2,z2,X2,Z2=q["box"]
            assert X<=x2 or X2<=x or Z<=z2 or Z2<=z
    assert len({c["module_sha256"] for c in m["courts"]})>=4

def test_every_court_and_gate_reachable_three_wide():
    f=generate_ward(spec());m=f.manifest;s=f.scene
    centers={tuple(p) for p in m["route_centers"]}
    start=tuple(m["spawn"][::2]);assert start in centers
    visited={start};q=deque([start])
    while q:
        x,z=q.popleft()
        for p in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
            if p in centers and p not in visited:visited.add(p);q.append(p)
    assert visited==centers
    for c in m["courts"]:
        assert tuple(c["entrance"]) in visited and tuple(c["interior_target"]) in visited
    for g in m["gates"]:
        assert tuple(g["outside"]) in visited and tuple(g["inside"]) in visited
        for x,z in g["lane"]:assert (x,z) in visited
    cols={(x+i,z+j) for x,z in centers for i in (-1,0,1) for j in (-1,0,1)}
    assert len(cols)==m["clearance_columns"]
    for x,z in cols:
        assert s.get(x,0,z)!=AIR and s.get(x,1,z)==s.get(x,2,z)==AIR

def test_seed_replay_and_incremental_plot_override_only():
    a=generate_ward(spec());b=generate_ward(spec())
    assert a.manifest==b.manifest and a.scene.voxels==b.scene.voxels
    c=generate_ward(spec(plot_overrides={"P00":999}))
    changed=[x["id"] for x,y in zip(a.manifest["courts"],c.manifest["courts"]) if x["module_sha256"]!=y["module_sha256"]]
    assert changed==["P00"]
    edits=[(x,z) for z in range(0,256,16) for x in range(0,256,16) if a.scene.extract(x,z,16,16).voxels!=c.scene.extract(x,z,16,16).voxels]
    assert 0<len(edits)<16
    assert a.manifest["gates"]==c.manifest["gates"]
    assert generate_ward(spec(grid=2)).manifest["court_count"]==4

@pytest.mark.parametrize("kw",[dict(size=221),dict(size=120),dict(grid=3),dict(street_width=4),dict(street_width=19),dict(seed=True),dict(wall_height=0),dict(classification="HISTORICAL"),dict(plot_overrides={"P99":2}),dict(plot_overrides={"P00":True}),dict(size=192,street_width=9)])
def test_invalid_specs_fail_closed(kw):
    with pytest.raises(ValueError):generate_ward(spec(**kw))
