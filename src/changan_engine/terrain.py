"""Local 1m research-height columns to isolated Minecraft 26.3 full Anvil chunks.

No world origins or historical coordinates are approved by this format. Render
only solid terrain and selected surface markers, never buildings or entities.
Chunk encoding follows the actual pinned Paper 5023 fixture's string palettes,
section ranges and no-cross-word heightmap layout. No generated game data here.
"""
from __future__ import annotations
import math,os,struct,tempfile,zlib
from pathlib import Path
from collections import defaultdict
import numpy as np
from .schematic import _utf,_tag,_compound,_int,_string,_num

DATA_VERSION=5023
MIN_Y=-64
MAX_Y=319
PALETTE=('minecraft:air','minecraft:bedrock','minecraft:stone','minecraft:dirt','minecraft:grass_block','minecraft:terracotta','minecraft:cyan_terracotta','minecraft:packed_mud','minecraft:polished_andesite')
SURFACE_ROLES=('background','reference_boundary_marker','reference_gap_centerline','hypothetical_L1_width_marker','hypothetical_L2_centerline')


def _check(cond,msg):
    if not cond:raise ValueError(msg)


def engineering_heights(dem,h0,y0):
    """Nearest metre (positive .5 rounds up), preserve modern elevation differences.
    h0/y0 are explicitly local game height offset; not a historical datum.
    """
    a=np.asarray(dem)
    _check(a.ndim==2 and 0<min(a.shape)<=max(a.shape)<=2048 and all(s%16==0 for s in a.shape),'Chunk-aligned local raster required')
    _check(a.dtype.kind in 'fiu' and np.isfinite(a).all() and np.min(a)>=-500 and np.max(a)<=9000,'Invalid or missing elevation samples')
    _check(type(h0) in (int,float) and math.isfinite(h0) and type(y0) is int,'Explicit local engineering vertical offset required')
    h=np.floor(a.astype(np.float64)-h0+y0+.5)
    _check(np.min(h)>=MIN_Y+4 and np.max(h)<=MAX_Y-2,'Elevation exceeds supported volume; no silent clipping')
    return h.astype(np.int16)


def pack_values(values,bits):
    a=np.asarray(values)
    _check(type(bits) is int and 1<=bits<=32 and a.dtype.kind in 'iu' and np.all(a>=0) and np.all(a<(1<<bits)),'Invalid padded palette values')
    a=a.astype(np.uint64).reshape(-1);per=64//bits;pad=(-len(a))%per
    if pad:a=np.pad(a,(0,pad))
    words=np.bitwise_or.reduce(a.reshape(-1,per)<< (np.arange(per,dtype=np.uint64)*bits),axis=1)
    return words.astype('>u8').tobytes()


