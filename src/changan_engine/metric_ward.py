"""Bounded private infill of variable metric ward reservations."""
from functools import lru_cache
import hashlib
import numpy as np
from .architecture import SYNTHETIC
from .court_fixture import _variant
from .composition import MODULE_MAP,PALETTE
from .metric_surface import surface_region,_validated,ROAD,OUTLINE

def ward_plan(d,id):
    _validated(d)
    p=next((p for p in d["plots"] if p["id"]==id),None)
    if not p or p["withheld"] or p["kind"]!="ward" or not p["footprint"]:
        raise ValueError("Eligible private residential placeholder required")
    x,z,X,Z=p["footprint"]
    if min(X-x,Z-z)<100:raise ValueError("Reservation too small")
    nx,nz=(X-x-24)//56,(Z-z-24)//56
    if min(nx,nz)<1:raise ValueError("No full procedural cell")
    xs=[x+12+round(i*(X-x-24)/nx) for i in range(nx+1)]
    zs=[z+12+round(i*(Z-z-24)/nz) for i in range(nz+1)]
    gx,gz=xs[nx//2],zs[nz//2]
    gates=[[gx,z],[gx,Z-1],[x,gz],[X-1,gz]]
    routes=[[[i,zs[0]],[i,zs[-1]]] for i in xs]+[[[xs[0],j],[xs[-1],j]] for j in zs]
    routes += [[g,a] for g,a in zip(gates,[[gx,zs[0]],[gx,zs[-1]],[xs[0],gz],[xs[-1],gz]])]
    courts=[]
    for i in range(nz):
        for j in range(nx):
            key=f"{id}:{i}:{j}";b=hashlib.sha256(key.encode()).digest()
            w=(24,28,30,32)[b[0]%4];dep=(26,30,32,34)[b[1]%4]
            spec=dict(classification=SYNTHETIC,wall_height=2+b[2]%2,wall_thickness=1,opening_side="south",
                      opening_width=3,hall_width=9+2*(b[3]%3),hall_depth=5+2*(b[4]%3),column_height=3+b[5]%2,roof_pitch_percent=35+5*(b[6]%4))
            a=(xs[j]+xs[j+1])//2-w//2;c=(zs[i]+zs[i+1])//2-dep//2
            box=[a,c,a+w,c+dep];mid=a+w//2;target=[mid,c+dep-3]
            if not(xs[j]+5<=a<a+w<=xs[j+1]-5 and zs[i]+5<=c<c+dep<=zs[i+1]-5):raise ValueError("Court intersects street")
            routes.append([[mid,zs[i+1]],target])
            courts.append({"id":key,"box":box,"spec":spec,"target":target,"cell":[i,j]})
    return {"id":id,"bounds":p["footprint"],"classification":"PRIVATE_SYNTHETIC_WARD_INFILL",
            "historical_ready":False,"publishable_geometry":False,"origin":None,"courts":courts,"court_count":len(courts),
            "gates":gates,"routes":routes,"road_width":7,"wall_height":4,"wall_thickness":2}

def ward_regions(p):
    x,z,X,Z=p["bounds"]
    return [(a,b) for b in range(z//512,(Z-1)//512+1) for a in range(x//512,(X-1)//512+1)]

@lru_cache(maxsize=256)
def _court(w,d,params):
    s=_variant(w,d,dict(params))
    return MODULE_MAP[np.frombuffer(s.voxels,np.uint8).reshape(32,d,w)]

def render_ward_region(d,p,rx,rz):
    if p["historical_ready"] is not False or p["classification"]!="PRIVATE_SYNTHETIC_WARD_INFILL":
        raise ValueError("Unapproved infill only")
    ox,oz=rx*512,rz*512
    a=np.zeros((32,512,512),np.uint8);a[0]=surface_region(d,rx,rz)
    x,z,X,Z=p["bounds"]
    def clipped(b):
        u,v,U,V=b
        u,v,U,V=max(u,x,ox),max(v,z,oz),min(U,X,ox+512),min(V,Z,oz+512)
        return (u,v,U,V) if u<U and v<V else None
    def fill(b,y,Y,k):
        q=clipped(b)
        if q:
            u,v,U,V=q;a[y:Y,v-oz:V-oz,u-ox:U-ox]=k
    for b in [(x,z,X,z+2),(x,Z-2,X,Z),(x,z+2,x+2,Z-2),(X-2,z+2,X,Z-2)]:
        fill(b,0,1,OUTLINE);fill(b,1,5,OUTLINE)
    for g in p["gates"]:
        u,v=g
        # Gate passage width 7, with canopy above the clear opening only.
        if v in (z,Z-1):
            b=(u-5,v if v==z else v-6,u+6,v+7 if v==z else v+1)
            clear=(u-3,b[1],u+4,b[3])
        else:
            b=(u if u==x else u-6,v-5,u+7 if u==x else u+1,v+6)
            clear=(b[0],v-3,b[2],v+4)
        fill(b,1,9,OUTLINE);fill(b,9,10,PALETTE.index("minecraft:deepslate_tiles"))
        fill(clear,0,1,ROAD);fill(clear,1,6,0)
    for c in p["courts"]:
        u,v,U,V=c["box"];q=clipped(c["box"])
        if not q:continue
        t=_court(U-u,V-v,tuple(sorted(c["spec"].items())));a1,b1,A,B=q
        a[:,b1-oz:B-oz,a1-ox:A-ox]=t[:,b1-v:B-v,a1-u:A-u]
    # Paved paths never clear solid building blocks to hide bad placements.
    for a1,b1 in p["routes"]:
        u,v=a1;U,V=b1
        q=clipped((min(u,U)-3,min(v,V)-3,max(u,U)+4,max(v,V)+4))
        if q:
            u,v,U,V=q
            view=a[:,v-oz:V-oz,u-ox:U-ox]
            # Approaches narrow to three cells to fit courtyard openings.
            if a1 not in p["gates"] and a1[0]==b1[0] and b1 in [c["target"] for c in p["courts"]]:
                mid=a1[0];u=max(u,mid-1);U=min(U,mid+2);view=a[:,v-oz:V-oz,u-ox:U-ox]
            if np.any(view[1:3]!=0):raise ValueError("Blocked route: "+str((a1,b1)))
            view[0]=ROAD
    return a
