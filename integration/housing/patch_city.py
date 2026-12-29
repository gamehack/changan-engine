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
from changan_engine.housing_typologies import build_enclosed,choose
p=Path('build/m9-2-20261229');q=Path('build/m8-4-20261229')
src=q/'Changan_M8_4_City_Modern_Relief_Study';dest=p/'Changan_M9_2_Diverse_City_Study';rel=Path('dimensions/minecraft/overworld/region')
acc=json.loads((q/'acceptance.json').read_text());grid=acc['grid'];x,z,X,Z=grid['bounds'];h=np.load('build/m8-3-20261229/solver-v1/height.npy',mmap_mode='r')
wards=json.loads(Path('build/m5-2-20261229/plans.json').read_text())
p.mkdir(exist_ok=True);(dest/rel).mkdir(parents=True,exist_ok=True)
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
progress=p/'progress.json';done=json.loads(progress.read_text()) if progress.exists() else {}
pal={n:i for i,n in enumerate(PALETTE)}
@lru_cache(maxsize=768)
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
index=defaultdict(list);region_index=defaultdict(set);counts=Counter();plans=[]
for ward in wards:
 for c in ward['courts']:
  if c['id']=='E3-13:5:13':continue
  u,v,U,V=c['box'];kind=choose(c['id']);grade=h[v-z:V-z,u-x:U-x];assert grade.min()==grade.max()
  y=132+int(grade[0,0]);data=build_enclosed(U-u,V-v,kind,c['spec']['wall_height'],c['spec']['roof_pitch_percent'])
  counts[kind]+=1;plans.append({'id':c['id'],'box':c['box'],'type':kind,'floor':y-64,'target':c['target'],'voxel_sha256':hashlib.sha256(data.tobytes()).hexdigest()})
  for cz in range(v//16,(V-1)//16+1):
   for cx in range(u//16,(U-1)//16+1):
    index[cx,cz].append((u,v,U,V,y,data));region_index[cx//32,cz//32].add((cx,cz))
assert len(plans)==15955
(p/'layouts.json').write_text(json.dumps(plans,indent=2),encoding='utf8')
# Verify affected 3-cell entrance approach, including exact 2-cell headroom.
for c in plans:
 u,v,U,V=c['box'];cx,cz=c['target'];assert (cx,cz)==((u+U)//2,V-3)
 model=next(data for x0,z0,x1,z1,y,data in index[cx//16,cz//16] if (x0,z0,x1,z1)==(u,v,U,V))
 assert not model[1:3,-6:,cx-u-1:cx-u+2].any()
assert len({c['id'] for c in plans})==len(plans)
files=sorted((src/rel).glob('*.mca'),key=lambda f:(tuple(map(int,f.name[2:-4].split('.'))) not in region_index,f.name));sourcehashes={f.relative_to(src).as_posix():sha(f) for f in src.rglob('*') if f.is_file()}
for name,props in acc['regions'].items():assert sourcehashes[(rel/name).as_posix()]==props['sha256']
start=time.time();limit=int(sys.argv[1]) if len(sys.argv)>1 else len(files)
for f in files:
 name=f.name;rx,rz=map(int,name[2:-4].split('.'))
 if name in done:
  assert sha(dest/rel/name)==done[name]['sha256'];continue
 assert not (dest/rel/name).exists()
 original={};expected={};chunks={};changed=0;blocks=0;n=0
 affected=region_index.get((rx,rz))
 if not affected:
  shutil.copy2(f,dest/rel/name);assert sha(dest/rel/name)==sha(f)
  n=acc['regions'][name]['chunks'];newsha=sha(f)
 else:
  for coord,raw in chunks_in_region(f):
   cx,cz=coord;u,v=cx*16,cz*16;n+=1
   if coord in affected:
    b=decode(relocate(raw,coord,(0,0)));a=b.copy();mask=np.zeros((384,16,16),bool)
    for x0,z0,x1,z1,y,model in index[coord]:
     i,j,I,J=max(x0,u),max(z0,v),min(x1,u+16),min(z1,v+16)
     a[y:y+32,j-v:J-v,i-u:I-u]=model[:,j-z0:J-z0,i-x0:I-x0]
     mask[y:y+32,j-v:J-v,i-u:I-u]=True
    assert np.array_equal(a[~mask],b[~mask])
    new=encode(cx,cz,a);expected[coord]=a
    if not np.array_equal(a,b):changed+=1;blocks+=int((a!=b).sum())
   else:new=raw;original[coord]=hashlib.sha256(raw).digest()
   digest=hashlib.sha256(new).hexdigest();chunks[coord]=(digest,digest,new)
  assert len(expected)==len(affected)
  scratch=p/'scratch';r=write_chunk_regions(chunks,scratch);assert set(r)=={name}
  for coord,new in chunks_in_region(scratch/name):
   if coord in expected:assert np.array_equal(decode(relocate(new,coord,(0,0))),expected[coord])
   else:assert hashlib.sha256(new).digest()==original[coord]
  os.rename(scratch/name,dest/rel/name);scratch.rmdir();newsha=r[name]
 assert n==acc['regions'][name]['chunks']
 done[name]={'sha256':newsha,'chunks':n,'changed_chunks':changed,'changed_blocks':blocks,'source_sha256':sourcehashes[(rel/name).as_posix()]}
 tmp=progress.with_suffix('.tmp');tmp.write_text(json.dumps(done,indent=2));os.replace(tmp,progress)
 print(len(done),len(files),name,n,changed,blocks,round(time.time()-start,1),flush=True)
 if len(done)>=limit:break
if len(done)==len(files):
 for r,v in sourcehashes.items():assert sha(src/r)==v
 n=sum(v['chunks'] for v in done.values());assert n==336087
 for r in sourcehashes:
  if not r.endswith('.mca'):
   f=dest/r;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src/r,f)
 raw=gzip.decompress((dest/'level.dat').read_bytes());d=parse(raw)['Data'];ns=lambda s:struct.pack('>H',len(s.encode()))+s.encode();aa=b'\x08'+ns('LevelName')+ns(d['LevelName']);bb=b'\x08'+ns('LevelName')+ns('Changan M9.2 Diverse City - Study');assert raw.count(aa)==1;(dest/'level.dat').write_bytes(gzip.compress(raw.replace(aa,bb),mtime=0))
 result={'classification':'PRIVATE_PROCEDURAL_CITY_ALPHA','historical_ready':False,'origin':None,'courts':len(plans),'types':dict(counts),'chunks':n,'changed_chunks':sum(v['changed_chunks'] for v in done.values()),'changed_blocks':sum(v['changed_blocks'] for v in done.values()),'regions':done,'source_files_unchanged':len(sourcehashes),'entrance_corridors_checked':len(plans),'spawn':acc['spawn'],'grid':grid}
 (p/'acceptance.json').write_text(json.dumps(result,indent=2))
 print('COMPLETE',len(plans),counts,n,result['changed_chunks'],result['changed_blocks'],flush=True)

