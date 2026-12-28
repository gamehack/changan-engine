from copy import deepcopy
from dataclasses import replace
import json
import pytest
from changan_engine.model import CitySpec
from changan_engine.incremental import canonical, digest

def fixture():
    base = CitySpec()
    evidence = {"schema":"changan-evidence-v1","classification":"D_SYNTHETIC_FIXTURE",
                "records":[{"id":"S1","source":"Synthetic engineering brief","page":"1",
                            "epoch":"synthetic","grade":"D","target":0,"parameter":"roof_pitch_percent",
                            "unit":"percent","min":40,"max":70}]}
    proposal = {"schema":"changan-proposal-v1","classification":"D_SYNTHETIC_FIXTURE",
                "base_sha256":digest(canonical(base.to_dict())),
                "evidence_sha256":digest(canonical(evidence)),
                "change":{"op":"set_roof_pitch","target":0,"value":65,"evidence_ids":["S1"]}}
    return base,evidence,proposal

def test_validated_proposal_changes_only_allowed_parameter():
    from changan_engine.proposal import validate_proposal
    base,evidence,p=fixture()
    result=validate_proposal(base,evidence,p)
    assert result==replace(base,courtyards=(replace(base.courtyards[0],roof_pitch_percent=65),*base.courtyards[1:]))

@pytest.mark.parametrize("mutation",["empty_evidence","unknown_evidence","wrong_target","unsupported_value","wrong_type","extra_code","unknown_operator","stale_base","stale_evidence","history_claim","conflicting_sources","omitted_conflict","wrong_unit","outside_bounds","duplicate_evidence"])
def test_rejects_unsafe_or_unsupported_proposals(mutation):
    from changan_engine.proposal import validate_proposal
    base,e,p=fixture()
    c=p["change"]
    if mutation=="empty_evidence": c["evidence_ids"]=[]
    elif mutation=="unknown_evidence": c["evidence_ids"]=["missing"]
    elif mutation=="wrong_target": c["target"]=1
    elif mutation=="unsupported_value": c["value"]=39
    elif mutation=="wrong_type": c["value"]=True
    elif mutation=="extra_code": c["shell"]="echo should-not-run"
    elif mutation=="unknown_operator": c["op"]="execute"
    elif mutation=="stale_base": p["base_sha256"]="0"*64
    elif mutation=="stale_evidence": p["evidence_sha256"]="0"*64
    elif mutation=="history_claim": p["classification"]="A_HISTORICAL"
    elif mutation in ("conflicting_sources","omitted_conflict"):
        e["records"].append(dict(e["records"][0],id="S2",min=20,max=35))
        p["evidence_sha256"]=digest(canonical(e))
        if mutation=="conflicting_sources": c["evidence_ids"].append("S2")
    elif mutation=="wrong_unit":
        e["records"][0]["unit"]="metres"
        p["evidence_sha256"]=digest(canonical(e))
    elif mutation=="outside_bounds": c["target"]=4
    elif mutation=="duplicate_evidence": c["evidence_ids"]=["S1","S1"]
    with pytest.raises(ValueError):
        validate_proposal(base,e,p)

@pytest.mark.parametrize("raw",['{"x":1,"x":2}','{"x":NaN}','{"x":Infinity}','[]'])
def test_strict_json_rejects_invalid_envelopes(raw):
    from changan_engine.proposal import strict_json
    with pytest.raises(ValueError): strict_json(raw)

def test_geometry_feedback_and_offline_replay(tmp_path):
    from changan_engine.proposal import validate_proposal, compile_proposal, inspect_roof
    from changan_engine.incremental import assemble
    base,e,p=fixture()
    first=compile_proposal(base,e,p,tmp_path/"first")
    assert first["roof"]["rise_blocks"]==12
    assert first["roof"]["within_target"] is False
    nextbase=validate_proposal(base,e,p)
    revision=deepcopy(p)
    revision["base_sha256"]=digest(canonical(nextbase.to_dict()))
    revision["change"]["value"]=45
    second=compile_proposal(nextbase,e,revision,tmp_path/"second",baseline=tmp_path/"first"/"tileset")
    assert second["roof"]["rise_blocks"]==8
    assert second["roof"]["within_target"] is True
    assert second["built_tiles"]==4 and second["reused_tiles"]==12
    replay=compile_proposal(nextbase,e,revision,tmp_path/"replay")
    assert second["artifact_sha256"]==replay["artifact_sha256"]
    assert second["voxel_sha256"]==replay["voxel_sha256"]
    assert set(second["artifact_sha256"]) >= {"top.png","south.png","east.png","tileset/manifest.json"}
    assert inspect_roof(assemble(tmp_path/"second"/"tileset"),validate_proposal(nextbase,e,revision),0)==second["roof"]

def test_rejected_proposal_does_not_create_output(tmp_path):
    from changan_engine.proposal import compile_proposal
    base,e,p=fixture()
    p["change"]["op"]="execute"
    out=tmp_path/"blocked"
    with pytest.raises(ValueError): compile_proposal(base,e,p,out)
    assert not out.exists()

def test_captured_ai_examples_are_hash_bound_and_replayable(tmp_path):
    from pathlib import Path
    import hashlib
    from changan_engine.model import read_spec
    from changan_engine.proposal import strict_json, compile_proposal
    p=Path(__file__).resolve().parents[1]/"examples"/"p5"
    records=json.loads((p/"provenance.json").read_text())["records"]
    for record in records:
        for kind in ("input","output","feedback"):
            assert hashlib.sha256((p/record[kind+"_file"]).read_bytes()).hexdigest()==record[kind+"_sha256"]
    evidence=strict_json((p/"evidence.json").read_text(encoding="utf-8"))
    base=read_spec(p/"base.json")
    first=compile_proposal(base,evidence,strict_json((p/"proposal-1.json").read_text()),tmp_path/"first")
    newbase=read_spec(tmp_path/"first"/"tileset"/"city.json")
    second=compile_proposal(newbase,evidence,strict_json((p/"proposal-2.json").read_text()),tmp_path/"second",tmp_path/"first"/"tileset")
    assert first["voxel_sha256"]==json.loads((p/"feedback-1.json").read_text())["voxel_sha256"]
    assert second["voxel_sha256"]==json.loads((p/"feedback-2.json").read_text())["voxel_sha256"]
    assert first["roof"]["within_target"] is False
    assert second["roof"]["within_target"] is True
