import numpy as np
from changan_engine.housing_typologies import build,choose
from changan_engine.composition import PALETTE

def test_all_lot_sizes_have_safe_distinct_layouts():
    for w in (24,28,30,32):
        for d in (26,30,32,34):
            plans=[build(w,d,k,3,40) for k in ('small','three_sided','two_entry')]
            assert all(p.shape==(32,d,w) for p in plans)
            assert len({p.tobytes() for p in plans})==3
            for p in plans:
                mid=w//2
                assert not p[1:3,2:,mid-1:mid+2].any()
                assert np.all(p[0]>0)
                assert np.all(p[1,0]>0)
                assert not p[1:3,-1,mid-1:mid+2].any()
            # Larger compounds include genuine additional roof mass.
            roof=PALETTE.index('minecraft:deepslate_tiles')
            assert (plans[1]==roof).sum()>(plans[0]==roof).sum()
            assert (plans[2]==roof).sum()>(plans[0]==roof).sum()

def test_deterministic_synthetic_assignment():
    a=[choose(f'ward:lot:{i}') for i in range(1000)]
    assert a==[choose(f'ward:lot:{i}') for i in range(1000)]
    assert set(a)=={'small','three_sided','two_entry'}
def test_enclosed_houses_preserve_entrance_and_roof():
    from changan_engine.housing_typologies import build_enclosed
    material=PALETTE.index('minecraft:terracotta')
    roof=PALETTE.index('minecraft:deepslate_tiles')
    for w in (24,28,30,32):
        for d in (26,30,32,34):
            for k in ('small','three_sided','two_entry'):
                a=build(w,d,k,3,40);b=build_enclosed(w,d,k,3,40)
                assert (b==material).sum()>8
                assert np.array_equal(a==roof,b==roof)
                assert not b[1:3,2:,w//2-1:w//2+2].any()
                assert np.array_equal(a[0],b[0])
                assert np.all(b[a!=0]==a[a!=0])
