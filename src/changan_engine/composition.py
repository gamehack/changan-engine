"""Private synthetic terrain composition. Only local block coordinates.
Never infer archaeological placement or change original terrain/markers."""
from dataclasses import dataclass
from collections import defaultdict
import hashlib, struct, zlib, tempfile, os
from pathlib import Path
import numpy as np
from . import terrain as t
from .architecture import SYNTHETIC
from .voxel import PALETTE_ROLES, STONE
from .schematic import BLOCK_PALETTE, _utf, _compound, _int, _string

PALETTE=tuple(dict.fromkeys(t.PALETTE+tuple(BLOCK_PALETTE.values())))
MODULE_MAP=np.array([PALETTE.index(BLOCK_PALETTE[k]) for k in PALETTE_ROLES],dtype=np.uint8)

@dataclass(frozen=True)
class Placement:
    id: str
    x: int
    z: int
    angle: int
    floor: int
    shape: tuple
    blocks: bytes
    cut: int
    fill: int
    module_sha: str
    @property
    def width(self): return self.shape[2]
    @property
    def depth(self): return self.shape[1]
    @property
    def height(self): return self.shape[0]

def _overlap(x,z,w,d,p,margin=0):
    return x-margin<p.x+p.width and p.x-margin<x+w and z-margin<p.z+p.depth and p.z-margin<z+d

