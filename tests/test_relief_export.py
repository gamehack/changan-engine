import numpy as np
from changan_engine.composition import _encode
from changan_engine.relief_export import relocate_columns,encode

def test_translation_and_serialization():
    a=np.zeros((384,16,16),np.uint8);a[0]=1;a[1:129]=2;a[129:132]=3;a[132]=4;a[133:145,7,7]=2
    h=np.tile(np.arange(-8,8,dtype=np.int16),(16,1))
    b=relocate_columns(a,h)
    for j,i in np.ndindex(h.shape):
        y=132+int(h[j,i]);assert np.array_equal(b[y:y+152,j,i],a[132:284,j,i])
        assert b[0,j,i]==1 and np.all(b[1:y-3,j,i]==2) and np.all(b[y-3:y,j,i]==3)
    assert encode(-7,8,b)==_encode(-7,8,b)
