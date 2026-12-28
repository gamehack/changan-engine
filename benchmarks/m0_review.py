"""P6 independently re-read the frozen M0 artifacts and exact P5 revision."""
from pathlib import Path
import argparse
import hashlib
import json
from collections import Counter
from statistics import median
from changan_engine.incremental import assemble,verify_manifest,digest
from changan_engine.voxel import AIR,ROAD,WALL,STONE,TILE

def inspect(first,second,replay,benchmark):
    s,b=verify_manifest(first)
    v,d=verify_manifest(second)
    _,r=verify_manifest(replay)
    assert b["size"]==d["size"]=={"x":256,"y":32,"z":256}
    assert d==r
    a,z=assemble(first),assemble(second)
    assert s.courtyards[1:]==v.courtyards[1:]
    c=v.courtyards[0]
    footprint=(c.center_x-c.width//2,c.center_x+c.width//2,c.center_z-c.depth//2,c.center_z+c.depth//2)
    changed=Counter()
    for i,(old,new) in enumerate(zip(a.voxels,z.voxels)):
        if old==new: continue
        x=i%z.width
        y=i//(z.width*z.length)
        k=(i//z.width)%z.length
        assert footprint[0]<=x<footprint[1] and footprint[2]<=k<footprint[3]
        assert {old,new}=={AIR,TILE}
        changed[f"{old}->{new}"]+=1
    assert changed
    # Independently survey the two street cross-sections and four wall gaps.
    center=128
    roads=[[x for x in range(256) if z.get(x,4,40)==ROAD],
           [k for k in range(256) if z.get(40,4,k)==ROAD]]
    assert roads==[list(range(122,134))]*2
    for x in range(122,134):
        for j in (24,25,26,229,230,231):
            assert z.get(x,6,j)==AIR and z.get(j,6,x)==AIR
    for j in (24,25,26,229,230,231):
        assert z.get(40,6,j)==WALL and z.get(j,6,40)==WALL
    bounds=[]
    for c in v.courtyards:
        x0,x1=c.center_x-c.width//2,c.center_x+c.width//2
        z0,z1=c.center_z-c.depth//2,c.center_z+c.depth//2
        assert (x1-x0,z1-z0)==(56,56)
        for k in range(z0,z1):
            for x in range(x0,x1):
                assert z.get(x,5,k)==STONE
        for u0,u1,w0,w1 in bounds:
            assert x1<=u0 or u1<=x0 or z1<=w0 or w1<=z0
        bounds.append((x0,x1,z0,z1))
    assert z.get(128,4,128)==ROAD and z.get(128,5,128)==AIR
    report=json.loads(benchmark.read_text(encoding="utf-8"))
    metrics={}
    for size in (256,1024):
        rows=report["rows"]
        cold=[x for x in rows if x["size"]==size and x["mode"]=="cold"]
        delta=[x for x in rows if x["size"]==size and x["mode"]=="delta"]
        assert len(cold)==len(delta)==3
        assert all(i["built_tiles"]==4 for i in delta)
        metrics[str(size)]={"cold_s":median(i["seconds"] for i in cold),"delta_s":median(i["seconds"] for i in delta),
                           "delta_reused":delta[0]["reused_tiles"],"delta_peak_rss_bytes":median(i["peak_rss_bytes"] for i in delta)}
    return {"classification":"D_SYNTHETIC_FIXTURE","fixture_size":d["size"],"road_widths_blocks":[len(x) for x in roads],
            "four_gates_pass":True,"wall_thickness_blocks":3,"compound_bounds":bounds,
            "no_compound_overlap":True,"spawn_floor_clear":True,"changed_material_counts":dict(changed),
            "unchanged_outside_target":True,"cold_replay_manifest_equal":True,"final_voxel_sha256":z.sha256(),
            "benchmark_previous_measured_medians":metrics}

def main():
    p=argparse.ArgumentParser()
    for n in ("first","second","replay","benchmark","output"):
        p.add_argument("--"+n,type=Path,required=True)
    args=p.parse_args()
    result=inspect(args.first,args.second,args.replay,args.benchmark)
    with args.output.open("x",encoding="utf-8",newline="\n") as out: json.dump(result,out,indent=2);out.write("\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":main()
