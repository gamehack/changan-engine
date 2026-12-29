from pathlib import Path
import json, numpy as np
from changan_engine.xingqing_study import plan,render,encode,WATER,WATER_PALETTE
from changan_engine.composition import _encode
def test_fluid_encoder_solid_compatible():
    a=np.zeros((384,16,16),np.uint8);a[:133]=1
    assert encode(0,0,a)==_encode(0,0,a)
    a[132,0,0]=WATER
    assert b'minecraft:water' in encode(0,0,a)
def test_lake_and_no_global_origin():
    p=plan({'plots':[{'id':i,'reservation':[0,0,1113,794]} for i in ('E5-04','E5-03','E4-04','E4-05','E5-05')]})
    assert p['origin'] is None and p['diagnostic']['unresolved']
    a=render(p,1,1)
    assert a[1,810%512,540%512]==WATER
    assert a[0,810%512,540%512]==WATER_PALETTE.index('minecraft:dirt')
