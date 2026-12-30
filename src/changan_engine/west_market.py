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
    ywall=13+(variant%2)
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
    fill(0,0,8,w,house,9,"smooth_sandstone")
    fill(1,1,8,w-1,house-1,9,"spruce_planks" if kind%2 else "packed_mud")
    # Uprights and wall panel infill. Front intentionally open, with a broad doorway.
    for u in (0,w-1):
        fill(u,1,9,u+1,house, ywall,wall)
        for d in (1,house-1):fill(u,d,9,u+1,d+1,roofbase,timber)
        if house>=7:
            fill(u,3,10,u+1,4,12,"spruce_fence")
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
    # Longitudinal two-slope tiled roof with lower slab eaves, stair slopes and ridge.
    # Curve achieved by alternating half-block lift and stair bands. No royal roof.
    for d in range(0,house+1):
        dist=min(d,house-d);y=roofbase+dist//2
        if d==0 or d==house:
            top=_state(roof+"_slab",type="bottom",waterlogged="false")
        elif d==house//2 and house%2==0:top=_state(roof+"_slab",type="top",waterlogged="false")
        elif dist%2:top=_state(roof+"_stairs",facing=inward if d<house/2 else forward,half="bottom",shape="straight",waterlogged="false")
        else:top=_state(roof+"_slab",type="bottom",waterlogged="false")
        fill(0,d,y,w,d+1,y+1,top)
        if y>roofbase:fill(0,d,roofbase,1,d+1,y,wall);fill(w-1,d,roofbase,w,d+1,y,wall)
    # Ridge line without out-of-scale decoration; varied exposed-beam profile.
    fill(0,house//2,roofbase+house//4+1,w,house//2+1,roofbase+house//4+2,
         _state(roof+"_slab",type="bottom",waterlogged="false"))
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
    # Decorative rear shed cover, open on front; central passage stays open.
    if w>=8 and variant%3!=0:
        for u in (0,1,w-2,w-1):
            for d in range(depth-4,depth):
                block(u,d,13,_state(roof+"_slab",type="bottom",waterlogged="false"))
        for u in (0,w-1):
            fill(u,depth-4,11,u+1,depth-3,13,timber)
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
    return dict(kind=name,width=w,depth=depth,side=side,front=[start,front],route=route,signature=sig,grade="D",interior=True)


def sample_scene():
    import numpy as np
    p=evidence_plan();pal=Palette()
    a=np.zeros((32,128,128),dtype=np.uint8)
    a[:8]=pal.id("dirt");a[8]=pal.id("packed_mud")
    def surface(z0,z1,x0,x1,block):a[8,z0:z1,x0:x1]=pal.id(block)
    # 16m-wide road core exact and unobstructed. Subtle wheel-worn strips.
    surface(56,72,0,128,"coarse_dirt");surface(0,128,56,72,"coarse_dirt")
    for k in (61,66):
        surface(k,k+1,0,56,"packed_mud");surface(k,k+1,72,128,"packed_mud")
        surface(0,56,k,k+1,"packed_mud");surface(72,128,k,k+1,"packed_mud")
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
        for start in (5,77):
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
    # Design a breathing layer of yard & alleys, not a second row of duplicate storefronts.
    return a,tuple(pal.names),dict(classification="PRIVATE_WM1_CANDIDATE",historical_ready=False,absolute_origin=None,
         bounds=p["sample_bounds"],local_ground_y=68,volume_y0=60,shops=shops,
         road_core=[56,72],gutter_phase="early_timber_candidate",source_claims=[c["id"] for c in p["claims"]])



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

