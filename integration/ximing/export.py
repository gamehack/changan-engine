import sys,json,hashlib,os,gzip,struct,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path[:0]=['src','integration/paper']
from verify_anvil import parse
from changan_engine.ximing_study import plan,study
from changan_engine.composition import PALETTE, _encode as encode;WATER_PALETTE=PALETTE;WATER=255
from changan_engine.composition import write_chunk_regions
from changan_engine.daming_attachment import chunks_in_region
p=Path('build/m10-2-20261229');m=plan();a=study(m);dest=p/'Changan_M10_2_Ximing_Courtyard_Study';rel=Path('dimensions/minecraft/overworld/region');assert not dest.exists();(dest/rel).parent.mkdir(parents=True)
chunks={}
for cz in range(18):
 for cx in range(34):
  b=a[:,cz*16:cz*16+16,cx*16:cx*16+16];raw=encode(cx,cz,b);dg=hashlib.sha256(raw).hexdigest();chunks[cx,cz]=(dg,dg,raw)
regions=write_chunk_regions(chunks,dest/rel);assert len(regions)==2
pal={n:i for i,n in enumerate(WATER_PALETTE)};count=0
def unpack(words,n,bits):
 i=np.arange(n,dtype=np.int64);per=64//bits;w=np.asarray(words,np.int64).view(np.uint64);return ((w[i//per]>>(i%per*bits).astype(np.uint64))&((1<<bits)-1)).astype(np.int32)
for f in (dest/rel).glob('*.mca'):
 for (cx,cz),raw in chunks_in_region(f):
  c=parse(raw);assert (c['xPos'],c['zPos'])==(cx,cz);v=np.zeros((384,16,16),np.uint8)
  for s in c['sections']:
   sy=s['Y'];ps=s['block_states'];ids=np.array([pal[n] for n in ps['palette']],np.uint8)
   v[(sy+4)*16:(sy+5)*16]=ids[unpack(ps['data'],4096,max(4,(len(ids)-1).bit_length()))].reshape(16,16,16) if 'data'in ps else ids[0]
  assert np.array_equal(v,a[:,cz*16:cz*16+16,cx*16:cx*16+16]);surface=384-np.argmax((v!=0)[::-1],axis=0);solid=384-np.argmax(((v!=0)&(v!=WATER))[::-1],axis=0)
  for k,b in c['Heightmaps'].items():assert np.array_equal(unpack(b,256,9).reshape(16,16),solid if k=='OCEAN_FLOOR' else surface)
  count+=1
assert count==612
tmpl=Path('build/p6-vanilla-world');raw=gzip.decompress((tmpl/'level.dat').read_bytes());old=parse(raw)['Data'];ns=lambda s:struct.pack('>H',len(s.encode()))+s.encode();spawn=[460,69,249]
for aa,bb in [(b'\x08'+ns('LevelName')+ns(old['LevelName']),b'\x08'+ns('LevelName')+ns('Changan M10.2 Ximing Courtyard - Study')),(b'\x0b'+ns('pos')+struct.pack('>iiii',3,*old['spawn']['pos']),b'\x0b'+ns('pos')+struct.pack('>iiii',3,*spawn))]:
 assert raw.count(aa)==1;raw=raw.replace(aa,bb)
(dest/'level.dat').write_bytes(gzip.compress(raw,mtime=0))
for r in ['dimensions/minecraft/overworld/data/minecraft/world_gen_settings.dat','data/minecraft/world_gen_settings.dat']:
 f=dest/r;f.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(tmpl/r,f)
bf='dimensions/minecraft/overworld/data/minecraft/world_border.dat';border=gzip.decompress((tmpl/bf).read_bytes());bd=parse(border)['data']
for key,val in [('center_x',272.),('center_z',144.),('size',544.),('lerp_target',544.)]:
 aa=b'\x06'+ns(key)+struct.pack('>d',bd[key]);bb=b'\x06'+ns(key)+struct.pack('>d',val);assert border.count(aa)==1;border=border.replace(aa,bb)
(dest/bf).write_bytes(gzip.compress(border,mtime=0))
# Top-down inspection from actual final blocks and visible water.
colors={'air':(0,0,0),'grass_block':(65,104,59),'gravel':(185,170,144),'packed_mud':(152,101,63),'stone_bricks':(184,182,167),'oak_log':(115,74,41),'deepslate_tiles':(61,76,83),'terracotta':(155,82,50),'cyan_terracotta':(59,80,83),'polished_andesite':(148,155,154),'stone':(130,130,130),'dirt':(102,72,46),'bedrock':(34,34,34),'water':(38,126,177)}
rgb=np.array([colors[n.split(':')[1]] for n in WATER_PALETTE],np.uint8);top=383-np.argmax((a!=0)[::-1],axis=0);mat=rgb[np.take_along_axis(a,top[None],axis=0)[0]]
out=Image.new('RGB',(2100,1470),'#17272d');d=ImageDraw.Draw(out);font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',29);title=ImageFont.truetype('C:/Windows/Fonts/msyhbd.ttc',42)
d.text((35,18),'M10.2 | Ximing monastery eastern courtyard',font=title,fill='#f3e9d3')
d.text((35,78),'Reported corridors 6.74 / 10.44 / 12.5m; first-second hall axes 60.28m. Roofs are hypothetical.',font=font,fill='#ecdfd0')
out.paste(Image.fromarray(mat).resize((2048,1084),Image.Resampling.NEAREST),(26,125))
d.text((35,1420),'Only the eastern courtyard is modelled; remaining monastery quarter is reserved, not invented.',font=font,fill='#ecdfd0')
out.save(p/'ximing-courtyard-preview.png')
meta={'classification':m['classification'],'historical_ready':False,'origin':None,'chunks':count,'regions':regions,'logical_blocks':count*384*256,'heightmap_values':count*1024,'route_points':len(m['route_points']),'halls':3,'mismatches':0,'spawn':spawn,'plan':m}
(p/'acceptance.json').write_text(json.dumps(meta,indent=2),encoding='utf8');print(meta,flush=True)
np.savez_compressed(p/'scene.npz',a=a)

