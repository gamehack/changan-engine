"""M3.2 synthetic four-ward city district, local grid only."""
from collections import deque
from copy import deepcopy
from dataclasses import dataclass
import hashlib
from .history import keys,check
from .architecture import SYNTHETIC
from .ward_generator import generate_ward
from .modules import _paste
from .voxel import VoxelScene,AIR,GRASS,ROAD

@dataclass(frozen=True)
class District:
    scene: VoxelScene
    manifest: dict

def generate_district(spec):
    keys(spec,("classification","seeds","arterial_width","ward_overrides"))
    check(spec["classification"]==SYNTHETIC,"Only synthetic district")
    seeds=spec["seeds"];width=spec["arterial_width"];over=spec["ward_overrides"]
    ids={"W00","W01","W10","W11"}
    check(type(seeds) in (tuple,list) and len(seeds)==4 and all(type(v) is int and 0<=v<2**32 for v in seeds) and len(set(seeds))==4,"Four distinct seeds required")
    check(type(width) is int and 5<=width<=11 and width%2==1,"Invalid arterial width")
    check(type(over) is dict and set(over)<=ids,"Invalid ward overrides")
    s=VoxelScene.empty(512,32,512)
    centers=set();targets=[];wards=[];protected=[]
    def shift(p,ox,oz):return [p[0]+ox,p[1]+oz]
    def lane(a,b):
        x,z=a;X,Z=b
        check(x==X or z==Z,"Noncardinal street connection")
        centers.update((xx,z) for xx in range(min(x,X),max(x,X)+1)) if z==Z else centers.update((x,zz) for zz in range(min(z,Z),max(z,Z)+1))
    for i in range(2):
        for j in range(2):
            label=f"W{i}{j}";ox,oz=j*256,i*256
            ws=dict(classification=SYNTHETIC,size=224,grid=4,street_width=5,wall_height=4,seed=seeds[2*i+j],plot_overrides=over.get(label,{}))
            w=generate_ward(ws);m=w.manifest;_paste(s,w.scene,ox,oz)
            lo,hi=m["ward_bounds"];protected.append((ox+lo,oz+lo,ox+hi,oz+hi,w.scene.extract(lo,lo,hi-lo,hi-lo).sha256()))
            centers.update(tuple(shift(p,ox,oz)) for p in m["route_centers"])
            for c in m["courts"]:targets.append(dict(ward=label,id=c["id"],kind="court",pos=shift(c["interior_target"],ox,oz)))
            connectors=[]
            for g in m["gates"]:
                a=shift(g["outside"],ox,oz);x,z=a;side=g["side"]
                if side=="north":b=[x,7 if i==0 else 256]
                elif side=="south":b=[x,256 if i==0 else 504]
                elif side=="west":b=[7 if j==0 else 256,z]
                else:b=[256 if j==0 else 504,z]
                lane(a,b);targets.append(dict(ward=label,id=side,kind="gate",pos=a))
                connectors.append(dict(side=side,gate=a,arterial=b))
            wards.append(dict(id=label,origin=[ox,oz],ward_sha256=m["scene_sha256"],spec=ws,box=[ox+lo,oz+lo,ox+hi,oz+hi],
                              court_count=m["court_count"],gate_count=len(m["gates"]),connectors=connectors))
    r=width//2
    # Three north/south and three east/west shared urban roads, ring and cross.
    for center in (7,256,504):
        s.fill(center-r,center+r+1,0,1,7-r,504+r+1,ROAD)
        s.fill(7-r,504+r+1,0,1,center-r,center+r+1,ROAD)
        lane((center,7),(center,504));lane((7,center),(504,center))
    cols={(x+i,z+j) for x,z in centers for i in (-1,0,1) for j in (-1,0,1)}
    for x,z in cols:
        check(0<=x<512 and 0<=z<512 and s.get(x,0,z)!=AIR and s.get(x,1,z)==s.get(x,2,z)==AIR,"Blocked district route")
        if s.get(x,0,z)==GRASS:s.put(x,0,z,ROAD)
    for w,(x,z,X,Z,digest) in zip(wards,protected):
        check(s.extract(x,z,X-x,Z-z).sha256()==digest,"City network modified protected ward")
        w["interior_unchanged"]=True;w["protected_sha256"]=digest
    root=(256,256);seen={root};q=deque([root])
    while q:
        x,z=q.popleft()
        for p in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
            if p in centers and p not in seen:seen.add(p);q.append(p)
    check(seen==centers and all(tuple(t["pos"]) in seen for t in targets),"Disconnected district")
    unknown={k:None for k in ("absolute_origin","historical_ward_count","historical_ward_dimensions","historical_road_geometry","historical_gate_positions","historic_building_layout","historical_elevation","exact_750_ce_phase")}
    m=dict(schema="changan-district-prototype-v1",classification=SYNTHETIC,explicit_spec=deepcopy(spec),wards=wards,
           court_count=sum(w["court_count"] for w in wards),gate_count=sum(w["gate_count"] for w in wards),
           arterial_centers=[7,256,504],route_centers=[list(p) for p in sorted(centers)],targets=targets,
           clearance_columns=len(cols),spawn=[256,1,256],historical_ready=False,publishable_geometry=False,origin_approved=False,
           unknown_historical_geometry=unknown,scene_sha256=s.sha256(),histogram=s.histogram())
    return District(s,m)

