"""Pagoda form comparisons; historic date ambiguity is never collapsed into a single fact."""
import numpy as np
from .composition import PALETTE
SOURCES={
'measure':'https://dfz.shaanxi.gov.cn/zslm/fzzlk/xbsxsz/szdylpdf/201404/P020240923623109161543.pdf#page=153',
'annal':'https://dfz.shaanxi.gov.cn/zslm/fzzlk/xbsxsz/szdylpdf/201404/P020240923616206405975.pdf#page=125',
'poem':'https://archives.xjtu.edu.cn/__local/2/CA/43/F61B7CA0604DCCBC889F30CB07B_9AF89A28_298956.pdf?e=.pdf#page=29',
'date':'https://wxy.qhnu.edu.cn/info/1088/1593.htm',
'modern_small':'https://zhuanti.mct.gov.cn/xabwy2022/2572.html',
'base_small':'https://zdcs.nuaa.edu.cn/zdcsyzd/article/html/202202024?st=search',
'temples':'https://news.xjtu.edu.cn/info/1219/143154.htm',
'unesco':'https://whc.unesco.org/en/list/1442/maps'}
def plan():
    return {'classification':'PRIVATE_PAGODA_FORM_STUDY','historical_ready':False,'origin':None,'publishable_geometry':False,
      'bounds':[-64,-64,384,160],'sources':SOURCES,'historical_epoch':750,
      'great':{'reported_initial_year':652,'reported_initial_storeys':5,'reported_rebuild_year':703,'reported_rebuild_storeys':10,
      'poem_dated_752_storeys':7,'epoch_storeys':None,'modern_measured_height':63.25,'modern_measured_body_top':59.05,'modern_ew_range':[25.48,25.55],'modern_ns':25.35,'later_ming_outer_rebuild':True,'modern_storey_heights':[10.36,7.37,7.15,6.65,6.7,6.4,5.2]},
      'small':{'reported_initial_year_range':[707,709],'reported_initial_storeys':15,'modern_storeys':13,'modern_height':43.38,'modern_base_width':11.38,'historic_height':None,'later_repairs':True},
      'models':[
       {'id':'great_7_reference','center':[64,48],'base':25,'heights':[10,7,7,7,7,6,5],'widths':[25,23,21,19,17,15,13],'plinth':4,'crown':10,'form':'pavilion','evidence':'seven storey 752 textual / modern analog; height 63 only comparative'},
       {'id':'great_10_alternative','center':[192,48],'base':25,'heights':[10,7,7,7,7,6,5,4,4,3],'widths':[25,23,23,21,19,17,15,13,11,9],'plinth':4,'crown':6,'form':'pavilion','evidence':'703 ten storeys; speculative 70m total and taper, not historical measurement'},
       {'id':'small_15_alternative','center':[320,48],'base':11,'heights':[13,3,3,3,3,2,2,2,2,2,2,2,2,2,2],'widths':[11,11,11,11,9,9,9,9,7,7,7,7,5,5,3],'plinth':1,'crown':3,'form':'dense','evidence':'original fifteen eaves; unknown original height, candidate width based on later 11.38m'}],
      'scope':'separate forms in exhibition coordinates only; no ancient temple footprints inferred; ground passages only, upper floors not accessible in this prototype'}

def tower_metadata(m):
    y=m['plinth']+1;bands=[]
    for h,w in zip(m['heights'],m['widths']):
        bands.append({'start':y,'end':y+h,'width':w,'eave_y':y+h-1});y+=h
    return {'bands':bands,'total_height':y-1+m['crown'],'top_y':y+m['crown']-1}

def region(p,rx,rz):
    if p['historical_ready'] is not False:raise ValueError('Private study only')
    ox,oz=rx*512,rz*512;a=np.zeros((96,512,512),np.uint8);pal={n.split(':')[1]:i for i,n in enumerate(PALETTE)};a[0]=pal['grass_block']
    def rect(r,y,Y,k):
        u,v,U,V=r;u,v,U,V=max(u,ox),max(v,oz),min(U,ox+512),min(V,oz+512)
        if u<U and v<V:a[y:Y,v-oz:V-oz,u-ox:U-ox]=pal[k]
    def square(cx,cz,w):return(cx-w//2,cz-w//2,cx+w//2+1,cz+w//2+1)
    for m in p['models']:
        cx,cz=m['center'];meta=tower_metadata(m);pl=m['plinth'];base=m['base'];shape=m['form']
        rect((cx-28,cz-28,cx+29,cz+29),0,1,'gravel')
        rect(square(cx,cz,base+4),1,pl+1,'stone_bricks')
        # full-block one-step ground access: only lower vestibule guaranteed playable
        gate_depth=base//2+3
        for i in range(pl):
            dz=cz+gate_depth+pl-i
            rect((cx-2,dz,cx+3,dz+1),1,i+2,'stone_bricks')
        rect((cx-2,cz+base//2,cx+3,cz+gate_depth+1),1,pl+1,'stone_bricks')
        for j,b in enumerate(meta['bands']):
            y,Y,w=b['start'],b['end'],b['width'];s=square(cx,cz,w)
            rect(s,y,Y,'terracotta')
            if w>=5 and Y-y>=2:
                rect(square(cx,cz,max(1,w-4)),y,Y-1,'air')
            # projecting layered brick cornice distinguishes pavilion and dense forms
            rect(square(cx,cz,w+2),Y-1,Y,'stone_bricks')
            if shape=='pavilion' and Y-y>=5:
                rect(square(cx,cz,w+4),Y-2,Y-1,'terracotta')
                # shallow central arches; first band includes a walkable doorway
                for face in ((cx-1,cz-w//2,cx+2,cz-w//2+2),(cx-1,cz+w//2-1,cx+2,cz+w//2+1),(cx-w//2,cz-1,cx-w//2+2,cz+2),(cx+w//2-1,cz-1,cx+w//2+1,cz+2)):
                    rect(face,y+1 if j else y,min(Y-2,y+4),'air')
                # pilasters on facade, not claims about removed Tang-period surface
                for x in range(cx-w//2+3,cx+w//2-1,4):
                    rect((x,cz-w//2,x+1,cz-w//2+1),y,Y-2,'stone_bricks')
            elif shape=='dense' and j==0:
                for zz in (cz-w//2,cz+w//2-1):rect((cx-1,zz,cx+2,zz+2),y,y+4,'air')
        end=meta['bands'][-1]['end'];crown=m['crown'];w=m['widths'][-1]
        for k in range(crown):
            side=max(1,w-2-2*k)
            rect(square(cx,cz,side),end+k,end+k+1,'stone_bricks' if k%2==0 else 'terracotta')
    return a

