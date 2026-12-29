"""Independent Daming southern axial study, without a world/geographical origin."""
import numpy as np
from .composition import PALETTE

SOURCE="https://img.dpm.org.cn/Uploads/file/2025/07/17/1752722606mrRKbMRSX218986.pdf"
SITE="https://daminggong.net/"
REPORT="https://dfz.shaanxi.gov.cn/zslm/fzzlk/xbsxsz/szdylpdf/201404/P020240923623109161543.pdf#page=110"

def daming_plan():
    segments=[10,9,3,8,3,9,3,8,3,9,10];cur=-37;centers=[]
    for i,n in enumerate(segments):
        if i%2:centers.append(cur+n//2)
        cur+=n
    return {"classification":"PRIVATE_DAMING_SOUTH_STUDY","historical_ready":False,"publishable_geometry":False,"origin":None,
      "bounds":[-800,-1200,800,80],"danfeng":{"reported_width":74.5,"depth":33,"reported_clear_passage_width":8.5,
      "segments":segments,"passage_centers":centers,"quantization":"75m width and alternating 8/9m clear widths; each error <=0.5m; partition 3m candidate"},
      "side_gates":[{"id":"jianfu","x":-430,"width":36,"depth":18,"passages":3,"clear_width":5},
                    {"id":"wangxian","x":430,"width":34,"depth":18,"passages":3,"clear_width":5,"reported_width_range":[33,35]}],
      "xingan_late_reference":{"x_approx":-650,"width":28,"depth":18.9,"passages":2,"built":False,"reason":"phase and compound boundary separately unknown"},
      "yangzheng_gate":None,
      "axis":{"danfeng":0,"hanyuan":-610,"xuanzheng_gate":-780,"xuanzheng_hall":-910,"zichen_gate":-945,"zichen_hall":-1005},
      "axis_basis":"Reported approximately 780m from Danfeng to Xuanzheng gate; 170m Hanyuan to gate derived, 130m gate-to-hall, 35m hall-to-Zichen gate, 60m to hall. Unapproved local frame.",
      "hanyuan":{"reported_bays":[11,4],"reported_bay_width":5.3,"reported_height":15.6,"platform_model_height":16,
                 "reported_ramp_length":78,"grid_x":[round((i-5.5)*5.3) for i in range(12)],"grid_z":[-610+round((j-2)*5.3) for j in range(5)],
                 "terraced_footprints":"synthetic envelopes around reported bay grid; actual platforms not surveyed here",
                 "roof_and_towers":"private synthetic visualization, not a reconstruction"},
      "scope":"southern axial sample only; no fictitious full Daming outline, water, second wall or global registration","sources":[SOURCE,SITE,REPORT]}

def daming_regions(p):
    x,z,X,Z=p["bounds"];return [(i,j) for j in range(z//512,(Z-1)//512+1) for i in range(x//512,(X-1)//512+1)]

def render_daming_region(p,rx,rz):
    if p["historical_ready"] is not False or p["classification"]!="PRIVATE_DAMING_SOUTH_STUDY":raise ValueError("Unapproved local study only")
    x,z,X,Z=p["bounds"];ox,oz=rx*512,rz*512
    a=np.zeros((64,512,512),np.uint8);a[0]=PALETTE.index("minecraft:grass_block")
    road=PALETTE.index("minecraft:gravel");mud=PALETTE.index("minecraft:packed_mud");stone=PALETTE.index("minecraft:stone_bricks")
    wood=PALETTE.index("minecraft:oak_log");red=PALETTE.index("minecraft:terracotta");tile=PALETTE.index("minecraft:deepslate_tiles")
    def fill(b,y,Y,k):
        u,v,U,V=b;u,v,U,V=max(u,x,ox),max(v,z,oz),min(U,X,ox+512),min(V,Z,oz+512)
        if u<U and v<V:a[y:Y,v-oz:V-oz,u-ox:U-ox]=k
    def roof(rect,eave,pitch):
        u,v,U,V=rect
        for zz in range(v,V):
            rise=round(min(zz-v,V-1-zz)*pitch)
            fill((u,zz,U,zz+1),eave+rise,eave+rise+1,tile)
    def pavilion(rect,y,h,cols_x,cols_z):
        u,v,U,V=rect
        for xx in cols_x:
            for zz in cols_z:fill((xx,zz,xx+1,zz+1),y,y+h,red)
        for zz in (cols_z[0],cols_z[-1]):fill((u,zz,U,zz+1),y+h-1,y+h+1,wood)
        for xx in (cols_x[0],cols_x[-1]):fill((xx,v,xx+1,V),y+h-1,y+h+1,wood)
        roof((u-3,v-3,U+3,V+3),y+h+1,.36)
    # Axial walking corridor; unknown second wall and all unlocated wings remain grass.
    fill((-60,-1200,60,80),0,1,road)
    fill((-800,-5,800,5),0,1,road)
    fill((-800,-48,800,-40),0,1,road);fill((-800,40,800,48),0,1,road)
    # One gate plinth at its reported size, and independently hypothesized building elevation.
    def gate(cx,width,depth,segments):
        start=cx-width//2;v=-depth//2;end=start+width;V=v+depth
        fill((start,v,end,V),0,1,mud);fill((start,v,end,V),1,11,mud)
        u=start
        for i,n in enumerate(segments):
            if i%2:
                fill((u,v,u+n,V),0,1,road);fill((u,v,u+n,V),1,8,0)
                fill((u,v-32,u+n,v),0,1,road);fill((u,V,u+n,V+32),0,1,road)
            u+=n
        fill((start,v,end,V),11,12,stone)
        cols=sorted({start+3,end-4,*range(start+5,end-3,7)})
        pavilion((start+2,v+2,end-2,V-2),12,9,cols,[v+3,V-4])
        roof((start+8,v+7,end-8,V-7),27,.4)
    gate(0,75,33,p["danfeng"]["segments"])
    gate(-430,36,18,[7,5,3,5,3,5,8])
    gate(430,34,18,[6,5,3,5,3,5,7])
    # Reported axial positions indicated as paths/markers; no unknown halls erected.
    for v in (p["axis"]["xuanzheng_gate"],p["axis"]["xuanzheng_hall"],p["axis"]["zichen_gate"],p["axis"]["zichen_hall"]):
        fill((-28,v-2,28,v+3),0,1,stone)
    # Hanyuan stepped engineering platform, 16m quantized reported height.
    fill((-45,-635,45,-585),1,6,mud);fill((-40,-631,40,-589),6,11,stone);fill((-35,-626,35,-594),11,17,stone)
    # Continuously walkable stylized 78m southern ramp, 0->16m step distribution.
    for i in range(78):
        zz=-594+i;h=round(16*(77-i)/77)
        fill((-6,zz,7,zz+1),0,h+1,stone)
    q=p["hanyuan"]
    pavilion((-30,-621,30,-599),17,9,q["grid_x"],q["grid_z"])
    roof((-23,-619,24,-601),31,.45)
    # Hypothetical flanking pavilions and raised connection walks; not precise archaeological wings.
    for cx in (-75,75):
        fill((cx-13,-600,cx+14,-573),1,17,stone)
        pavilion((cx-10,-597,cx+11,-576),17,10,[cx-8,cx,cx+8],[-595,-587,-579])
        roof((cx-7,-594,cx+8,-579),32,.35)
        if cx<0:fill((cx+12,-597,-34,-592),16,17,stone)
        else:fill((35,-597,cx-12,-592),16,17,stone)
    return a

