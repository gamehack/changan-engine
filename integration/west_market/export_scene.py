"""Streaming native world exporter for independent WM research candidates."""
import sys,gzip,json,hashlib,struct,shutil,math,os
from pathlib import Path
import numpy as np
sys.path[:0]=['src','integration/paper','integration/west_market']
from verify_anvil import parse
from changan_engine import composition
from changan_engine.west_market import workshop_scene,market_scene,market_scene_v2,encode_state_chunk
from changan_engine.daming_attachment import chunks_in_region
from export_sample import unpack


def export_scene(out,template,a,pal,m,slug,label,spawn,points):
    assert not out.exists(),out
    assert a.shape[0]==32 and len(pal)<254
    palette=list(pal)+[n for n in ('minecraft:bedrock','minecraft:stone') if n not in pal]
    D,W=a.shape[1:]; nx,nz=math.ceil(W/16),math.ceil(D/16)
    padded=np.zeros((32,nz*16,nx*16),np.uint8);padded[:,:D,:W]=a
    # No terrain outside the explicit study boundary above the underlying geological slab.
    def chunk(x,z):
        v=np.zeros((384,16,16),np.uint8);v[0]=palette.index('minecraft:bedrock');v[1:124]=palette.index('minecraft:stone');v[124:156]=padded[:,z*16:z*16+16,x*16:x*16+16]
        return v
    dest=out/'dimensions/minecraft/overworld/region';dest.mkdir(parents=True)
    hashes={};count=checks=0
    for rz in range(math.ceil(nz/32)):
        for rx in range(math.ceil(nx/32)):
            chunks={}
            for z in range(rz*32,min(nz,(rz+1)*32)):
                for x in range(rx*32,min(nx,(rx+1)*32)):
                    raw=encode_state_chunk(x,z,chunk(x,z),palette);h=hashlib.sha256(raw).hexdigest();chunks[x,z]=(h,h,raw)
            stage=out/f'region-stage-{rx}-{rz}';hashes.update(composition.write_chunk_regions(chunks,stage));del chunks
            for file in stage.glob('*.mca'):
                for (x,z),data in chunks_in_region(file):
                    ch=parse(data);arr=np.zeros((384,16,16),np.uint8);assert ch['DataVersion']==5023
                    for s in ch['sections']:
                        sy=s['Y'];ps=s['block_states'];psnames=[n if isinstance(n,str) else (n[''] if '' in n else n['id']+('['+','.join(f'{k}={v}' for k,v in sorted(n['properties'].items()))+']' if 'properties' in n else '')) for n in ps['palette']]
                        ids=np.array([palette.index(n) for n in psnames],np.uint8)
                        arr[(sy+4)*16:(sy+5)*16]=ids[unpack(ps['data'],4096,max(4,(len(ids)-1).bit_length()))].reshape(16,16,16) if 'data' in ps else ids[0]
                    assert np.array_equal(arr,chunk(x,z)),(x,z);count+=1;checks+=arr.size
                os.replace(file,dest/file.name)
            stage.rmdir()
    assert count==nx*nz
    raw=gzip.decompress((template/'level.dat').read_bytes());meta=parse(raw)['Data'];ns=lambda s:struct.pack('>H',len(s.encode()))+s.encode()
    for aa,bb in ((b'\x08'+ns('LevelName')+ns(meta['LevelName']),b'\x08'+ns('LevelName')+ns(label)),(b'\x0b'+ns('pos')+struct.pack('>iiii',3,*meta['spawn']['pos']),b'\x0b'+ns('pos')+struct.pack('>iiii',3,*spawn))):
        assert raw.count(aa)==1;raw=raw.replace(aa,bb)
    (out/'level.dat').write_bytes(gzip.compress(raw,mtime=0))
    for r in ('dimensions/minecraft/overworld/data/minecraft/world_gen_settings.dat','data/minecraft/world_gen_settings.dat'):
        target=out/r;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(template/r,target)
    bf='dimensions/minecraft/overworld/data/minecraft/world_border.dat';border=gzip.decompress((template/bf).read_bytes());bd=parse(border)['data']
    # Square MC border can enclose a rectangular candidate; the wall marks exact market bounds.
    for key,val in (('center_x',W/2),('center_z',D/2),('size',float(max(W,D)-4)),('lerp_target',float(max(W,D)-4))):
        aa=b'\x06'+ns(key)+struct.pack('>d',bd[key]);bb=b'\x06'+ns(key)+struct.pack('>d',val);assert border.count(aa)==1;border=border.replace(aa,bb)
    (out/bf).write_bytes(gzip.compress(border,mtime=0));(out/'README-RESEARCH.txt').write_text('Independent original West Market research candidate; placement and construction not verified as AD750. No production deployment.',encoding='utf8')
    (out.parent/(slug+'-points.json')).write_text(json.dumps(points),encoding='utf8')
    m.update(chunks=count,blocks_checked=checks,region_hashes=hashes,palette=palette,points=len(points),chunk_dims=[nx,nz])
    (out.parent/(slug+'-raw-audit.json')).write_text(json.dumps(m,indent=2),encoding='utf8');print({'world':str(out),'chunks':count,'blocks':checks,'points':len(points)},flush=True)


