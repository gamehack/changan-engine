from copy import deepcopy
import pytest
from test_measurement import ledger
from changan_engine.court_fixture import build_court_fixture
from changan_engine.voxel import AIR,ROAD,GRASS,WALL,WOOD,TILE,STONE

def input_ledger():
    d=ledger([16.5,18.9])
    d["claims"][-2].update(parameter="reported_east_west_span",subject="synthetic_court")
    d["claims"][-1].update(parameter="reported_north_south_span",subject="synthetic_court")
    return d

def spec(side="south"):
    return dict(classification="D_SYNTHETIC_FIXTURE",wall_height=2,wall_thickness=1,opening_side=side,opening_width=3,hall_width=9,hall_depth=5,column_height=3,roof_pitch_percent=40)

def test_candidate_marker_only_and_dimensions_retained():
    d=input_ledger();f=build_court_fixture(d,"M0","M1",[spec(),spec("east")])
    m=f.manifest
    assert m["candidate_dimensions_mm"]==[16500,18900]
    assert m["quantized_dimensions"]==[17,19] and m["signed_error_mm"]==[500,100]
    assert all(v is None for v in m["unknown_historical_geometry"].values())
    assert m["historical_ready"] is False and m["publishable_geometry"] is False
    s=f.marker
    assert (s.width,s.length)==(17,19)
    assert s.histogram()=={"air":17*19*(s.height-1),"grass":15*17,"road":2*17+2*17}
    assert all(s.get(x,y,z)==AIR for y in range(1,s.height) for z in range(s.length) for x in range(s.width))
    assert d["claims"][-2]["value"]==16.5

def test_two_ambiguity_variants_same_envelope_distinct_voxels():
    f=build_court_fixture(input_ledger(),"M0","M1",[spec(),spec("east")])
    a,b=f.variants
    assert (a.width,a.length)==(b.width,b.length)==(17,19)
    assert a.sha256()!=b.sha256()
    assert a.histogram()["wood"]>0 and b.histogram()["tile"]>0
    for x in (7,8,9):
        assert a.get(x,1,18)==AIR and b.get(x,1,18)==WALL
    for z in (8,9,10):
        assert b.get(16,1,z)==AIR and a.get(16,1,z)==WALL
    assert all(v["classification"]=="D_SYNTHETIC_FIXTURE" and v["historical_ready"] is False for v in f.manifest["variants"])

def test_gallery_panels_separate_and_deterministic():
    l=input_ledger();s=[spec(),spec("east")];a=build_court_fixture(l,"M0","M1",s);b=build_court_fixture(l,"M0","M1",s)
    assert a.manifest==b.manifest and a.gallery.voxels==b.gallery.voxels
    assert (a.gallery.width,a.gallery.height,a.gallery.length)==(256,32,256)
    for item,scene in zip(a.manifest["panels"],[a.marker,*a.variants]):
        x,z=item["origin"];assert a.gallery.extract(x,z,scene.width,scene.length).voxels==scene.voxels
    assert a.gallery.get(128,0,128)==STONE and a.gallery.get(128,1,128)==AIR

@pytest.mark.parametrize("mode",["swapped","different_subject","wrong_parameter","conflict","same_id","noncandidate","too_small","approved_spec","inferred_gate","invalid_hall","duplicate"])
def test_fail_closed(mode):
    d=input_ledger();a,b="M0","M1";s=[spec(),spec("east")]
    if mode=="swapped":a,b=b,a
    elif mode=="different_subject":d["claims"][-1]["subject"]="another_object"
    elif mode=="wrong_parameter":d["claims"][-1]["parameter"]="wall_height"
    elif mode=="conflict":a="C1"
    elif mode=="same_id":b=a
    elif mode=="noncandidate":d["claims"][-1]["status"]="source_verified"
    elif mode=="too_small":d["claims"][-2]["value"]=5
    elif mode=="approved_spec":s[0]["classification"]="HISTORICAL"
    elif mode=="inferred_gate":s[0]["historical_opening_width"]=3
    elif mode=="invalid_hall":s[0]["hall_width"]=17
    elif mode=="duplicate":s[1]=deepcopy(s[0])
    with pytest.raises(ValueError):build_court_fixture(d,a,b,s)

def test_context_is_metadata_not_geometry():
    from copy import deepcopy
    d=input_ledger();c=deepcopy(d["claims"][-1]);c.update(id="M2",parameter="possible_passage",value="unmeasured gap",unit="interpretation");d["claims"].append(c)
    a=build_court_fixture(d,"M0","M1",[spec(),spec("east")],["M2"])
    c["value"]="different conjecture"
    b=build_court_fixture(d,"M0","M1",[spec(),spec("east")],["M2"])
    assert a.gallery.voxels==b.gallery.voxels and a.manifest["ledger_sha256"]!=b.manifest["ledger_sha256"]
    assert a.manifest["context_only"][0]["geometry_allowed"] is False
    c["subject"]="another"
    with pytest.raises(ValueError):build_court_fixture(d,"M0","M1",[spec(),spec("east")],["M2"])
