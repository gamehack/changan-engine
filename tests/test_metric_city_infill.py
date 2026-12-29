import numpy as np
from changan_engine.city_layout import draft_layout
from changan_engine.metric_city_infill import city_plans,render_city_region,region_index
from changan_engine.metric_surface import surface_region
from test_city_layout import records

def test_city_plans_and_reserved_types():
    d=draft_layout(records(),blocked={'E1-03'})
    p=city_plans(d)
    assert all(r['kind'] not in ('market','landscape','unnamed') for r in p)
    assert 'E1-03' not in {r['id'] for r in p}
    assert len(p)==107  # synthetic test records all wards except two markets, 4 split and blocked? 
    assert len({r['id'] for r in p})==len(p)

def test_multiward_overlay_preserves_unassigned_area():
    d=draft_layout(records(),blocked={'E1-03'})
    plans=city_plans(d);idx=region_index(plans)
    (rx,rz),rows=next((k,v) for k,v in idx.items() if len(v)>1)
    a=render_city_region(d,rows,rx,rz);f=surface_region(d,rx,rz)
    xs=np.arange(rx*512,(rx+1)*512)[None,:];zs=np.arange(rz*512,(rz+1)*512)[:,None]
    union=np.zeros((512,512),bool)
    for r in rows:
        x,z,X,Z=r['bounds'];union|=(xs>=x)&(xs<X)&(zs>=z)&(zs<Z)
    assert np.array_equal(a[0][~union],f[~union])
    assert not a[1:,~union].any() and a[1:].any()
