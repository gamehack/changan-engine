"""M2.4 local synthetic pedestrian network. Roads replace surface only.
Three-wide cardinal routes on modern candidate terrain, not archaeological roads."""
from dataclasses import dataclass
from collections import deque
import numpy as np
from . import terrain as t
from .composition import PALETTE, footprint_mask

FACES=("north","east","south","west")
NEIGHBORS=((0,-1),(1,0),(0,1),(-1,0))

@dataclass(frozen=True)
class Entrance:
    id:str
    face:str
    edge:tuple
    port:tuple
    apron:tuple
    inside:tuple
    path:tuple

@dataclass(frozen=True)
class Network:
    root:tuple
    entrances:tuple
    mask:np.ndarray
    classification:str="D_SYNTHETIC_FIXTURE"
    historical_ready:bool=False
    publishable_geometry:bool=False

def _centers(h,r,occupied):
    # Any cell touching a forbidden or too-high adjacent step is conservatively
    # excluded. No cut/fill, bridges, protected-marker crossing or tunneling.
    bad=(r!=0)|occupied
    h=h.astype(np.int32)
    dz=np.abs(h[1:]-h[:-1])>1
    dx=np.abs(h[:,1:]-h[:,:-1])>1
    bad=bad.copy()
    bad[1:]|=dz;bad[:-1]|=dz;bad[:,1:]|=dx;bad[:,:-1]|=dx
    centers=np.zeros(h.shape,dtype=bool)
    interior=np.ones((h.shape[0]-2,h.shape[1]-2),dtype=bool)
    for z in range(3):
        for x in range(3):interior&=~bad[z:z+h.shape[0]-2,x:x+h.shape[1]-2]
    centers[1:-1,1:-1]=interior
    return centers

def _options(h,p,faces,dist,through=False):
    a=np.frombuffer(p.blocks,dtype=np.uint8).reshape(p.shape)
    for face in faces:
        dx,dz=NEIGHBORS[FACES.index(face)]
        vertical=dx==0
        width=p.width if vertical else p.depth
        depth=p.depth if vertical else p.width
        if depth<2:continue
        for i in range(1,width-1):
            x=p.x+(i if vertical else (0 if dx<0 else p.width-1))
            z=p.z+((0 if dz<0 else p.depth-1) if vertical else i)
            inside=tuple((x+q*(1 if vertical else 0)-k*dx,z+q*(0 if vertical else 1)-k*dz) for k in (range(depth) if through else (0,1)) for q in (-1,0,1))
            if not all(a[0,zz-p.z,xx-p.x]!=0 and not a[1:3,zz-p.z,xx-p.x].any() for xx,zz in inside):continue
            apron=tuple((x+dx+q*(1 if vertical else 0),z+dz+q*(0 if vertical else 1)) for q in (-1,0,1))
            port=(x+2*dx,z+2*dz)
            if port not in dist:continue
            if any(abs(int(h[zz,xx])-p.floor)>1 for xx,zz in apron):continue
            yield (dist[port],abs(2*i-width+1),FACES.index(face),z,x),face,(x,z),port,apron,inside

def route_network(h,r,placements,root,faces_by_id=None):
    """Deterministic unit-cost cardinal shortest-path tree from one supplied
    root, choose nearest reachable geometrically open three-wide approach.
    Explicit face requirements can enforce e.g. both ends of a through gate.
    Paths are connected via the shared root; no change to buildings or markers.
    """
    t._validate_columns(h,r);placements=tuple(placements)
    ids=[p.id for p in placements];t._check(len(set(ids))==len(ids),"Unique placement ids required")
    faces_by_id=faces_by_id or {}
    t._check(set(faces_by_id)<=set(ids),"Unknown placement access request")
    for req in faces_by_id.values():
        t._check(isinstance(req,(list,tuple)) and req and len(set(req))==len(req) and all(f in FACES for f in req),"Invalid access face")
    foot=footprint_mask(h,placements);centers=_centers(h,r,foot)
    t._check(isinstance(root,(tuple,list)) and len(root)==2 and all(type(i) is int for i in root) and 0<=root[0]<h.shape[1] and 0<=root[1]<h.shape[0] and centers[root[1],root[0]],"Invalid or blocked root")
    root=tuple(root);dist={root:0};parent={};q=deque([root])
    while q:
        x,z=q.popleft()
        for dx,dz in NEIGHBORS:
            n=(x+dx,z+dz)
            if n not in dist and 0<=n[0]<h.shape[1] and 0<=n[1]<h.shape[0] and centers[n[1],n[0]]:
                parent[n]=(x,z);dist[n]=dist[x,z]+1;q.append(n)
    mask=np.zeros(h.shape,dtype=bool);entrances=[]
    for p in sorted(placements,key=lambda p:p.id):
        requests=[(face,) for face in faces_by_id[p.id]] if p.id in faces_by_id else [FACES]
        faces=faces_by_id.get(p.id,())
        if len(faces)==2 and (FACES.index(faces[0])-FACES.index(faces[1]))%4==2:
            # A wall+gate assembly has deceptively open strips before the wall.
            # Require both opposite ports on exactly the same full-depth lane.
            axis=0 if faces[0] in ("north","south") else 1
            left=list(_options(h,p,(faces[0],),dist,through=True))
            right={v[2][axis]:v for v in _options(h,p,(faces[1],),dist,through=True)}
            pairs=[(v,right[v[2][axis]]) for v in left if v[2][axis] in right]
            pair=min(pairs,key=lambda pair:(pair[0][0][0]+pair[1][0][0],pair[0][0][1],pair[0][2][axis]),default=None)
            t._check(pair is not None,f"No reachable three-wide through lane for {p.id}")
            choices=pair
        else:
            choices=[]
            for wanted in requests:
                choice=min(_options(h,p,wanted,dist),key=lambda v:v[0],default=None)
                t._check(choice is not None,f"No reachable three-wide entrance for {p.id} {wanted}")
                choices.append(choice)
        for choice in choices:
            _,face,edge,port,apron,inside=choice
            path=[port]
            while path[-1]!=root:path.append(parent[path[-1]])
            path.reverse()
            for x,z in path:mask[z-1:z+2,x-1:x+2]=True
            t._check(all(mask[zz,xx] for xx,zz in apron),"Apron outside road")
            entrances.append(Entrance(p.id,face,edge,port,apron,inside,tuple(path)))
    t._check(not np.any(mask&((r!=0)|foot)),"Unexpected protected intersection")
    mask.setflags(write=False)
    return Network(root,tuple(entrances),mask)
