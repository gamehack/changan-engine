import numpy as np
from changan_engine.pagoda_attachment import patch_chunk
def test_no_outside_edit():
 a=np.zeros((384,16,16),np.uint8);a[:133]=1;source=np.zeros((96,512,512),np.uint8);source[0]=4;source[1,8,8]=2
 p={'great':{'rect':[6,6,10,10],'center':[8,8],'source_center':[8,8]},'small':{'rect':[100,100,110,110],'center':[105,105],'source_center':[15,15],'connector':[100,110,105,120]}}
 b,m=patch_chunk(a,0,0,p,source)
 assert m.sum()==16 and b[133,8,8]==2 and np.array_equal(a[:,~m],b[:,~m])
