"""Private market candidates: evidence-bound reported extent, synthetic interior geometry."""
from .metric_surface import surface_region,_validated,ROAD,OUTLINE
from .composition import PALETTE
import numpy as np

SOURCE_CASS="https://www.cass.cn/xueshuchengguo/wenzhexuebulishixuebu/201701/t20170106_3372549.shtml"
SOURCE_MUSEUM="https://www.sxhm.com/info/industry/detail/13160.html"
SOURCE_REPORT="https://finance.sina.cn/sa/2006-11-30/detail-ikkntiam0800180.d.html"

def market_plan(d,id):
    _validated(d);r=next((p for p in d["plots"] if p["id"]==id),None)
    if id not in ("W4-05","E4-05") or not r or r["withheld"] or r["kind"]!="market":raise ValueError("Eligible market reservation required")
    west=id.startswith("W");w,depth=(927,1031) if west else (1000,1000)
    a,b,A,B=r["reservation"];x=(a+A-w)//2;z=(b+B-depth)//2;X=x+w;Z=z+depth
    if not(a+7<=x<X<=A-7 and b+7<=z<Z<=B-7):raise ValueError("Market evidence envelope cannot fit reservation")
    xs=[x+round(w/3),x+round(2*w/3)];zs=[z+round(depth/3),z+round(2*depth/3)]
    main=[]
    for u in xs:main.append([u-8,b,u+8,B])
    for v in zs:main.append([a,v-8,A,v+8])
    # Ring lane (D assumption) links frontage on exterior edges.
    ring=[[x+2,z+2,X-2,z+7],[x+2,Z-7,X-2,Z-2],[x+2,z+7,x+7,Z-7],[X-7,z+7,X-2,Z-7]]
    xb=[(x+7,xs[0]-8),(xs[0]+8,xs[1]-8),(xs[1]+8,X-7)]
    zb=[(z+7,zs[0]-8),(zs[0]+8,zs[1]-8),(zs[1]+8,Z-7)]
    districts=[];shops=[];alleys=[]
    for i,(v,V) in enumerate(zb):
        for j,(u,U) in enumerate(xb):
            districts.append([u,v,U,V]);label=f"{i}{j}"
            # Two facing rows of stores on main/edge roads; surrounding five-cell service alleys.
            alleys += [[u+13,v+13,U-13,v+18],[u+13,V-18,U-13,V-13],
                       [u+13,v+18,u+18,V-18],[U-18,v+18,U-13,V-18],
                       [u+13,v,u+18,v+18],[u+13,V-18,u+18,V]]
            for side in ("north","south","west","east"):
                horizontal=side in ("north","south")
                lo,hi=(u,U) if horizontal else (v,V)
                for k,c in enumerate(range(lo+20,hi-32,18)):
                    if side=="north":box=[c,v+1,c+12,v+12];target=[c+6,v+2]
                    elif side=="south":box=[c,V-12,c+12,V-1];target=[c+6,V-3]
                    elif side=="west":box=[u+1,c,u+12,c+12];target=[u+2,c+6]
                    else:box=[U-12,c,U-1,c+12];target=[U-3,c+6]
                    tx,tz=target
                    if side=="north":approach=[tx-1,v-1,tx+2,tz+1]
                    elif side=="south":approach=[tx-1,tz,tx+2,V+1]
                    elif side=="west":approach=[u-1,tz-1,tx+1,tz+2]
                    else:approach=[tx,tz-1,U+1,tz+2]
                    shops.append({"id":f"{label}-{side}-{k}","box":box,"side":side,"target":target,"approach":approach,"district":label})
    gates=[[u,z] for u in xs]+[[u,Z-1] for u in xs]+[[x,v] for v in zs]+[[X-1,v] for v in zs]
    return {"id":id,"kind":"market","classification":"PRIVATE_MARKET_CANDIDATE","historical_ready":False,"publishable_geometry":False,"origin":None,
            "reservation":r["reservation"],"bounds":[x,z,X,Z],"size":[w,depth],"reported_width_m":16 if west else None,
            "road_width_m":16,"road_width_basis":"reported west street measurement; extent chronology unresolved" if west else "engineering assumption only",
            "extent_basis":"reported west archaeological range (modern reference only)" if west else "area-based square engineering hypothesis",
            "districts":districts,"main_roads":main,"ring":ring,"alleys":alleys,"shops":shops,"gates":gates,
            "intersections":[[u,v] for u in xs for v in zs],"source_urls":[SOURCE_CASS,SOURCE_MUSEUM,SOURCE_REPORT] if west else [SOURCE_CASS],
            "unknown":{"absolute_origin":None,"750_phase":None,"gate_count":None,"district_exact_boundaries":None,"shop_count":None,"elevation":None}}

