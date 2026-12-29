"""Locally bounded tower placement candidates, never an historical registration."""
import math
import numpy as np
from .composition import PALETTE

def plan(layout,ward,points):
    rows={p['id']:p['reservation'] for p in layout['plots']}
    great,small=points
    for pt,ident in zip(points,('E3-13','E1-03')):
        u,v,U,V=rows[ident]
        if not u<pt[0]<U or not v<pt[1]<V:raise ValueError('Reference not inside expected unregistered ward')
    def center(c):b=c['box'];return ((b[0]+b[2])/2,(b[1]+b[3])/2)
    court=min(ward['courts'],key=lambda c:math.dist(center(c),great));x,z=center(court)
    vertical=sorted({r[0][0] for r in ward['routes'] if r[0][0]==r[1][0] and r[0][1]==ward['bounds'][1]+12 and r[1][1]==ward['bounds'][3]-12})
    horizontal=sorted({r[0][1] for r in ward['routes'] if r[0][1]==r[1][1] and r[0][0]==ward['bounds'][0]+12 and r[1][0]==ward['bounds'][2]-12})
    u=max(q for q in vertical if q<x);U=min(q for q in vertical if q>x);v=max(q for q in horizontal if q<z);V=min(q for q in horizontal if q>z)
    rect=[u+4,v+4,U-3,V-3];cx,cz=(u+U)//2,(v+V)//2
    assert rect[0]<cx-18 and cx+18<rect[2] and rect[1]<cz-18 and cz+22<rect[3]
    overlapping=[c['id'] for c in ward['courts'] if c['box'][0]<rect[2] and rect[0]<c['box'][2] and c['box'][1]<rect[3] and rect[1]<c['box'][3]]
    assert overlapping==[court['id']]
    sx,sz=map(round,small);srect=[sx-27,sz-27,sx+28,sz+28];su,sv,sU,sV=rows['E1-03'];assert su<srect[0]<srect[2]<sU and sv<srect[1]<srect[3]<sV
    return {'classification':'PRIVATE_LOCAL_LANDMARK_PLACEMENT','historical_ready':False,'origin':None,'publishable_geometry':False,'modern_relative_points':points,
      'great':{'ward':'E3-13','center':[cx,cz],'rect':rect,'removed_court':overlapping[0],'source_center':[64,48],'south_grid_road':V,'distance_from_diagnostic':math.dist((cx,cz),great)},
      'small':{'ward':'E1-03','center':[sx,sz],'rect':srect,'source_center':[320,48],'connector':[sx-2,srect[3],sx+3,sV],'distance_from_diagnostic':math.dist((sx,sz),small)},
      'historical_temple_extent':None,'note':'one synthetic residential court replaced in a new copy only; no temple boundary reconstruction; smaller tower ward was withheld in original'}

def patch_chunk(a,cx,cz,p,source):
    """Return new full-height chunk and explicit change mask. All edits stay in selected columns."""
    out=a.copy();mask=np.zeros((16,16),bool);ox,oz=cx*16,cz*16
    for key in ('great','small'):
        q=p[key];x,z=q['center'];sx,sz=q['source_center'];u,v,U,V=q['rect']
        i,j,I,J=max(u,ox),max(v,oz),min(U,ox+16),min(V,oz+16)
        if i>=I or j>=J:continue
        c=out[:,j-oz:J-oz,i-ox:I-ox];c[132:]=0
        c[132:228]=source[:,j-z+sz:J-z+sz,i-x+sx:I-x+sx]
        mask[j-oz:J-oz,i-ox:I-ox]=True
    # Clear/pave the narrow connector in the formerly withheld (flat) ward only.
    u,v,U,V=p['small']['connector'];i,j,I,J=max(u,ox),max(v,oz),min(U,ox+16),min(V,oz+16)
    if i<I and j<J:
        c=out[:,j-oz:J-oz,i-ox:I-ox]
        if c[133:].any():raise ValueError('Unknown small ward obstruction')
        c[132]=PALETTE.index('minecraft:gravel');mask[j-oz:J-oz,i-ox:I-ox]=True
    assert np.array_equal(a[:,~mask],out[:,~mask])
    return out,mask
