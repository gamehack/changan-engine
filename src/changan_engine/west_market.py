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