def _fit(h,r,m,x,z,angle,placed,max_grade):
    s=m.scene;manifest=m.manifest
    t._check(manifest.get("classification")==SYNTHETIC and manifest.get("historical_ready") is False and manifest.get("publishable_geometry") is False,"Only private synthetic modules")
    t._check(manifest.get("voxel_sha256")==s.sha256() and manifest.get("dimensions")==[s.width,s.height,s.length],"Module digest/dimensions mismatch")
    t._check(type(x) is int and type(z) is int and type(angle) is int and angle in (0,90,180,270),"Invalid placement coordinate/rotation")
    a=np.frombuffer(s.voxels,dtype=np.uint8).reshape(s.height,s.length,s.width)
    t._check(a.max()<len(MODULE_MAP) and np.all(a[0]==STONE),"Unsupported module foundation")
    a=np.rot90(a,k=-(angle//90),axes=(1,2)); ysize,d,w=a.shape
    t._check(x>=1 and z>=1 and x+w<h.shape[1] and z+d<h.shape[0],"Footprint/access boundary")
    t._check(not any(_overlap(x,z,w,d,p,2) for p in placed),"Footprint/access collision")
    t._check(not np.any(r[z-1:z+d+1,x-1:x+w+1]),"Protected marker intersected")
    area=h[z:z+d,x:x+w].astype(np.int32)
    edge=h[z-1:z+d+1,x-1:x+w+1]; ring=np.concatenate([edge[0],edge[-1],edge[1:-1,0],edge[1:-1,-1]])
    lo=max(int(area.max())-max_grade,int(ring.max())-1,t.MIN_Y+4)
    hi=min(int(area.min())+max_grade,int(ring.min())+1,t.MAX_Y-ysize+1)
    t._check(lo<=hi,"Excessive terrain grade or access step")
    floor=max(lo,min(hi,int(np.median(area))))
    return Placement(manifest["id"],x,z,angle,floor,a.shape,MODULE_MAP[a].tobytes(),
       int(np.maximum(area-floor,0).sum()),int(np.maximum(floor-area,0).sum()),s.sha256())

def plan(h,r,requests,max_grade=4):
    t._validate_columns(h,r);t._check(type(max_grade) is int and 0<=max_grade<=8,"Invalid grade bound")
    result=[]
    for m,x,z,angle in requests: result.append(_fit(h,r,m,x,z,angle,result,max_grade))
    return tuple(result)

def auto_place(h,r,requests,max_grade=4,step=4):
    """Each request is (module, x0,z0,x1,z1) synthetic search box.
    Deterministic minimum earthwork, then center distance, rotation,z,x."""
    t._validate_columns(h,r);t._check(type(step) is int and 1<=step<=16,"Invalid scan step")
    t._check(type(max_grade) is int and 0<=max_grade<=8,"Invalid grade bound")
    results=[]
    for m,x0,z0,x1,z1 in requests:
        t._check(all(type(i) is int for i in (x0,z0,x1,z1)) and 1<=x0<x1<h.shape[1] and 1<=z0<z1<h.shape[0],"Invalid search box")
        best=None
        for angle in (0,90,180,270):
            w,d=(m.scene.width,m.scene.length) if angle%180==0 else (m.scene.length,m.scene.width)
            for z in range(z0,z1-d+1,step):
                for x in range(x0,x1-w+1,step):
                    try:p=_fit(h,r,m,x,z,angle,results,max_grade)
                    except ValueError:continue
                    score=(p.cut+p.fill,abs(2*x+w-x0-x1)+abs(2*z+d-z0-z1),angle,z,x)
                    if best is None or score<best[0]:best=(score,p)
        t._check(best is not None,"No feasible terrain placement for "+m.manifest["id"])
        results.append(best[1])
    return tuple(results)

def footprint_mask(h,placements):
    mask=np.zeros(h.shape,dtype=bool)
    for p in placements:
        t._check(p.x>=0 and p.z>=0 and p.x+p.width<=h.shape[1] and p.z+p.depth<=h.shape[0],"Invalid placement footprint")
        part=mask[p.z:p.z+p.depth,p.x:p.x+p.width]
        t._check(not part.any(),"Placement footprint collision")
        part[:]=True
    return mask

def _validate_roads(h,r,placements,roads):
    if roads is not None:
        t._check(isinstance(roads,np.ndarray) and roads.shape==h.shape and roads.dtype==np.bool_,"Invalid road mask")
        t._check(not np.any(roads&((r!=0)|footprint_mask(h,placements))),"Invalid road intersection")

def apply_layout(h,r,placements,cx,cz,roads=None):
    placements=tuple(placements);_validate_roads(h,r,placements,roads)
    x,z=cx*16,cz*16
    hh=h[z:z+16,x:x+16];rr=r[z:z+16,x:x+16]
    t._validate_columns(hh,rr,True)
    yy=np.arange(t.MIN_Y,t.MAX_Y+1,dtype=np.int16)[:,None,None]
    v=np.where(yy==t.MIN_Y,1,np.where(yy>hh,0,np.where(yy==hh,4+rr,np.where(yy>=hh-2,3,2)))).astype(np.uint8)
    for p in placements:
        ax,bx=max(x,p.x),min(x+16,p.x+p.width)
        az,bz=max(z,p.z),min(z+16,p.z+p.depth)
        if ax>=bx or az>=bz:continue
        a=np.frombuffer(p.blocks,dtype=np.uint8).reshape(p.shape)
        view=v[:,az-z:bz-z,ax-x:bx-x]
        floor=p.floor-t.MIN_Y
        # Regrade the full foundation only. Preserve deep original substrate;
        # fill below the slab using dirt and remove all above-floor terrain.
        surface=hh[az-z:bz-z,ax-x:bx-x]
        for zz,xx in np.ndindex(surface.shape):
            top=int(surface[zz,xx])-t.MIN_Y
            if top<floor:view[top:floor,zz,xx]=3
        view[floor:]=0
        view[floor:floor+p.height]=a[:,az-p.z:bz-p.z,ax-p.x:bx-p.x]
    if roads is not None:
        road=roads[z:z+16,x:x+16]
        zz,xx=np.where(road)
        v[(hh[zz,xx]-t.MIN_Y).astype(int),zz,xx]=PALETTE.index("minecraft:gravel")
    return v

def _encode(cx,cz,v):
    sections=[]
    for sy in range(-4,20):
        a=v[(sy+4)*16:(sy+5)*16];ids,inv=np.unique(a,return_inverse=True)
        block=[t._list('palette',8,[_utf(PALETTE[i]) for i in ids])]
        if len(ids)>1:block.append(t._long_array('data',t.pack_values(inv,max(4,(len(ids)-1).bit_length()))))
        sections.append(t._payload([t._byte('Y',sy),_compound('block_states',block),_compound('biomes',[t._list('palette',8,[_utf('minecraft:plains')])])]))
    # Minecraft motion-blocking and ocean-floor heightmaps: all palette solids.
    height=384-np.argmax((v!=0)[::-1],axis=0)
    hm=t.pack_values(height.astype(np.int32).reshape(-1),9)
    ht=_compound('Heightmaps',[t._long_array(k,hm) for k in ('MOTION_BLOCKING','MOTION_BLOCKING_NO_LEAVES','WORLD_SURFACE','OCEAN_FLOOR')])
    return _compound('',[_int('DataVersion',t.DATA_VERSION),_int('xPos',cx),_int('zPos',cz),_int('yPos',-4),_string('Status','minecraft:full'),t._long('LastUpdate',0),t._long('InhabitedTime',0),t._byte('isLightOn',0),t._list('sections',10,sections),ht,t._list('PostProcessing',9,[b'\x02\x00\x00\x00\x00']*24),t._list('block_entities',10,[]),t._list('block_ticks',10,[]),t._list('fluid_ticks',10,[]),_compound('structures',[_compound('References',[]),_compound('starts',[])])])

def compile_chunks(h,r,placements,origin=(0,0),previous=None,roads=None):
    placements=tuple(placements)
    t._validate_columns(h,r);_validate_roads(h,r,placements,roads)
    t._check(len(origin)==2 and all(type(i) is int for i in origin),"Invalid chunk origin")
    previous=previous or {};out={};reused=0
    for cz in range(h.shape[0]//16):
        for cx in range(h.shape[1]//16):
            gx,gz=cx+origin[0],cz+origin[1]
            t._check(-1875000<=gx<=1874999 and -1875000<=gz<=1874999,"Chunk outside supported world")
            hh=h[cz*16:(cz+1)*16,cx*16:(cx+1)*16];rr=r[cz*16:(cz+1)*16,cx*16:(cx+1)*16]
            parts=tuple(p for p in placements if _overlap(cx*16,cz*16,16,16,p))
            key=hashlib.sha256(b'M23-v1'+struct.pack('>ii',gx,gz)+hh.astype('<i2').tobytes()+rr.astype('u1').tobytes())
            for p in parts:
                key.update(struct.pack('>7i',p.x,p.z,p.floor,*p.shape,p.angle));key.update(p.blocks)
            has_road=roads is not None and roads[cz*16:(cz+1)*16,cx*16:(cx+1)*16].any()
            if has_road:key.update(b'M24-road'+roads[cz*16:(cz+1)*16,cx*16:(cx+1)*16].astype('u1').tobytes())
            fingerprint=key.hexdigest();old=previous.get((gx,gz))
            if old and old[0]==fingerprint and hashlib.sha256(old[2]).hexdigest()==old[1]:
                out[gx,gz]=old;reused+=1;continue
            raw=_encode(gx,gz,apply_layout(h,r,parts,cx,cz,roads=roads)) if parts or has_road else t.encode_chunk(gx,gz,hh,rr)
            out[gx,gz]=(fingerprint,hashlib.sha256(raw).hexdigest(),raw)
    return out,{"chunks":len(out),"compiled":len(out)-reused,"reused":reused}

def write_chunk_regions(chunks,destination):
    dest=Path(destination).resolve();t._check(not dest.exists(),"Choose a new region directory");dest.parent.mkdir(parents=True,exist_ok=True)
    groups=defaultdict(list)
    for (cx,cz),(_,sha,raw) in sorted(chunks.items()):
        t._check(hashlib.sha256(raw).hexdigest()==sha,"Chunk digest mismatch")
        groups[cx//32,cz//32].append((cx,cz,raw))
    stage=Path(tempfile.mkdtemp(prefix='.'+dest.name+'.incomplete-',dir=dest.parent))
    for (rx,rz),entries in sorted(groups.items()):
        header=bytearray(8192);offset=2
        with (stage/f'r.{rx}.{rz}.mca').open('wb') as f:
            f.write(header)
            for cx,cz,raw in sorted(entries):
                comp=zlib.compress(raw,6);rec=struct.pack('>I',len(comp)+1)+b'\x02'+comp;n=(len(rec)+4095)//4096
                t._check(1<=n<=255 and offset<1<<24,"Chunk sector bounds")
                i=4*((cz%32)*32+cx%32);header[i:i+4]=offset.to_bytes(3,'big')+bytes([n]);f.write(rec+b'\0'*(n*4096-len(rec)));offset+=n
            f.seek(0);f.write(header)
    t._check(not dest.exists(),"Destination appeared");os.rename(stage,dest)
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dest.iterdir())}
