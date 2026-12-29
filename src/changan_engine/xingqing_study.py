"""Independent Xingqing palace geometry study; no historical origin or registration."""
import numpy as np
from .composition import PALETTE
from . import terrain as t
from .schematic import _compound,_int,_string,_utf

WATER_PALETTE=PALETTE+('minecraft:water',)
WATER=len(PALETTE)
SOURCES={
 'museum':'https://www.chnmuseum.cn/zp/zpml/gjwxbt/202008/t20200824_247155.shtml',
 'stele':'https://www.beilin-museum.com/index.php?a=index&aid=3399&c=View&m=home',
 'xjtu':'https://szwb.xjtu.edu.cn/info/1071/1609.htm',
 'plazas':'https://szwb.xjtu.edu.cn/info/1071/1619.htm',
 'su':'https://ygx.sxu.edu.cn/static/xzts/1/%E9%9A%8B%E5%94%90%E9%95%BF%E5%AE%89%E5%9F%8E%E5%92%8C%E6%B4%9B%E9%98%B3%E5%9F%8E_%E5%AE%BF%E7%99%BD.pdf#page=7',
 'lake':'https://www.dpm.org.cn/Uploads/File/2019/12/15/u5df5f0c30fe12.pdf#page=2',
 'gazetteer':'https://dfz.shaanxi.gov.cn/zslm/fzzlk/xbsxsz/szdylpdf/201404/P020240923623109161543.pdf#page=113',
 'debate':'https://iqh.ruc.edu.cn/old/zglsdlyj/lsdl_lzjj/xbml/2302e67db6394664866fa55fb5eb921c.htm',
}
def plan(layout):
    rows={p['id']:p['reservation'] for p in layout['plots']}
    main=rows['E5-04'];north=rows['E5-03'];west=rows['E4-04']
    # Even the single synthetic ward is wider than the reported expanded palace.
    diagnostic={'main':main,'north':north,'west':west,
      'synthetic_main_width':main[2]-main[0],
      'reported_full_width':1080,'unresolved':True,
      'east_market_corner':rows['E4-05'],'daozheng_corner':rows['E5-05'],
      'reason':'Exact 1080m palace cannot contain the entire 1113m synthetic ward while also annexing part of western ward; 732 corner cuts also unregistered. Leave city unchanged.'}
    return {'classification':'PRIVATE_XINGQING_STUDY','historical_ready':False,'origin':None,'publishable_geometry':False,
      'bounds':[-64,-64,1152,1312],'palace':[0,0,1080,1250],'reported_wall_east_south':6,'reported_wall_west_north':5,
      'south_second_wall_offset':20,'south_outer_width_hypothesis':4,
      'lake':{'reported_width':915,'reported_depth':214,'center':[540,810],'shape':'uniform ellipse hypothesis','water_depth':1,'bottom_y':67},
      'north_hall_markers':[[490,150,590,190],[490,260,590,300],[490,370,590,410]],
      'qinzhen_site1':{'reported_width':26.5,'reported_depth':19,'reported_bays':[5,3],'association':'debated site 1; no real coordinate','candidate_width':27,'candidate_depth':19,'candidate_passage_width':5,'candidate_center':[280,1241]},
      'gate_openings':{'west':[290,1030],'east':[290,1030],'north':[540],'south':[540]},
      'gates_note':'Only candidate openings; exact gate names/count locations remain unresolved. West main access and northern court/southern garden are reported qualitative organization.',
      'diagnostic':diagnostic,'sources':SOURCES}

