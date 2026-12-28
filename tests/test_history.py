from copy import deepcopy
import json
import sqlite3
import pytest

def fixture():
    sources=[
      {"id":"S1","title":"Synthetic original report","kind":"archaeology_report","publication_year":2000,"url":"https://example.com/report","locator":"p.1","access":"public_fulltext","license":"unverified","sha256":None,"archive_ref":None,"related_source_ids":[],"note":"test fixture"},
      {"id":"S2","title":"Synthetic secondary study","kind":"research","publication_year":2020,"url":"https://example.com/study","locator":"p.2","access":"public_fulltext","license":"unverified","sha256":None,"archive_ref":None,"related_source_ids":["S1"],"note":"test fixture"}]
    c={"id":"C1","subject":"city","parameter":"width","value":10,"unit":"m","grade":"C","status":"conflict","valid_from":None,"valid_to":None,"scope":"synthetic scope","uncertainty":None,
       "evidence":[{"source_id":"S1","locator":"p.1","basis":"direct"}],"note":"not a historical claim"}
    d=deepcopy(c);d.update(id="C2",value=12,evidence=[{"source_id":"S2","locator":"p.2","basis":"direct"}])
    return {"schema":"changan-historical-ledger-v1","classification":"PRIVATE_RESEARCH_CANDIDATES","epoch":750,"epoch_label":"engineering target only",
            "sources":sources,"claims":[c,d],"conflicts":[{"id":"K1","claim_ids":["C1","C2"],"status":"open","decision":None,"note":"Test conflict; not averaged"}]}

def test_open_conflict_is_not_admitted_and_sqlite_replay(tmp_path):
    from changan_engine.history import validate_ledger,build_ledger
    data=fixture()
    report=validate_ledger(data)
    assert report["sources"]==2 and report["claims"]==2 and report["open_conflicts"]==1
    assert report["accepted_claim_ids"]==[]
    a=build_ledger(data,tmp_path/"a");b=build_ledger(data,tmp_path/"b")
    assert a==b
    with sqlite3.connect(tmp_path/"a"/"ledger.sqlite") as db:
        assert db.execute("select count(*) from claim_evidence").fetchone()==(2,)
        assert db.execute("select count(*) from conflict_members").fetchone()==(2,)
        assert db.execute("pragma foreign_key_check").fetchall()==[]
        assert db.execute("pragma integrity_check").fetchone()==("ok",)

@pytest.mark.parametrize("bad",["unknown_source","duplicate_source","circular_source","unverified_archive","fake_A","missing_locator","duplicate_claim","invalid_year","accepted_unknown_date","accepted_open_conflict","cross_subject","missing_conflict","fake_unknown","invalid_count","unsupported_field","bad_license"])
def test_invalid_ledger_fails_closed(bad,tmp_path):
    from changan_engine.history import build_ledger
    d=fixture();c=d["claims"][0]
    if bad=="unknown_source":c["evidence"][0]["source_id"]="missing"
    elif bad=="duplicate_source":d["sources"][1]["id"]="S1"
    elif bad=="circular_source":d["sources"][0]["related_source_ids"]=["S2"]
    elif bad=="unverified_archive":d["sources"][0]["access"]="private_archive"
    elif bad=="fake_A":c["grade"]="A";c["evidence"][0]["basis"]="cited"
    elif bad=="missing_locator":c["evidence"][0]["locator"]=""
    elif bad=="duplicate_claim":d["claims"][1]["id"]="C1"
    elif bad=="invalid_year":c["valid_from"]=800;c["valid_to"]=700
    elif bad=="accepted_unknown_date":c["status"]="accepted";c["grade"]="B";d["conflicts"]=[];d["claims"][1]["status"]="candidate"
    elif bad=="accepted_open_conflict":c["status"]="accepted";c["grade"]="B";c["valid_from"]=700;c["valid_to"]=800
    elif bad=="cross_subject":d["claims"][1]["subject"]="other"
    elif bad=="missing_conflict":d["conflicts"]=[]
    elif bad=="fake_unknown":c["status"]="unknown"
    elif bad=="invalid_count":c["unit"]="count";c["value"]=1.5
    elif bad=="unsupported_field":c["shell"]="echo no"
    elif bad=="bad_license":d["sources"][0]["license"]="free because online"
    out=tmp_path/"bad"
    with pytest.raises(ValueError):build_ledger(d,out)
    assert not out.exists()

@pytest.mark.parametrize("raw",['{"a":1,"a":2}','{"a":NaN}','{"a":Infinity}'])
def test_strict_json_rejects_duplicate_and_nonfinite(raw,tmp_path):
    from changan_engine.history import strict_load
    p=tmp_path/"bad.json";p.write_text(raw)
    with pytest.raises(ValueError):strict_load(p)

@pytest.mark.parametrize("field,value",[("kind",[]),("license",{}),("access",False)])
def test_invalid_source_enum_is_diagnostic(field,value):
    from changan_engine.history import validate_ledger
    d=fixture();d["sources"][0][field]=value
    with pytest.raises(ValueError):validate_ledger(d)
