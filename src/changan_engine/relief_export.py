"""Streaming column relocation for a private modern-relief engineering study."""
from functools import lru_cache
import numpy as np
from .composition import PALETTE
from . import terrain as t
from .schematic import _utf,_compound,_int,_string

@lru_cache(maxsize=8192)
def section_blocks(b):
    arr=np.frombuffer(b,np.uint8)
    ids=np.flatnonzero(np.bincount(arr,minlength=len(PALETTE)))
    block=[t._list('palette',8,[_utf(PALETTE[i]) for i in ids])]
    if len(ids)>1:
        inverse=np.empty(len(PALETTE),np.uint8)
        inverse[ids]=np.arange(len(ids),dtype=np.uint8)
        block.append(t._long_array('data',t.pack_values(inverse[arr],max(4,(len(ids)-1).bit_length()))))
    return _compound('block_states',block)

BIOMES=_compound('biomes',[t._list('palette',8,[_utf('minecraft:plains')])])
Y=np.arange(384,dtype=np.int16)[:,None,None]

def relocate_columns(source,h):
    if source.shape!=(384,16,16) or h.shape!=(16,16) or not np.issubdtype(h.dtype,np.signedinteger):raise ValueError('shape')
    if h.min()<-100 or h.max()>100:raise ValueError('grade outside range')
    if not (np.all(source[0]==1) and np.all(source[1:129]==2) and np.all(source[129:132]==3)):raise ValueError('unexpected source substrate')
    floor=132+h
    if not np.all(source[284:]==0):raise ValueError('source height exceeds safe range')
    i=np.clip(Y-h,132,383)
    a=np.take_along_axis(source,i,axis=0)
    a=np.where(Y<floor,np.where(Y==0,1,np.where(Y>=floor-3,3,2)),a).astype(np.uint8)
    return a

def encode(cx,cz,v):
    sections=[t._payload([t._byte('Y',sy),section_blocks(v[(sy+4)*16:(sy+5)*16].tobytes()),BIOMES]) for sy in range(-4,20)]
    height=384-np.argmax((v!=0)[::-1],axis=0)
    hm=t.pack_values(height.astype(np.int32).reshape(-1),9)
    ht=_compound('Heightmaps',[t._long_array(k,hm) for k in ('MOTION_BLOCKING','MOTION_BLOCKING_NO_LEAVES','WORLD_SURFACE','OCEAN_FLOOR')])
    return _compound('',[_int('DataVersion',t.DATA_VERSION),_int('xPos',cx),_int('zPos',cz),_int('yPos',-4),_string('Status','minecraft:full'),t._long('LastUpdate',0),t._long('InhabitedTime',0),t._byte('isLightOn',0),t._list('sections',10,sections),ht,t._list('PostProcessing',9,[b'\x02\x00\x00\x00\x00']*24),t._list('block_entities',10,[]),t._list('block_ticks',10,[]),t._list('fluid_ticks',10,[]),_compound('structures',[_compound('References',[]),_compound('starts',[])])])
