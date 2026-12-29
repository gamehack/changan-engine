"""M2.6 private evidence-constrained teaching fixture, not historical geometry.

Only the reported courtyard spans constrain the display envelope. The C panel
is a flat ruler-like marker with no wall, house, or passage. Two explicitly
D-class synthetic alternatives demonstrate non-identifiability. They are not
historical presets, do not enter the architecture catalogue, and are never
combined with a reference terrain or an approved historical origin.
"""
from copy import deepcopy
from dataclasses import dataclass
from .history import check,keys,refs
from .measurement import dimension_report
from .architecture import SYNTHETIC
from .voxel import VoxelScene,AIR,GRASS,ROAD,WALL,WOOD,TILE,STONE,GATE
from .modules import _roof,_paste

SPEC_KEYS=("classification","wall_height","wall_thickness","opening_side","opening_width",
           "hall_width","hall_depth","column_height","roof_pitch_percent")
HEIGHT=32

@dataclass(frozen=True)
class CourtFixture:
    marker:VoxelScene
    variants:tuple
    gallery:VoxelScene
    manifest:dict

def _marker(w,d):
    s=VoxelScene.empty(w,HEIGHT,d)
    s.fill(0,w,0,1,0,d,ROAD)
    s.fill(1,w-1,0,1,1,d-1,GRASS)
    return s

