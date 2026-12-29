"""Global bounded foundation solver using memory-mapped arrays and explicit pads."""
from pathlib import Path
import numpy as np

def solve(raw,rectangles,destination,anchor,blend=10,strip=128):
    root=Path(destination)
    if root.exists():raise ValueError('New output required')
    root.mkdir()
    shape=raw.shape
    # Memory mapped work arrays keep footprint bounded and use exact tile-independent global coordinates.
    delta=np.lib.format.open_memmap(root/'delta.npy',mode='w+',dtype='float32',shape=shape)
    weight=np.lib.format.open_memmap(root/'weight.npy',mode='w+',dtype='float32',shape=shape)
    occupied=np.lib.format.open_memmap(root/'occupied.npy',mode='w+',dtype='uint8',shape=shape)
    delta[:]=0;weight[:]=0;occupied[:]=0;plates=[]
    for ident,u,v,U,V in rectangles:
        if not (0<=u<U<=shape[1] and 0<=v<V<=shape[0]) or occupied[v:V,u:U].any():raise ValueError('Pad collision or clipped '+ident)
        occupied[v:V,u:U]=1
        grade=int(round(float(np.median(raw[v:V,u:U]))-anchor));plates.append((ident,u,v,U,V,grade))
        x,z,X,Z=max(0,u-blend),max(0,v-blend),min(shape[1],U+blend),min(shape[0],V+blend)
        xx,zz=np.meshgrid(np.arange(x,X),np.arange(z,Z));dist=np.hypot(np.maximum(np.maximum(u-xx,xx-U+1),0),np.maximum(np.maximum(v-zz,zz-V+1),0))
        w=np.maximum(0,1-dist/(blend+1));delta[z:Z,x:X]+=w*(grade-(raw[z:Z,x:X]-anchor));weight[z:Z,x:X]+=w
    h=np.lib.format.open_memmap(root/'height.npy',mode='w+',dtype='int16',shape=shape)
    for j in range(0,shape[0],strip):
        r=slice(j,min(j+strip,shape[0]));h[r]=np.rint(raw[r]-anchor+delta[r]/np.maximum(1,weight[r])).astype(np.int16)
    for _,u,v,U,V,y in plates:h[v:V,u:U]=y
    h.flush()
    stats={'pads':len(plates),'shape':shape,'anchor':anchor,'minimum':int(h.min()),'maximum':int(h.max()),'max_step':0,'step_violations':0,'max_deviation':0.0}
    for j in range(0,shape[0],strip):
        end=min(j+strip,shape[0]);r=h[j:end];dx=np.abs(np.diff(r,axis=1));dz=np.abs(np.diff(h[j:min(end+1,shape[0])],axis=0));stats['max_step']=max(stats['max_step'],int(dx.max()),int(dz.max()) if dz.size else 0)
        stats['step_violations']+=int((dx>1).sum())+int((dz>1).sum());stats['max_deviation']=max(stats['max_deviation'],float(np.max(np.abs(r-(raw[j:end]-anchor)))))
    for ident,u,v,U,V,y in plates:
        if not np.all(h[v:V,u:U]==y):raise ValueError('Pad not rigid '+ident)
    return stats,plates
