import pytest
from changan_engine.schematic_registration import fit_reference_pair, project_reference, compare_reference

def test_two_point_similarity_flips_raster_y():
    f=fit_reference_pair([(0,0),(10,0)],[(100,200),(120,200)])
    assert f["scale_m_per_px"]==2
    assert project_reference(f,(0,5))==pytest.approx((100,190))
    assert not f["qualified"] and f["independent_holdout_count"]==0

def test_rotated_prediction_and_residual():
    f=fit_reference_pair([(0,0),(10,0)],[(100,200),(100,220)])
    assert project_reference(f,(0,5))==pytest.approx((110,200))
    r=compare_reference(f,[{"name":"third","pixel":[0,5],"reference_utm":[113,204]}])
    assert r[0]["distance_m"]==pytest.approx(5)
    assert r[0]["qualified"] is False

@pytest.mark.parametrize("pts", [[(0,0),(0,0)],[(0,0),(float('nan'),1)]])
def test_invalid_pair(pts):
    with pytest.raises(ValueError):fit_reference_pair(pts,[(100,200),(120,200)])
