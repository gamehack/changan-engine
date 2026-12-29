"""Local constraint display: no archaeological plan or historical geometry."""
from dataclasses import dataclass
from copy import deepcopy
from .history import check, keys
from .measurement import dimension_report
from .voxel import VoxelScene, STONE, ROAD, SOIL, GRASS, GATE
from .modules import _paste
from .architecture import SYNTHETIC
from .court_fixture import _label

@dataclass(frozen=True)
class CourtTopology:
    panels: tuple
    gallery: VoxelScene
    manifest: dict

def build_topology(ledger, ids, specs):
    keys(ids, ("ew","ns","spacing","count","order","shared"))
    check(len(set(ids.values()))==6,"Six distinct evidence claims required")
    q=dimension_report(ledger,[ids[k] for k in ("ew","ns","spacing")])
    claims={c["id"]:c for c in ledger["claims"]}
    expected={
        "ew":("reported_east_west_span","m",None),
        "ns":("reported_north_south_span","m",None),
        "spacing":("L2_west_of_L1_approx","m",None),
        "count":("observed_adjacent_compounds","count",2),
        "order":("relative_position","relation","west of court 1, between court 1 and L2"),
        "shared":("shared_wall_remnant_labels","relation","Q2 and Q5")}
    bound={}
    for k,(parameter,unit,value) in expected.items():
        check(ids[k] in claims,"Missing bound claim")
        c=claims[ids[k]]
        check(c["parameter"]==parameter and c["unit"]==unit and c["grade"]=="C"
              and c["status"] in ("candidate","source_verified") and any(e["basis"]=="direct" for e in c["evidence"]),
              "Only directly bound C evidence")
        check(value is None or c["value"]==value,"Unsupported topology relation")
        bound[k]=c
    check(all(bound[k]["subject"]==bound["ew"]["subject"] for k in ("ns","order","shared"))
          and bound["spacing"]["subject"]==bound["count"]["subject"]
          and bound["spacing"]["subject"]!=bound["ew"]["subject"],"Evidence subject mismatch")
    dim={c["claim_id"]:c for c in q["dimensions"]}
    w,d,spacing=(dim[ids[k]]["nearest_cells"] for k in ("ew","ns","spacing"))
    check(12<=w<=32 and 12<=d<=32 and 40<=spacing<=80,"Outside local display bounds")
    check(type(specs) in (list,tuple) and len(specs)==2 and specs[0]!=specs[1],"Two distinct explicit alternatives required")
    panels=[]; records=[]
    gallery=VoxelScene.empty(256,32,256);gallery.fill(0,256,0,1,0,256,STONE)
    for p,name,origin in zip(specs,("DA","DB"),((16,32),(144,32))):
        keys(p,("classification","west_clearance","court1_width","court1_depth","court1_z_offset"))
        check(p["classification"]==SYNTHETIC,"Explicit synthetic alternative required")
        g,b,h,o=(p[k] for k in ("west_clearance","court1_width","court1_depth","court1_z_offset"))
        check(all(type(v) is int for v in (g,b,h,o)) and g>=2 and b>=2 and h>=2,"Invalid synthetic geometry")
        west=8;east=west+spacing;x=west+g;z=22;x1=x+w;z1=z+d
        y=x1;t=z+o;y1=y+b;t1=t+h
        lo=max(z,t);hi=min(z1,t1)
        check(west<x<x1==y<y1<east-1 and 2<=t<t1<=62 and hi>lo,"Infeasible order, bounds or shared contact")
        s=VoxelScene.empty(96,32,64);s.fill(0,96,0,1,0,64,STONE)
        # Single-cell guides are diagram markers, never historical road widths.
        for a in (west,east):s.fill(a,a+1,0,1,4,60,ROAD)
        s.fill(x,x1,0,1,z,z1,GRASS);s.fill(y,y1,0,1,t,t1,SOIL)
        # A dotted marker on the eastern cell side signifies adjacency only;
        # no actual wall line, Q-segment location, height or entrance.
        for zz in range(lo,hi,2):s.put(y,0,zz,GATE)
        _paste(gallery,s,*origin)
        _label(gallery,origin[0]+48,105,name)
        panels.append(s)
        records.append(dict(label=name,panel_origin=list(origin),classification=SYNTHETIC,
            explicit_parameters=deepcopy(p),court2=[x,z,x1,z1],court1=[y,t,y1,t1],
            L2_guide_x=west,L1_guide_x=east,shared_contact=[y,lo,hi],
            east_clearance=east-y1,voxel_sha256=s.sha256(),historical_ready=False,publishable_geometry=False))
    check(panels[0].sha256()!=panels[1].sha256(),"Identical display alternatives")
    unknown={k:None for k in ("absolute_origin","surveyed_wall_lines","court1_width","court1_depth",
        "court1_north_south_offset","L1_L2_spacing_reference","L1_L2_spacing_uncertainty",
        "L1_design_width","L2_design_width","shared_wall_full_trace","Q2_Q5_segment_coordinates",
        "entrance_width","entrance_location","wall_height","buildings","exact_750_ce_phase")}
    m=dict(schema="changan-court-topology-v1",classification="PRIVATE_CANDIDATE_TOPOLOGY_DISPLAY",
        ledger_sha256=q["ledger_sha256"],claim_bindings=deepcopy(ids),
        order_west_to_east=["L2","court2","court1","L1"],shared_remnant_labels=bound["shared"]["value"],
        candidate_spacing_mm=dim[ids["spacing"]]["observed_mm"],candidate_spacing_uncertainty_mm=None,
        candidate_court2_span_mm=[dim[ids[k]]["observed_mm"] for k in ("ew","ns")],
        numerical_diagnostics=q["dimensions"],unknown_historical_geometry=unknown,
        guide_semantics="Approximate observation; exact nearest-cell separation is a synthetic guide assumption, not centerline or edge survey.",
        contact_semantics="Dotted adjacency marker is synthetic, not Q2/Q5 positions or wall reconstruction.",
        alternatives=records,spawn=[128,1,128],gallery_sha256=gallery.sha256(),
        historical_ready=False,publishable_geometry=False,origin_approved=False)
    return CourtTopology(tuple(panels),gallery,m)