def market_regions(p):
    x,z,X,Z=p["reservation"];return [(a,b) for b in range(z//512,(Z-1)//512+1) for a in range(x//512,(X-1)//512+1)]

def render_market_region(d,p,rx,rz):
    if p["classification"]!="PRIVATE_MARKET_CANDIDATE" or p["historical_ready"] is not False:raise ValueError("Unapproved market only")
    ox,oz=rx*512,rz*512;a=np.zeros((32,512,512),np.uint8);a[0]=surface_region(d,rx,rz)
    x,z,X,Z=p["bounds"];u,v,U,V=p["reservation"]
    def fill(rect,y,Y,k):
        b,c,B,C=rect;b,c,B,C=max(b,u,ox),max(c,v,oz),min(B,U,ox+512),min(C,V,oz+512)
        if b<B and c<C:a[y:Y,c-oz:C-oz,b-ox:B-ox]=k
    stone=PALETTE.index("minecraft:stone_bricks");wood=PALETTE.index("minecraft:oak_log");tile=PALETTE.index("minecraft:deepslate_tiles")
    for rect in p["main_roads"]+p["ring"]+p["alleys"]:fill(rect,0,1,ROAD)
    for rect in [[x,z,X,z+2],[x,Z-2,X,Z],[x,z+2,x+2,Z-2],[X-2,z+2,X,Z-2]]:fill(rect,1,5,OUTLINE)
    for gx,gz in p["gates"]:
        if gz in (z,Z-1):
            rect=[gx-8,gz if gz==z else gz-1,gx+8,gz+2 if gz==z else gz+1]
        else:rect=[gx if gx==x else gx-1,gz-8,gx+2 if gx==x else gx+1,gz+8]
        fill(rect,0,1,ROAD);fill(rect,1,5,0)
    for q in p["shops"]:
        b,c,B,C=q["box"];side=q["side"]
        if B<=ox or C<=oz or b>=ox+512 or c>=oz+512:continue
        fill(q["box"],0,1,stone)
        # Back wall and side supports, open frontage, timber posts, tiled pitched roof.
        if side in ("north","south"):
            back=[b,C-1,B,C] if side=="north" else [b,c,B,c+1]
            front=c if side=="north" else C-1
            for xx in (b,b+3,B-4,B-1):fill([xx,front,xx+1,front+1],1,5,wood)
            for zz in range(c,C):
                rise=min(zz-c,C-1-zz)//2
                fill([b,zz,B,zz+1],5+rise,6+rise,tile)
            for xx in (b,B-1):fill([xx,c,xx+1,C],1,4,OUTLINE)
        else:
            back=[B-1,c,B,C] if side=="west" else [b,c,b+1,C]
            front=b if side=="west" else B-1
            for zz in (c,c+3,C-4,C-1):fill([front,zz,front+1,zz+1],1,5,wood)
            for xx in range(b,B):
                rise=min(xx-b,B-1-xx)//2
                fill([xx,c,xx+1,C],5+rise,6+rise,tile)
            for zz in (c,C-1):fill([b,zz,B,zz+1],1,4,OUTLINE)
        fill(back,1,4,OUTLINE)
    for q in p["shops"]:
        b,c,B,C=q["approach"];b,c,B,C=max(b,u,ox),max(c,v,oz),min(B,U,ox+512),min(C,V,oz+512)
        if b<B and c<C:
            area=a[:,c-oz:C-oz,b-ox:B-ox]
            if np.any(area[1:3]!=0):raise ValueError("Blocked shop approach")
            area[0]=ROAD
    return a