def regions(p):
    x,z,X,Z=p['bounds'];return [(i,j) for j in range(z//512,(Z-1)//512+1) for i in range(x//512,(X-1)//512+1)]

def render(p,rx,rz):
    if p['historical_ready'] is not False or p['classification']!='PRIVATE_XINGQING_STUDY':raise ValueError('Private study only')
    a=np.zeros((40,512,512),np.uint8);ox,oz=rx*512,rz*512;pal={n.split(':')[1]:i for i,n in enumerate(WATER_PALETTE)}
    a[0]=pal['dirt'];a[1]=pal['grass_block'] # index 1 is y68, index zero is y67.
    def fill(b,y,Y,k):
        u,v,U,V=b;u,v,U,V=max(u,ox),max(v,oz),min(U,ox+512),min(V,oz+512)
        if u<U and v<V:a[y:Y,v-oz:V-oz,u-ox:U-ox]=pal[k]
    mud='packed_mud';road='gravel';stone='stone_bricks'
    for rect in [(0,0,1080,5),(0,0,5,1250),(1074,0,1080,1250),(0,1244,1080,1250),(0,1264,1080,1268)]:fill(rect,1,8,mud)
    # East/west corridor and main entrances; all precise placements are hypotheses.
    for z in p['gate_openings']['west']:
        fill((-64,z-5,540,z+6),1,2,road);fill((0,z-5,5,z+6),2,8,'air')
    for z in p['gate_openings']['east']:
        fill((540,z-5,1152,z+6),1,2,road);fill((1074,z-5,1080,z+6),2,8,'air')
    fill((535,-64,546,690),1,2,road);fill((535,0,546,5),2,8,'air')
    fill((535,930,546,1312),1,2,road);fill((535,1244,546,1250),2,8,'air');fill((535,1264,546,1268),2,8,'air')
    # Actual one-block water, floor y67. Axis/shape/position/depth explicitly synthetic.
    xx,zz=np.meshgrid(np.arange(ox,ox+512)+.5,np.arange(oz,oz+512)+.5)
    inside=((xx-540)/(915/2))**2+((zz-810)/(214/2))**2<=1
    a[1][inside]=WATER
    ring=(((xx-540)/(915/2+8))**2+((zz-810)/(214/2+8))**2<=1)&~inside
    a[1][ring]=pal[road]
    # Road rings around lake; connect east-west across northern and southern portions by side paths.
    for x in (45,1035):fill((x-4,290,x+5,1036),1,2,road)
    for rect in p['north_hall_markers']:fill(rect,1,2,stone)
    # Reported five by three bay archaeological footprint, anonymous site 1 candidate.
    cx,cz=p['qinzhen_site1']['candidate_center'];u,v,U,V=cx-13,cz-9,cx+14,cz+10
    fill((u,v,U,V),1,9,mud);fill((cx-2,v,cx+3,V),1,2,road);fill((cx-2,v,cx+3,V),2,7,'air')
    fill((cx-2,V,cx+3,1264),1,2,road);fill((cx-2,1264,cx+3,1268),1,2,road);fill((cx-2,1264,cx+3,1268),2,8,'air')
    fill((u,v,U,V),9,10,stone)
    for x in [u+1,u+6,u+11,u+16,u+21,U-2]:
        for z in (v+1,v+6,v+12,V-2):fill((x,z,x+1,z+1),10,17,'terracotta')
    for z in range(v-2,V+2):
        rise=round(min(z-v+2,V+1-z)*.45)
        fill((u-2,z,U+2,z+1),17+rise,18+rise,'deepslate_tiles')
    # Center passage joins north inside path. Roof is not archaeological reconstruction.
    fill((cx-2,1030,cx+3,v),1,2,road)
    return a

def encode(cx,cz,a):
    # Dedicated fluid-aware encoding, preserving previous solid-only compiler behavior.
    if a.shape!=(384,16,16) or a.dtype!=np.uint8:raise ValueError('Invalid block array')
    sections=[]
    for sy in range(-4,20):
        v=a[(sy+4)*16:(sy+5)*16];ids,inv=np.unique(v,return_inverse=True)
        block=[t._list('palette',8,[_utf(WATER_PALETTE[i]) for i in ids])]
        if len(ids)>1:block.append(t._long_array('data',t.pack_values(inv,max(4,(len(ids)-1).bit_length()))))
        sections.append(t._payload([t._byte('Y',sy),_compound('block_states',block),_compound('biomes',[t._list('palette',8,[_utf('minecraft:plains')])])]))
    surface=384-np.argmax((a!=0)[::-1],axis=0);solid=384-np.argmax(((a!=0)&(a!=WATER))[::-1],axis=0)
    ht=_compound('Heightmaps',[t._long_array(k,t.pack_values(v.astype(np.int32).reshape(-1),9)) for k,v in [('MOTION_BLOCKING',surface),('MOTION_BLOCKING_NO_LEAVES',surface),('WORLD_SURFACE',surface),('OCEAN_FLOOR',solid)]])
    return _compound('',[_int('DataVersion',t.DATA_VERSION),_int('xPos',cx),_int('zPos',cz),_int('yPos',-4),_string('Status','minecraft:full'),t._long('LastUpdate',0),t._long('InhabitedTime',0),t._byte('isLightOn',0),t._list('sections',10,sections),ht,t._list('PostProcessing',9,[b'\x02\x00\x00\x00\x00']*24),t._list('block_entities',10,[]),t._list('block_ticks',10,[]),t._list('fluid_ticks',10,[]),_compound('structures',[_compound('References',[]),_compound('starts',[])])])
