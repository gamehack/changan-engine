"""Private north-axis candidate, not accepted palace or imperial city geometry."""
import numpy as np
from .metric_surface import surface_region,_validated,ROAD,OUTLINE
from .composition import PALETTE

GAZETTEER="https://dfz.shaanxi.gov.cn/zslm/fzzlk/xbsxsz/szdylpdf/201404/P020240923623109161543.pdf#page=110"
PLAZA="https://zjj.panjin.gov.cn/2025_02/05_09/content-506994.html"
AXIS="https://www.bjrd.gov.cn/fwhd/bjrdzz/bjrdzz2019/bjrdzz201907q/tbgz201907/202101/t20210106_2199247.html"
PROFILES="https://xnfz.nwu.edu.cn/file/up_document/2019/08/Bk5VvuL1HfA8Vmbj.pdf#page=4"

def court_axis_plan(d):
    _validated(d);x,z,X,Z=d["north_reservation"]
    if [x,z,X,Z]!=[-1351,0,1450,3336]:raise ValueError("Expected separate M4.7 north reservation")
    return {"classification":"PRIVATE_NORTH_AXIS_CANDIDATE","historical_ready":False,"publishable_geometry":False,
      "origin":None,"bounds":[x,z,X,Z],"palace":{"bounds":[x,z,X,1492],"wall_thickness":18,
      "north_gate_count":3,"south_gate_count":5,"north_gate_centers":[-900,0,900],
      "south_gate_centers":[-1000,-500,0,500,1000],"reported_perimeter_m":8600,"reported_area_km2":4.2,
      "computed_perimeter_m":2*(X-x+1492),"computed_area_km2":(X-x)*1492/1e6,
      "width_assumption":"same EW span as imperial B-table2; not an independent measured palace width"},
      "plaza":{"bounds":[x,1492,X,1932],"width":440,"basis":"secondary exhibition report; assumed placed within NS profile"},
      "imperial":{"bounds":[x,1932,X,Z],"wall_thickness":12,"south_gate_centers":[-900,0,900],
      "north_gate_centers":[0],"basis":"width from B-table2; depth after assumed 440m plaza; wall and gate locations synthetic"},
      "chengtian_passages":[-14,0,14],"chengtian_passage_width":7,"chengtian_width_basis":"three passages reported; widths and span assumed",
      "axial_road_widths":{"outer_road":150,"inside":24},"unknown":{"actual_gate_coordinates":None,"buildings":None,
      "wall_height":None,"historical_750_phase":None},"daming_palace_location":None,
      "source_urls":[GAZETTEER,PLAZA,AXIS,PROFILES]}

def court_regions(p):
    x,z,X,Z=p["bounds"];return [(i,j) for j in range(z//512,(Z-1)//512+1) for i in range(x//512,(X-1)//512+1)]

def render_court_region(d,p,rx,rz):
    if p["classification"]!="PRIVATE_NORTH_AXIS_CANDIDATE" or p["historical_ready"] is not False:raise ValueError("Private candidate only")
    x,z,X,Z=p["bounds"];ox,oz=rx*512,rz*512
    a=np.zeros((32,512,512),np.uint8);a[0]=surface_region(d,rx,rz)
    def fill(b,y,Y,k):
        u,v,U,V=b;u,v,U,V=max(u,x,ox),max(v,z,oz),min(U,X,ox+512),min(V,Z,oz+512)
        if u<U and v<V:a[y:Y,v-oz:V-oz,u-ox:U-ox]=k
    tile=PALETTE.index("minecraft:deepslate_tiles");wood=PALETTE.index("minecraft:oak_log");red=PALETTE.index("minecraft:terracotta");stone=PALETTE.index("minecraft:stone_bricks")
    fill(p["plaza"]["bounds"],0,1,ROAD)
    # Axial route crosses the entire local reservation.
    fill([-12,0,12,Z],0,1,ROAD)
    for kind in ("palace","imperial"):
        q=p[kind];u,v,U,V=q["bounds"];th=q["wall_thickness"]
        for b in [[u,v,U,v+th],[u,V-th,U,V],[u,v+th,u+th,V-th],[U-th,v+th,U,V-th]]:
            fill(b,0,1,OUTLINE);fill(b,1,10,OUTLINE)
        for side,zz in (("north",v),("south",V-th)):
            for c in q[side+"_gate_centers"]:
                if kind=="palace" and side=="south" and c==0:continue
                b=[c-8,zz,c+8,zz+th];fill(b,0,1,ROAD);fill(b,1,10,0)
                # Interior corridor to transverse collector. Gates remain non-reconstructed openings.
                if side=="north":fill([c-8,v+th,c+8,v+th+50],0,1,ROAD)
                else:fill([c-8,V-th-50,c+8,V-th],0,1,ROAD)
        for zz in (v+th+42,V-th-50):fill([u+th,zz,U-th,zz+8],0,1,ROAD)
    # Cheng Tian gate study: separate hypothetical 45m span, three 7m openings,
    # based only on reported passage count, not a reconstruction of height/structure.
    b=[-22,1474,23,1492];fill(b,0,1,OUTLINE);fill(b,1,10,OUTLINE)
    for c in p["chengtian_passages"]:
        passage=[c-3,1474,c+4,1492];fill(passage,0,1,ROAD);fill(passage,1,8,0)
        fill([c-3,1450,c+4,1474],0,1,ROAD)
    fill([-22,1474,23,1492],10,11,stone)
    # Red-timber pavilion and deep double-tiered tile roof, engineering visual hypothesis.
    for xx in range(-20,22,7):
        for zz in (1475,1490):
            fill([xx,zz,xx+1,zz+1],11,18,wood)
    for zz in (1475,1490):fill([-20,zz,22,zz+1],17,19,red)
    for xx in (-20,21):fill([xx,1475,xx+1,1491],17,19,red)
    for zz in range(1471,1495):
        rise=min(zz-1471,1494-zz)//3
        fill([-25,zz,26,zz+1],19+rise,20+rise,tile)
    fill([-16,1478,17,1488],23,25,red)
    for zz in range(1476,1490):
        rise=min(zz-1476,1489-zz)//2
        fill([-19,zz,20,zz+1],25+rise,26+rise,tile)
    return a
