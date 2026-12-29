import pytest
from copy import deepcopy
from test_history import fixture
from changan_engine.measurement import dimension_report

def ledger(values):
    d=fixture()
    for i,value in enumerate(values):
        c=deepcopy(d["claims"][0])
        c.update(id="M"+str(i),subject="synthetic_measured_object",parameter="dimension_"+str(i),value=value,status="candidate")
        d["claims"].append(c)
    return d

def test_decimal_mm_and_half_up_keep_continuous_value():
    d=ledger([16.5,18.9,0.75,0.12,0.27])
    a=dimension_report(d,["M0","M1","M2","M3","M4"])
    x=a["dimensions"]
    assert [(v["observed_mm"],v["nearest_cells"],v["signed_error_mm"]) for v in x]==[(16500,17,500),(18900,19,100),(750,1,250),(120,0,-120),(270,0,-270)]
    assert (x[0]["floor_cells"],x[0]["ceil_cells"])==(16,17)
    assert x[3]["zero_cell_warning"] and x[4]["zero_cell_warning"]
    assert a["historical_ready"] is False and a["publishable_geometry"] is False
    assert a["geometry"] is None and a["entrance"] is None
    assert d["claims"][-1]["value"]==0.27

def test_exact_and_submeter_resolution():
    d=ledger([1,0.31,0.13,0.05])
    a=dimension_report(d,["M0","M1","M2","M3"],cell_mm=50)
    assert [v["nearest_cells"] for v in a["dimensions"]]==[20,6,3,1]
    assert [v["signed_error_mm"] for v in a["dimensions"]]==[0,-10,20,0]
    assert a["cell_mm"]==50 and a["geometry"] is None

@pytest.mark.parametrize("ids",[["C1"],["missing"],["M0","M0"],[],None])
def test_reject_conflicts_unknown_duplicate_or_empty(ids):
    with pytest.raises(ValueError):dimension_report(ledger([2.5]),ids)

@pytest.mark.parametrize("value",[-0.12,0,1.0001,"0.12",True])
def test_reject_nonpositive_or_unrepresentable_mm(value):
    with pytest.raises(ValueError):dimension_report(ledger([value]),["M0"])

@pytest.mark.parametrize("n",[0,True,-1,1.2,100000])
def test_reject_invalid_cell_resolution(n):
    with pytest.raises(ValueError):dimension_report(ledger([1.1]),["M0"],cell_mm=n)

def test_reject_nonmetres_and_citation_only_claim():
    d=ledger([2.5]);d["claims"][-1]["unit"]="chi"
    with pytest.raises(ValueError):dimension_report(d,["M0"])
    d=ledger([2.5]);d["claims"][-1]["evidence"][0]["basis"]="cited"
    with pytest.raises(ValueError):dimension_report(d,["M0"])

def test_digest_binding_and_reordered_claims():
    d=ledger([1.25,2.75])
    a=dimension_report(d,["M1","M0"])
    b=dimension_report(d,["M0","M1"])
    assert a==b
    d["claims"][-1]["value"]=2.8
    c=dimension_report(d,["M0","M1"])
    assert c["ledger_sha256"]!=a["ledger_sha256"] and c["dimensions"]!=a["dimensions"]
