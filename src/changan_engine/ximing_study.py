"""Independent, dimension-constrained eastern Ximing monastery courtyard study."""
import numpy as np
from .composition import PALETTE
PAL={n.split(':')[1]:i for i,n in enumerate(PALETTE)}
SOURCES={'article':'https://www.sohu.com/a/905617144_121119016',
 'publisher':'https://www.wenwu.com/newsinfo/8168318.html',
 'researcher':'https://history.nju.edu.cn/lsy/main.htm',
 'excavation_abstract':'https://dlbs.liberal.ntu.edu.tw/search/search_detail.jsp?seq=292442'}
def plan():
    return dict(classification='PRIVATE_XIMING_EAST_COURTYARD_STUDY',historical_ready=False,origin=None,publishable_geometry=False,
      reported_ward_size=[1020,540],quarter_derived_from_ward=[510,270],quarter=[17,9,527,279],
      reported_corridor_widths=[6.74,10.44,12.5],quantized_corridor_widths=[7,10,13],
      reported_spacing=60.28,hall_centers=[[460,170],[460,110],[460,60]],hall_sizes=[[45,25],[35,21],[35,17]],
      corridor_rects=[[400,25,410,227],[509,25,522,116],[515,116,522,227],[410,220,515,227]],
      measured_scope='Corridor foundation widths and first-second hall axis spacing; west, north and southern limits not surveyed here.',
      relative_location='Eastern courtyard of monastery in southwestern quarter of Yankang ward, origin not accepted.',
      ward_conflict='Reported 1020 east-west x540 north-south vs current hypothetical W3-07 1107x551; do not automatically map or remove existing houses.',
      dimensions_hypothetical='All hall sizes, #2-#3 spacing, positions, roof elevation, columns and extent of eastern courtyard are engineering visualization. Quarter size inferred arithmetically, not exact measured temple wall.',
      inferred_zhanchi_mm=294,route_points=[[460,z] for z in range(18,269)],sources=SOURCES)
def study(m):
    if m!=plan():raise ValueError('Explicit private display only')
    a=np.zeros((384,288,544),np.uint8);a[0]=PAL['bedrock'];a[1:129]=PAL['stone'];a[129:132]=PAL['dirt'];a[132]=PAL['grass_block']
    def fill(b,y,Y,k):
        x,z,X,Z=b;a[y:Y,z:Z,x:X]=PAL[k]
    x,z,X,Z=m['quarter']
    for q in [(x,z,X,z+1),(x,Z-1,X,Z),(x,z,x+1,Z),(X-1,z,X,Z)]:fill(q,132,133,'gravel')
    # Reserve unknown other courtyards as grass with no invented large buildings.
    for x,z,X,Z in m['corridor_rects']:
        fill((x,z,X,Z),132,133,'stone_bricks')
        if X-x<Z-z:
            for zz in range(z+2,Z-1,6):
                for xx in (x+1,X-2):fill((xx,zz,xx+1,zz+1),133,138,'terracotta')
            for xx in range(x,X):
                rise=min(xx-x,X-1-xx)//3;fill((xx,z,xx+1,Z),138+rise,139+rise,'deepslate_tiles')
        else:
            for xx in range(x+2,X-1,6):
                if abs(xx-460)<=1:continue
                for zz in (z+1,Z-2):fill((xx,zz,xx+1,zz+1),133,138,'terracotta')
            for zz in range(z,Z):
                rise=min(zz-z,Z-1-zz)//3;fill((x,zz,X,zz+1),138+rise,139+rise,'deepslate_tiles')
    for (cx,cz),(w,l),height in zip(m['hall_centers'],m['hall_sizes'],(9,7,7)):
        x,z=cx-w//2,cz-l//2;X,Z=x+w,z+l
        fill((x,z,X,Z),132,133,'stone_bricks')
        for xx in range(x+2,X-1,5):
            if abs(xx-cx)<=1:continue
            for zz in (z+2,Z-3):fill((xx,zz,xx+1,zz+1),133,133+height,'terracotta')
        for zz in range(z-1,Z+1):
            run=min(zz-z+1,Z-zz)
            for xx in range(x-1,X+1):
                rise=min(run,min(xx-x+1,X-xx)+3)//3
                a[133+height+rise,zz,xx]=PAL['deepslate_tiles']
    # Central circulation remains passable across the main and southern corridors.
    fill((459,18,462,269),132,133,'gravel')
    assert not a[133:135,18:269,459:462].any()
    return a
