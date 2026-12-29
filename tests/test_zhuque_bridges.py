import numpy as np
from changan_engine.zhuque_bridges import study,plan
from changan_engine.xingqing_study import WATER_PALETTE,WATER

def test_bridges_walkable_and_ordered():
    m=plan();a=study(m);assert a.shape==(384,160,256)
    assert len(m['centers'])==5 and np.diff(m['centers']).tolist()==[20]*4
    assert m['widths']==[7,7,9,7,7] and not m['historical_ready']
    for x in m['centers']:
        assert not a[133:135,12:148,x-1:x+2].any()
        assert np.all(a[132,12:148,x-1:x+2]!=0)
    assert (a==WATER).sum()>2000
    assert m['source_road_span_m']==130 and m['accepted_origin'] is None
