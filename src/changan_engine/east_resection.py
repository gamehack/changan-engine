"""Exhaustive fixed-layout diagnostic, not a proposal to replace unknown historical boundaries."""
import numpy as np

def audit(layout):
    rows={p['id']:p['reservation'] for p in layout['plots']}
    keys=('E5-04','E5-03','E4-04','E4-03','E4-05','E5-05')
    m,n,w,q,market,dao=(rows[k] for k in keys)
    W,H=1080,1250
    def area(r):return (r[2]-r[0])*(r[3]-r[1])
    A=area(m);B=area(n);C=area(w)
    # Exhaust all integer origins for rectangles intersecting the three documented nominal blocks.
    # No rotation: published long side N/S.
    x=np.arange(max(m[0],n[0],w[0])-W+1,min(m[2],n[2],w[2]),dtype=np.int32)
    z=np.arange(max(m[1],n[1],w[1])-H+1,min(m[3],n[3],w[3]),dtype=np.int32)
    def overlap(r):
        dx=np.maximum(0,np.minimum(x+W,r[2])-np.maximum(x,r[0]))
        dz=np.maximum(0,np.minimum(z+H,r[3])-np.maximum(z,r[1]))
        return dz[:,None]*dx[None,:]
    ma,na,wa,qa,mka,da=(overlap(r) for r in (m,n,w,q,market,dao))
    valid=(ma>0)&(na>0)&(wa>0)
    zero_fourth=valid&(qa==0)
    exact=valid&(ma==A)&(na*2>=B)&(wa*2>=C)&(qa==0)
    # Partial overlap cannot identify the historical boundary. Evaluate sensitivity only.
    partial25=valid&(ma*4>=3*A)&(na*4>=B)&(wa*4>=C)
    score=np.minimum.reduce([ma/A,na/B*2,wa/C*2]);score[~valid]=-1
    best=np.unravel_index(np.argmax(score),score.shape)
    def record(i,j):
        return {'origin':[int(x[j]),int(z[i])],'areas':dict(zip(keys,map(int,[ma[i,j],na[i,j],wa[i,j],qa[i,j],mka[i,j],da[i,j]]))),
                'coverage_ratios':[float(ma[i,j]/A),float(na[i,j]/B),float(wa[i,j]/C)],'minimum_scaled_coverage':float(score[i,j])}
    # No rectangle can cover both north and west overlap and avoid the NW diagonal block:
    # these four equal street-grid rectangles have shared row and column intervals.
    assert q[:2]==[w[0],n[1]] and q[2:]==[w[2],n[3]]
    assert not zero_fourth.any()
    out={'classification':'PRIVATE_FIXED_LAYOUT_INCOMPATIBILITY_DIAGNOSTIC','historical_ready':False,'origin':None,
      'reported_palace_area':W*H,'synthetic_ward_areas':{keys[0]:A,keys[1]:B,keys[2]:C},
      'full_main_plus_half_neighbors_area':A+(B+C)/2,'area_excess':A+(B+C)/2-W*H,
      'origins_tested':int(valid.sum()),'zero_diagonal_overlap':int(zero_fourth.sum()),'full_main_and_half_each_no_diagonal':int(exact.sum()),
      'partial_75_25_25':int(partial25.sum()),'best_balanced_diagnostic':record(*best),
      'unknown_cut_732':{'east_market_ne':market,'daozheng_nw':dao,'author_reported_plaza_size':[469.4,256.83],
       'status':'exact polygons and offsets unknown; full plaza size is not corner area'},
      'reason':'No reported-palace rectangle can cover any positive part of both north and west named neighbors while not crossing the NW diagonal synthetic ward. Literal area targets exceed palace area even before streets; independent local block geometry must be re-surveyed or revised. No city edit.'}
    return out,x,z,ma,na,wa,qa,score
