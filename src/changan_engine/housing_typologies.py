"""Synthetic differentiated Tang-inspired court types, not measured house plans."""
import hashlib
from functools import lru_cache
import numpy as np
from .composition import PALETTE

ROLE={n.split(':')[-1]:i for i,n in enumerate(PALETTE)}
def choose(lot_id):
    n=int.from_bytes(hashlib.sha256(('house-type-v1:'+lot_id).encode()).digest()[:2],'big')%100
    # Engineering mix only, not historical wealth/demography.
    return 'small' if n<50 else 'three_sided' if n<85 else 'two_entry'

@lru_cache(maxsize=512)
def build(w,d,kind,wall=3,pitch=40):
    if w not in (24,28,30,32) or d not in (26,30,32,34) or kind not in ('small','three_sided','two_entry') or wall not in (2,3) or not 35<=pitch<=50:
        raise ValueError('Unsupported synthetic courtyard parameters')
    p=np.zeros((32,d,w),np.uint8)
    stone,wallmat,soil,grass,wood,tile,road=(ROLE[n] for n in ('stone','stone_bricks','packed_mud','grass_block','oak_log','deepslate_tiles','gravel'))
    p[0]=soil
    p[1:wall+1,0,:]=p[1:wall+1,-1,:]=wallmat;p[1:wall+1,:,0]=p[1:wall+1,:,-1]=wallmat
    mid=w//2;p[1:wall+1,-1,mid-1:mid+2]=0
    # Side support posts leave a three-block-wide central circulation spine.
    def hall(x,X,z,Z,height,axis='x',hip=False):
        assert 1<x<X<w-1 and 1<z<Z<d-1 and X-x>=3 and Z-z>=3
        p[0,z:Z,x:X]=stone
        for xx in (x,X-1):
            for zz in (z,Z-1):p[1:height+1,zz,xx]=wood
        p[height,z,x:X]=p[height,Z-1,x:X]=wood
        p[height,z:Z,x]=p[height,z:Z,X-1]=wood
        for zz in range(z-1,Z+1):
            for xx in range(x-1,X+1):
                run=min(zz-z+1,Z-zz) if axis=='x' else min(xx-x+1,X-xx)
                if hip:
                    end=min(xx-x+1,X-xx) if axis=='x' else min(zz-z+1,Z-zz)
                    run=min(run,end+2)
                rise=(run*pitch+50)//100;y=height+1+rise
                p[y,zz,xx]=tile
                if rise:p[y-1,zz,xx]=tile
    if kind=='small':
        # Compact northern hall, larger open earthen yard and two planted strips.
        hw=9 if w==24 else 11;hall(mid-hw//2,mid+hw//2+1,3,10,3)
        p[0,12:d-5,3:mid-3]=grass;p[0,12:d-5,mid+4:w-3]=grass
    elif kind=='three_sided':
        # Main hall with paired detached galleries, central courtyard.
        hall(5,w-5,3,10,4,hip=True)
        hall(3,7,13,d-5,3,axis='z')
        hall(w-7,w-3,13,d-5,3,axis='z')
        p[0,12:d-5,8:mid-3]=grass;p[0,12:d-5,mid+4:w-8]=grass
    else:
        # Northern rear hall, separate southern reception pavilion, planted sides.
        hall(4,w-4,3,10,5,hip=True)
        hall(5,w-5,d-13,d-7,4,hip=True)
        p[0,11:d-14,3:mid-3]=grass;p[0,11:d-14,mid+4:w-3]=grass
        # Roofed side veranda on larger land parcels, clear of both main halls.
        if d>=32:
            hall(3,7,13,d-16,3,axis='z')
            hall(w-7,w-3,13,d-16,3,axis='z')
    p[0,2:,mid-1:mid+2]=road
    if p[1:3,2:,mid-1:mid+2].any():raise ValueError('Blocked spine')
    p.flags.writeable=False
    return p

@lru_cache(maxsize=512)
def build_enclosed(w,d,kind,wall=3,pitch=40):
    """Housing study refinement: enclosing rear living hall with doors/windows.
    Only fills air; existing roofs, columns, floors and path remain unchanged.
    """
    a=build(w,d,kind,wall,pitch);b=a.copy();mid=w//2
    if kind=='small':hw=9 if w==24 else 11;x,X=mid-hw//2,mid+hw//2+1;height=3
    elif kind=='three_sided':x,X,height=5,w-5,4
    else:x,X,height=4,w-4,5
    clay=ROLE['terracotta']
    for z in (3,9):
        for xx in range(x+1,X-1):
            if mid-1<=xx<=mid+1:continue
            for y in range(1,height):
                if y==2 and (xx-x)%3==1:continue
                if b[y,z,xx]==0:b[y,z,xx]=clay
    for xx in (x,X-1):
        for z in range(4,9):
            for y in range(1,height):
                if y==2 and z in (5,7):continue
                if b[y,z,xx]==0:b[y,z,xx]=clay
    assert np.all(b[a!=0]==a[a!=0]) and not b[1:3,2:,mid-1:mid+2].any()
    b.flags.writeable=False
    return b
