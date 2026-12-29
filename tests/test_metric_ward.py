import pytest
from changan_engine.city_layout import draft_layout
from changan_engine.metric_ward import ward_plan,render_ward_region,ward_regions
from changan_engine.composition import PALETTE
from test_city_layout import records

def test_variable_ward_plan():
    d=draft_layout(records())
    p=ward_plan(d,'W2-04')
    assert p['court_count']>16
    assert p['historical_ready'] is False
    assert len(p['gates'])==4
    assert p==ward_plan(d,'W2-04')
    for r in p['courts']:
        x,z,X,Z=r['box'];a,b,c,e=p['bounds']
        assert a<x<X<c and b<z<Z<e
    with pytest.raises(ValueError):ward_plan(d,'E3-01')
    with pytest.raises(ValueError):ward_plan(d,'E4-05')

def test_ward_route_and_overlay():
    d=draft_layout(records());p=ward_plan(d,'W2-04')
    def get(x,y,z):
        a=render_ward_region(d,p,x//512,z//512)
        return PALETTE[a[y,z%512,x%512]]
    for x,z in p['gates']:
        assert get(x,0,z)=='minecraft:gravel'
        assert get(x,1,z)==get(x,2,z)=='minecraft:air'
    for r in p['courts'][::13]:
        x,z=r['target']
        assert get(x,1,z)==get(x,2,z)=='minecraft:air'
        assert get(x,0,z)!='minecraft:air'
