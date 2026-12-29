import pytest
from changan_engine.relative_city import transect, text_edges, local_constraints

def test_left_right_profile_keeps_nonclosure():
    p=transect("A","x",["west","inner_w","axis","inner_e","east"],
               [3360,1320,1510,3420],2,9560,"source:table2")
    assert p["positions_mm"] == [-4680000,-1320000,0,1510000,4930000]
    assert p["segment_total_mm"]==9610000 and p["closure_delta_mm"]==50000
    assert p["origin"] is None and not p["publishable_geometry"]

def test_north_south_fractional_precision():
    p=transect("NS","south",["north","palace_s","imperial_s","outer_s"],
               [1492.1,1843.6,5316.0],0,8651.7,"source:table1")
    assert p["positions_mm"]==[0,1492100,3335700,8651700]
    assert p["closure_delta_mm"]==0 and not p["publishable_geometry"]

@pytest.mark.parametrize("widths", [[0,1],[-1,1],[True,1],[float("nan"),1],[0.0001,1]])
def test_invalid_dimensions(widths):
    with pytest.raises(ValueError):transect("bad","x",["w","0","e"],widths,1,2,"src")

def test_text_edges_preserve_sequence_not_adjacency():
    rows=[dict(id="E3-01",group="E3",sequence=1,relation="first_from_north",source_url="a"),
          dict(id="E3-02",group="E3",sequence=2,relation="west_of_previous",source_url="b"),
          dict(id="E3-03",group="E3",sequence=3,relation="next_south_text_order",source_url="c"),
          dict(id="E4-01",group="E4",sequence=1,relation="first_from_north",source_url="d")]
    edges=text_edges(rows)
    assert len(edges)==2
    assert edges[0]["relation"]=="west_of_previous" and edges[0]["from"]=="E3-02"
    assert edges[1]["relation"]=="next_south_text_order"
    assert all(e["geometric_adjacency"] is None and e["distance_mm"] is None for e in edges)

def test_gap_and_bad_relation_rejected():
    first=dict(id="W1-01",group="W1",sequence=1,relation="first_from_north",source_url="a")
    with pytest.raises(ValueError):text_edges([first,dict(id="W1-03",group="W1",sequence=3,relation="next_south_text_order",source_url="b")])
    with pytest.raises(ValueError):text_edges([first,dict(id="W1-02",group="W1",sequence=2,relation="connected",source_url="b")])

def test_constraints_never_promote_or_synthesize_distance():
    r=local_constraints(["a","b"],[dict(subject="a",object="b",relation="split_from",evidence="source",value=None,unit=None)])
    assert r[0]["value"] is None and r[0]["status"]=="candidate"
    assert r[0]["geometry"] is None
    with pytest.raises(ValueError):local_constraints(["a"],[dict(subject="a",object="b",relation="split_from",evidence="source",value=None,unit=None)])

@pytest.mark.parametrize("bad", [float("nan"),float("inf"),True])
def test_constraint_rejects_nonfinite_or_boolean_measurements(bad):
    with pytest.raises(ValueError):
        local_constraints(["a","b"], [dict(subject="a",object="b",relation="distance",evidence="src",value=bad,unit="m")])
