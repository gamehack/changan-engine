"""Relative evidence section plus explicitly hypothetical gate foundation panels."""
from .voxel import VoxelScene,STONE,SOIL,ROAD,WALL,TILE,AIR,GATE
from .court_fixture import _label

def gate_layout(mode,spec):
    fields={"R":{"pier_mm","gap_mm","partition_mm","pier_depth_mm","partition_depth_mm"},
            "A":{"span_mm","depth_mm","passage_mm","partition_mm"},
            "B":{"span_mm","depth_mm","pier_mm","gap_mm","partition_mm"}}
    if mode not in fields or set(spec)!=fields[mode] or any(type(v) is not int or not 1000<=v<=100000 for v in spec.values()):
        raise ValueError("invalid metric parameters")
    if mode=="R":
        widths=[spec["partition_mm"],spec["gap_mm"],spec["pier_mm"]]
        depths=[spec["partition_depth_mm"],None,spec["pier_depth_mm"]]
        kinds=["partition","passage_gap","pier"]
        states=["observed_reported_foundation","observed_reported_gap","observed_reported_foundation"]
        depth=max(x for x in depths if x)
    else:
        depth=spec["depth_mm"]
        if mode=="A":
            gap=spec["passage_mm"];part=spec["partition_mm"]
            remaining=spec["span_mm"]-3*gap-2*part
            if remaining<2000 or remaining%2:raise ValueError("infeasible symmetric piers")
            pier=remaining//2;middle=gap
        else:
            pier=spec["pier_mm"];gap=spec["gap_mm"];part=spec["partition_mm"]
            middle=spec["span_mm"]-2*(pier+gap+part)
            if middle<1000:raise ValueError("infeasible central passage")
        widths=[pier,gap,part,middle,part,gap,pier]
        depths=[depth]*7
        kinds=["pier","passage_gap","partition","passage_gap","partition","passage_gap","pier"]
        states=["hypothesis"]*7
    pos=[0]
    for w in widths:pos.append(pos[-1]+w)
    cells=[(x+500)//1000 for x in pos]
    if any(b<=a for a,b in zip(cells,cells[1:])):raise ValueError("grid loses segment")
    parts=[dict(kind=k,status=s,width_mm=w,depth_mm=d,start_mm=a,end_mm=b,grid_start=c,grid_end=e)
           for k,s,w,d,a,b,c,e in zip(kinds,states,widths,depths,pos,pos[1:],cells,cells[1:])]
    return dict(mode=mode,parts=parts,span_mm=pos[-1],depth_display_mm=depth,grid_boundaries=cells,
                boundary_errors_mm=[a*1000-b for a,b in zip(cells,pos)],western_half=None,
                north_south_alignment=None,geometry_750=None,absolute_origin=None,
                source_parameters=dict(spec),historical_ready=False,publishable_geometry=False)

def gallery(layouts):
    if [p["mode"] for p in layouts]!=["R","A","B"]:raise ValueError("three independent panels required")
    s=VoxelScene.empty(256,32,256);s.fill(0,256,0,1,0,256,STONE)
    panels=[]
    for r,(ox,oz) in zip(layouts,((16,32),(80,32),(144,32))):
        if r["grid_boundaries"][-1]>48 or r["depth_display_mm"]>32000:raise ValueError("panel outside display")
        for p in r["parts"]:
            # Unknown longitudinal offsets are not being reconstructed: all
            # footprints use a common diagram baseline solely for display.
            depth=(p["depth_mm"] or r["depth_display_mm"]+0)
            n=(depth+500)//1000
            role=ROAD if p["kind"]=="passage_gap" else SOIL if r["mode"]=="R" else WALL if r["mode"]=="A" else TILE
            s.fill(ox+p["grid_start"],ox+p["grid_end"],0,1,oz,oz+n,role)
        if r["mode"]=="R":
            for dz,row in enumerate(("110","101","110","101","101")):
                for dx,v in enumerate(row):
                    if v=="1":s.put(ox+17+dx,0,oz+28+dz,GATE)
        else:_label(s,ox+18,oz+28,r["mode"])
        panels.append({"origin":[ox,oz],"layout":r,"display_y":0,"artificial_alignment":True})
    return s,dict(classification="PRIVATE_LOCAL_EVIDENCE_DISPLAY",panels=panels,spawn=[128,1,128],
                  height_of_historical_structure=None,global_origin=None,publishable_geometry=False,
                  historical_ready=False,scene_sha256=s.sha256())

