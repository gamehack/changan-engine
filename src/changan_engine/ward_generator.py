"""M3.1 deterministic synthetic ward generator; no historical position or dimensions."""
from dataclasses import dataclass
from copy import deepcopy
from collections import deque
import hashlib
from .history import keys,check
from .architecture import SYNTHETIC
from .court_fixture import _variant
from .modules import _gate,_paste
from .voxel import VoxelScene,AIR,GRASS,ROAD,WALL,STONE

@dataclass(frozen=True)
class Ward:
    scene: VoxelScene
    manifest: dict

def _transpose(s):
    t=VoxelScene.empty(s.length,s.height,s.width)
    for y in range(s.height):
        for z in range(s.length):
            for x in range(s.width):t.put(z,y,x,s.get(x,y,z))
    return t

def generate_ward(spec):
    keys(spec,("classification","size","grid","street_width","wall_height","seed","plot_overrides"))
    check(spec["classification"]==SYNTHETIC,"Only explicit D synthetic ward")
    size,n,width,h,seed=(spec[k] for k in ("size","grid","street_width","wall_height","seed"))
    check(all(type(v) is int for v in (size,n,width,h,seed)),"Integer ward parameters required")
    check(192<=size<=224 and size%2==0 and n in (2,4) and 3<=width<=9 and width%2
          and 2<=h<=6 and 0<=seed<2**32,"Invalid synthetic bounds")
    check((size-24)%n==0 and (size-24)//n>=width+38,"No room for plots and streets")
    overrides=spec["plot_overrides"]
    plot_ids={f"P{i}{j}" for i in range(n) for j in range(n)}
    check(type(overrides) is dict and set(overrides)<=plot_ids and all(type(v) is int and 0<=v<2**32 for v in overrides.values()),"Invalid plot overrides")
    lo=128-size//2;hi=lo+size;step=(size-24)//n
    lines=[lo+12+i*step for i in range(n+1)];r=width//2
    s=VoxelScene.empty(256,32,256);s.fill(0,256,0,1,0,256,GRASS)
    # Entire perimeter is a two-cell synthetic wall.
    for a,b,c,d in ((lo,hi,lo,lo+2),(lo,hi,hi-2,hi),(lo,lo+2,lo+2,hi-2),(hi-2,hi,lo+2,hi-2)):
        s.fill(a,b,0,1,c,d,STONE);s.fill(a,b,1,h+1,c,d,WALL)
    # Four M2.2 gate modules, one per wall, all aligned to the grid centerline.
    gate_spec=dict(width=11,depth=7,height=9,opening_width=5,opening_height=4)
    g,_=_gate(gate_spec);rot=_transpose(g)
    gate_positions=[("north",g,123,lo,(128,lo-4),(128,lines[0])),
                    ("south",g,123,hi-7,(128,hi+3),(128,lines[-1])),
                    ("west",rot,lo,123,(lo-4,128),(lines[0],128)),
                    ("east",rot,hi-7,123,(hi+3,128),(lines[-1],128))]
    gates=[];centers=set()
    def lane(a,b):
        x,z=a;X,Z=b;check(x==X or z==Z,"Noncardinal lane")
        out=[(xx,z) for xx in range(min(x,X),max(x,X)+1)] if z==Z else [(x,zz) for zz in range(min(z,Z),max(z,Z)+1)]
        centers.update(out);return [list(p) for p in out]
    for side,v,x,z,outside,inside in gate_positions:
        _paste(s,v,x,z);gates.append(dict(side=side,box=[x,z,x+v.width,z+v.length],outside=list(outside),
            inside=list(inside),lane=lane(outside,inside),module_sha256=v.sha256()))
    for c in lines:
        s.fill(c-r,c+r+1,0,1,lines[0]-r,lines[-1]+r+1,ROAD)
        s.fill(lines[0]-r,lines[-1]+r+1,0,1,c-r,c+r+1,ROAD)
        lane((c,lines[0]),(c,lines[-1]));lane((lines[0],c),(lines[-1],c))
    courts=[]
    for i in range(n):
        for j in range(n):
            label=f"P{i}{j}"
            # Independent per-plot deterministic variation, no RNG-order coupling.
            b=hashlib.sha256(f"{overrides.get(label,seed)}:{label}".encode("ascii")).digest()
            w=(24,28,30,32)[b[0]%4];d=(26,30,32,34)[b[1]%4]
            p=dict(classification=SYNTHETIC,wall_height=2+b[2]%2,wall_thickness=1,
                opening_side="south",opening_width=3,hall_width=9+2*(b[3]%3),
                hall_depth=5+2*(b[4]%3),column_height=3+b[5]%2,roof_pitch_percent=35+5*(b[6]%4))
            a,c=lines[j]+r+2,lines[i]+r+2;A,C=lines[j+1]-r-1,lines[i+1]-r-1
            gx=(lines[j]+lines[j+1])//2;gz=(lines[i]+lines[i+1])//2
            x,z=gx-w//2,gz-d//2;X,Z=x+w,z+d
            check(a<=x<X<=A and c<=z<Z<=C,"Court exceeds assigned plot")
            v=_variant(w,d,p);_paste(s,v,x,z)
            entry=(gx,Z-1);target=(gx,Z-3)
            approach=lane((gx,lines[i+1]),target)
            courts.append(dict(id=label,plot=[a,c,A,C],box=[x,z,X,Z],module_sha256=v.sha256(),
                explicit_parameters=p,entrance=list(entry),interior_target=list(target),approach=approach))
    # Every declared center must have a full three-wide lane with two air
    # blocks; only grass outside physical modules becomes road.
    cols={(x+i,z+j) for x,z in centers for i in (-1,0,1) for j in (-1,0,1)}
    for x,z in cols:
        check(0<=x<256 and 0<=z<256 and s.get(x,0,z)!=AIR and s.get(x,1,z)==s.get(x,2,z)==AIR,
              "Blocked route clearance")
        if s.get(x,0,z)==GRASS:s.put(x,0,z,ROAD)
    root=(128,128);seen={root};q=deque([root])
    while q:
        x,z=q.popleft()
        for p in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
            if p in centers and p not in seen:seen.add(p);q.append(p)
    check(seen==centers,"Disconnected street network")
    unknown={k:None for k in ("absolute_origin","historical_ward_dimensions","surveyed_wall_trace",
        "historical_gate_count_and_positions","historic_street_widths","historical_plot_count",
        "historic_house_footprints","historic_materials","historical_elevation","exact_750_ce_phase")}
    m=dict(schema="changan-ward-prototype-v1",classification=SYNTHETIC,explicit_spec=deepcopy(spec),
        historical_ready=False,publishable_geometry=False,origin_approved=False,unknown_historical_geometry=unknown,
        ward_bounds=[lo,hi],street_centers=lines,court_count=len(courts),courts=courts,gates=gates,
        route_centers=[list(p) for p in sorted(centers)],clearance_columns=len(cols),
        spawn=[128,1,128],scene_sha256=s.sha256(),histogram=s.histogram(),
        notice="All dimensions, buildings, roads and gates are independent D engineering choices; not a reconstructed ward.")
    return Ward(s,m)
