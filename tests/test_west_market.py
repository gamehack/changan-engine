import importlib
import pytest

def test_geometry_and_evidence_not_equal_thirds():
    mod = importlib.import_module("changan_engine.west_market")
    p = mod.evidence_plan()
    assert p["bounds"] == [0,0,927,1031]
    assert p["axes_x"] == [325,634] and p["axes_z"] == [336,663]
    assert p["road_width"] == 16 and p["wall_base"] == 4 and p["ring_width"] == 14
    assert len(p["districts"]) == 9 and len(p["gates"]) == 8
    assert p["sample_bounds"] == [570,272,698,400]
    assert p["absolute_origin"] is None and p["historical_ready"] is False

def test_uncertainty_never_becomes_historical_geometry():
    mod = importlib.import_module("changan_engine.west_market")
    p = mod.evidence_plan()
    assert p["unresolved"]["north_cross_distance_m"] == [305,309]
    assert p["unresolved"]["channel_width_m"] == [3.4,34]
    assert p["unresolved"]["pool_shape"] is None
    assert p["unresolved"]["gate_elevation"] is None
    assert p["unresolved"]["office_position"] is None
    assert p["chronology"]["750"]["gutter"] == "early_timber_candidate"
    assert "late_brick" in p["chronology"]["excluded"]
    assert all(c["sources"] and c["grade"] in "ABCD" and c["qualification"] for c in p["claims"])
    assert all(c["source"] in p["sources"] for c in p["reference_assets"])