def _list(name,tag_type,payloads):return _tag(9,name,bytes([tag_type])+_num(len(payloads),'i')+b''.join(payloads))
def _payload(fields):return b''.join(fields)+b'\x00'
def _byte(name,v):return _tag(1,name,_num(v,'b'))
def _long(name,v):return _tag(4,name,_num(v,'q'))
def _long_array(name,packed):return _tag(12,name,_num(len(packed)//8,'i')+packed)

def _validate_columns(h,r,chunk=False):
    _check(isinstance(h,np.ndarray) and isinstance(r,np.ndarray) and h.ndim==r.ndim==2 and h.shape==r.shape and min(h.shape)>0 and max(h.shape)<=2048 and all(s%16==0 for s in h.shape),'Height/mask sizes must be equal, chunk aligned')
    if chunk:_check(h.shape==(16,16),'One chunk of columns required')
    _check(h.dtype.kind in 'iu' and r.dtype.kind in 'iu' and np.min(h)>=MIN_Y+4 and np.max(h)<=MAX_Y-2,'Invalid integer heights')
    _check(np.min(r)>=0 and np.max(r)<len(SURFACE_ROLES),'Unknown surface role')


def _section(sy,h,r,hmin,hmax):
    floor=sy*16;ceil=floor+15
    if floor>hmax:idx=[0];packed=None
    elif floor>MIN_Y and ceil<=hmin-3:idx=[2];packed=None
    else:
        y=np.arange(floor,floor+16,dtype=np.int16)[:,None,None];hh=h[None,:,:];rr=r[None,:,:]
        values=np.where(y==MIN_Y,1,np.where(y>hh,0,np.where(y==hh,4+rr,np.where(y>=hh-2,3,2)))).astype(np.uint8).reshape(-1)
        idx,reverse=np.unique(values,return_inverse=True);idx=idx.tolist();packed=pack_values(reverse,max(4,(len(idx)-1).bit_length())) if len(idx)>1 else None
    block=[_list('palette',8,[_utf(PALETTE[i]) for i in idx])]
    if packed is not None:block.append(_long_array('data',packed))
    return _payload([_byte('Y',sy),_compound('block_states',block),_compound('biomes',[_list('palette',8,[_utf('minecraft:plains')])])])


def encode_chunk(cx,cz,h,r):
    _check(type(cx) is int and type(cz) is int and -1875000<=cx<=1874999 and -1875000<=cz<=1874999,'Invalid chunk coordinate')
    _validate_columns(h,r,True);hmin,hmax=int(h.min()),int(h.max());sections=[_section(s,h,r,hmin,hmax) for s in range(-4,20)]
    hm=pack_values(h.astype(np.int32).reshape(-1)-MIN_Y+1,9)
    ht=_compound('Heightmaps',[_long_array(k,hm) for k in ('MOTION_BLOCKING','MOTION_BLOCKING_NO_LEAVES','WORLD_SURFACE','OCEAN_FLOOR')])
    return _compound('',[_int('DataVersion',DATA_VERSION),_int('xPos',cx),_int('zPos',cz),_int('yPos',-4),_string('Status','minecraft:full'),_long('LastUpdate',0),_long('InhabitedTime',0),_byte('isLightOn',0),_list('sections',10,sections),ht,_list('PostProcessing',9,[b'\x02\x00\x00\x00\x00']*24),_list('block_entities',10,[]),_list('block_ticks',10,[]),_list('fluid_ticks',10,[]),_compound('structures',[_compound('References',[]),_compound('starts',[])])])


def write_regions(h,r,destination,chunk_origin=(0,0)):
    """Write closed isolated region directory; 32x32 region sectors, no overwrite."""
    _validate_columns(h,r);_check(type(chunk_origin) in (tuple,list) and len(chunk_origin)==2 and all(type(x) is int for x in chunk_origin),'Integer chunk origin required')
    dest=Path(destination).resolve();_check(not dest.exists(),'Choose a new region directory');dest.parent.mkdir(parents=True,exist_ok=True)
    groups=defaultdict(list);ox,oz=chunk_origin
    for z in range(h.shape[0]//16):
        for x in range(h.shape[1]//16):
            cx,cz=ox+x,oz+z;groups[(cx//32,cz//32)].append((cx,cz,x,z))
    stage=Path(tempfile.mkdtemp(prefix='.'+dest.name+'.incomplete-',dir=dest.parent));total=0
    for (rx,rz),chunks in sorted(groups.items()):
        file=stage/f'r.{rx}.{rz}.mca';table=bytearray(8192);offset=2
        with file.open('wb') as out:
            out.write(table)
            for cx,cz,x,z in chunks:
                raw=encode_chunk(cx,cz,h[z*16:(z+1)*16,x*16:(x+1)*16],r[z*16:(z+1)*16,x*16:(x+1)*16]);comp=zlib.compress(raw,6);size=len(comp)+1;record=struct.pack('>I',size)+b'\x02'+comp;sectors=(len(record)+4095)//4096
                _check(1<=sectors<=255 and offset<1<<24,'Chunk exceeds region sector bounds');i=((cz%32)*32+cx%32)*4;table[i:i+4]=offset.to_bytes(3,'big')+bytes([sectors]);out.write(record+b'\x00'*(sectors*4096-len(record)));offset+=sectors;total+=1
            out.seek(0);out.write(table)
    _check(not dest.exists(),'Destination appeared');os.rename(stage,dest)
    return {'data_version':DATA_VERSION,'chunks':total,'regions':len(groups),'classification':'PRIVATE_RESEARCH_TECHNICAL_CANDIDATE','publishable_geometry':False,'origin_approved':False}
