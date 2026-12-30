"""WM0: West Market in an independent, local metric coordinate system.

The plan is a period-aware research candidate, not a surveyed AD750 reconstruction.
Bounds use half-open integer metres; x east, z south. No absolute positioning.
"""
from __future__ import annotations

SOURCE = {
    "HE": {"url": "https://www.sohu.com/a/776660886_501362", "kind": "excavator article, public repost, 2024"},
    "CASS": {"url": "https://www.cass.cn/xueshuchengguo/wenzhexuebulishixuebu/201701/t20170106_3372549.shtml", "kind": "first-person excavation research, 2017"},
    "SXHM": {"url": "https://www.sxhm.com/info/industry/detail/13160.html", "kind": "museum-hosted field summary, 2016"},
    "MUSEUM": {"url": "https://www.museumschina.cn/museums/details?id=202208241417019519", "kind": "museum directory, secondary"},
    "LIUDIAN": {"url": "https://zh.wikisource.org/zh-hant/唐六典/卷20", "kind": "institutional text"},
    "HUIYAO": {"url": "https://zh.wikisource.org/zh-hant/唐會要/卷086", "kind": "institutional text, later compilation"},
    "DUNHUANG": {"url": "https://ip.e-dunhuang.com/article/3.html", "kind": "digital archive licensing"},
    "WUTAI": {"url": "https://whc.unesco.org/en/list/1279/", "kind": "Tang surviving high-status timber analog"},
    "PMC": {"url": "https://www.planetminecraft.com/project/tang-dynasty-chinese-cities-at-7th-ad/", "kind": "non-metric creative map, reuse unverified"},
    "HW": {"url": "https://www.historyworlds.org/changan/index.html", "kind": "simplified visual reference, redistribution forbidden"},
    "PEOPLE": {"url": "https://art.people.com.cn/n1/2018/1106/c226026-30384619.html", "kind": "museum interview, object context"}
}

def evidence_plan():
    def claim(id, value, grade, sources, qualification):
        return dict(id=id, value=value, grade=grade, sources=sources, qualification=qualification)
    claims = [
        claim("extent",[927,1031],"A",["HE","SXHM"],"measured overall enclosure; no surveyed AD750 absolute origin"),
        claim("wall_base",4,"A",["HE","CASS"],"north/east excavated foundation approximate; elevation unknown"),
        claim("gate_count",8,"B",["HE"],"documentary and alignment inference, no discovered gate remains"),
        claim("north_road_offset",336,"A",["HE"],"local distance, engineering axis convention not independently survey-registered"),
        claim("east_road_offset",293,"A",["HE"],"local distance from east perimeter; axis convention candidate"),
        claim("ns_street_spacing",309,"A",["HE"],"earlier study; newer intersection observation 305 m"),
        claim("ew_street_spacing",327,"A",["HE"],"earlier reported overall measurement"),
        claim("road_width",16,"A",["HE","SXHM"],"excavated road remains; phase-specific 750 width unresolved"),
        claim("ring_width",14,"A",["HE"],"approximate parallel borderline road"),
        claim("shop_width",[4,10],"A",["HE"],"frontage excavated; upper structure and inventory unknown"),
        claim("shop_depth_min_approx",3,"A",["HE"],"observed surviving shop bases; not maximum depth"),
        claim("rear_alley_and_workshop",True,"A",["CASS","SXHM"],"differing excavated service passages and production evidence; no full network map"),
        claim("early_drain",[0.75,0.9],"A",["HE","SXHM"],"wood-reinforced early channel, quantized candidate for 750"),
        claim("late_drain",{"width":1.15,"depth":0.65},"A",["HE"],"later masonry; excluded from default 750 scene"),
        claim("northeast_slab_bridge",[5.5,1.75],"A",["HE","SXHM"],"connected late masonry drains; do not certify as 750"),
        claim("pool_northwest",True,"B",["HE"],"Changan zhi text dates pond to 701–705; exact footprint unknown"),
        claim("channel_width_conflict",[3.4,34],"B",["HE","MUSEUM"],"conflicting published secondary numbers; no final dimensions"),
        claim("bone_workshop","west avenue mid-south east side; south avenue area also found","A",["HE","SXHM","CASS"],"relative report only; exact local location not locked"),
        claim("trade_objects",["ceramics","bone ornaments","grinding tools","gemstone","Kaiyuan coins"],"A",["CASS","SXHM"],"excavated in mixed layers; exhibit sample, not dated shop inventory"),
        claim("market_hours","midday to before sunset","B",["LIUDIAN","HUIYAO"],"institutional descriptions; drum counts differ"),
        claim("office","market officials; exact archaeological site uncertain","B",["LIUDIAN","SXHM"],"do not locate a palace arbitrarily"),
        claim("timber_visual","timber beams/posts/tiled eaves","C",["WUTAI","DUNHUANG"],"comparative, later or high-status examples; shop scale must differ"),
        claim("shop_program","ceramic/textile/food/bone/jewelry/goods/spice/storage","D",["CASS","SXHM","PEOPLE"],"candidate thematic assignment; not claimed exact historic address"),
    ]
    W,D=927,1031
    # Coordinate datum is an explicit convention; use consistent half-open bounds.
    x=[W-293-309,W-293];z=[336,336+327]
    xr=[[u-8,u+8] for u in x];zr=[[u-8,u+8] for u in z]
    inner=18
    xb=[(inner,xr[0][0]),(xr[0][1],xr[1][0]),(xr[1][1],W-inner)]
    zb=[(inner,zr[0][0]),(zr[0][1],zr[1][0]),(zr[1][1],D-inner)]
    cells=[dict(id=f"{i+1}-{j+1}",bounds=[a,b,A,B],classification="candidate_block",historical_shop_count=None)
           for i,(b,B) in enumerate(zb) for j,(a,A) in enumerate(xb)]
    gates=[dict(side=side,center=[u,v],grade="B",elevation=None)
           for side,coords in (("north",[(u,0) for u in x]),("south",[(u,D-1) for u in x]),
             ("west",[(0,v) for v in z]),("east",[(W-1,v) for v in z])) for u,v in coords]
    return dict(classification="PRIVATE_WEST_MARKET_750_STUDY",target_year=750,
        historical_ready=False,publishable_geometry=False,absolute_origin=None,
        axis_convention="local NW; x east, z south; reported offsets interpreted as axes pending survey verification",
        bounds=[0,0,W,D],axes_x=x,axes_z=z,road_width=16,wall_base=4,ring_width=14,
        xroads=xr,zroads=zr,districts=cells,gates=gates,sample_bounds=[x[1]-64,z[0]-64,x[1]+64,z[0]+64],
        unresolved=dict(north_cross_distance_m=[305,309],channel_width_m=[3.4,34],pool_shape=None,gate_elevation=None,
          office_position=None,exact_750_surface=None,shop_counts=None,ancient_elevation=None,gate_appearance=None),
        chronology={"750":{"gutter":"early_timber_candidate","coin":"Kaiyuan candidate"},
          "excluded":["late_brick","late_stone_culvert","Qianyuan_coin_758_or_later"],"interpretation":"early plausible, not independently dated to a single year"},
        sources={k:dict(v) for k,v in SOURCE.items()},claims=claims,
        reference_assets=[dict(source=k,usage="reference_only",import_allowed=False) for k in ("DUNHUANG","WUTAI","PMC","HW","PEOPLE")])


# WM1: eight differentiated commercial functions; all are candidate locations.
# Shapes, props and material variation are original, not copied from a map.
TYPES = (
    ("ceramic", "light_gray_terracotta", "bricks", ("flower_pot","terracotta","white_terracotta")),
    ("silk", "yellow_terracotta", "green_terracotta", ("red_wool","cyan_wool","white_wool")),
    ("food", "packed_mud", "brown_terracotta", ("hay_block","cauldron","barrel")),
    ("bone", "white_terracotta", "gray_terracotta", ("bone_block","stonecutter","smooth_sandstone")),
    ("jewelry", "orange_terracotta", "cyan_terracotta", ("cut_copper","calcite","amethyst_block")),
    ("spice", "terracotta", "yellow_terracotta", ("barrel","yellow_wool","orange_terracotta")),
    ("general", "mud_bricks", "gray_terracotta", ("barrel","oak_planks","hay_block")),
    ("warehouse", "brown_terracotta", "dark_oak_planks", ("barrel","hay_block","chiseled_bookshelf")),
)
# Only block names/states here; no custom texture or resource pack.
def _state(name, **properties):
    return "minecraft:"+name+("["+",".join(f"{k}={v}" for k,v in sorted(properties.items()))+"]" if properties else "")