def wm2(out,template):
    a,p,m=workshop_scene();points=set()
    for s in m['stations']:
        for x,z in s['route'][::5]+[s['route'][-1]]:
            for y in (8,9,10):points.add((x,y+60,z,p[a[y,z,x]]))
    for i,n in enumerate(p):
        if '[' in n or n.split(':')[-1] in {'bone_block','stonecutter','grindstone','barrel','crafting_table'}:
            idx=np.argwhere(a==i)
            if idx.size:
                y,z,x=idx[0];points.add((int(x),int(y)+60,int(z),n))
    export_scene(out,template,a,p,m,'wm2','West Market WM2 - Bone Workshop Study',[32,69,32],sorted(points))

def wm3(out,template,enhanced=False):
    a,p,m=(market_scene_v2() if enhanced else market_scene());points=set()
    for c in m['complexes']:
        x,z=c['route'][0]
        for x,z in (c['route'][0],c['route'][len(c['route'])//2],c['route'][-1]):
            for y in (8,9,10):points.add((x,y+60,z,p[a[y,z,x]]))
        x,z,X,Z=c['bounds'];idx=np.argwhere(a[13:20,z:Z,x:X]!=0)
        if len(idx):
            y,d,u=idx[len(idx)//2];points.add((int(x+u),int(y+13+60),int(z+d),p[a[y+13,z+d,x+u]]))
    for g in m['gates']:
        for x,z in g['passage'][::4]:
            for y in (8,9,10):points.add((x,y+60,z,p[a[y,z,x]]))
    for sub in m['integrated']:
        x0,z0,_,_=sub['bounds']
        for record in sub.get('shops',sub.get('stations',[])):
            for x,z in record['route'][::5]+[record['route'][-1]]:
                x+=x0;z+=z0
                for y in (8,9,10):points.add((x,y+60,z,p[a[y,z,x]]))
    for feature in m.get('street_fronts',[])+m.get('yard_features',[]):
        for x,z in (feature['access'][0],feature['access'][-1]):
            for y in (8,9,10):points.add((x,y+60,z,p[a[y,z,x]]))
        x,z,X,Z=feature['bounds'];idx=np.argwhere(a[9,z:Z,x:X]!=0)
        if len(idx):
            dz,dx=idx[0];points.add((int(x+dx),69,int(z+dz),p[a[9,z+dz,x+dx]]))
    export_scene(out,template,a,p,m,'wm3','West Market WM3.2 - Market Study' if enhanced else 'West Market WM3 - Nine District Study',[634,69,336],sorted(points))

if __name__=='__main__':
    if len(sys.argv)>3 and sys.argv[3] in ('wm3','wm3v2'):wm3(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]=='wm3v2')
    else:wm2(Path(sys.argv[1]),Path(sys.argv[2]))
