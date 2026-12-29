from collections import deque
from copy import deepcopy
import pytest
from changan_engine.district_generator import generate_district,compile_tiles
from changan_engine.voxel import AIR
def spec(**kw):
    return dict(dict(classification="D_SYNTHETIC_FIXTURE",seeds=[241,242,243,244],arterial_width=9,ward_overrides={}),**kw)

def test_four_complete_distinct_wards():
    f=generate_district(spec());m=f.manifest;s=f.scene
    assert (s.width,s.height,s.length)==(512,32,512)
    assert len(m["wards"])==4 and m["court_count"]==64 and m["gate_count"]==16
    assert len({w["ward_sha256"] for w in m["wards"]})==4
    assert all(w["interior_unchanged"] for w in m["wards"])
    assert [w["origin"] for w in m["wards"]]==[[0,0],[256,0],[0,256],[256,256]]
    assert not m["historical_ready"] and not m["publishable_geometry"]
    assert all(v is None for v in m["unknown_historical_geometry"].values())

def test_global_connected_paths_and_seams():
    f=generate_district(spec());m=f.manifest;s=f.scene
    centers={tuple(c) for c in m["route_centers"]};start=tuple(m["spawn"][::2])
    seen={start};q=deque([start])
    while q:
        x,z=q.popleft()
        for p in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
            if p in centers and p not in seen:seen.add(p);q.append(p)
    assert seen==centers
    assert len(m["targets"])==80 and all(tuple(t["pos"]) in seen for t in m["targets"])
    for x,z in [(255,128),(256,128),(255,384),(256,384),(128,255),(128,256),(384,255),(384,256)]:
        assert (x,z) in seen
    cols={(x+i,z+j) for x,z in centers for i in (-1,0,1) for j in (-1,0,1)}
    assert len(cols)==m["clearance_columns"]
    for x,z in cols:
        assert s.get(x,0,z)!=AIR and s.get(x,1,z)==s.get(x,2,z)==AIR

def test_tiles_replay_reuse_and_corruption():
    a=generate_district(spec());b=generate_district(spec())
    assert a.manifest==b.manifest and a.scene.voxels==b.scene.voxels
    first,s1=compile_tiles(a);fresh,s2=compile_tiles(b)
    assert s1==s2=={"chunks":1024,"compiled":1024,"reused":0} and first==fresh
    c=generate_district(spec(ward_overrides={"W00":{"P00":999}}))
    delta,s3=compile_tiles(c,first)
    assert delta==compile_tiles(c)[0] and 0<s3["compiled"]<16 and s3["reused"]==1024-s3["compiled"]
    assert all(x<16 and z<16 for (x,z) in delta if delta[x,z]!=first[x,z])
    assert [w["ward_sha256"] for w in a.manifest["wards"][1:]]==[w["ward_sha256"] for w in c.manifest["wards"][1:]]
    bad=deepcopy(first);h,raw=bad[(0,0)];bad[(0,0)]=(h,bytes([255])+raw[1:])
    fixed,metric=compile_tiles(a,bad)
    assert fixed==first and metric["compiled"]==1

@pytest.mark.parametrize("kw",[dict(seeds=[1,2,3]),dict(seeds=[1,2,3,3]),dict(seeds=[1,2,3,True]),dict(arterial_width=4),dict(arterial_width=33),dict(classification="HISTORICAL"),dict(ward_overrides={"W99":{"P00":1}}),dict(ward_overrides={"W00":{"P99":1}})])
def test_invalid_parameters(kw):
    with pytest.raises(ValueError):generate_district(spec(**kw))

def test_serialized_chunk_cache_verified_and_coordinate_bound():
    from changan_engine.district_generator import compile_anvil_tiles
    import hashlib
    raw=bytes([2])*256+bytes(31*256);h=hashlib.sha256(raw).hexdigest()
    tiles={(0,0):(h,raw),(1,0):(h,raw)}
    a,m=compile_anvil_tiles(tiles)
    assert m=={"chunks":2,"compiled":2,"reused":0} and a[0,0][0]!=a[1,0][0]
    assert a[0,0][2]!=a[1,0][2]
    b,m=compile_anvil_tiles(tiles,a)
    assert a==b and m["reused"]==2
    old=deepcopy(a);fp,sha,blob=old[0,0];old[0,0]=(fp,sha,blob+b'x')
    c,m=compile_anvil_tiles(tiles,old)
    assert c==a and m["compiled"]==1
    with pytest.raises(ValueError):compile_anvil_tiles({(0,0):(h,raw[:-1])})
