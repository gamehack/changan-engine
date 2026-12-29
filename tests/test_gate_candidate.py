import pytest
from changan_engine.gate_candidate import gate_layout, gallery
from changan_engine.voxel import SOIL, ROAD, AIR

def test_measured_east_section_keeps_unmeasured_west_missing():
    r=gate_layout("R", {"pier_mm":7000,"gap_mm":4500,"partition_mm":3900,"pier_depth_mm":13300,"partition_depth_mm":13000})
    assert r["span_mm"]==15400
    assert [p["width_mm"] for p in r["parts"]]==[3900,4500,7000]
    assert r["parts"][1]["kind"]=="passage_gap"
    assert r["parts"][1]["depth_mm"] is None
    assert r["western_half"] is None and r["absolute_origin"] is None

def test_reconstruction_and_sensitivity_are_separate():
    a=gate_layout("A",{"span_mm":35400,"depth_mm":13300,"passage_mm":4200,"partition_mm":4100})
    b=gate_layout("B",{"span_mm":35400,"depth_mm":13300,"pier_mm":7000,"gap_mm":4500,"partition_mm":3900})
    assert [p["width_mm"] for p in a["parts"]]==[7300,4200,4100,4200,4100,4200,7300]
    assert [p["width_mm"] for p in b["parts"]]==[7000,4500,3900,4600,3900,4500,7000]
    assert all(p["status"]=="hypothesis" for p in a["parts"]+b["parts"])
    assert a["span_mm"]==b["span_mm"]==35400
    assert a["grid_boundaries"][-1]==35 and b["grid_boundaries"][-1]==35
    assert a["historical_ready"] is False and b["historical_ready"] is False

@pytest.mark.parametrize("span",[10000,20801,True])
def test_reject_infeasible_reconstruction(span):
    with pytest.raises(ValueError):gate_layout("A",{"span_mm":span,"depth_mm":13300,"passage_mm":4200,"partition_mm":4100})

def test_gallery_reproducible_separate_and_flat():
    r=gate_layout("R", {"pier_mm":7000,"gap_mm":4500,"partition_mm":3900,"pier_depth_mm":13300,"partition_depth_mm":13000})
    a=gate_layout("A",{"span_mm":35400,"depth_mm":13300,"passage_mm":4200,"partition_mm":4100})
    b=gate_layout("B",{"span_mm":35400,"depth_mm":13300,"pier_mm":7000,"gap_mm":4500,"partition_mm":3900})
    s,m=gallery([r,a,b])
    assert s.sha256()==gallery([r,a,b])[0].sha256()
    assert len(m["panels"])==3 and set(s.voxels[256*256:])=={AIR}
    assert m["height_of_historical_structure"] is None and m["publishable_geometry"] is False
    first=m["panels"][0]["origin"];x,z=first
    assert s.get(x,0,z)==SOIL and s.get(x+5,0,z)==ROAD
