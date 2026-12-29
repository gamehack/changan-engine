"""Engineering-only relief adapter. Keep full building footprints rigid, constrain grade."""
import numpy as np

def fit_relief(raw,rectangles,blend=10):
    if raw.ndim!=2 or not np.isfinite(raw).all() or blend<1:raise ValueError('Invalid candidate')
    h=raw.astype(np.float64).copy();anchor=float(np.median(h));h=h-anchor
    weights=np.zeros_like(h);delta=np.zeros_like(h)
    occupied=np.zeros(h.shape,bool);plateaus=[]
    for u,v,U,V in rectangles:
        if not (0<=u<U<=h.shape[1] and 0<=v<V<=h.shape[0]) or occupied[v:V,u:U].any():raise ValueError('Overlap or cropped footprint')
        occupied[v:V,u:U]=True
        grade=int(round(float(np.median(h[v:V,u:U]))))
        plateaus.append((u,v,U,V,grade))
        x,z,X,Z=max(0,u-blend),max(0,v-blend),min(h.shape[1],U+blend),min(h.shape[0],V+blend)
        xx,zz=np.meshgrid(np.arange(x,X),np.arange(z,Z))
        dist=np.hypot(np.maximum(np.maximum(u-xx,xx-U+1),0),np.maximum(np.maximum(v-zz,zz-V+1),0))
        w=np.maximum(0,1-dist/(blend+1))
        delta[z:Z,x:X]+=w*(grade-h[z:Z,x:X]);weights[z:Z,x:X]+=w
    fitted=h+delta/np.maximum(1,weights)
    for u,v,U,V,y in plateaus:fitted[v:V,u:U]=y
    out=np.rint(fitted).astype(np.int16)
    if max(np.abs(np.diff(out,axis=0)).max(),np.abs(np.diff(out,axis=1)).max())>1:raise ValueError('Adjacent ground grades exceed one block')
    return out,plateaus,anchor
