import json,hashlib,zipfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
p=Path('build/m8-3-20261229');a=json.loads((p/'solver-v1-result.json').read_text())
h=np.load(p/'solver-v1/height.npy',mmap_mode='r');raw=np.load(p/'raw-relative-reference.npy',mmap_mode='r');pads=json.loads((p/'solver-v1-plateaus.json').read_text())
assert list(h.shape)==a['shape'];assert int(h.min())==-20 and int(h.max())==51
count=0;maxdev=0.;step=0;violations=0
for i in range(0,h.shape[0],64):
 j=min(i+64,h.shape[0]);v=h[i:j];dx=np.abs(v[:,1:]-v[:,:-1]);dz=np.abs(h[i+1:min(j+1,h.shape[0])]-h[i:min(j,h.shape[0]-1)])
 step=max(step,int(dx.max()),int(dz.max()) if dz.size else 0);violations+=int((dx>1).sum())+int((dz>1).sum());maxdev=max(maxdev,float(np.abs(v-(raw[i:j]-a['anchor'])).max()));count+=v.size
for ident,u,v,U,V,y in pads: assert np.all(h[v:V,u:U]==y),ident
assert count==96032256 and step==1 and violations==0 and len(pads)==17454 and abs(maxdev-a['max_deviation'])<1e-6
audit=dict(cells=count,pads=len(pads),max_grade=step,violations=violations,max_deviation=maxdev,min=int(h.min()),max=int(h.max()),historical_ready=False)
(p/'independent-grid-audit.json').write_text(json.dumps(audit,indent=2))
down=h[::5,::5].astype(float);norm=(down+20)/71
base=np.stack([65+137*norm,94+89*norm,88+50*norm],axis=-1);gy,gx=np.gradient(down);shade=np.clip(1-.12*gx-.12*gy,.68,1.3);rgb=np.clip(base*shade[...,None],0,255).astype(np.uint8)
baseimg=Image.fromarray(rgb);g=ImageDraw.Draw(baseimg)
for id,u,v,U,V,y in pads:g.rectangle((u//5,v//5,(U-1)//5,(V-1)//5),outline='#e8d3a2' if 'pagoda' not in id else '#f76f52')
out=Image.new('RGB',(2100,2220),'#17272d');d=ImageDraw.Draw(out);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',30);title=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',43)
d.text((35,16),'M8.3 | City-wide modern relief foundation (private study)',font=title,fill='#f3e9d3')
d.text((35,75),'9.712 x 9.888 km grid | +51 / -20 m | 17,454 rigid foundations | max adjacent step 1 m',font=font,fill='#e4dfce')
out.paste(baseimg.resize((1943,1978)),(78,128));d.text((35,2123),'Pale outlines: synthetic foundations. Not an archaeological reconstruction.',font=font,fill='#e4dfce')
d.text((35,2170),'Produced using Copernicus WorldDEM-30; see accompanying attribution.',font=font,fill='#cdd9cc')
out.save(p/'city-relief-grid-preview.png')
archive=p/'city-relief-grid-M8.3-private.zip'
with zipfile.ZipFile(archive,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as zz:
 for r in ['solver-v1/height.npy','solver-v1-result.json','solver-v1-plateaus.json','pads.json','independent-grid-audit.json','solve_grid.py','city-relief-grid-preview.png']:zz.write(p/r,r)
 zz.write('build/m8-1-20261229/ATTRIBUTION.txt','ATTRIBUTION.txt')
 zz.write('src/changan_engine/city_relief.py','city_relief.py')
with zipfile.ZipFile(archive) as zz:assert zz.testzip() is None
print(audit,archive.stat().st_size,hashlib.sha256(archive.read_bytes()).hexdigest(),flush=True)
