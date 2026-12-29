"""Independent Anvil decode for M2.3 composition; no production encoder used."""
import argparse, gzip, json, struct, zlib, time
from pathlib import Path
import numpy as np
from verify_anvil import parse
from verify_terrain_anvil import states, decode_words

def verify(world, expected_file, palette_file):
    start=time.perf_counter(); world=Path(world)
    data=np.load(expected_file);want=data['blocks'];names=json.loads(Path(palette_file).read_text(encoding='utf-8-sig'))
    assert want.shape==(384,256,256)
    level=parse(gzip.decompress((world/'level.dat').read_bytes()))['Data'];assert level['DataVersion']==5023
    f=(world/'dimensions/minecraft/overworld/region/r.0.0.mca').read_bytes();spans=set();count=0;diff=0;hm_diff=0;samples=[];height_checks=0
    for cz in range(16):
        for cx in range(16):
            i=4*(32*cz+cx);o=int.from_bytes(f[i:i+3],'big');n=f[i+3];assert o>=2 and n and (o+n)*4096<=len(f);span=set(range(o,o+n));assert not spans&span;spans.update(span)
            pos=o*4096;size=struct.unpack('>I',f[pos:pos+4])[0];assert 1<=size<=n*4096-4
            c=parse({1:gzip.decompress,2:zlib.decompress,3:lambda s:s}[f[pos+4]](f[pos+5:pos+4+size]));assert (c['xPos'],c['zPos'],c['DataVersion'])==(cx,cz,5023)
            sections={s['Y']:s for s in c['sections']};actual=np.zeros((384,16,16),np.uint8)
            for sy in range(-4,20):
                if sy not in sections:continue
                pal,m=states(sections[sy]);assert pal is not None
                idx=np.array([names.index(k) for k in pal],np.uint8)
                actual[(sy+4)*16:(sy+5)*16]=idx[0] if m is None else idx[m]
            ex=want[:,cz*16:(cz+1)*16,cx*16:(cx+1)*16]
            error=actual!=ex;diff+=int(error.sum());count+=actual.size
            for yy,zz,xx in np.argwhere(error)[:max(0,12-len(samples))]:samples.append([cx*16+int(xx),int(yy)-64,cz*16+int(zz),names[ex[yy,zz,xx]],names[actual[yy,zz,xx]]])
            ht=384-np.argmax((ex!=0)[::-1],axis=0)
            for k in ('WORLD_SURFACE','MOTION_BLOCKING','MOTION_BLOCKING_NO_LEAVES','OCEAN_FLOOR'):
                hm=decode_words(c['Heightmaps'][k],9,256).reshape(16,16)
                hm_diff+=int((hm!=ht).sum());height_checks+=256
    return dict(chunks=256,blocks=count,mismatches=diff,heightmap_checks=height_checks,heightmap_mismatches=hm_diff,samples=samples,elapsed=time.perf_counter()-start)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('world');p.add_argument('expected');p.add_argument('palette');p.add_argument('--output',type=Path);a=p.parse_args()
    r=verify(a.world,a.expected,a.palette);print(json.dumps(r,indent=2))
    if a.output:a.output.write_text(json.dumps(r,indent=2),encoding='utf8')
    if r['mismatches'] or r['heightmap_mismatches']:raise SystemExit(1)
