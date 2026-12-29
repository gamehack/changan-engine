import numpy as np
import pytest
from changan_engine.city_layout import draft_layout
from changan_engine.metric_market import market_plan,market_regions,render_market_region
from changan_engine.composition import PALETTE
from test_city_layout import records

def test_market_evidence_differentiation_and_9_cells():
    d=draft_layout(records())
    west=market_plan(d,'W4-05');east=market_plan(d,'E4-05')
    assert west['size']==[927,1031] and west['reported_width_m']==16
    assert east['size']==[1000,1000] and east['reported_width_m'] is None
    assert len(west['districts'])==len(east['districts'])==9
    assert all(not p['historical_ready'] and p['origin'] is None for p in (west,east))
    assert west['shops'] and east['shops']
    with pytest.raises(ValueError):market_plan(d,'W2-04')

def test_market_render_path_and_protected_reservation():
    d=draft_layout(records());p=market_plan(d,'W4-05')
    def get(x,y,z):
        a=render_market_region(d,p,x//512,z//512)
        return PALETTE[a[y,z%512,x%512]]
    for x,z in [*p['gates'],*p['intersections']]:
        assert get(x,0,z)=='minecraft:gravel'
        assert get(x,1,z)==get(x,2,z)=='minecraft:air'
    for r in p['shops'][::31]:
        x,z=r['target'];assert get(x,1,z)==get(x,2,z)=='minecraft:air'
