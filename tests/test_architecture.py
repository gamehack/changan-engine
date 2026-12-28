from copy import deepcopy
from pathlib import Path
import pytest
from test_history import fixture
from changan_engine.incremental import canonical, digest

def catalog():
    ledger=fixture()
    p={
        "courtyard":dict(width=40,depth=44,wall_thickness=1,hall_width=19,hall_depth=11),
        "ward_wall":dict(length=48,thickness=2,height=4,material="earth"),
        "ward_gate":dict(width=13,depth=7,height=9,opening_width=5,opening_height=4),
        "roof":dict(span=11,length=19,pitch_percent=45,eave_overhang=2,shape="gable"),
        "timber_frame":dict(bays=3,bay_width=5,depth=9,column_height=4,column_width=1),
    }
    variants=[dict(id=k+"-test",family=k,classification="D_SYNTHETIC_FIXTURE",parameters=v) for k,v in p.items()]
    data=dict(schema="changan-architecture-catalog-v1",classification="PRIVATE_RESEARCH_CANDIDATES",epoch=750,
              ledger_sha256=digest(canonical(ledger)),variants=variants,
              references=[dict(family="courtyard",claim_id="C1",relation="site_observation",note="synthetic reference")])
    return data,ledger

def test_catalog_preserves_conflict_and_closed_historical_gate():
    from changan_engine.architecture import validate_catalog
    d,l=catalog(); a=validate_catalog(d,l)
    assert a["variant_count"]==5 and a["reference_count"]==1
    assert a["historical_ready"] is False and a["publishable_geometry"] is False
    assert a["reference_cards"][0]["claim"]["status"]=="conflict"
    assert a["reference_cards"][0]["usable_for_geometry"] is False
    assert all(v is None for p in a["historical_parameters"].values() for v in p.values())
    assert a["historical_parameters"]["roof"]["pitch_percent"] is None

def test_resolve_uses_only_engineering_parameters_and_binds_inputs():
    from changan_engine.architecture import resolve_variant
    d,l=catalog(); a=resolve_variant(d,l,"roof-test")
    assert a["classification"]=="D_SYNTHETIC_FIXTURE"
    assert a["parameters"]["pitch_percent"]==45
    assert a["catalog_sha256"]==digest(canonical(d))
    assert a["ledger_sha256"]==d["ledger_sha256"]
    assert a["parameters"] is not d["variants"][3]["parameters"]
    assert "reference_cards" not in a
    with pytest.raises(ValueError):resolve_variant(d,l,"C1")

@pytest.mark.parametrize("bad",[
    "wrong_schema","wrong_class","wrong_epoch","stale_hash","extra_key","duplicate_id",
    "unknown_family","missing_family","wrong_variant_class","missing_param","extra_param",
    "bool_number","float_number","bad_material","bad_roof_shape","overbound","negative",
    "crowded_courtyard","gate_open_height","gate_open_width","frame_column_width",
    "roof_overhang","unknown_claim","duplicate_ref","bad_relation","bad_ref_family",
    "claim_value_override","bad_variants","empty_note","list_family","invalid_ledger"
])
def test_catalog_rejects_invalid_inputs(bad,tmp_path):
    from changan_engine.architecture import build_catalog
    d,l=catalog()
    v=d["variants"];r=d["references"]
    if bad=="wrong_schema": d["schema"]="x"
    elif bad=="wrong_class":d["classification"]="HISTORICAL"
    elif bad=="wrong_epoch":d["epoch"]=751
    elif bad=="stale_hash":d["ledger_sha256"]="0"*64
    elif bad=="extra_key":d["publish"]=True
    elif bad=="duplicate_id":v[1]["id"]=v[0]["id"]
    elif bad=="unknown_family":v[0]["family"]="other"
    elif bad=="missing_family":v.pop()
    elif bad=="wrong_variant_class":v[0]["classification"]="HISTORICAL"
    elif bad=="missing_param":v[0]["parameters"].pop("width")
    elif bad=="extra_param":v[0]["parameters"]["claim_id"]="C1"
    elif bad=="bool_number":v[0]["parameters"]["width"]=True
    elif bad=="float_number":v[0]["parameters"]["width"]=40.0
    elif bad=="bad_material":v[1]["parameters"]["material"]="random"
    elif bad=="bad_roof_shape":v[3]["parameters"]["shape"]="unknown"
    elif bad=="overbound":v[1]["parameters"]["height"]=1000
    elif bad=="negative":v[0]["parameters"]["depth"]=-1
    elif bad=="crowded_courtyard":v[0]["parameters"]["hall_width"]=40
    elif bad=="gate_open_height":v[2]["parameters"]["opening_height"]=9
    elif bad=="gate_open_width":v[2]["parameters"]["opening_width"]=13
    elif bad=="frame_column_width":v[4]["parameters"]["column_width"]=5
    elif bad=="roof_overhang":v[3]["parameters"]["eave_overhang"]=8
    elif bad=="unknown_claim":r[0]["claim_id"]="unknown"
    elif bad=="duplicate_ref":r.append(deepcopy(r[0]))
    elif bad=="bad_relation":r[0]["relation"]="historical"
    elif bad=="bad_ref_family":r[0]["family"]="unknown"
    elif bad=="claim_value_override":r[0]["value"]=20
    elif bad=="bad_variants":d["variants"]={}
    elif bad=="empty_note":r[0]["note"]=""
    elif bad=="list_family":v[0]["family"]=[]
    elif bad=="invalid_ledger":l["claims"][0]["status"]="accepted";d["ledger_sha256"]=digest(canonical(l))
    dest=tmp_path/"bad"
    with pytest.raises(ValueError):build_catalog(d,l,dest)
    assert not dest.exists()

def test_build_replay_and_no_overwrite(tmp_path):
    from changan_engine.architecture import build_catalog
    d,l=catalog(); a=tmp_path/"a";b=tmp_path/"b"
    assert build_catalog(d,l,a)==build_catalog(d,l,b)
    assert {p.name for p in a.iterdir()}=={"catalog.json","audit.json","synthetic-parameters.json"}
    assert all(p.read_bytes()==(b/p.name).read_bytes() for p in a.iterdir())
    with pytest.raises(ValueError):build_catalog(d,l,a)

def test_accepted_reference_still_never_promotes_to_geometry():
    from changan_engine.architecture import validate_catalog
    d,l=catalog()
    l["conflicts"]=[]
    l["claims"][0].update(status="accepted",grade="B",valid_from=740,valid_to=760,uncertainty=1)
    l["claims"][1].update(status="candidate")
    d["ledger_sha256"]=digest(canonical(l))
    a=validate_catalog(d,l)
    assert a["reference_cards"][0]["claim"]["status"]=="accepted"
    assert a["reference_cards"][0]["usable_for_geometry"] is False
    assert a["historical_ready"] is False
    assert all(x is None for f in a["historical_parameters"].values() for x in f.values())

def test_reference_date_and_original_unit_survive_without_conversion():
    from changan_engine.architecture import validate_catalog
    d,l=catalog()
    c=l["claims"][0];c.update(valid_from=857,valid_to=857,unit="chi",value=17)
    d["ledger_sha256"]=digest(canonical(l))
    d["references"][0]["relation"]="comparative"
    card=validate_catalog(d,l)["reference_cards"][0]
    assert card["claim"]["value"]==17 and card["claim"]["unit"]=="chi"
    assert card["claim"]["valid_from"]==857
    assert card["usable_for_geometry"] is False
