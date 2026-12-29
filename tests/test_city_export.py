import hashlib,json
from pathlib import Path
import pytest
from changan_engine.city_export import export_city
def spec(**kw):
    return dict(dict(classification="D_SYNTHETIC_FIXTURE",rows=1,cols=3,seed_base=241,arterial_width=9,ward_overrides={}),**kw)
def test_partial_regions_have_exact_chunk_headers(tmp_path):
    dest=tmp_path/"city";m=export_city(spec(),dest)
    assert m["chunks"]==768 and m["ward_count"]==3 and m["seams"]["reachable_targets"]==60
    assert len(m["regions"])==2
    assert m["regions"]["r.0.0.mca"]["chunks"]==512 and m["regions"]["r.1.0.mca"]["chunks"]==256
    for name,v in m["regions"].items():
        raw=(dest/"region"/name).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==v["sha256"]
        assert sum(bool(raw[i+3]) for i in range(0,4096,4))==v["chunks"]
    assert json.loads((dest/"manifest.json").read_text())==m
    assert not m["historical_ready"] and not m["publishable_geometry"]
    with pytest.raises(ValueError):export_city(spec(),dest)

def test_replay_exact_region_bytes_and_callback(tmp_path):
    seen=[]
    def cb(i,j,s,a):
        seen.append((i,j,s.sha256()))
    a=export_city(spec(rows=1,cols=1),tmp_path/"a",on_tile=cb)
    b=export_city(spec(rows=1,cols=1),tmp_path/"b")
    assert a==b and seen[0][2]==a["wards"][0]["tile_sha256"]
    assert (tmp_path/"a"/"region"/"r.0.0.mca").read_bytes()==(tmp_path/"b"/"region"/"r.0.0.mca").read_bytes()

def test_invalid_grid_never_creates_output(tmp_path):
    dest=tmp_path/"bad"
    with pytest.raises(ValueError):export_city(spec(rows=13),dest)
    assert not dest.exists()
