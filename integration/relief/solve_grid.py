import sys,json,hashlib,time
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
sys.path.insert(0,'src')
from changan_engine.city_relief import solve
p=Path('build/m8-3-20261229');m=Path('build/m8-1-20261229');info=json.loads((m/'diagnostic.json').read_text());grid=np.load(m/'modern-diagnostic-arrays.npz')['low'];gt=info['crop_transform'];a=info['uncalibrated_local_anchor']
x,z,X,Z=-4800,-1232,4912,8656
shape=(Z-z,X-x);raw=np.lib.format.open_memmap(p/'raw-relative-reference.npy',mode='w+',dtype='float32',shape=shape)
for j in range(0,shape[0],256):
 k=min(j+256,shape[0]);xx,zz=np.meshgrid(np.arange(x,X)+.5,np.arange(z+j,z+k)+.5);raw[j:k]=map_coordinates(grid,[(gt[3]-(a[1]+8652-zz))/30-.5,(a[0]+xx-gt[0])/30-.5],order=1,mode='nearest')
raw.flush();anchor=float(np.median(grid));rects=[];groups={}
def pad(id,b,group):
 assert len(b)==4
 rects.append((id,b[0]-x,b[1]-z,b[2]-x,b[3]-z));groups[group]=groups.get(group,0)+1
wards=json.loads(Path('build/m5-2-20261229/plans.json').read_text())
for w in wards:
 u,v,U,V=w['bounds']
 for c in w['courts']:
  if c['id']=='E3-13:5:13':continue
  pad(c['id'],c['box'],'residential')
 for i,(gx,gz) in enumerate(w['gates']):
  b=(gx-5,gz if gz==v else gz-6,gx+6,gz+7 if gz==v else gz+1) if gz in (v,V-1) else (gx if gx==u else gx-6,gz-5,gx+7 if gx==u else gx+1,gz+6)
  pad(w['id']+'-gate'+str(i),b,'ward_gate')
for market in json.loads(Path('build/m5-3-20261229/market-plans.json').read_text()):
 u,v,U,V=market['bounds']
 for s in market['shops']:pad(market['id']+'-'+s['id'],s['box'],'market_shop')
 for i,(gx,gz) in enumerate(market['gates']):
  b=[gx-8,gz if gz==v else gz-1,gx+8,gz+2 if gz==v else gz+1] if gz in(v,V-1) else [gx if gx==u else gx-1,gz-8,gx+2 if gx==u else gx+1,gz+8]
  pad(market['id']+'-gate'+str(i),b,'market_gate')
pad('chengtian',[-25,1471,26,1495],'palace_structure')
dx,dz=2368,-32
for id,b in [('danfeng',[-40,-19,41,18]),('jianfu',[-450,-12,-409,13]),('wangxian',[410,-12,451,13]),('hanyuan-and-ramp',[-91,-640,92,-514])]:pad(id,[b[0]+dx,b[1]+dz,b[2]+dx,b[3]+dz],'daming_structure')
q=json.loads(Path('build/m7-2-20261229/placement-plan.json').read_text())
for k in ('great','small'):pad(k+'-pagoda',q[k]['rect'],'pagoda')
assert len({r[0] for r in rects})==len(rects)
(p/'pads.json').write_text(json.dumps({'bounds':[x,z,X,Z],'anchor':anchor,'groups':groups,'rectangles':rects},indent=2));print('PAD GROUPS',groups,'raw',float(raw.min()),float(raw.max()),flush=True)
stats,plates=solve(raw,rects,p/'solver-v1',anchor,blend=10)
stats.update({'classification':'PRIVATE_GLOBAL_MODERN_RELIEF_GRID','historical_ready':False,'origin':None,'bounds':[x,z,X,Z],'groups':groups})
(p/'solver-v1-result.json').write_text(json.dumps(stats,indent=2));(p/'solver-v1-plateaus.json').write_text(json.dumps(plates));print(stats,flush=True)
