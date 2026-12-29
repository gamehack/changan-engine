import numpy as np,pytest
from changan_engine.modern_dsm import diagnose
def test_constant_and_spike():
 a=np.full((60,60),400.,np.float64);a[30,30]=480
 m,lo,med,p=diagnose(a)
 assert not m['historical_ready'] and m['origin'] is None
 assert np.allclose(lo,400) and np.allclose(med,400)
 assert m['raw_minus_low']['maximum']==80 and len(m['diagnostic_peaks'])==0
 with pytest.raises(ValueError):diagnose(np.full((40,40),np.nan))
