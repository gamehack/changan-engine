import numpy as np
import pytest
from changan_engine.metric_surface import surface_region, encode_surface, export_surface, region_positions
from changan_engine.composition import PALETTE
from changan_engine.city_layout import draft_layout
from test_city_layout import records

def test_meter_surface_and_unknown_preserved():
    d=draft_layout(records(),blocked={'E1-01'})
    for key in ('E1-01','E1-02','W1-01'):
        p=next(r for r in d['plots'] if r['id']==key);x,z,X,Z=p['reservation']
        a=surface_region(d,x//512,z//512)
        assert int(a[z%512,x%512])==PALETTE.index('minecraft:grass_block' if key=='E1-01' else 'minecraft:packed_mud')
    a=surface_region(d,0,7)
    assert a[0,0]==PALETTE.index('minecraft:gravel')
    assert len(region_positions(d))==340

def test_cached_nbt_coordinates_are_distinct():
    floor=np.full((16,16),4,np.uint8)
    a=encode_surface(-300,10,floor);b=encode_surface(9,-10,floor)
    from changan_engine.composition import _encode
    v=np.zeros((384,16,16),np.uint8);v[0]=1;v[1:129]=2;v[129:132]=3;v[132]=floor
    assert a==_encode(-300,10,v)
    assert b==_encode(9,-10,v)
    assert a!=b

def test_export_refuses_overwriting(tmp_path):
    d=draft_layout(records())
    dest=tmp_path/'x';dest.mkdir()
    with pytest.raises(ValueError):export_surface(d,dest,positions=[(0,7)])
