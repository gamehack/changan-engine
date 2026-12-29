"""Append-only relocation of generated, coordinate-independent Anvil chunks."""
import hashlib,struct,zlib
from pathlib import Path
from .schematic import _int
from .composition import write_chunk_regions

def chunks_in_region(path):
    path=Path(path);rx,rz=map(int,path.name[2:-4].split('.'));data=path.read_bytes()
    if len(data)<8192 or len(data)%4096:raise ValueError('Invalid region length')
    used={0,1}
    for i in range(1024):
        o=int.from_bytes(data[i*4:i*4+3],'big');n=data[i*4+3]
        if not o and not n:continue
        if not o or not n or o+n>len(data)//4096 or used.intersection(range(o,o+n)):raise ValueError('Invalid sector range')
        used.update(range(o,o+n));s=o*4096;size=struct.unpack_from('>I',data,s)[0]
        if not 1<size<=n*4096-4 or data[s+4]!=2:raise ValueError('Unsupported chunk payload')
        yield (rx*32+i%32,rz*32+i//32),zlib.decompress(data[s+5:s+4+size])

def relocate(raw,old,new):
    for k,a,b in zip(('xPos','zPos'),old,new):
        t=_int(k,a)
        if raw.count(t)!=1:raise ValueError('Ambiguous chunk coordinate')
        raw=raw.replace(t,_int(k,b),1)
    return raw

def candidate_offset(east_difference):
    # 32m south allowance preserves the entire gate roof and a walking strip.
    if not 1000<east_difference<3500:raise ValueError('Out of candidate range')
    return round(east_difference/16)*16,-32

def append_north(source,destination,dx,dz):
    if dx%16 or dz%16 or dz>=0:raise ValueError('Aligned north-only offset required')
    chunks={}
    for f in sorted(Path(source).glob('r.*.*.mca')):
        for (cx,cz),raw in chunks_in_region(f):
            new=(cx+dx//16,cz+dz//16)
            if new[1]>=0:continue
            if new in chunks:raise ValueError('Duplicate chunk')
            shifted=relocate(raw,(cx,cz),new);h=hashlib.sha256(shifted).hexdigest()
            chunks[new]=(h,h,shifted)
    return write_chunk_regions(chunks,destination),len(chunks)
