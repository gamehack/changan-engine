import sys,json,hashlib,os,shutil,gzip,struct,time
from collections import Counter,defaultdict
from pathlib import Path
from functools import lru_cache
import numpy as np
sys.path[:0]=['src','integration/paper']
from verify_anvil import parse
from changan_engine.composition import PALETTE,write_chunk_regions
from changan_engine.daming_attachment import chunks_in_region,relocate
from changan_engine.relief_export import encode
from changan_engine.housing_typologies import build,choose
p=Path('build/m9-1-20261229');q=Path('build/m8-2-20261229')
src=q/'Changan_M8_2_Modern_Relief_Ward_Study';dest=p/'Changan_M9_1_Housing_Diversity_Study';rel=Path('dimensions/minecraft/overworld/region')
a=json.loads((q/'acceptance.json').read_text());x,z,X,Z=a['bounds'];h=np.load(q/'sample.npz')['heights'];ward=next(w for w in json.loads(Path('build/m5-2-20261229/plans.json').read_text()) if w['id']==a['ward']);old=json.loads((q/'hmcl-copy-audit.json').read_text())['hashes']
assert not dest.exists();shutil.copytree(src,dest)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
pal={n:i for i,n in enumerate(PALETTE)}
@lru_cache(maxsize=512)
def decode(raw):
 c=parse(raw);assert c['xPos']==c['zPos']==0
 v=np.zeros((384,16,16),np.uint8)
 def unpack(words,n,bits):
  i=np.arange(n,dtype=np.int64);per=64//bits;w=np.asarray(words,np.int64).view(np.uint64);return ((w[i//per]>>(i%per*bits).astype(np.uint64))&((1<<bits)-1)).astype(np.int32)
 for s in c['sections']:
  sy=s['Y'];ps=s['block_states'];ids=np.array([pal[n] for n in ps['palette']],np.uint8)
  v[(sy+4)*16:(sy+5)*16]=ids[unpack(ps['data'],4096,max(4,(len(ids)-1).bit_length()))].reshape(16,16,16) if 'data'in ps else ids[0]
 top=384-np.argmax((v!=0)[::-1],axis=0)
 for b in c['Heightmaps'].values():assert np.array_equal(unpack(b,256,9).reshape(16,16),top)
 return v
index=defaultdict(list);counts=Counter();plans=[]
for c in ward['courts']:
 u,v,U,V=c['box'];kind=choose(c['id']);grade=h[v-z:V-z,u-x:U-x];assert grade.min()==grade.max()
 y=132+int(grade[0,0]);data=build(U-u,V-v,kind,c['spec']['wall_height'],c['spec']['roof_pitch_percent'])
 counts[kind]+=1;plans.append({'id':c['id'],'box':c['box'],'type':kind,'floor':y-64,'target':c['target'],'voxel_sha256':hashlib.sha256(data.tobytes()).hexdigest()})
 for cz in range(v//16,(V-1)//16+1):
  for cx in range(u//16,(U-1)//16+1):index[cx,cz].append((u,v,U,V,y,data))
(p/'layouts.json').write_text(json.dumps(plans,indent=2))
route_points=set()
for (sx,sz),(ex,ez) in ward['routes']:
 for P in ([(sx,k) for k in range(min(sz,ez),max(sz,ez)+1)] if sx==ex else [(k,sz) for k in range(min(sx,ex),max(sx,ex)+1)]):route_points.add(P)
route_local=defaultdict(list)
for sx,sz in route_points:route_local[sx//16,sz//16].append((sx%16,sz%16))
count=0;changed=0;changed_blocks=0;regions={};topmat=np.zeros((Z-z,X-x),np.uint8);topheight=np.zeros((Z-z,X-x),np.int16);road_clear=0
for f in sorted((src/rel).glob('*.mca')):
 chunks={};expected={};count_before=count
 for coord,raw in chunks_in_region(f):
  cx,cz=coord;u,v=cx*16,cz*16;b=decode(relocate(raw,coord,(0,0)));a=b.copy()
  for x0,z0,x1,z1,y,model in index[coord]:
   i,j,I,J=max(x0,u),max(z0,v),min(x1,u+16),min(z1,v+16)
   a[y:y+32,j-v:J-v,i-u:I-u]=model[:,j-z0:J-z0,i-x0:I-x0]
  if not np.array_equal(a,b):
   changed+=1;changed_blocks+=int((a!=b).sum());new=encode(cx,cz,a)
  else:new=raw
  dg=hashlib.sha256(new).hexdigest();chunks[coord]=(dg,dg,new);expected[coord]=a
  count+=1
 scratch=p/'scratch';r=write_chunk_regions(chunks,scratch)
 for coord,new in chunks_in_region(scratch/f.name):
  actual=decode(relocate(new,coord,(0,0)));assert np.array_equal(actual,expected[coord])
  cx,cz=coord;u,v=cx*16-x,cz*16-z;top=383-np.argmax((actual!=0)[::-1],axis=0)
  topmat[v:v+16,u:u+16]=np.take_along_axis(actual,top[None],axis=0)[0];topheight[v:v+16,u:u+16]=top-64
  # Verify center-line access on source and new output, through actual terrain.
  for i,j in route_local.get(coord,[]):
   floor=132+int(h[v+j,u+i]);assert actual[floor,j,i]!=0 and not actual[floor+1:floor+3,j,i].any()
   road_clear+=1
 os.replace(scratch/f.name,dest/rel/f.name);scratch.rmdir();regions[f.name]={'sha256':r[f.name],'chunks':count-count_before};print(f.name,count,changed,flush=True)
assert all(sha(src/r)==v for r,v in old.items())
assert road_clear==len(route_points)
raw=gzip.decompress((dest/'level.dat').read_bytes());d=parse(raw)['Data'];ns=lambda s:struct.pack('>H',len(s.encode()))+s.encode();aa=b'\x08'+ns('LevelName')+ns(d['LevelName']);bb=b'\x08'+ns('LevelName')+ns('Changan M9.1 Housing Diversity - Study');assert raw.count(aa)==1;(dest/'level.dat').write_bytes(gzip.compress(raw.replace(aa,bb),mtime=0))
np.savez_compressed(p/'top-preview.npz',material=topmat,heights=topheight,ground=h)
out={'classification':'PRIVATE_HOUSING_TYPOLOGY_STUDY','historical_ready':False,'origin':None,'ward':ward['id'],'bounds':[x,z,X,Z],'courts':len(plans),'types':dict(counts),'chunks':count,'changed_chunks':changed,'changed_blocks':changed_blocks,'regions':regions,'logical_blocks':count*384*256,'verified_route_points':road_clear,'source_files_unchanged':len(old),'spawn':json.loads((q/'acceptance.json').read_text())['spawn']}
(p/'acceptance.json').write_text(json.dumps(out,indent=2));print(out,flush=True)