def _variant(w,d,p):
    keys(p,SPEC_KEYS)
    check(p["classification"]==SYNTHETIC,"Only D synthetic display")
    bounds={"wall_height":(1,4),"wall_thickness":(1,2),"opening_width":(3,5),
            "hall_width":(5,21),"hall_depth":(5,21),"column_height":(3,6),"roof_pitch_percent":(20,80)}
    for k,(lo,hi) in bounds.items():
        check(type(p[k]) is int and lo<=p[k]<=hi,"Invalid synthetic parameter "+k)
    b=p["wall_thickness"];h=p["wall_height"];opening=p["opening_width"]
    side=p["opening_side"];check(side in ("south","east") and opening%2==1,"Explicit odd-width synthetic opening on south or east only")
    hw,hd,ch=p["hall_width"],p["hall_depth"],p["column_height"]
    check(hw+2*b+6<=w and hd+2*b+7<=d and opening+2*b+4<=(w if side=="south" else d),"Synthetic hall/opening exceeds envelope")
    s=VoxelScene.empty(w,HEIGHT,d);s.fill(0,w,0,1,0,d,STONE)
    for xa,xb,za,zb in ((0,w,0,b),(0,w,d-b,d),(0,b,b,d-b),(w-b,w,b,d-b)):
        s.fill(xa,xb,1,h+1,za,zb,WALL)
    a=opening//2
    if side=="south":s.fill(w//2-a,w//2+a+1,1,h+1,d-b,d,AIR)
    else:s.fill(w-b,w,1,h+1,d//2-a,d//2+a+1,AIR)
    # Completely synthetic open timber hall with roof. No observed wall lines
    # or surviving brick dimensions are used, and no historical door predicted.
    x=(w-hw)//2;z=b+3;x1=x+hw;z1=z+hd
    for xx in sorted({x,x1-1,x+hw//2}):
        for zz in (z,z1-1):s.fill(xx,xx+1,1,ch+1,zz,zz+1,WOOD)
    for zz in (z,z1-1):s.fill(x,x1,ch+1,ch+2,zz,zz+1,WOOD)
    for xx in (x,x1-1):s.fill(xx,xx+1,ch+1,ch+2,z,z1,WOOD)
    _roof(s,x-1,x1+1,z-1,z1+1,ch+2,p["roof_pitch_percent"],"gable")
    return s

_GLYPH={"C":("111","100","100","100","111"),"D":("110","101","101","101","110"),
        "A":("010","101","111","101","101"),"B":("110","101","110","101","110")}
def _label(s,center,z,name):
    width=4*len(name)-1;x=center-width//2
    for j,c in enumerate(name):
        for zz,row in enumerate(_GLYPH[c]):
            for xx,v in enumerate(row):
                if v=="1":s.put(x+j*4+xx,0,z+zz,GATE)

def build_court_fixture(ledger,ew_id,ns_id,specs,context_claim_ids=()):
    check(type(specs) in (list,tuple) and len(specs)==2,"Two distinct D display alternatives required")
    check(type(specs[0]) is dict and type(specs[1]) is dict and specs[0]!=specs[1],"Two distinct D display alternatives required")
    q=dimension_report(ledger,[ew_id,ns_id])
    byid={c["claim_id"]:c for c in q["dimensions"]};ew,ns=byid[ew_id],byid[ns_id]
    check(ew["subject"]==ns["subject"] and ew["parameter"]=="reported_east_west_span"
          and ns["parameter"]=="reported_north_south_span","Expected paired courtyard span claims for one object")
    check(all(v["grade"]=="C" and v["status"]=="candidate" for v in (ew,ns)),"Only C candidate bindings in this fixture")
    w,d=ew["nearest_cells"],ns["nearest_cells"]
    check(12<=w<=32 and 12<=d<=32,"Candidate envelope outside small display bounds")
    contexts=[]
    allclaims={c["id"]:c for c in ledger["claims"]}
    for cid in sorted(refs(list(context_claim_ids))):
        check(cid in allclaims and cid not in (ew_id,ns_id),"Unknown/duplicate contextual claim")
        c=allclaims[cid]
        check(c["subject"]==ew["subject"] and c["status"]=="candidate" and c["grade"]=="C","Context must be same-object candidate")
        contexts.append({"claim_id":cid,"parameter":c["parameter"],"value":c["value"],"note":c["note"],"geometry_allowed":False})
    marker=_marker(w,d);variants=tuple(_variant(w,d,p) for p in specs)
    check(variants[0].sha256()!=variants[1].sha256(),"Synthetic alternatives have identical voxels")
    g=VoxelScene.empty(256,HEIGHT,256);g.fill(0,256,0,1,0,256,STONE)
    panels=[]
    for center,name,scene,classification in zip((48,128,208),("C","DA","DB"),(marker,*variants),
                                                ("CANDIDATE_SPAN_DISPLAY_ONLY",SYNTHETIC,SYNTHETIC)):
        x=center-w//2;z=72;_paste(g,scene,x,z);_label(g,center,112,name)
        panels.append({"label":name,"origin":[x,z],"dimensions":[w,HEIGHT,d],"classification":classification,
                       "voxel_sha256":scene.sha256(),"historical_ready":False,"publishable_geometry":False})
    unknown={k:None for k in ("absolute_origin","surveyed_wall_lines","wall_height","full_wall_thickness",
                             "entrance_width","entrance_location","entrance_superstructure","internal_house_footprints",
                             "roof_shape","roof_pitch","historical_floor_elevation","exact_750_ce_phase")}
    manifest={"schema":"changan-candidate-court-fixture-v1","classification":"PRIVATE_EVIDENCE_CONSTRAINED_ENGINEERING_DISPLAY",
              "ledger_sha256":q["ledger_sha256"],"subject":ew["subject"],
              "candidate_dimensions_mm":[ew["observed_mm"],ns["observed_mm"]],
              "quantized_dimensions":[w,d],"signed_error_mm":[ew["signed_error_mm"],ns["signed_error_mm"]],
              "measurement_claims":[ew,ns],"context_only":contexts,"unknown_historical_geometry":unknown,
              "marker_semantics":"C flat span visualization; gravel border is a ruler around a rectangle, not a measured wall trace or enclosure reconstruction.",
              "variants":[{"label":n,"classification":SYNTHETIC,"explicit_parameters":deepcopy(p),"voxel_sha256":v.sha256(),
                           "historical_ready":False,"publishable_geometry":False} for n,p,v in zip(("DA","DB"),specs,variants)],
              "panels":panels,"spawn":[128,1,128],"gallery_sha256":g.sha256(),
              "historical_ready":False,"publishable_geometry":False,"origin_approved":False,
              "notice":"All geometry except local span constraints is independent synthetic display. No historical geometry or original figure is reconstructed."}
    return CourtFixture(marker,variants,g,manifest)
