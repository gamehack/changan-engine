from copy import deepcopy
import pytest
from test_measurement import ledger
from changan_engine.court_topology import build_topology
from changan_engine.voxel import AIR, GRASS, ROAD, GATE, SOIL, STONE

IDS = dict(ew="M0", ns="M1", spacing="M2", count="M3", order="M4", shared="M5")
def evidence():
    d=ledger([16.5,18.9,67,2,"west of court 1, between court 1 and L2","Q2 and Q5"])
    for c,p,u,s in zip(d["claims"][-6:],
        ["reported_east_west_span","reported_north_south_span","L2_west_of_L1_approx","observed_adjacent_compounds","relative_position","shared_wall_remnant_labels"],
        ["m","m","m","count","relation","relation"],
        ["court2","court2","ward","ward","court2","court2"]):
        c.update(parameter=p,unit=u,subject=s)
    return d

def spec(gap=8,width=24,depth=22,offset=-4):
    return dict(classification="D_SYNTHETIC_FIXTURE",west_clearance=gap,court1_width=width,court1_depth=depth,court1_z_offset=offset)

def test_constraints_bind_observations_without_acceptance():
    f=build_topology(evidence(),IDS,[spec(),spec(15,20,13,8)])
    m=f.manifest
    assert m["order_west_to_east"]==["L2","court2","court1","L1"]
    assert m["candidate_spacing_mm"]==67000 and m["candidate_spacing_uncertainty_mm"] is None
    assert m["candidate_court2_span_mm"]==[16500,18900]
    assert m["shared_remnant_labels"]=="Q2 and Q5"
    assert m["historical_ready"] is False and m["publishable_geometry"] is False
    assert all(v is None for v in m["unknown_historical_geometry"].values())
    for a in m["alternatives"]:
        x,z,x1,z1=a["court2"]; y,t,y1,t1=a["court1"]
        assert x1-x==17 and z1-z==19
        assert a["L2_guide_x"]<x<x1==y<y1<a["L1_guide_x"]
        assert a["L1_guide_x"]-a["L2_guide_x"]==67
        assert a["shared_contact"]==[x1,max(z,t),min(z1,t1)]
        assert min(z1,t1)>max(z,t)
        assert a["historical_ready"] is False
    assert m["alternatives"][0]["court1"]!=m["alternatives"][1]["court1"]

def test_surfaces_only_deterministic_and_panel_exact():
    a=build_topology(evidence(),IDS,[spec(),spec(15,20,13,8)])
    b=build_topology(evidence(),IDS,[spec(),spec(15,20,13,8)])
    assert a.manifest==b.manifest and a.gallery.voxels==b.gallery.voxels
    assert (a.gallery.width,a.gallery.height,a.gallery.length)==(256,32,256)
    for s,rec in zip(a.panels,a.manifest["alternatives"]):
        assert set(s.voxels[96*64:])=={AIR}
        assert set(s.voxels)<={AIR,GRASS,ROAD,GATE,SOIL,STONE}
        x,z=rec["panel_origin"]
        assert a.gallery.extract(x,z,96,64).voxels==s.voxels
    assert a.panels[0].sha256()!=a.panels[1].sha256()

@pytest.mark.parametrize("kind",["reversed_order","wrong_shared","too_many","conflict","swapped","wrong_subject","missing","approx_as_approved"])
def test_evidence_fail_closed(kind):
    d=evidence(); ids=deepcopy(IDS)
    if kind=="reversed_order":d["claims"][-2]["value"]="east of court 1"
    elif kind=="wrong_shared":d["claims"][-1]["value"]="Q99"
    elif kind=="too_many":d["claims"][-3]["value"]=3
    elif kind=="conflict":d["claims"][-1]["status"]="conflict"
    elif kind=="swapped":ids["ew"],ids["ns"]=ids["ns"],ids["ew"]
    elif kind=="wrong_subject":d["claims"][-1]["subject"]="other"
    elif kind=="missing":ids["order"]="none"
    elif kind=="approx_as_approved":d["claims"][-4]["grade"]="A"
    with pytest.raises(ValueError):build_topology(d,ids,[spec(),spec(15,20,13,8)])

@pytest.mark.parametrize("p",[spec(0),spec(50),spec(8,60),spec(8,24,22,25),spec(8,24,22,-25),spec(8,0),dict(spec(),classification="HISTORICAL"),dict(spec(),opening=3),spec(True)])
def test_infeasible_or_unapproved_synthetic_spec(p):
    with pytest.raises(ValueError):build_topology(evidence(),IDS,[p,spec(15,20,13,8)])

def test_duplicate_alternative_rejected():
    with pytest.raises(ValueError):build_topology(evidence(),IDS,[spec(),spec()])

