import sys,json,hashlib,time,os,gzip,struct,shutil
from pathlib import Path
from functools import lru_cache
import numpy as np
sys.path[:0]=['src','integration/paper']
from verify_anvil import parse
from changan_engine.composition import PALETTE,write_chunk_regions
from changan_engine.daming_attachment import chunks_in_region,relocate
from changan_engine.relief_export import relocate_columns,encode
p=Path('build/m8-3-20261229');q=Path('build/m8-4-20261229');q.mkdir(exist_ok=True)
base=Path('build/m7-2-20261229/Changan_M7_2_Tower_Landmarks_Candidate')
dest=q/'Changan_M8_4_City_Modern_Relief_Study';rel=Path('dimensions/minecraft/overworld/region')
region=dest/rel;region.mkdir(parents=True,exist_ok=True)
stats=json.loads((p/'solver-v1-result.json').read_text());x,z,X,Z=stats['bounds'];h=np.load(p/'solver-v1/height.npy',mmap_mode='r')
old=json.loads(Path('build/m7-2-20261229/hmcl-copy-audit.json').read_text())['hashes']
progress=q/'progress.json';done=json.loads(progress.read_text()) if progress.exists() else {}
pal={n:i for i,n in enumerate(PALETTE)};sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
@lru_cache(maxsize=1024)
def decode(raw):
 c=parse(raw);assert c['xPos']==c['zPos']==0
 a=np.zeros((384,16,16),np.uint8)
 def unpack(words,n,bits):
  i=np.arange(n,dtype=np.int64);per=64//bits;w=np.asarray(words,np.int64).view(np.uint64);return ((w[i//per]>>(i%per*bits).astype(np.uint64))&((1<<bits)-1)).astype(np.int32)
 for s in c['sections']:
  sy=s['Y'];ps=s['block_states'];ids=np.array([pal[n] for n in ps['palette']],np.uint8)
  a[(sy+4)*16:(sy+5)*16]=ids[unpack(ps['data'],4096,max(4,(len(ids)-1).bit_length()))].reshape(16,16,16) if 'data'in ps else ids[0]
 top=384-np.argmax((a!=0)[::-1],axis=0)
 for b in c['Heightmaps'].values():assert np.array_equal(unpack(b,256,9).reshape(16,16),top)
 return a
@lru_cache(maxsize=2048)
def transform(source,grade):
 a=decode(source);g=np.frombuffer(grade,np.int16).reshape(16,16)
 return encode(0,0,relocate_columns(a,g))
@lru_cache(maxsize=2048)
def verify(source,grade,actual):
 a=decode(source);b=decode(actual);g=np.frombuffer(grade,np.int16).reshape(16,16)
 # Independent inverse lookup: every source surface/structure cell, all substrate, no unexpected upper blocks.
 indices=np.arange(132,284,dtype=np.int16)[:,None,None]+g
 assert np.array_equal(np.take_along_axis(b,indices,axis=0),a[132:284])
 y=np.arange(384,dtype=np.int16)[:,None,None];floor=132+g
 assert np.all(b[0]==1) and np.all(b[(y>0)&(y<floor-3)]==2) and np.all(b[(y>=floor-3)&(y<floor)]==3)
 assert not b[y>=284+g].any()
 return True
def chunk_grade(coord):
 cx,cz=coord;g=h[cz*16-z:cz*16-z+16,cx*16-x:cx*16-x+16];assert g.shape==(16,16);return g.tobytes()
files=sorted((base/rel).glob('*.mca'));started=time.time();nall=sum(v['chunks'] for v in done.values())
limit=int(sys.argv[1]) if len(sys.argv)>1 else len(files)
for f in files:
 name=f.name
 assert sha(f)==old[(rel/f.name).as_posix()]
 if name in done:
  assert sha(region/name)==done[name]['sha256'];continue
 assert not (region/name).exists()
 chunks={};original={}
 for coord,data in chunks_in_region(f):
  src=relocate(data,coord,(0,0));grade=chunk_grade(coord)
  raw=relocate(transform(src,grade),(0,0),coord);b=hashlib.sha256(raw).hexdigest();chunks[coord]=(b,b,raw);original[coord]=(src,grade)
 scratch=q/'scratch';assert not scratch.exists()
 result=write_chunk_regions(chunks,scratch);assert set(result)=={name}
 n=0
 for coord,raw in chunks_in_region(scratch/name):
  src,g=original[coord];verify(src,g,relocate(raw,coord,(0,0)));n+=1
 assert n==len(chunks)
 os.rename(scratch/name,region/name);scratch.rmdir()
 nall+=n;done[name]={'sha256':result[name],'chunks':n,'source_sha256':old[(rel/f.name).as_posix()]}
 tmp=progress.with_suffix('.tmp');tmp.write_text(json.dumps(done,indent=2));os.replace(tmp,progress)
 print(f'{len(done)}/{len(files)} {name} chunks={nall} elapsed={time.time()-started:.1f} cache={transform.cache_info().hits}/{transform.cache_info().misses}',flush=True)
 if len(done)>=limit:break
if len(done)==len(files):
 assert nall==336087
 for r,v in old.items():assert sha(base/r)==v
 for r in old:
  if not r.endswith('.mca'):
   f=dest/r;f.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(base/r,f)
 raw=gzip.decompress((dest/'level.dat').read_bytes());olddata=parse(raw)['Data'];ns=lambda s:struct.pack('>H',len(s.encode()))+s.encode()
 sx,sy,sz=olddata['spawn']['pos'];spawn=[sx,sy+int(h[sz-z,sx-x]),sz]
 for aa,bb in [(b'\x08'+ns('LevelName')+ns(olddata['LevelName']),b'\x08'+ns('LevelName')+ns('Changan M8.4 City Modern Relief - Study')),(b'\x0b'+ns('pos')+struct.pack('>iiii',3,sx,sy,sz),b'\x0b'+ns('pos')+struct.pack('>iiii',3,*spawn))]:
  assert raw.count(aa)==1;raw=raw.replace(aa,bb)
 (dest/'level.dat').write_bytes(gzip.compress(raw,mtime=0))
 audit=dict(classification='PRIVATE_CITY_MODERN_RELIEF_STUDY',historical_ready=False,origin=None,chunks=nall,regions=done,logical_blocks=nall*384*256,heightmap_values=nall*1024,source_files_unchanged=len(old),mismatches=0,spawn=spawn,grid=stats)
 (q/'acceptance.json').write_text(json.dumps(audit,indent=2))
 print('COMPLETE',nall,len(done),spawn,flush=True)
