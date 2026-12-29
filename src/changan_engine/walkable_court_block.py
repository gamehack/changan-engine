"""M2.8 synthetic walkable street block, derived from a local topology fixture.

All physical roads, walls, doors, halls and passage dimensions are explicit
engineering hypotheses. No georeference, archaeological wall coordinates
or actual street design width is inferred.
"""
from dataclasses import dataclass
from copy import deepcopy
from .history import check,keys
from .court_topology import build_topology
from .court_fixture import _variant
from .modules import _paste
from .voxel import VoxelScene,AIR,GRASS,ROAD,STONE,WALL

@dataclass(frozen=True)
class WalkableBlock:
    scene: VoxelScene
    manifest: dict

def build_walkable_block(ledger, ids, alternatives, selected, court_specs, street_widths):
    top=build_topology(ledger,ids,alternatives)
    rec=next((r for r in top.manifest["alternatives"] if r["label"]==selected),None)
    check(rec is not None,"Select a validated synthetic alternative")
    check(type(court_specs) in (list,tuple) and len(court_specs)==2,"Two explicit building specs required")
    keys(street_widths,("L2","L1"))
    check(all(type(v) is int and 3<=v<=15 and v%2 for v in street_widths.values()),"Odd synthetic street width 3..15")
    ox,oz=80,72
    def shift(box):
        x,z,X,Z=box
        return [ox+x,oz+z,ox+X,oz+Z]
    boxes=[shift(rec[k]) for k in ("court2","court1")]
    x,z,X,Z=boxes[0];y,t,Y,T=boxes[1]
    lo,hi=max(z,t),min(Z,T)
    roads={k:ox+rec[k+"_guide_x"] for k in ("L2","L1")}
    check(roads["L2"]+street_widths["L2"]//2<x-1 and roads["L1"]-street_widths["L1"]//2>Y,
          "Street intersects compound or removes clearance")
    check(X==y and hi>lo,"Shared-wall contact missing")
    s=VoxelScene.empty(256,32,256);s.fill(0,256,0,1,0,256,GRASS)
    courts=[]
    for label,box,p in zip(("court2","court1"),boxes,court_specs):
        a,b,A,B=box
        check(type(p) is dict and p.get("opening_side")=="south" and p.get("wall_thickness")==1,
              "Independent south entrance and one-cell shared wall required")
        v=_variant(A-a,B-b,p)
        _paste(s,v,a,b)
        gx=a+(A-a)//2;gz=B-1
        courts.append(dict(label=label,box=box,explicit_spec=deepcopy(p),entrance=[gx,gz],
                           interior_target=[gx,gz-2],independent_module_sha256=v.sha256()))
    # Keep court1's west wall on its cell side of the shared edge. Remove the
    # redundant synthetic court2 eastern wall only at contact; not a Q trace.
    s.fill(X-1,X,1,court_specs[0]["wall_height"]+1,lo,hi,AIR)
    check(all(s.get(X,1,zz)==WALL for zz in range(lo,hi)),"Shared wall not continuous")
    root=(128,128);north=78;south=132
    for k,center in roads.items():
        r=street_widths[k]//2
        s.fill(center-r,center+r+1,0,1,north-1,south+2,ROAD)
    s.fill(roads["L2"]-1,roads["L1"]+2,0,1,root[1]-1,root[1]+2,ROAD)
    paths={}
    def route(name,target):
        cx,cz=target
        points=[root]
        for xx in range(root[0]+(1 if cx>root[0] else -1),cx+(1 if cx>root[0] else -1),1 if cx>root[0] else -1):
            points.append((xx,root[1]))
        if cx==root[0]:points=[root]
        if cz!=root[1]:
            dz=1 if cz>root[1] else -1
            points.extend((cx,zz) for zz in range(root[1]+dz,cz+dz,dz))
        for xx,zz in points:
            check(0<xx<255 and 0<zz<255,"Route out of bounds")
            for j in (-1,0,1):
                for i in (-1,0,1):
                    a,b=xx+i,zz+j
                    check(s.get(a,0,b)!=AIR and s.get(a,1,b)==s.get(a,2,b)==AIR,"Obstructed three-wide route")
                    if not any(p<=a<P and q<=b<Q for p,q,P,Q in boxes):
                        s.put(a,0,b,ROAD)
        paths[name]=[list(pt) for pt in points]
    for k,c in roads.items():
        route(k+"_north",(c,north));route(k+"_south",(c,south))
    for c in courts:
        route(c["label"],tuple(c["interior_target"]))
        check(c["entrance"] in paths[c["label"]],"Route did not cross actual entrance")
    m=dict(schema="changan-walkable-court-block-v1",classification="D_SYNTHETIC_FIXTURE",
           ledger_sha256=top.manifest["ledger_sha256"],topology_selected=selected,
           topology=deepcopy(rec),unknown_historical_geometry=deepcopy(top.manifest["unknown_historical_geometry"]),
           courts=courts,shared_contact_length=hi-lo,shared_wall_is_synthetic=True,
           street_widths=deepcopy(street_widths),street_centers=roads,paths=paths,spawn=[root[0],1,root[1]],
           historical_ready=False,publishable_geometry=False,origin_approved=False,
           notice="All physical elements and route widths are synthetic engineering choices, not historical reconstruction.",
           scene_sha256=s.sha256(),histogram=s.histogram())
    return WalkableBlock(s,m)
