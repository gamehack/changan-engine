import numpy as np
from changan_engine.ximing_study import plan,study

def test_measured_and_hypothetical_separated():
    m=plan();a=study(m)
    assert m['reported_ward_size']==[1020,540]
    assert m['reported_corridor_widths']==[6.74,10.44,12.5]
    assert m['quantized_corridor_widths']==[7,10,13]
    assert m['hall_centers'][0][1]-m['hall_centers'][1][1]==60
    assert m['reported_spacing']==60.28
    assert m['origin'] is None and not m['historical_ready']
    assert a.shape==(384,288,544)
    for x,z in m['route_points']:
        assert a[132,z,x]!=0 and not a[133:135,z,x].any()
