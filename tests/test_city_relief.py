import numpy as np,pytest
from changan_engine.city_relief import solve
from changan_engine.terrain_foundation import fit_relief
def test_global_solver_reproduces_small(tmp_path):
 x,z=np.meshgrid(np.arange(100),np.arange(80));r=400+x*.07+z*.025
 boxes=[(10,10,35,31),(45,10,73,35)]
 h,plates,a=fit_relief(r,boxes)
 s,ps=solve(r,[('a',*boxes[0]),('b',*boxes[1])],tmp_path/'o',a,strip=9)
 assert s['step_violations']==0 and np.array_equal(np.load(tmp_path/'o'/'height.npy'),h)
 with pytest.raises(ValueError):solve(r,[('a',*boxes[0]),('b',20,20,30,30)],tmp_path/'bad',a)
