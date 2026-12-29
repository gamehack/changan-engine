import numpy as np
from changan_engine.city_layout import draft_layout
from changan_engine.metric_court_axis import court_axis_plan, render_court_region
from changan_engine.composition import PALETTE
from test_city_layout import records

def test_metric_court_axis_partition_and_evidence_flags():
    d=draft_layout(records());p=court_axis_plan(d)
    assert p['palace']['bounds']==[-1351,0,1450,1492]
    assert p['palace']['wall_thickness']==18
    assert p['imperial']['bounds']==[-1351,1932,1450,3336]
    assert p['plaza']['bounds']==[-1351,1492,1450,1932]
    assert p['palace']['south_gate_count']==5 and p['palace']['north_gate_count']==3
    assert len(p['chengtian_passages'])==3
    assert p['origin'] is None and not p['historical_ready']
    assert p['daming_palace_location'] is None

def test_central_gate_passages_and_axis():
    d=draft_layout(records());p=court_axis_plan(d)
    def get(x,y,z):
        a=render_court_region(d,p,x//512,z//512)
        return PALETTE[a[y,z%512,x%512]]
    for x,z in [[0,3335],[0,1932],[0,1491],[0,0],[0,2000],[0,1000],[-14,1483],[14,1483]]:
        assert get(x,0,z)=='minecraft:gravel'
        assert get(x,1,z)==get(x,2,z)=='minecraft:air'
    assert get(8,1,1483)=='minecraft:packed_mud'
    assert get(-100,1,1491)=='minecraft:packed_mud'