def compile_tiles(district,previous=None):
    """Checksum-verified local semantic 16x32x16 tiles.

    The raw extraction/hashing is still performed for each tile; downstream
    chunk serialization can reuse verified unchanged entries.
    """
    s=district.scene;check(s.sha256()==district.manifest["scene_sha256"],"Scene digest mismatch")
    check((s.width,s.height,s.length)==(512,32,512),"Unexpected district dimensions")
    old=previous or {};out={};reused=0
    for z in range(0,512,16):
        for x in range(0,512,16):
            k=(x//16,z//16);raw=bytes(s.extract(x,z,16,16).voxels);h=hashlib.sha256(raw).hexdigest()
            e=old.get(k)
            if e and e[0]==h and hashlib.sha256(e[1]).hexdigest()==h:
                out[k]=e;reused+=1
            else:out[k]=(h,raw)
    return out,dict(chunks=len(out),compiled=len(out)-reused,reused=reused)

def compile_anvil_tiles(tiles,previous=None):
    """Encode local semantic tiles as real full-height Anvil chunks.

    Fixed independent flat foundation below y=68. All cached identities
    include global chunk coordinate, encoder/foundation version and semantics.
    """
    import struct
    import numpy as np
    from .composition import _encode,MODULE_MAP
    old=previous or {};out={};reused=0
    for k,(h,raw) in sorted(tiles.items()):
        check(type(k) is tuple and len(k)==2 and all(type(v) is int and 0<=v<2048 for v in k),"Invalid local chunk coordinate")
        check(type(raw) is bytes and len(raw)==8192 and hashlib.sha256(raw).hexdigest()==h,"Invalid semantic tile digest")
        a=np.frombuffer(raw,dtype=np.uint8).reshape(32,16,16)
        check(a.max()<len(MODULE_MAP) and np.all(a[0]!=AIR),"Invalid semantic palette or floor")
        fp=hashlib.sha256(b'M32-Y68-v1'+struct.pack('>ii',*k)+bytes.fromhex(h)).hexdigest()
        entry=old.get(k)
        if entry and entry[0]==fp and hashlib.sha256(entry[2]).hexdigest()==entry[1]:
            out[k]=entry;reused+=1;continue
        v=np.zeros((384,16,16),dtype=np.uint8)
        v[0]=1;v[1:129]=2;v[129:132]=3;v[132:164]=MODULE_MAP[a]
        encoded=_encode(*k,v);out[k]=(fp,hashlib.sha256(encoded).hexdigest(),encoded)
    return out,dict(chunks=len(out),compiled=len(out)-reused,reused=reused)
