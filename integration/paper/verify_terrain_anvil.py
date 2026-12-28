import sys,json,zlib,gzip,struct,math,hashlib,time
from pathlib import Path
import numpy as np
from verify_anvil import parse

SURFACE=('minecraft:grass_block','minecraft:terracotta','minecraft:cyan_terracotta','minecraft:packed_mud','minecraft:polished_andesite')
def decode_words(words,bits,n):
 per=64//bits;assert len(words)==math.ceil(n/per);mask=(1<<bits)-1
 return np.asarray([(words[i//per]>>((i%per)*bits))&mask for i in range(n)],dtype=np.int32)
def states(section):
 bs=section.get('block_states');
 if not bs:return None,None
 names=[v.split('[',1)[0] if isinstance(v,str) else v['Name'] for v in bs['palette']]
 if len(names)==1:return names,None
 return names,decode_words(bs['data'],max(4,(len(names)-1).bit_length()),4096).reshape(16,16,16)
def verify(world,columns):
 world=Path(world);a=np.load(columns);h=a['height'];r=a['role'];assert h.ndim==2 and h.shape==r.shape and all(s%16==0 for s in h.shape)
 level=parse(gzip.decompress((world/'level.dat').read_bytes()))['Data'];assert level['DataVersion']==5023
 region=world/'dimensions/minecraft/overworld/region';seen=set();n=0;topchecks=0;hmchecks=0;foundationchecks=0;start=time.perf_counter()
 for rz in range(math.ceil(h.shape[0]/512)):
  for rx in range(math.ceil(h.shape[1]/512)):
   fpath=region/f'r.{rx}.{rz}.mca';file=fpath.read_bytes();header=file[:8192];spans=set()
   for z in range(rz*32,min((rz+1)*32,h.shape[0]//16)):
    for x in range(rx*32,min((rx+1)*32,h.shape[1]//16)):
      i=(z%32)*32+x%32;off=int.from_bytes(header[4*i:4*i+3],'big');sectors=header[4*i+3];assert off>=2 and sectors>0 and (off+sectors)*4096<=len(file);span=set(range(off,off+sectors));assert not spans&span;spans.update(span);pos=off*4096;size=struct.unpack('>I',file[pos:pos+4])[0];assert 1<=size<=sectors*4096-4;mode=file[pos+4];raw={1:gzip.decompress,2:zlib.decompress,3:lambda x:x}[mode](file[pos+5:pos+4+size]);c=parse(raw);assert (c['xPos'],c['zPos'],c['DataVersion'])==(x,z,5023),(x,z,c.get('DataVersion'));assert c['Status']=='minecraft:full';seen.add((x,z));n+=1
      want=h[z*16:(z+1)*16,x*16:(x+1)*16];want_role=r[z*16:(z+1)*16,x*16:(x+1)*16];actual=np.full((16,16),-1000,dtype=np.int16);actual_role=np.full((16,16),-1,dtype=np.int16)
      sections={s['Y']:s for s in c['sections']}; assert all(i in sections for i in range(-4,20))
      for sy in range(19,-5,-1):
        names,m=states(sections[sy]);assert names is not None
        if names==['minecraft:air']:continue
        if m is None:
          unknown=actual==-1000;actual[unknown]=sy*16+15;actual_role[unknown]=SURFACE.index(names[0]) if names[0] in SURFACE else -2
        else:
          air_idx=names.index('minecraft:air') if 'minecraft:air' in names else -1; solid=(m!=air_idx);has=solid.any(axis=0)&(actual==-1000);local_y=15-np.argmax(solid[::-1],axis=0);actual[has]=(sy*16+local_y)[has];material=np.take_along_axis(m,local_y[None,:,:],axis=0)[0];rolemap=np.array([SURFACE.index(v) if v in SURFACE else -2 for v in names],dtype=np.int16);actual_role[has]=rolemap[material][has]
        if (actual!=-1000).all():break
      assert np.array_equal(actual,want),(x,z,'height',np.max(np.abs(actual-want)))
      assert np.array_equal(actual_role,want_role),(x,z,'surface role')
      topchecks+=256
      hm=decode_words(c['Heightmaps']['WORLD_SURFACE'],9,256).reshape(16,16)-65;assert np.array_equal(hm,want),(x,z,'heightmap');hmchecks+=256
      bed,mat=states(sections[-4]); assert (mat is None and bed[0]=='minecraft:bedrock') or (mat is not None and np.all(np.asarray(bed)[mat[0]]=='minecraft:bedrock')),(x,z,'bedrock');foundationchecks+=256
      # Independently sample four vertical profiles per chunk, including air above, dirt and stone.
      for zz,xx in [(0,0),(3,7),(12,9),(15,15)]:
        for yy,expected in [(int(want[zz,xx])+1,'minecraft:air'),(int(want[zz,xx])-1,'minecraft:dirt'),(0,'minecraft:stone')]:
          names,m=states(sections[yy//16]);v=names[0] if m is None else names[int(m[yy%16,zz,xx])];assert v==expected,(x,z,xx,zz,yy,v,expected)
 assert n==h.size//256 and topchecks==h.size
 return dict(chunks=n,all_column_heights_and_surface_materials=topchecks,all_heightmaps=hmchecks,all_bedrock_columns=foundationchecks,vertical_profile_samples=n*12,mismatches=0,data_version=5023,elapsed_s=time.perf_counter()-start)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('world');p.add_argument('columns');p.add_argument('--output',type=Path);a=p.parse_args();r=verify(a.world,a.columns);print(json.dumps(r,indent=2));
 if a.output:a.output.write_text(json.dumps(r,indent=2),encoding='utf8')
