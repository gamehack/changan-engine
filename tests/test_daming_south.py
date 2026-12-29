import numpy as np
from changan_engine.daming_south import daming_plan,render_daming_region
from changan_engine.composition import PALETTE

def test_gate_metrics_and_axis():
    p=daming_plan()
    assert p['danfeng']['reported_width']==74.5 and p['danfeng']['segments']==[10,9,3,8,3,9,3,8,3,9,10]
    assert sum(p['danfeng']['segments'])==75 and p['danfeng']['depth']==33
    assert p['axis']['hanyuan']==-610 and p['axis']['xuanzheng_gate']==-780 and p['axis']['zichen_hall']==-1005
    assert p['origin'] is None and not p['historical_ready']
    assert p['yangzheng_gate'] is None

def test_actual_gate_openings_and_ramp():
    p=daming_plan()
    def get(x,y,z):return PALETTE[render_daming_region(p,x//512,z//512)[y,z%512,x%512]]
    for x in p['danfeng']['passage_centers']:
        assert get(x,0,0)=='minecraft:gravel' and get(x,1,0)==get(x,2,0)=='minecraft:air'
    for x in [-430,430]:
        assert get(x,1,0)=='minecraft:air'
    assert get(0,16,-610)!='minecraft:air' and get(0,17,-610)=='minecraft:air'
