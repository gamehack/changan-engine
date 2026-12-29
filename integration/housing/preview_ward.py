import json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'src')
from changan_engine.composition import PALETTE
from changan_engine.housing_typologies import build
p=Path('build/m9-1-20261229');q=Path('build/m8-2-20261229');a=json.loads((p/'acceptance.json').read_text());m=np.load(p/'top-preview.npz');g=np.load(q/'sample.npz');h=m['ground'];original=g['original'].copy();x,z,X,Z=a['bounds']
ward=next(w for w in json.loads(Path('build/m5-2-20261229/plans.json').read_text()) if w['id']==a['ward']);byid={c['id']:c for c in ward['courts']};plans=json.loads((p/'layouts.json').read_text())
for c in plans:
 u,v,U,V=c['box'];spec=byid[c['id']]['spec'];original[:,v-z:V-z,u-x:U-x]=build(U-u,V-v,c['type'],spec['wall_height'],spec['roof_pitch_percent'])
np.savez_compressed(p/'sample.npz',heights=h,original=original)
colors={'air':(0,0,0),'grass_block':(65,104,59),'gravel':(185,170,144),'packed_mud':(152,101,63),'stone_bricks':(184,182,167),'oak_log':(115,74,41),'deepslate_tiles':(61,76,83),'terracotta':(155,82,50),'cyan_terracotta':(59,80,83),'polished_andesite':(148,155,154),'stone':(130,130,130),'dirt':(102,72,46),'bedrock':(34,34,34)}
rgb=np.array([colors[n.split(':')[1]] for n in PALETTE],np.uint8)
mat=rgb[m['material']];gy,gx=np.gradient(h.astype(float));shade=np.clip(1-.3*gx-.3*gy,.6,1.2);img=np.clip(mat*shade[...,None],0,255).astype(np.uint8)
out=Image.new('RGB',(2100,1440),'#17272d');d=ImageDraw.Draw(out);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',27);title=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',42)
d.text((35,15),'M9.1 | Three procedural housing typologies',font=title,fill='#f3e9d3')
d.text((35,70),'171 distinct lot instances. The distribution and block dimensions are synthetic, not demographic data.',font=font,fill='#e2dfce')
out.paste(Image.fromarray(img).resize((2020,996)),(40,110))
# Exact generated voxel geometry with visible +x,+z,top faces.
def iso(kind,center):
 a=build(28,34,kind,3,40);sf=8
 def pt(x,y,z):return(center+(x-z)*sf,1335+(x+z-31)*sf*.44-y*sf*.85)
 def color(k,s):return tuple(int(v*s) for v in rgb[k])
 for yy,zz,xx in sorted(zip(*np.nonzero(a)),key=lambda c:sum(c)):
  k=a[yy,zz,xx]
  if xx+1==a.shape[2] or a[yy,zz,xx+1]==0:d.polygon([pt(xx+1,yy,zz),pt(xx+1,yy+1,zz),pt(xx+1,yy+1,zz+1),pt(xx+1,yy,zz+1)],fill=color(k,.73))
  if zz+1==a.shape[1] or a[yy,zz+1,xx]==0:d.polygon([pt(xx,yy,zz+1),pt(xx,yy+1,zz+1),pt(xx+1,yy+1,zz+1),pt(xx+1,yy,zz+1)],fill=color(k,.88))
  if yy+1==a.shape[0] or a[yy+1,zz,xx]==0:d.polygon([pt(xx,yy+1,zz),pt(xx+1,yy+1,zz),pt(xx+1,yy+1,zz+1),pt(xx,yy+1,zz+1)],fill=color(k,1))
for i,(k,n) in enumerate([('small','Small courtyard: 92'),('three_sided','Three-sided court: 53'),('two_entry','Two-entry court: 26')]):
 center=350+i*700;d.text((center-180,1118),n,font=font,fill='#f3e9d3');iso(k,center)
out.save(p/'housing-typologies-preview.png')