class Palette:
    def __init__(self):
        self.names=["minecraft:air"]
    def id(self,name):
        if not name.startswith("minecraft:"):name="minecraft:"+name
        if name not in self.names:self.names.append(name)
        return self.names.index(name)


def _transform(side, u, d, start, front):
    # Front faces the street, d increases inward. u follows global positive street axis.
    if side=="south":return start+u,front-d
    if side=="north":return start+u,front+d
    if side=="east":return front-d,start+u
    if side=="west":return front+d,start+u
    raise ValueError(side)


def _build_lot(a,pal,side,start,front,w,kind,variant):
    import numpy as np
    import hashlib
    data=TYPES[kind];name,wall,accent,goods=data
    depth=14+(variant%3)*2
    house=6+(kind%3)
    if name=="warehouse":house=9
    ywall=12+(variant%2)
    roofbase=ywall+1
    timber=("stripped_spruce_log","stripped_dark_oak_log","stripped_oak_log")[variant%3]
    roof=("deepslate_tile","deepslate_brick","polished_blackstone_brick")[variant%3]
    back_open=w//2
    forward={"north":"north","south":"south","west":"west","east":"east"}[side]
    inward={"north":"south","south":"north","west":"east","east":"west"}[side]
    # State direction for each placed stair is expressed globally; no after-the-fact rotation.
    lot=np.zeros((32,depth+1,w),dtype=np.uint8)
    lot[:8]=pal.id("dirt")
    lot[8]=pal.id("packed_mud")
    def fill(u0,d0,y0,u1,d1,y1,block):
        assert 0<=u0<u1<=w and 0<=d0<d1<=depth+1 and 0<=y0<y1<=32,(u0,d0,y0,u1,d1,y1)
        lot[y0:y1,d0:d1,u0:u1]=pal.id(block)
    def block(u,d,y,name):fill(u,d,y,u+1,d+1,y+1,name)
    # Veranda, threshold, earthen yard, masonry footings and interior floor.
    fill(0,0,8,w,house,9,"packed_mud" if variant%3 else "mud_bricks")
    fill(1,1,8,w-1,house-1,9,"spruce_planks" if kind%2 else "packed_mud")
    # Uprights and wall panel infill. Front intentionally open, with a broad doorway.
    for u in (0,w-1):
        fill(u,1,9,u+1,house, ywall,wall)
        # Earthen wall infill framed by timber sill/rail and posts.
        fill(u,1,9,u+1,house,10,"mud_bricks")
        fill(u,1,ywall-1,u+1,house,ywall,"stripped_spruce_log")
        for d in (1,house-1):fill(u,d,9,u+1,d+1,roofbase,timber)
        if house>=7:
            fill(u,3,10,u+1,4,12,"spruce_fence")
            if house>=8:fill(u,5,10,u+1,6,12,"spruce_fence")
    for u in range(w):
        if u not in (back_open,):
            fill(u,house-1,9,u+1,house,ywall,wall)
    columns=[0,w-1]
    if w>=8:columns.append(2 if variant%2 else w-3)
    columns=[u for u in columns if u!=back_open]
    for u in columns:fill(u,1,9,u+1,2,roofbase,timber)
    fill(0,1,ywall,w,2,roofbase,"dark_oak_planks")
    fill(0,house-1,ywall,w,house,roofbase,"dark_oak_planks")
    # Side-wall lattices, front transom and timber beams under eaves.
    for u in range(1,w-1):
        if u!=back_open and u%2==variant%2:
            block(u,1,ywall-1,"spruce_fence")
    # Exposed sill and bracket-like corbels at the columns; not temple-scale dougong.
    for u in (0,w-1):
        block(u,1,9,"chiseled_stone_bricks")
        block(u,0,ywall-1,"dark_oak_planks")
        block(u,0,ywall,"stripped_spruce_log")
        block(u,1,ywall-2,"stripped_spruce_log")
    for u in range(1,w-1):
        if u!=back_open:
            block(u,1,ywall,"stripped_dark_oak_log")
    # Sheltered street-facing display outside the hall (at the veranda edge).
    display_u=1 if variant%2==0 else w-2
    if w>5 and display_u!=back_open:
        block(display_u,0,9,"spruce_planks")
        block(display_u,0,10,goods[(variant+2)%3])
    # Two distinct structural ridge directions, with stepped ends, eaves and wall infill.
    # A continuous timber deck and solid tile backing avoid visible horizontal roof gaps.
    fill(0,0,ywall,w,house+1,ywall+1,"dark_oak_planks")
    perpendicular=w>=8 and variant%3==0
    roof_orientation="perpendicular" if perpendicular else "parallel"
    if perpendicular:
        pos="east" if side in ("north","south") else "south"
        neg="west" if side in ("north","south") else "north"
        for u in range(w):
            dist=min(u,w-1-u);y=roofbase+dist//2
            if u in (0,w-1) or u==w//2:top=_state(roof+"_slab",type="bottom",waterlogged="false")
            elif dist%2:top=_state(roof+"_stairs",facing=pos if u<w/2 else neg,half="bottom",shape="straight",waterlogged="false")
            else:top=_state(roof+"_slab",type="top",waterlogged="false")
            fill(u,0,y,u+1,house+1,y+1,top)
            if y>roofbase:fill(u,0,y-1,u+1,house+1,y,roof+"s")
            if y>roofbase:
                fill(u,1,roofbase,u+1,2,y,wall);fill(u,house-1,roofbase,u+1,house,y,wall)
        r=roofbase+(w-1)//4
        fill(w//2,0,r,w//2+1,house+1,r+1,_state(roof+"_slab",type="double",waterlogged="false"))
    else:
        for d in range(0,house+1):
            dist=min(d,house-d);y=roofbase+dist//2
            if d==0 or d==house:top=_state(roof+"_slab",type="bottom",waterlogged="false")
            elif d==house//2 and house%2==0:top=_state(roof+"_slab",type="top",waterlogged="false")
            elif dist%2:top=_state(roof+"_stairs",facing=inward if d<house/2 else forward,half="bottom",shape="straight",waterlogged="false")
            else:top=_state(roof+"_slab",type="top",waterlogged="false")
            fill(0,d,y,w,d+1,y+1,top)
            if y>roofbase:fill(0,d,y-1,w,d+1,y,roof+"s")
            if y>roofbase:fill(0,d,roofbase,1,d+1,y,wall);fill(w-1,d,roofbase,w,d+1,y,wall)
        fill(0,house//2,roofbase+house//4,w,house//2+1,roofbase+house//4+1,_state(roof+"_slab",type="double",waterlogged="false"))
    # Counter on one side. Player route from façade through shop to yard remains unobstructed.
    cu=1 if variant%2==0 else w-2
    for d in range(2,min(house-1,5)):
        block(cu,d,9,"spruce_planks")
        if d%2==0:block(cu,d,10,goods[d%3])
    # Secondary display rack opposite wall, leaving centre aisle.
    ou=w-2 if cu==1 else 1
    if w>=7:
        block(ou,house-2,9,goods[variant%3])
        block(ou,house-3,9,"dark_oak_planks")
        block(ou,house-3,10,goods[(variant+1)%3])
    # A modest coloured hanging cloth/awning swatch, not a false historical shop sign.
    if name in {"silk","food","spice","ceramic"}:
        cloth={"silk":"cyan_wool","food":"brown_wool","spice":"yellow_wool","ceramic":"white_wool"}[name]
        block(cu,0,ywall-1,cloth)
        if w>=8 and name=="silk":block(cu+1 if cu==1 else cu-1,0,ywall-1,"red_wool")
    # Enclosed work yard, back access and secondary function. Keep central axis open.
    for d in range(house+1,depth):
        fill(0,d,9,1,d+1,11,wall);fill(w-1,d,9,w,d+1,11,wall)
    for u in range(w):
        if u!=back_open:block(u,depth,9,wall)
    if name in {"ceramic","bone","warehouse","food","spice"}:
        for d in range(depth-4,depth-1):
            block(cu,d,9,goods[(d+variant)%3])
        if name in {"ceramic","bone","food"} and w>=7:
            block(ou,depth-3,9,"crafting_table")
            block(ou,depth-2,9,"furnace")
    else:
        for d in range(depth-3,depth-1):
            block(cu,d,9,"barrel")
        if w>=7:block(ou,depth-3,9,"spruce_planks")
    # Supported secondary lean-to: pair of beams and four visible corner uprights.
    # No airborne strip detached from its rear yard walls.
    if w>=8 and variant%3!=0:
        side_left=variant%2==0
        u0=0 if side_left else w-2
        u1=u0+2
        for u in (u0,u1-1):
            for d in (depth-4,depth-1):
                fill(u,d,9,u+1,d+1,13,timber)
            fill(u,depth-4,12,u+1,depth,13,"dark_oak_planks")
            for d in range(depth-4,depth):
                block(u,d,13,_state(roof+"_slab",type="bottom",waterlogged="false"))
        fill(u0,depth-4,12,u1,depth-3,13,"dark_oak_planks")
        fill(u0,depth-1,12,u1,depth,13,"dark_oak_planks")
    sig=hashlib.sha256(lot.tobytes()+str((side,kind,variant)).encode()).hexdigest()
    route=[]
    for d in range(depth+1):
        for u in range(w):
            x,z=_transform(side,u,d,start,front)
            assert 0<=x<a.shape[2] and 0<=z<a.shape[1]
            assert not a[9:,z,x].any(), ("overlapping lots",side,start,front,w,d,u)
            a[:,z,x]=lot[:,d,u]
        x,z=_transform(side,back_open,d,start,front)
        assert a[9,z,x]==a[10,z,x]==0 and a[8,z,x]!=0,(name,side,d,back_open)
        route.append([x,z])
    return dict(kind=name,width=w,depth=depth,side=side,front=[start,front],route=route,signature=sig,grade="D",interior=True,roof_orientation=roof_orientation)


def _service_courts(a,pal,shops):
    """Four distinct inner-yard candidates; rear approaches remain traversable."""
    import hashlib
    names=("warehouse and receiving yard","ceramic preparation yard",
           "merchant rest and covered storage","textile finishing yard")
    records=[]
    for i,(mx,mz) in enumerate(((False,False),(True,False),(False,True),(True,True))):
        def pt(u,v):return (127-u if mx else u,127-v if mz else v)
        def fill(u0,v0,y0,u1,v1,y1,block):
            x,z=pt(u0,v0);X,Z=pt(u1-1,v1-1)
            a[y0:y1,min(z,Z):max(z,Z)+1,min(x,X):max(x,X)+1]=pal.id(block)
        def one(u,v,y,b):fill(u,v,y,u+1,v+1,y+1,b)
        def shed(u,v,w,d,roof,wall,open_front=True):
            # Two/three timber bays with visible posts and windows; roof is truly supported.
            fill(u,v,8,u+w,v+d,9,"mud_bricks")
            fill(u+1,v+1,8,u+w-1,v+d-1,9,"spruce_planks")
            base=13
            for x in (u,u+w-1):
                fill(x,v+1,9,x+1,v+d-1,12,wall)
                fill(x,v+1,9,x+1,v+d-1,10,"mud_bricks")
                fill(x,v,12,x+1,v+d,13,"stripped_spruce_log")
                for z in (v,v+d//2,v+d-1):fill(x,z,9,x+1,z+1,base,"stripped_spruce_log")
                for z in (v+2,v+d-3):fill(x,z,10,x+1,z+1,12,"spruce_fence")
            for z in (v,v+d-1):fill(u,z,12,u+w,z+1,13,"dark_oak_planks")
            fill(u,v+d-1,9,u+w,v+d,12,wall)
            fill(u,v+d-1,9,u+w,v+d,10,"mud_bricks")
            for x in (u,u+w//2,u+w-1):fill(x,v+d-1,9,x+1,v+d,base,"stripped_spruce_log")
            for x in (u+2,u+w-3):fill(x,v+d-1,10,x+1,v+d,12,"spruce_fence")
            for x in (u,u+w//2-2,u+w-1):
                fill(x,v,9,x+1,v+1,base,"stripped_spruce_log")
                one(x,v,9,"chiseled_stone_bricks")
            if not open_front:
                fill(u,v,9,u+w,v+1,12,wall)
                fill(u+w//2,v,9,u+w//2+1,v+1,12,"air")
            f="south" if mz else "north";b="north" if mz else "south"
            for dz in range(d):
                dist=min(dz,d-1-dz);y=base+dist//2
                block=_state(roof+"_slab",type="bottom",waterlogged="false") if dz in (0,d-1) else _state(roof+"_stairs",facing=b if dz<d//2 else f,half="bottom",shape="straight",waterlogged="false")
                fill(u,v+dz,y,u+w,v+dz+1,y+1,block)
                if y>base:fill(u,v+dz,base,u+1,v+dz+1,y,wall);fill(u+w-1,v+dz,base,u+w,v+dz+1,y,wall)
            ridge=base+(d-1)//4
            fill(u,v+d//2,ridge,u+w,v+d//2+1,ridge+1,_state(roof+"_slab",type="double",waterlogged="false"))
        # The courtyard is compact but has two independent 2m access routes.
        fill(3,3,8,31,31,9,"packed_mud")
        fill(15,3,8,18,34,9,"coarse_dirt")
        fill(3,15,8,34,18,9,"coarse_dirt")
        for u in (3,30):
            for v in range(3,31):
                if v not in range(14,19):one(u,v,9,"mud_bricks")
        for v in (3,30):
            for u in range(3,31):
                if u not in range(14,19):one(u,v,9,"mud_bricks")
        if i==0:
            shed(5,5,9,8,"deepslate_tile","packed_mud")
            shed(19,20,10,8,"deepslate_brick","brown_terracotta")
            for u in (6,8,10,12):
                for v in (7,9,11):one(u,v,9,"barrel");one(u,v,10,"hay_block" if u%4 else "spruce_planks")
            for u in (20,23,26):fill(u,23,9,u+2,26,11,"hay_block")
            fill(5,21,8,13,28,9,"mud_bricks")
            for u in (6,10):fill(u,23,9,u+2,25,11,"barrel")
            # A distinct receiving platform and stacking racks in the former empty corner.
            fill(20,5,8,29,13,9,"mud_bricks")
            for u,v in ((21,6),(25,6),(22,10),(26,10)):
                fill(u,v,9,u+2,v+2,10,"barrel")
                if (u+v)%2:one(u,v,10,"hay_block")
            for u in (20,28):
                fill(u,5,9,u+1,6,11,"stripped_spruce_log")
                fill(u,12,9,u+1,13,11,"stripped_spruce_log")
        elif i==1:
            shed(5,5,9,8,"deepslate_brick","light_gray_terracotta")
            for u in (6,9,12):
                for v in (8,11):one(u,v,9,"terracotta");one(u,v,10,"flower_pot")
            # Kiln-form comparative candidate, not a recorded exact kiln footprint.
            for u in range(21,28):
                for v in range(5,12):
                    if (u-24)**2+(v-8)**2<=10:fill(u,v,9,u+1,v+1,12,"bricks")
            fill(24,8,12,25,9,15,"bricks");fill(5,20,8,13,28,9,"packed_mud")
            for u in (6,9,12):one(u,23,9,"crafting_table");one(u,24,9,"terracotta")
            shed(20,21,8,7,"deepslate_tile","mud_bricks")
            for u,v in ((6,21),(11,25),(23,25),(26,26)):one(u,v,9,"terracotta")
            fill(20,5,8,29,13,9,"mud_bricks")
        elif i==2:
            shed(5,5,9,8,"deepslate_tile","yellow_terracotta")
            for u in (6,11):
                one(u,7,9,"spruce_stairs");one(u,9,9,"oak_planks");one(u,11,9,"spruce_stairs")
            shed(20,5,9,8,"deepslate_brick","brown_terracotta")
            for u in (21,24,27):one(u,8,9,"barrel")
            for u in (6,10,22,26):
                one(u,13,9,"oak_planks")
                one(u,12,9,"spruce_stairs")
            for u,v in ((8,23),(25,23)):
                fill(u-1,v-1,8,u+2,v+2,9,"grass_block")
                fill(u,v,9,u+1,v+1,13,"oak_log")
                fill(u-2,v-2,12,u+3,v+3,14,"oak_leaves")
                fill(u-1,v-1,14,u+2,v+2,15,"oak_leaves")
                one(u,v-2,9,"spruce_stairs")
        else:
            shed(5,5,9,8,"deepslate_brick","cyan_terracotta")
            for u,v,color in ((6,7,"red_wool"),(8,10,"cyan_wool"),(11,8,"white_wool")):
                fill(u,v,9,u+1,v+1,11,color)
            shed(20,20,9,8,"deepslate_tile","white_terracotta")
            for u in (21,24,27):one(u,23,9,"cauldron");one(u,25,9,"barrel")
            fill(20,5,8,29,13,9,"mud_bricks")
            for u in (21,24,27):
                one(u,7,9,"barrel");one(u,10,9,("red_wool","yellow_wool","white_wool")[u//3%3])
            for u in (6,9,12):
                fill(u,21,9,u+1,22,13,"stripped_spruce_log");fill(u,26,9,u+1,27,13,"stripped_spruce_log")
                fill(u,21,12,u+1,27,13,"spruce_fence")
                fill(u,22,10,u+1,25,12,("red_wool","yellow_wool","cyan_wool")[u//3%3])
        walk=[pt(16,v) for v in range(16,34)]+[pt(u,16) for u in range(17,34)]
        assert all(a[9,z,x]==a[10,z,x]==0 for x,z in walk)
        x,z=pt(3,3);X,Z=pt(30,30)
        signature=hashlib.sha256(a[9:,min(z,Z):max(z,Z)+1,min(x,X):max(x,X)+1].tobytes()).hexdigest()
        records.append(dict(program=names[i],grade="D",walk_path=walk,signature=signature,local_placement="illustrative; not a located AD750 property"))
    # Connect each back door to the continuous ring of service passages.
    for s in shops:
        x,z=s["route"][-1];dx,dz={"south":(0,-1),"north":(0,1),"east":(-1,0),"west":(1,0)}[s["side"]]
        target=33 if dx<0 or dz<0 else 94
        route=[]
        while (x if dx else z)!=target:
            x+=dx;z+=dz
            assert a[9,z,x]==a[10,z,x]==0,(s["id"],x,z)
            a[8,z,x]=pal.id("coarse_dirt");route.append([x,z])
        # Reach the shared side lane rather than stopping immediately outside the yard.
        if dx:
            end=16 if z<64 else 111
            while z!=end:
                z+=1 if end>z else -1
                assert a[9,z,x]==a[10,z,x]==0,(s["id"],x,z)
                a[8,z,x]=pal.id("coarse_dirt");route.append([x,z])
        else:
            end=16 if x<64 else 111
            while x!=end:
                x+=1 if end>x else -1
                assert a[9,z,x]==a[10,z,x]==0,(s["id"],x,z)
                a[8,z,x]=pal.id("coarse_dirt");route.append([x,z])
        s["service_route"]=route
    return records


def _corner_stations(a,pal,shops):
    """Four small candidate open stands, not claimed permanent shop locations."""
    import numpy as np
    blocked={tuple(p) for s in shops for p in s["route"]+s["service_route"]}
    # Also preserve every threshold and gutter crossing.
    for s in shops:
        start,front=s["front"];w=s["width"]
        blocked.update(_transform(s["side"],w//2,d,start,front) for d in range(-4,0))
    records=[]
    for i,(xlo,xhi,zlo,zhi) in enumerate(((36,53,36,53),(74,91,36,53),(36,53,74,91),(74,91,74,91))):
        # At least one metre of empty space around the station. Prefer closest corner to crossing.
        candidates=[]
        for z in range(zlo+1,zhi-4):
            for x in range(xlo+1,xhi-3):
                if a[9:,z-1:z+5,x-1:x+4].any():continue
                if any((X,Z) in blocked for X in range(x-1,x+4) for Z in range(z-1,z+5)):continue
                if np.any(a[8,z:z+4,x:x+3]==0):continue
                candidates.append((abs(x+1-64)+abs(z+2-64),x,z))
        if not candidates:raise ValueError(("No safe corner station",i))
        _,x,z=min(candidates)
        # Three-by-four bay: one protected side counter, opposing two-metre walk strip.
        for dx,dz in ((0,0),(0,3),(2,0),(2,3)):
            a[9:12,z+dz,x+dx]=pal.id("stripped_spruce_log")
        a[12,z:z+4,x:x+3]=pal.id(_state("spruce_slab",type="bottom",waterlogged="false"))
        color=("brown_wool","white_wool","red_terracotta","yellow_wool")[i]
        a[12,z+1:z+3,x+1]=pal.id(color)
        a[9,z+1:z+3,x]=pal.id("spruce_planks")
        a[10,z+1,x]=pal.id(("terracotta","hay_block","white_terracotta","barrel")[i])
        a[8,z:z+4,x:x+3]=pal.id("mud_bricks")
        records.append(dict(program=("ceramics stall","receiving stand","food stand","cloth stand")[i],bounds=[x,z,x+3,z+4],grade="D"))
    return records


def sample_scene():
    import numpy as np
    p=evidence_plan();pal=Palette()
    a=np.zeros((32,128,128),dtype=np.uint8)
    a[:8]=pal.id("dirt");a[8]=pal.id("packed_mud")
    def surface(z0,z1,x0,x1,block):a[8,z0:z1,x0:x1]=pal.id(block)
    # 16m-wide road core exact and unobstructed. Subtle wheel-worn strips.
    surface(56,72,0,128,"packed_mud");surface(0,128,56,72,"packed_mud")
    for k in (61,66):
        surface(k,k+1,0,56,"dirt_path");surface(k,k+1,72,128,"dirt_path")
        surface(0,56,k,k+1,"dirt_path");surface(72,128,k,k+1,"dirt_path")
    # Early timber-lined gutters: 1m rasterised channel outside core; mostly open.
    # Use dry channel sections (no uncontrolled flowing fluid), bridges at approach.
    for k in (54,73):
        a[8,k,:56]=a[8,k,72:]=0;a[7,k,:56]=a[7,k,72:]=pal.id("dark_oak_planks")
        a[8,:56,k]=a[8,72:,k]=0;a[7,:56,k]=a[7,72:,k]=pal.id("dark_oak_planks")
    shops=[];i=0
    # Horizontal frontage rows first (8 groups total, each 4 lots).
    # The vertical rows end before the horizontal lots to leave genuinely independent corner circulation.
    groups=[]
    for side,front in (("south",52),("north",75)):
        for start in (5,87):
            groups.append((side,start,front,[6,8,10,9]))
    for side,front in (("east",52),("west",75)):
        for start in (1,95):
            groups.append((side,start,front,[5,7,8,9]))
    for g,(side,start,front,widths) in enumerate(groups):
        cur=start
        for j,w in enumerate(widths):
            k=(g*3+j)%len(TYPES);v=g*4+j
            # Horizontal max depth is 18; avoid corner overlap by reserving z=34..92.
            # Vertical rows fit outside centre; cap their lot depth at 18 normally.
            lot=_build_lot(a,pal,side,cur,front,w,k,v)
            lot["id"]=f"WM1-{i+1:02d}";shops.append(lot)
            # Approach crosses the timber drain via plank cover, connects to main road.
            ux=w//2
            for d in (-1,-2,-3,-4):
                x,z=_transform(side,ux,d,cur,front)
                if 0<=x<128 and 0<=z<128 and not (56<=x<72 or 56<=z<72):
                    a[8,z,x]=pal.id("spruce_planks" if x in (54,73) or z in (54,73) else "packed_mud")
            cur+=w+1;i+=1
    service_courts=_service_courts(a,pal,shops)
    corner_stations=_corner_stations(a,pal,shops)
    # Service courts are differentiated, evidence-qualified candidate spaces.
    return a,tuple(pal.names),dict(classification="PRIVATE_WM1_CANDIDATE",historical_ready=False,absolute_origin=None,
         bounds=p["sample_bounds"],local_ground_y=68,volume_y0=60,shops=shops,
         service_courts=service_courts,corner_stations=corner_stations,road_core=[56,72],gutter_phase="early_timber_candidate",source_claims=[c["id"] for c in p["claims"]])



def encode_state_chunk(cx,cz,v,palette):
    """Minecraft 26.3 accepts simple name strings or compound states.
    Stateful entries are encoded as uniform compound-list palettes (not bracket strings).
    """
    import numpy as np
    from . import terrain as t
    from .schematic import _utf,_compound,_int,_string
    def payload(name):
        block,sep,props=name.partition("[")
        if not sep:return t._payload([_string("",block)])
        fields=[_string("id",block)]
        if sep:
            if not props.endswith("]"):raise ValueError(name)
            pairs=[p.split("=",1) for p in props[:-1].split(",")]
            if not all(len(p)==2 for p in pairs):raise ValueError(name)
            fields.append(_compound("properties",[_string(k,val) for k,val in pairs]))
        return t._payload(fields)
    sections=[]
    for sy in range(-4,20):
        a=v[(sy+4)*16:(sy+5)*16];ids,inv=np.unique(a,return_inverse=True)
        names=[palette[i] for i in ids]
        # The compact string representation is supported for stateless-only sections.
        block=[t._list("palette",10,[payload(name) for name in names])] if any("[" in n for n in names) else [t._list("palette",8,[_utf(name) for name in names])]
        if len(ids)>1:block.append(t._long_array("data",t.pack_values(inv,max(4,(len(ids)-1).bit_length()))))
        sections.append(t._payload([t._byte("Y",sy),_compound("block_states",block),_compound("biomes",[t._list("palette",8,[_utf("minecraft:plains")])])]))
    height=384-np.argmax((v!=0)[::-1],axis=0)
    hm=t.pack_values(height.astype(np.int32).reshape(-1),9)
    ht=_compound("Heightmaps",[t._long_array(k,hm) for k in ("MOTION_BLOCKING","MOTION_BLOCKING_NO_LEAVES","WORLD_SURFACE","OCEAN_FLOOR")])
    return _compound("",[_int("DataVersion",t.DATA_VERSION),_int("xPos",cx),_int("zPos",cz),_int("yPos",-4),_string("Status","minecraft:full"),
        t._long("LastUpdate",0),t._long("InhabitedTime",0),t._byte("isLightOn",0),t._list("sections",10,sections),ht,
        t._list("PostProcessing",9,[b'\x02\x00\x00\x00\x00']*24),t._list("block_entities",10,[]),t._list("block_ticks",10,[]),
        t._list("fluid_ticks",10,[]),_compound("structures",[_compound("References",[]),_compound("starts",[])])])


def workshop_evidence():
    """WM2 production-site relative descriptions, never a survey registration."""
    return dict(target_year=750,historical_ready=False,
        findings=[
            dict(id="south_avenue_2006",relative_area="north of southern avenue",
                sources=["HE"],archaeology=["bone raw material","bone semifinished pieces","large production area"],
                excavation_range="2005-2006",grade="A",phase_at_750=None,absolute_coordinate=None,centroid=None),
            dict(id="west_avenue_2016",relative_area="east of western avenue, middle-south",
                sources=["HE","SXHM","CASS"],archaeology=["bone objects","production traces","bone waste deposit"],
                excavation_range="2016",grade="A",phase_at_750=None,absolute_coordinate=None,centroid=None)
        ],
        cross_site_support=dict(sources=["CASS"],findings=["rear workshops","alleys","wells","drains","pits","grinding tools","stone mortars"],
          qualification="East and West Market excavation synthesis; individual feature placement and period unresolved."),
        program_sequence=["raw storage","sorting","cutting","grinding","polishing","waste sorting","retail"],
        program_grade="D",
        sample_placement=dict(grade="D",region="illustrative east side of western avenue; constrain to relative region rather than assign excavated centre",
            local_candidate_bounds=[347,525,411,589],source_proven=False),
        warnings=["No exact excavated workshop footprint or centre accepted.",
            "No specific production station, inventory, roof arrangement or same-day dates proved.",
            "Separate southern avenue find from 2016 west avenue find; do not collapse into one site."])


def workshop_scene():
    """Independent 64m production courtyard at an illustrative relative location.

    Two rows of distinct candidate stations face a continuous 5m service avenue.
    All station access and evidence are exported explicitly; no recorded AD750 addresses.
    """
    import hashlib
    import numpy as np
    p=workshop_evidence(); pal=Palette(); a=np.zeros((32,64,64),np.uint8)
    a[:8]=pal.id('dirt');a[8]=pal.id('packed_mud')
    def box(x,z,y,X,Z,Y,block):
        assert 0<=x<X<=64 and 0<=z<Z<=64 and 0<=y<Y<=32
        a[y:Y,z:Z,x:X]=pal.id(block)
    def one(x,z,y,b):box(x,z,y,x+1,z+1,y+1,b)
    # Boundary walls deliberately leave western and eastern pedestrian openings.
    for x in (1,62):
        box(x,1,9,x+1,29,11,'mud_bricks');box(x,36,9,x+1,63,11,'mud_bricks')
    for z in (1,62):box(1,z,9,63,z+1,11,'mud_bricks')
    for z in (30,34):box(0,z,8,64,z+1,9,'coarse_dirt')
    # Inner circulation: no blockage at either entrance, or between workshops.
    box(0,31,8,64,34,9,'dirt_path')
    specs=[('raw storage',3,5,15,27,True,'brown_terracotta','deepslate_tile',('bone_block','barrel','oak_planks')),
           ('sorting',17,8,30,27,False,'packed_mud','deepslate_tile',('bone_block','calcite','barrel')),
           ('cutting',32,4,45,27,True,'light_gray_terracotta','deepslate_brick',('stonecutter','bone_block','smooth_sandstone')),
           ('grinding',47,7,61,27,True,'white_terracotta','polished_blackstone_brick',('grindstone','furnace','calcite')),
           ('polishing',3,38,19,58,True,'mud_bricks','deepslate_brick',('smooth_stone','bone_block','crafting_table')),
           ('waste sorting',21,38,35,60,False,'brown_terracotta','deepslate_tile',('gravel','bone_block','barrel')),
           ('retail',37,38,48,57,True,'yellow_terracotta','deepslate_tile',('bone_block','white_terracotta','barrel'))]
    records=[]
    for n,(program,x,z,X,Z,roofed,wall,roof,props) in enumerate(specs):
        north=Z<32; front=Z-1 if north else z; back=z if north else Z-1
        center=(x+X)//2
        box(x,z,8,X,Z,9,'mud_bricks')
        box(x+1,z+1,8,X-1,Z-1,9,'packed_mud')
        # Main station is shorter than the allotted yard; worktables occupy external forecourt.
        d=10+(n%3)*2; hz=z if north else Z-d; HZ=hz+d
        face=HZ-1 if north else hz; rear=hz if north else HZ-1
        base=14+(n%2)
        if roofed:
            for xx in (x,X-1):
                box(xx,hz,9,xx+1,HZ,base-1,wall)
                box(xx,hz,9,xx+1,HZ,10,'mud_bricks')
                box(xx,hz,base-1,xx+1,HZ,base,'stripped_dark_oak_log')
                for zz in (hz,hz+d//2,HZ-1):box(xx,zz,9,xx+1,zz+1,base,'stripped_spruce_log')
                for zz in (hz+2,HZ-3):box(xx,zz,11,xx+1,zz+1,13,'spruce_fence')
            box(x,rear,9,X,rear+1,base-1,wall)
            box(x,rear,base-1,X,rear+1,base,'stripped_dark_oak_log')
            for xx in (x,center-3,X-1):
                box(xx,face,9,xx+1,face+1,base,'stripped_spruce_log');one(xx,face,9,'chiseled_stone_bricks')
            box(x,face,base-1,X,face+1,base,'dark_oak_planks')
            # Deep veranda eaves and full ridge; filled timber-end gables.
            for zz in range(hz,HZ):
                dist=min(zz-hz,HZ-1-zz); y=base+dist//2
                name=_state(roof+'_slab',type='bottom',waterlogged='false') if dist==0 else _state(roof+'_stairs',facing='south' if zz<hz+d//2 else 'north',half='bottom',shape='straight',waterlogged='false')
                box(x,zz,y,X,zz+1,y+1,name)
                if y>base:
                    box(x,zz,base,x+1,zz+1,y,wall);box(X-1,zz,base,X,zz+1,y,wall)
            ridge=base+(d-1)//4;box(x,hz+d//2,ridge,X,hz+d//2+1,ridge+1,_state(roof+'_slab',type='double',waterlogged='false'))
        else:
            # Open working enclosures and a low rear wall (not a false roof).
            box(x,z,9,x+1,Z,11,wall);box(X-1,z,9,X,Z,11,wall)
            box(x,back,9,X,back+1,11,wall)
            for xx in (x,X-1):box(xx,front,9,xx+1,front+1,12,'stripped_spruce_log')
        # Distinct material displays or production tools on two sides of the central approach.
        # All rows preserve at least a two-block-high route to sheltered work.
        for zz in range(z+2,Z-2,3):
            for xx in (x+2,X-3):
                one(xx,zz,9,props[(zz+xx+n)%3])
                if program in ('raw storage','retail','sorting','waste sorting') and zz%2:one(xx,zz,10,props[(zz+n+1)%3])
        if program in ('cutting','grinding','polishing'):
            for zz in range(z+4,Z-3,5):
                one(x+3,zz,9,'spruce_planks');one(x+3,zz,10,props[0]);one(X-4,zz,9,'smooth_stone')
        if program=='raw storage':
            for zz in range(7,11):one(8,zz,9,'bone_block')
        if program=='retail':
            for xx in range(x+1,X-1):
                if abs(xx-center)>2:one(xx,front,9,'dark_oak_planks');one(xx,front,10,props[(xx+n)%3])
        # Every station has a continuous route from the western entrance into its workspace.
        stop=hz+d//2 if roofed else (z+Z)//2
        route=[[u,32] for u in range(center+1)]+[[center,v] for v in range(31,stop-1,-1)] if north else [[u,32] for u in range(center+1)]+[[center,v] for v in range(33,stop+1)]
        assert all(a[9,v,u]==a[10,v,u]==0 and a[8,v,u]!=0 for u,v in route),(program,route[-1])
        records.append(dict(program=program,grade='D',bounds=[x,z,X,Z],roofed=roofed,route=route,signature=hashlib.sha256(a[8:,z:Z,x:X].tobytes()).hexdigest()))
    # A lined well/pit/drain are plausible site infrastructure, not an archaeological reconstruction.
    utilities=[]
    for x,z,kind,block in ((52,42,'well','stone_bricks'),(57,49,'waste pit','mud_bricks'),(51,57,'drain','dark_oak_planks')):
        box(x-1,z-1,8,x+2,z+2,9,block);one(x,z,8,'air');one(x,z,7,'water' if kind=='well' else 'gravel')
        if kind=='well':
            for xx,zz in ((x-1,z),(x+1,z),(x,z-1),(x,z+1)):one(xx,zz,9,block)
        utilities.append(dict(program=kind,grade='D',bounds=[x-1,z-1,x+2,z+2]))
    return a,tuple(pal.names),dict(classification='PRIVATE_WM2_CANDIDATE',historical_ready=False,absolute_origin=None,
        bounds=p['sample_placement']['local_candidate_bounds'],stations=records,utilities=utilities,evidence=p,local_ground_y=68,volume_y0=60)



def market_scene():
    """WM3 metric enclosure with independent, evidence-qualified mixed-use parcels.

    Original small market modules remain intact. Parcel layouts are varied research
    candidates, not archaeological addresses. Open NW study space avoids inventing
    a map of the recorded pond; the unknown office location is left unset.
    """
    import numpy as np
    import hashlib,random
    e=evidence_plan();W,D=e['bounds'][2:];pal=Palette();a=np.zeros((32,D,W),np.uint8)
    a[:8]=pal.id('dirt');a[8]=pal.id('packed_mud')
    def box(x,z,y,X,Z,Y,b):
        assert 0<=x<X<=W and 0<=z<Z<=D and 0<=y<Y<=32
        a[y:Y,z:Z,x:X]=pal.id(b)
    def one(x,z,y,b):box(x,z,y,x+1,z+1,y+1,b)
    for x0,x1 in e['xroads']:
        box(x0,0,8,x1,D,9,'packed_mud')
        for x in (x0+5,x1-6):box(x,0,8,x+1,D,9,'dirt_path')
        for x in (x0-2,x1+1):
            a[8,:,x]=0;a[7,:,x]=pal.id('dark_oak_planks')
    for z0,z1 in e['zroads']:
        box(0,z0,8,W,z1,9,'packed_mud')
        for z in (z0+5,z1-6):box(0,z,8,W,z+1,9,'dirt_path')
        for z in (z0-2,z1+1):
            a[8,z,:]=0;a[7,z,:]=pal.id('dark_oak_planks')
    # Axes override transverse gutters. The local road cores are continuous.
    for x0,x1 in e['xroads']:box(x0,0,8,x1,D,9,'packed_mud')
    for z0,z1 in e['zroads']:box(0,z0,8,W,z1,9,'packed_mud')
    # Low wall schematic only: 4m excavated foundation band, inferred gate openings.
    for x0,x1 in ((0,4),(W-4,W)):box(x0,0,9,x1,D,12,'mud_bricks')
    for z0,z1 in ((0,4),(D-4,D)):box(0,z0,9,W,z1,12,'mud_bricks')
    gates=[]
    for g in e['gates']:
        x,z=g['center'];path=[]
        if g['side'] in ('north','south'):
            z0,z1=(0,18) if z==0 else (D-18,D)
            a[9:12,z0:z1,x-8:x+8]=0;box(x-8,z0,8,x+8,z1,9,'packed_mud');path=[[x,q] for q in range(z0,z1)]
        else:
            x0,x1=(0,18) if x==0 else (W-18,W)
            a[9:12,z-8:z+8,x0:x1]=0;box(x0,z-8,8,x1,z+8,9,'packed_mud');path=[[q,z] for q in range(x0,x1)]
        gates.append(dict(g,passage=path,upper_building=None))
    # Inner 14m ring from wall to district margin; no candidate building encroachment.
    for x0,x1 in ((4,18),(W-18,W-4)):box(x0,4,8,x1,D-4,9,'packed_mud')
    for z0,z1 in ((4,18),(D-18,D-4)):box(4,z0,8,W-4,z1,9,'packed_mud')
    sample1=sample_scene();sample2=workshop_scene();reserved=[tuple(sample1[2]['bounds']),tuple(sample2[2]['bounds'])]
    # Northwest historical pond location is approximate; do not invent its extent.
    # This low-density candidate open space is not a proxy for its footprint.
    unsurveyed=(22,22,136,132);reserved.append(unsurveyed)
    program_names=('low-density northwestern open space and receiving','textile and merchant lodging','north-eastern mixed trade',
        'ceramics and earthenware','bone craft and mixed workshops','fine goods and exchange',
        'grain and logistics','southern production and food','general goods and repair')
    colors=('brown_terracotta','light_gray_terracotta','packed_mud','white_terracotta','mud_bricks','yellow_terracotta')
    roofs=('deepslate_tile','deepslate_brick','polished_blackstone_brick')
    stock=(('barrel','hay_block','oak_planks'),('white_wool','red_wool','cyan_wool'),('terracotta','barrel','flower_pot'),('terracotta','bricks','flower_pot'),('bone_block','stonecutter','calcite'),('calcite','cut_copper','amethyst_block'),('hay_block','barrel','oak_planks'),('crafting_table','cauldron','barrel'),('barrel','crafting_table','spruce_planks'))
    def intersects(b,c):return b[0]<c[2] and b[2]>c[0] and b[1]<c[3] and b[3]>c[1]
    def hall(x,z,w,d,face,kind,variant):
        # Multi-bay timber-frame building with continuous tile backing, broad doors,
        # roof eaves and ridge; vary roof axis, bays and frontage character separately.
        y=13+(variant%3);r=roofs[variant%len(roofs)];wall=colors[(kind+variant)%len(colors)]
        box(x,z,8,x+w,z+d,9,'mud_bricks');box(x+1,z+1,8,x+w-1,z+d-1,9,'spruce_planks')
        front=z if face=='north' else z+d-1;rear=z+d-1 if face=='north' else z
        for xx in (x,x+w-1):
            box(xx,z,9,xx+1,z+d,y,wall);box(xx,z,9,xx+1,z+d,10,'mud_bricks')
            for zz in range(z,z+d,4):box(xx,zz,9,xx+1,zz+1,y+1,'stripped_spruce_log')
            for zz in range(z+2,z+d-2,4):box(xx,zz,11,xx+1,zz+1,y-1,'spruce_fence')
        box(x,rear,9,x+w,rear+1,y,wall)
        for xx in range(x,x+w,4):
            box(xx,rear,9,xx+1,rear+1,y+1,'stripped_dark_oak_log');box(xx,front,9,xx+1,front+1,y+1,'stripped_spruce_log');one(xx,front,9,'chiseled_stone_bricks')
        box(x,front,y,x+w,front+1,y+1,'dark_oak_planks');box(x,rear,y,x+w,rear+1,y+1,'dark_oak_planks')
        box(x,z,y,x+w,z+d,y+1,'dark_oak_planks')
        # All pitch rows receive solid backing, avoiding floating horizontal strips.
        for zz in range(z,z+d):
            dist=min(zz-z,z+d-1-zz);ry=y+1+dist//2
            if ry>y+1:box(x,zz,ry-1,x+w,zz+1,ry,r+'s')
            tile=_state(r+'_slab',type='bottom',waterlogged='false') if dist==0 else _state(r+'_stairs',facing='south' if zz<z+d//2 else 'north',half='bottom',shape='straight',waterlogged='false')
            box(x,zz,ry,x+w,zz+1,ry+1,tile)
            if ry>y+1:
                box(x,zz,y+1,x+1,zz+1,ry,wall);box(x+w-1,zz,y+1,x+w,zz+1,ry,wall)
        ridge=y+1+(d-1)//4;box(x,z+d//2,ridge,x+w,z+d//2+1,ridge+1,_state(r+'_slab',type='double',waterlogged='false'))
        # Distinct commercial racks, stock and stations inside; central access remains.
        for zz in range(z+2,z+d-2,3):
            one(x+2,zz,9,stock[kind][(variant+zz)%3]);one(x+w-3,zz,9,'spruce_planks');one(x+w-3,zz,10,stock[kind][(zz+1)%3])
        # End-corner eave accents are original visual interpretation, not fixed dates.
        for xx in (x,x+w-1):
            for zz in (z,z+d-1):one(xx,zz,y+2,_state(r+'_slab',type='bottom',waterlogged='false'))
    def tree(x,z):
        box(x-1,z-1,8,x+2,z+2,9,'grass_block');box(x,z,9,x+1,z+1,14,'oak_log')
        box(x-2,z-2,13,x+3,z+3,15,_state('oak_leaves',distance=1,persistent='true',waterlogged='false'))
        box(x-1,z-1,15,x+2,z+2,16,_state('oak_leaves',distance=1,persistent='true',waterlogged='false'))
    records=[];districts=[]
    for di,d in enumerate(e['districts']):
        x,z,X,Z=d['bounds'];districts.append(dict(d,program=program_names[di],grade='D'))
        # 6m side lanes on every side, connecting to public ring and bridged gutters.
        for xx in (x-2,X+1):
            if 0<=xx<W:box(xx,z,8,xx+1,Z,9,'packed_mud')
        for zz in (z-2,Z+1):
            if 0<=zz<D:box(x,zz,8,X,zz+1,9,'packed_mud')
        step=48+(di%3)*4;dzstep=46+((di//3)%3)*5
        for ix,xx in enumerate(range(x+4,X-32,step)):
            for iz,zz in enumerate(range(z+4,Z-32,dzstep)):
                rand=random.Random(750_000+di*10000+ix*173+iz*19)
                w=min(X-xx-4,step-7-rand.randrange(4));dep=min(Z-zz-4,dzstep-7-rand.randrange(4))
                if w<31 or dep<31:continue
                b=(xx,zz,xx+w,zz+dep)
                if any(intersects(b,r) for r in reserved):continue
                kind=di;v=rand.randrange(10000);cx=xx+w//2
                # Internal yard walls; open both north/south gates and central path.
                for u in (xx,xx+w-1):box(u,zz,9,u+1,zz+dep,11,'mud_bricks')
                for q in (zz,zz+dep-1):
                    box(xx,q,9,cx-2,q+1,11,'mud_bricks');box(cx+3,q,9,xx+w,q+1,11,'mud_bricks')
                box(cx-2,zz,8,cx+3,zz+dep,9,'coarse_dirt')
                # Two separate halls with variable length/depth and different front/back
                # orientation. Third building or yard use changes with trade family.
                lw=cx-xx-5;rw=xx+w-cx-5;hd=10+v%5
                hall(xx+2,zz+2,lw,hd,'south',kind,v)
                hall(cx+3,zz+3,rw,hd+(v%2),'south',kind,v+1)
                if (di+ix+iz)%4 in (0,1):
                    hall(xx+2,zz+dep-hd-2,lw,hd,'north',kind,v+2)
                    for k in range(3):one(cx+5+k*2,zz+dep-6,9,stock[kind][k])
                    if (di+v)%2:tree(cx+5,zz+dep-11)
                elif (di+ix+iz)%4==2:
                    hall(cx+3,zz+dep-hd-2,rw,hd,'north',kind,v+3)
                    for k in range(3):one(xx+4+k*2,zz+dep-5,9,stock[kind][k])
                    if (di+v)%2:tree(xx+6,zz+dep-11)
                else:
                    # Open receiving yard, paired material racks, selectively planted shade.
                    for q in range(zz+dep-11,zz+dep-4,3):
                        for u in (xx+4,cx+5):one(u,q,9,stock[kind][(q+v)%3]);one(u+1,q,9,'spruce_planks')
                    if di in (0,1,2,5):tree(xx+7,zz+dep-7)
                route=[[cx,q] for q in range(zz,zz+dep)]
                assert all(a[8,q,u]!=0 and not a[9:11,q,u].any() for u,q in route)
                records.append(dict(district=d['id'],program=program_names[di],bounds=b,grade='D',route=route,signature=hashlib.sha256(a[8:,zz:zz+dep,xx:xx+w].tobytes()).hexdigest()))
    # Integrate both independently generated zones at their declared local placements.
    for src,sp,sm in (sample1,sample2):
        x,z,X,Z=sm['bounds'];conv=np.array([pal.id(n) for n in sp],np.uint8);a[:,z:Z,x:X]=conv[src]
    # Continuous main roads verified (including exact sample crossing).
    for q0,q1 in e['xroads']:assert not a[9:11,:,q0:q1].any()
    for q0,q1 in e['zroads']:assert not a[9:11,q0:q1,:].any()
    return a,tuple(pal.names),dict(classification='PRIVATE_WM3_CANDIDATE',historical_ready=False,absolute_origin=None,bounds=e['bounds'],districts=districts,complexes=records,gates=gates,pool_shape=None,office_position=None,unsurveyed_open_space=dict(bounds=unsurveyed,grade='D',historical_pond_outline=False),integrated=[sample1[2],sample2[2]],road_width=16,wall_base=4,ring_width=14,local_ground_y=68,volume_y0=60)


def market_scene_v2():
    """WM3.2: enrich nine generic parcels and main-street frontage after visual review.

    All added structures are original D-grade candidate program, retaining the
    evidence-defined street core, reserved archaeology, and prior independent map.
    """
    import numpy as np
    import hashlib
    a,names,m=market_scene();pal=Palette();pal.names=list(names)
    W,D=m['bounds'][2:];plan=evidence_plan()
    # No bright continuous modern-looking yellow lane marking.
    a[8,a[8]==pal.id('dirt_path')]=pal.id('coarse_dirt')
    # Nonpersistent decorative leaves in WM1 sample could decay in actual Paper.
    if 'minecraft:oak_leaves' in pal.names:
        a[a==pal.id('oak_leaves')]=pal.id(_state('oak_leaves',distance=7,persistent='true',waterlogged='false'))
    def box(x,z,y,X,Z,Y,b):
        assert 0<=x<X<=W and 0<=z<Z<=D and 0<=y<Y<=32
        a[y:Y,z:Z,x:X]=pal.id(b)
    def one(x,z,y,b):box(x,z,y,x+1,z+1,y+1,b)
    def space(x,z,w,d,margin=1):
        return x-margin>=0 and z-margin>=0 and x+w+margin<=W and z+d+margin<=D and not a[9:,z-margin:z+d+margin,x-margin:x+w+margin].any() and np.all(a[8,z:z+d,x:x+w]!=0)
    def line(x,z,X,Z):
        assert x==X or z==Z
        if x==X:return [(x,v) for v in range(min(z,Z),max(z,Z)+1)]
        return [(u,z) for u in range(min(x,X),max(x,X)+1)]
    def clear(path):return all(a[8,z,x]!=0 and not a[9:11,z,x].any() for x,z in path)
    def canopy(x,z,w,d,kind,variant,face,roof=True):
        # Low original timber shelter with visibly supported tile/cloth roof, back counter and work surface.
        wall=('stripped_spruce_log','stripped_dark_oak_log','stripped_oak_log')[variant%3]
        color=('brown_wool','white_wool','red_wool','cyan_wool','yellow_wool','gray_wool')[kind%6]
        tile=('deepslate_tile','deepslate_brick','polished_blackstone_brick')[(variant+kind)%3]
        box(x,z,8,x+w,z+d,9,'mud_bricks')
        for xx in (x,x+w-1):
            for zz in (z,z+d-1):
                one(xx,zz,9,'chiseled_stone_bricks');box(xx,zz,10,xx+1,zz+1,13,wall)
        for zz in (z,z+d-1):box(x,zz,12,x+w,zz+1,13,'dark_oak_planks')
        for xx in (x,x+w-1):box(xx,z,12,xx+1,z+d,13,'dark_oak_planks')
        if roof:
            if variant%3==0:
                # Canvas over transverse supported beams; dull colours rather than bright palace ornament.
                box(x,z,13,x+w,z+d,14,_state('spruce_slab',type='bottom',waterlogged='false'))
                for zz in range(z+1,z+d-1):
                    for xx in range(x+1,x+w-1):one(xx,zz,13,color if (xx-x)%3 else 'white_wool')
            else:
                # A compact pitched shelter with full tile backing; axis varies by frontage.
                box(x,z,13,x+w,z+d,14,'dark_oak_planks')
                if variant%2:
                    for xx in range(x,x+w):
                        dist=min(xx-x,x+w-1-xx);y=14+dist//2
                        if y>14:box(xx,z,y-1,xx+1,z+d,y,tile+'s')
                        b=_state(tile+'_stairs',facing='east' if xx<x+w//2 else 'west',half='bottom',shape='straight',waterlogged='false') if dist else _state(tile+'_slab',type='bottom',waterlogged='false')
                        box(xx,z,y,xx+1,z+d,y+1,b)
                else:
                    for zz in range(z,z+d):
                        dist=min(zz-z,z+d-1-zz);y=14+dist//2
                        if y>14:box(x,zz,y-1,x+w,zz+1,y,tile+'s')
                        b=_state(tile+'_stairs',facing='south' if zz<z+d//2 else 'north',half='bottom',shape='straight',waterlogged='false') if dist else _state(tile+'_slab',type='bottom',waterlogged='false')
                        box(x,zz,y,x+w,zz+1,y+1,b)
        props=(('barrel','hay_block','oak_planks'),('red_wool','white_wool','cyan_wool'),('terracotta','flower_pot','barrel'),('terracotta','bricks','flower_pot'),('bone_block','stonecutter','calcite'),('calcite','cut_copper','amethyst_block'),('hay_block','barrel','oak_planks'),('cauldron','barrel','hay_block'),('crafting_table','barrel','spruce_planks'))[kind]
        # Face toward aisle; back and edges hold stock, central two-meter passage clear.
        if face in ('east','west'):
            xx=x+1 if face=='east' else x+w-2
            for zz in range(z+1,z+d-1):
                one(xx,zz,9,'spruce_planks');one(xx,zz,10,props[(zz+variant)%3])
        else:
            zz=z+1 if face=='south' else z+d-2
            for xx in range(x+1,x+w-1):
                one(xx,zz,9,'spruce_planks');one(xx,zz,10,props[(xx+variant)%3])
    def specialty(x,z,w,d,kind,v,face):
        mode=('receiving canopy','textile finishing rack','market counter','ceramic workshop','bone preparation workshop','fine goods booth','grain receiving stack','food and tea shelter','repair shed')[kind]
        if kind==1 and v%2:
            box(x,z,8,x+w,z+d,9,'mud_bricks')
            for xx in range(x+1,x+w-1,3):
                box(xx,z+1,9,xx+1,z+2,14,'stripped_spruce_log');box(xx,z+d-2,9,xx+1,z+d-1,14,'stripped_spruce_log')
                box(xx,z+1,13,xx+1,z+d-1,14,'spruce_fence');box(xx,z+2,10,xx+1,z+d-2,13,('white_wool','red_wool','cyan_wool')[(xx+v)%3])
            return mode
        if kind==3 and v%3==0:
            cx=x+w//2;cz=z+d//2
            for zz in range(z+1,z+d-1):
                for xx in range(x+1,x+w-1):
                    if (xx-cx)**2+(zz-cz)**2<=5:box(xx,zz,9,xx+1,zz+1,12,'bricks')
            box(cx,cz,12,cx+1,cz+1,15,'bricks');one(x+1,z+1,9,'terracotta');one(x+w-2,z+d-2,9,'flower_pot');return 'small firing kiln candidate'
        if kind==6 and v%2:
            box(x,z,8,x+w,z+d,9,'mud_bricks')
            for xx in range(x+1,x+w-2,3):
                for zz in range(z+1,z+d-2,3):box(xx,zz,9,xx+2,zz+2,11,'hay_block' if (xx+zz)%2 else 'barrel')
            return mode
        if kind in (0,5,7) and v%5==0:
            cx=x+w//2;cz=z+d//2
            box(cx-2,cz-2,8,cx+3,cz+3,9,'grass_block');box(cx,cz,9,cx+1,cz+1,14,'oak_log')
            box(cx-2,cz-2,13,cx+3,cz+3,15,_state('oak_leaves',distance=1,persistent='true',waterlogged='false'));box(cx-1,cz-1,15,cx+2,cz+2,16,_state('oak_leaves',distance=2,persistent='true',waterlogged='false'))
            for xx in (cx-2,cx+2):one(xx,cz,9,'spruce_stairs');one(xx,cz+1,9,'oak_planks')
            return 'shaded merchant rest'
        canopy(x,z,w,d,kind,v,face);return mode
    features=[];fronts=[]
    # Reserve paths, respect all existing courtyard walls and distinguish production types.
    for i,c in enumerate(m['complexes']):
        x,z,X,Z=c['bounds'];cx=c['route'][0][0];di=int(c['district'][0])-1;dj=int(c['district'][2])-1;kind=di*3+dj
        for half in (0,1):
            l,r=(x+2,cx-3) if half==0 else (cx+3,X-2);face='east' if half==0 else 'west'
            w=8+(i+half)%3;d=6+(i*3+half)%4;options=[]
            for zz in range(z+3,Z-d-1,2):
                for xx in range(l,r-w+1,2):
                    if not space(xx,zz,w,d):continue
                    az=zz+d//2;ax=xx+w if half==0 else xx-1;path=line(ax,az,cx,az)
                    if clear(path):options.append((abs(az-(z+Z)//2)+abs(ax-cx),xx,zz,path))
            if not options:continue
            _,xx,zz,path=min(options,key=lambda row:(row[0],row[1],row[2]));program=specialty(xx,zz,w,d,kind,i*2+half,face)
            features.append(dict(program=c['program'],type=program,bounds=[xx,zz,xx+w,zz+d],grade='D',access=[list(q) for q in path],district=c['district']))
    reserved=[tuple(s['bounds']) for s in m['integrated']]+[tuple(m['unsurveyed_open_space']['bounds'])]
    def intersects(b,c):return b[0]<c[2] and b[2]>c[0] and b[1]<c[3] and b[3]>c[1]
    # Original independent little retail sheds placed just outside the drainage strips,
    # never blocking the 16m evidence-based roads, gates, perimeter ring or sample.
    for axis,roads,limit in (('x',plan['xroads'],D),('z',plan['zroads'],W)):
        for lo,hi in roads:
            for side in (-1,1):
                for start in range(30,limit-35,12):
                    if any(abs(start-c)<18 for c in (plan['axes_z'] if axis=='x' else plan['axes_x'])):continue
                    short=5;long=8
                    for shift in (0,2,4):
                        pos=lo-3-short-shift if side<0 else hi+3+shift
                        xx,zz,w,d=(pos,start,short,long) if axis=='x' else (start,pos,long,short)
                        b=(xx,zz,xx+w,zz+d)
                        if any(intersects(b,r) for r in reserved) or not space(xx,zz,w,d,margin=0):continue
                        if axis=='x':az=zz+d//2;ax=xx+w if side<0 else xx-1;target=lo if side<0 else hi-1;path=line(ax,az,target,az);face='east' if side<0 else 'west'
                        else:ax=xx+w//2;az=zz+d if side<0 else zz-1;target=lo if side<0 else hi-1;path=line(ax,az,ax,target);face='south' if side<0 else 'north'
                        if any(a[9:11,v,u].any() for u,v in path):continue
                        if any(intersects((u,v,u+1,v+1),r) for u,v in path for r in reserved):continue
                        # Narrow wooden crossing over the drainage channel, rest unchanged.
                        for u,v in path:
                            if a[8,v,u]==0:one(u,v,8,'spruce_planks')
                        kind=(start//12+lo+side)%9;canopy(xx,zz,w,d,kind,len(fronts),face)
                        fronts.append(dict(program='mixed street retail candidate',type='supported street booth',bounds=b,grade='D',access=[list(q) for q in path],axis=axis));break
    assert len(pal.names)<254
    m.update(classification='PRIVATE_WM3_2_CANDIDATE',yard_features=features,street_fronts=fronts,visual_revision='distinct yard operations, supported street frontage, persistent leaves, subdued road ruts; no extra historical proof')
    return a,tuple(pal.names),m
