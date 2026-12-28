import math
import pytest
from changan_engine.geo import RasterBounds, Frame, Control, evaluate, transform, chunk_region


def test_utm_central_meridian_and_axis_order():
    assert transform(111, 0, 4326, 32649) == pytest.approx((500000, 0), abs=1e-6)
    e,n = transform(109,34,4326,32649)
    assert 310000 < e < 320000 and 3760000 < n < 3780000
    assert transform(e,n,32649,4326) == pytest.approx((109,34), abs=1e-9)
    x,y=transform(109,34,4326,3857)
    assert transform(x,y,3857,32649)==pytest.approx((e,n), abs=1e-6)

@pytest.mark.parametrize('x,y,src,dst',[(34,109,4326,32649),(float('nan'),34,4326,32649),(109,34,0,32649),(109,34,4326,4490),(181,34,4326,32649),(115,34,4326,32649)])
def test_reject_unknown_or_outside_zone(x,y,src,dst):
    with pytest.raises(ValueError): transform(x,y,src,dst)


def test_pixel_edges_and_center():
    b=RasterBounds(110,34,112,36,200,200,4326)
    assert b.pixel_to_xy(0,0)==pytest.approx((110,36))
    assert b.pixel_to_xy(200,200)==pytest.approx((112,34))
    assert b.pixel_to_xy(.5,.5)==pytest.approx((110.005,35.995))
    assert b.xy_to_pixel(*b.pixel_to_xy(83.5,42.5))==pytest.approx((83.5,42.5))


def test_raster_projection_hypothesis_changes_location():
    g=RasterBounds(110,34,112,36,200,200,4326)
    m=RasterBounds(110,34,112,36,200,200,3857)
    assert transform(*m.pixel_to_xy(0,0),3857,4326)==pytest.approx((110,36))
    assert abs(transform(*m.pixel_to_xy(100,100),3857,4326)[1]-g.pixel_to_xy(100,100)[1])>.001

@pytest.mark.parametrize('args',[(112,34,110,36,200,200,4326),(110,36,112,34,200,200,4326),(110,34,112,36,0,200,4326),(110,34,112,36,200,200,32649)])
def test_invalid_raster(args):
    with pytest.raises(ValueError): RasterBounds(*args)


def test_world_frame_roundtrip_and_negative_boundaries():
    f=Frame(320000,3800000)
    assert f.to_block(319999.49,3800000.51)==(-1,-1)
    assert f.to_block(320000.5,3799999.5)==(1,1)
    assert f.to_utm(-1,-1)==(319999,3800001)
    for v,c,r in [(-513,-33,-2),(-512,-32,-1),(-17,-2,-1),(-16,-1,-1),(-1,-1,-1),(0,0,0),(15,0,0),(16,1,0),(511,31,0),(512,32,1)]:
        assert chunk_region(v)==(c,r)


def test_synthetic_fit_and_holdout_gate():
    # Geometry deliberately synthetic. A source family cannot validate itself.
    fit=[Control(str(i),'fit','A',e,n,e+1,n-1,True) for i,(e,n) in enumerate([(0,0),(100,0),(0,100),(100,100),(50,5),(5,50)])]
    hold=[Control('h'+str(i),'holdout','B',e,n,e+3,n-4,True) for i,(e,n) in enumerate([(10,10),(80,20),(20,80)])]
    d=evaluate(fit+hold,(0,0,100,100))
    assert d['eligible'] and d['holdout_rmse_m']==pytest.approx(5)
    assert not evaluate(fit+hold[:2],(0,0,100,100))['eligible']
    assert not evaluate(fit+[Control(c.name,'holdout','A',c.e,c.n,c.ref_e,c.ref_n,True) for c in hold],(0,0,100,100))['eligible']
    assert not evaluate(fit+[Control('bad','holdout','B',10,10,100,100,True)]+hold[1:],(0,0,100,100))['eligible']
    assert not evaluate(fit+hold,(0,0,1000,1000))['eligible']
    assert not evaluate(fit+[Control(c.name,'holdout','B',c.e,c.n,c.ref_e,c.ref_n,False) for c in hold],(0,0,100,100))['eligible']


def test_duplicate_controls_rejected():
    c=Control('x','fit','A',1,2,1,2,True)
    with pytest.raises(ValueError): evaluate([c,c],(0,0,100,100))


def test_collinear_points_do_not_certify_2d_registration():
    fit=[Control('f'+str(i),'fit','A',v,v,v,v,True) for i,v in enumerate([0,20,40,60,80,100])]
    hold=[Control('h'+str(i),'holdout','B',e,n,e,n,True) for i,(e,n) in enumerate([(10,80),(80,10),(50,50)])]
    assert not evaluate(fit+hold,(0,0,100,100))['eligible']


def test_holdout_same_reference_coordinate_cannot_count_twice():
    fit=[Control(str(i),'fit','A',e,n,e,n,True) for i,(e,n) in enumerate([(0,0),(100,0),(0,100),(100,100),(50,5),(5,50)])]
    hold=[Control('h'+str(i),'holdout','B',e,n,re,rn,True) for i,(e,n,re,rn) in enumerate([(10,10,10,10),(11,11,10,10),(80,80,80,80)])]
    assert not evaluate(fit+hold,(0,0,100,100))['eligible']
