"""Streaming synthetic city: one ward volume, one encoded region at a time."""
from collections import deque
import hashlib
from .architecture import SYNTHETIC
from .history import check,keys
from .ward_generator import generate_ward
from .district_generator import compile_anvil_tiles
from .voxel import AIR,GRASS,ROAD

def _validate(spec):
    keys(spec,("classification","rows","cols","seed_base","arterial_width","ward_overrides"))
    check(spec["classification"]==SYNTHETIC,"Only synthetic city")
    rows,cols,seed,width=(spec[k] for k in ("rows","cols","seed_base","arterial_width"))
    check(all(type(v) is int for v in (rows,cols,seed,width)) and 1<=rows<=12 and 1<=cols<=12 and
          0<=seed<=2**32-rows*cols and 5<=width<=11 and width%2==1,"Invalid city dimensions")
    overrides=spec["ward_overrides"];ids={f"W{i:02}{j:02}" if i>9 or j>9 else f"W{i}{j}" for i in range(rows) for j in range(cols)}
    check(type(overrides) is dict and set(overrides)<=ids,"Invalid ward override")
    return rows,cols

def _id(i,j):return f"W{i:02}{j:02}" if i>9 or j>9 else f"W{i}{j}"

def region_positions(spec):
    rows,cols=_validate(spec)
    return [(x,z) for z in range((rows+1)//2) for x in range((cols+1)//2)]

def make_ward_tile(spec,i,j):
    rows,cols=_validate(spec)
    check(type(i) is int and type(j) is int and 0<=i<rows and 0<=j<cols,"Invalid ward location")
    label=_id(i,j);seed=spec["seed_base"]+i*cols+j
    w=generate_ward(dict(classification=SYNTHETIC,size=224,grid=4,street_width=5,wall_height=4,
                         seed=seed,plot_overrides=spec["ward_overrides"].get(label,{})))
    s=w.scene;m=w.manifest;before=s.extract(16,16,224,224).sha256()
    r=spec["arterial_width"]//2
    left=7 if j==0 else 0;right=248 if j==cols-1 else 256
    north=7 if i==0 else 0;south=248 if i==rows-1 else 256
    centers={tuple(p) for p in m["route_centers"]}
    def lane(a,b):
        x,z=a;X,Z=b;check(x==X or z==Z,"Noncardinal seam lane")
        centers.update((xx,z) for xx in range(min(x,X),max(x,X)+1)) if z==Z else centers.update((x,zz) for zz in range(min(z,Z),max(z,Z)+1))
    for x in (left,right):
        s.fill(max(0,x-r),min(256,x+r+1),0,1,max(0,north-r),min(256,south+r+1),ROAD)
        lane((min(x,255),north),(min(x,255),min(south,255)))
    for z in (north,south):
        s.fill(max(0,left-r),min(256,right+r+1),0,1,max(0,z-r),min(256,z+r+1),ROAD)
        lane((left,min(z,255)),(min(right,255),min(z,255)))
    targets=[dict(id=c["id"],kind="court",pos=c["interior_target"]) for c in m["courts"]]
    for g in m["gates"]:
        x,z=g["outside"];side=g["side"]
        to={"north":(x,north),"south":(x,min(south,255)),"west":(left,z),"east":(min(right,255),z)}[side]
        lane((x,z),to);targets.append(dict(id=side,kind="gate",pos=[x,z]))
    cols_needed={(x+a,z+b) for x,z in centers for a in (-1,0,1) for b in (-1,0,1)}
    halo=set();local=0
    for x,z in cols_needed:
        if 0<=x<256 and 0<=z<256:
            check(s.get(x,0,z)!=AIR and s.get(x,1,z)==s.get(x,2,z)==AIR,"Blocked local route")
            if s.get(x,0,z)==GRASS:s.put(x,0,z,ROAD)
            local+=1
        else:
            gx,gz=j*256+x,i*256+z
            check(0<=gx<cols*256 and 0<=gz<rows*256,"Route beyond city boundary")
            halo.add((gx,gz))
    root=(128,128);seen={root};q=deque([root])
    while q:
        x,z=q.popleft()
        for p in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
            if p in centers and p not in seen:seen.add(p);q.append(p)
    check(seen==centers and all(tuple(t["pos"]) in seen for t in targets),"Disconnected local routes")
    check(s.extract(16,16,224,224).sha256()==before,"Protected ward changed")
    edge={(x,z) for x in range(256) for z in (0,255)}|{(x,z) for z in range(256) for x in (0,255)}
    clear=[list((x,z)) for x,z in sorted(edge) if s.get(x,0,z)!=AIR and s.get(x,1,z)==s.get(x,2,z)==AIR]
    audit=dict(id=label,seed=seed,origin=[j*256,i*256],court_count=16,gate_count=4,protected_unchanged=True,
               protected_sha256=before,tile_sha256=s.sha256(),route_center_count=len(centers),
               local_clearance_columns=local,edge_clear=clear,edge_centers=[list(p) for p in sorted(centers&edge)],
               halo_requirements=[list(p) for p in sorted(halo)],targets=targets,locally_connected=True,
               historical_ready=False,publishable_geometry=False)
    return s,audit

def audit_seams(spec,audits):
    rows,cols=_validate(spec)
    check(set(audits)=={(i,j) for i in range(rows) for j in range(cols)},"Incomplete city audit")
    edge={k:{tuple(p) for p in a["edge_clear"]} for k,a in audits.items()}
    cent={k:{tuple(p) for p in a["edge_centers"]} for k,a in audits.items()}
    halos=set();pairs=0;crossings=0
    for (i,j),a in audits.items():
        check(a["locally_connected"] and a["protected_unchanged"],"Incomplete local audit")
        for x,z in a["halo_requirements"]:
            key=(z//256,x//256);check(key in edge and (x%256,z%256) in edge[key],"Blocked cross-tile halo")
            halos.add((x,z))
        if j+1<cols:
            shared={z for x,z in cent[i,j] if x==255}&{z for x,z in cent[i,j+1] if x==0}
            check(shared,"No east/west seam crossing");pairs+=1;crossings+=len(shared)
        if i+1<rows:
            shared={x for x,z in cent[i,j] if z==255}&{x for x,z in cent[i+1,j] if z==0}
            check(shared,"No north/south seam crossing");pairs+=1;crossings+=len(shared)
    # Every local graph is connected, and all grid-neighbor pairs have an
    # actual cardinal edge with halo clearance: the global graph is connected.
    return dict(ward_count=rows*cols,adjacent_pairs=pairs,seam_crossings=crossings,
                verified_halo_columns=len(halos),reachable_targets=sum(len(a["targets"]) for a in audits.values()),
                route_centers=sum(a["route_center_count"] for a in audits.values()),
                clearance_columns=sum(a["local_clearance_columns"] for a in audits.values()))

def compile_region(spec,rx,rz,previous=None,on_tile=None):
    rows,cols=_validate(spec)
    check((rx,rz) in region_positions(spec),"Invalid region")
    out={};audits={};encoded=reused=0
    for i in range(rz*2,min(rz*2+2,rows)):
        for j in range(rx*2,min(rx*2+2,cols)):
            s,a=make_ward_tile(spec,i,j);audits[i,j]=a
            if on_tile:on_tile(i,j,s,a)
            tiles={}
            for z in range(0,256,16):
                for x in range(0,256,16):
                    raw=bytes(s.extract(x,z,16,16).voxels);tiles[j*16+x//16,i*16+z//16]=(hashlib.sha256(raw).hexdigest(),raw)
            batch,stat=compile_anvil_tiles(tiles,previous)
            out.update(batch);encoded+=stat["compiled"];reused+=stat["reused"]
            del s,tiles,batch
    return out,dict(encoded=encoded,reused=reused,chunks=len(out),audits=audits,max_ward_voxels=256*32*256,max_region_chunks=len(out))
