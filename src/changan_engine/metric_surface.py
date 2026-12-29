"""One-metre surface compiler for independent private procedural reservations."""
from functools import lru_cache
from pathlib import Path
import hashlib,json,os,tempfile
import numpy as np
from .composition import PALETTE,_encode,write_chunk_regions
from .schematic import _int

GRASS=PALETTE.index("minecraft:grass_block")
ROAD=PALETTE.index("minecraft:gravel")
OUTLINE=PALETTE.index("minecraft:packed_mud")

def _validated(d):
    if d.get("classification")!="PRIVATE_PROCEDURAL_LAYOUT_CANDIDATE" or d.get("historical_ready") is not False or d.get("origin") is not None:
        raise ValueError("Only local unapproved candidate accepted")
    if d.get("publishable_geometry") is not False:raise ValueError("Unapproved source required")
    return d["bounds"]

def region_positions(d):
    x,z,X,Z=_validated(d)
    return [(i,j) for j in range(z//512,(Z-1)//512+1) for i in range(x//512,(X-1)//512+1)]

def surface_region(d,rx,rz):
    x,z,X,Z=_validated(d);ox,oz=rx*512,rz*512
    a=np.full((512,512),GRASS,dtype=np.uint8)
    def paint(rect,value):
        u,v,U,V=rect;u,U=max(u-ox,0),min(U-ox,512);v,V=max(v-oz,0),min(V-oz,512)
        if u<U and v<V:a[v:V,u:U]=value
    paint((x,z,X,Z),ROAD);paint(d["north_reservation"],GRASS)
    for p in d["plots"]:
        b=p["reservation"];paint(b,GRASS)
        if p["withheld"]:continue
        u,v,U,V=b
        paint((u,v,U,v+1),OUTLINE);paint((u,V-1,U,V),OUTLINE)
        paint((u,v,u+1,V),OUTLINE);paint((U-1,v,U,V),OUTLINE)
    return a

@lru_cache(maxsize=512)
def _template(floor):
    v=np.zeros((384,16,16),dtype=np.uint8);v[0]=1;v[1:129]=2;v[129:132]=3
    v[132]=np.frombuffer(floor,np.uint8).reshape(16,16)
    raw=_encode(0,0,v);x,z=_int("xPos",0),_int("zPos",0)
    if raw.count(x)!=1 or raw.count(z)!=1:raise ValueError("Coordinate tag ambiguity")
    return raw

def encode_surface(cx,cz,floor):
    if floor.shape!=(16,16) or floor.dtype!=np.uint8 or not np.isin(floor,[GRASS,ROAD,OUTLINE]).all():
        raise ValueError("Invalid surface palette")
    raw=_template(floor.tobytes())
    return raw.replace(_int("xPos",0),_int("xPos",cx),1).replace(_int("zPos",0),_int("zPos",cz),1)

def export_surface(d,destination,positions=None,on_region=None):
    x,z,X,Z=_validated(d);all_regions=region_positions(d)
    selected=all_regions if positions is None else list(positions)
    if not selected or len(set(selected))!=len(selected) or not set(selected)<=set(all_regions):raise ValueError("Invalid selected regions")
    dest=Path(destination).resolve()
    if dest.exists():raise ValueError("Choose a new candidate output")
    dest.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix="."+dest.name+".incomplete-",dir=dest.parent))
    region_dir=stage/"region";region_dir.mkdir()
    regions={};count=0
    for rx,rz in selected:
        a=surface_region(d,rx,rz);chunks={}
        for cz in range(max(rz*32,z//16),min(rz*32+32,(Z-1)//16+1)):
            for cx in range(max(rx*32,x//16),min(rx*32+32,(X-1)//16+1)):
                u,v=(cx-rx*32)*16,(cz-rz*32)*16
                floor=a[v:v+16,u:u+16]
                raw=encode_surface(cx,cz,floor);sha=hashlib.sha256(raw).hexdigest()
                chunks[cx,cz]=(sha,sha,raw)
        scratch=stage/"scratch";hashes=write_chunk_regions(chunks,scratch)
        name=f"r.{rx}.{rz}.mca"
        if set(hashes)!={name}:raise ValueError("Region mismatch")
        os.rename(scratch/name,region_dir/name);scratch.rmdir()
        path=region_dir/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=hashes[name]:raise ValueError("region digest mismatch")
        regions[name]={"chunks":len(chunks),"sha256":hashes[name],"size":path.stat().st_size}
        count+=len(chunks)
        if on_region:on_region(rx,rz,regions[name])
    full=set(selected)==set(all_regions)
    expected=((X-1)//16-x//16+1)*((Z-1)//16-z//16+1)
    if full and count!=expected:raise ValueError("Incomplete whole city")
    m={"classification":"PRIVATE_METRIC_SURFACE_CANDIDATE","historical_ready":False,"publishable_geometry":False,
       "origin":None,"full_extent":full,"bounds":d["bounds"],"floor_y":68,"chunks":count,"regions":regions,
       "expected_full_chunks":expected,"surface_template_cache":_template.cache_info()._asdict()}
    (stage/"manifest.json").write_text(json.dumps(m,indent=2),encoding="utf-8")
    if dest.exists():raise ValueError("Destination appeared")
    os.rename(stage,dest)
    return m
