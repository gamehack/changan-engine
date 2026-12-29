import numpy as np,pytest
from changan_engine.terrain_foundation import fit_relief
def test_rigid_wedge_and_grade():
 x,z=np.meshgrid(np.arange(100),np.arange(80));r=400+x*.07+z*.025
 h,p,a=fit_relief(r,[(10,10,35,31),(45,10,73,35)])
 assert len(p)==2 and h[10:31,10:35].min()==h[10:31,10:35].max()
 assert np.abs(np.diff(h,axis=1)).max()<=1
 with pytest.raises(ValueError):fit_relief(r,[(10,10,35,31),(30,10,73,35)])
