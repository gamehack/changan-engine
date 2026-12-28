from dataclasses import replace
import hashlib
from pathlib import Path
import pytest
from changan_engine.model import CitySpec, Courtyard
from changan_engine.voxel import build_scene, GRASS, SOIL, ROAD, WALL

def test_covered_grass_is_structural_soil_and_open_grass_preserved():
    s=build_scene(CitySpec())
    assert s.get(24,4,24)==SOIL
    assert s.get(24,5,24)==WALL
    assert s.get(12,4,12)==GRASS
    assert s.get(128,4,128)==ROAD
    plane=s.width*s.length
    assert not any(v==GRASS and s.voxels[i+plane] for i,v in enumerate(s.voxels[:-plane]))

def test_tile_render_matches_full_for_non_divisible_edge_and_crossed_objects():
    from changan_engine.voxel import build_tile
    spec=replace(CitySpec(),width=272,length=258,courtyards=(Courtyard(79,79),Courtyard(177,177)))
    full=build_scene(spec)
    for z in range(0,spec.length,64):
        for x in range(0,spec.width,64):
            w,l=min(64,spec.width-x),min(64,spec.length-z)
            assert build_tile(spec,x,z,w,l).voxels==full.extract(x,z,w,l).voxels

def test_local_roof_change_uses_only_four_dirty_tiles_and_matches_cold(tmp_path):
    from changan_engine.incremental import build_tiled, assemble
    old=CitySpec()
    new=replace(old,courtyards=(replace(old.courtyards[0],roof_pitch_percent=40),*old.courtyards[1:]))
    a=build_tiled(old,tmp_path/"base",5023)
    b=build_tiled(new,tmp_path/"delta",5023,baseline=tmp_path/"base")
    c=build_tiled(new,tmp_path/"cold",5023)
    assert a["built_tiles"]==16
    assert b["built_tiles"]==4 and b["reused_tiles"]==12
    assert b["manifest"]==c["manifest"]
    assert assemble(tmp_path/"delta").voxels==build_scene(new).voxels
    for t in b["manifest"]["tiles"]:
        old_t=next(q for q in a["manifest"]["tiles"] if (q["x"],q["z"])==(t["x"],t["z"]))
        if (t["x"],t["z"]) not in {(0,0),(0,64),(64,0),(64,64)}:
            assert t==old_t
    assert a["manifest"]["tiles"]!=b["manifest"]["tiles"]
    assert build_tiled(new,tmp_path/"delta",5023)["existing"]
    with pytest.raises(ValueError):
        build_tiled(old,tmp_path/"delta",5023)

def test_corrupted_baseline_fails_closed_without_publishing_target(tmp_path):
    from changan_engine.incremental import build_tiled
    a=build_tiled(CitySpec(),tmp_path/"base",5023)
    t=a["manifest"]["tiles"][0]
    (tmp_path/"base"/t["raw"]).write_bytes(b"corrupt")
    with pytest.raises(ValueError,match="digest"):
        build_tiled(CitySpec(),tmp_path/"delta",5023,baseline=tmp_path/"base")
    assert not (tmp_path/"delta").exists()

def test_removed_or_moved_compound_invalidates_old_and_new_tiles(tmp_path):
    from changan_engine.incremental import build_tiled, assemble
    old=CitySpec()
    moved=replace(old,courtyards=(replace(old.courtyards[0],center_x=115),*old.courtyards[1:]))
    a=build_tiled(old,tmp_path/"base",5023)
    b=build_tiled(moved,tmp_path/"delta",5023,baseline=tmp_path/"base")
    assert b["built_tiles"]==6 and b["reused_tiles"]==10
    assert assemble(tmp_path/"delta").voxels==build_scene(moved).voxels

def test_crash_does_not_publish_incomplete_output_and_clean_retry(monkeypatch,tmp_path):
    from changan_engine import incremental as inc
    original=inc.save_schematic
    calls=0
    def interrupted(*args,**kw):
        nonlocal calls
        calls+=1
        if calls==3: raise RuntimeError("simulated interrupted build")
        return original(*args,**kw)
    monkeypatch.setattr(inc,"save_schematic",interrupted)
    out=tmp_path/"candidate"
    with pytest.raises(RuntimeError,match="interrupted"):
        inc.build_tiled(CitySpec(),out,5023)
    assert not out.exists()
    assert list(tmp_path.glob(".candidate.incomplete-*"))
    monkeypatch.setattr(inc,"save_schematic",original)
    result=inc.build_tiled(CitySpec(),out,5023)
    assert result["built_tiles"]==16
    assert inc.assemble(out).voxels==build_scene(CitySpec()).voxels
    assert inc.build_tiled(CitySpec(),out,5023)["existing"]

def test_data_version_change_invalidates_every_tile(tmp_path):
    from changan_engine.incremental import build_tiled
    a=build_tiled(CitySpec(),tmp_path/"base",5023)
    b=build_tiled(CitySpec(),tmp_path/"delta",5024,baseline=tmp_path/"base")
    assert b["built_tiles"]==16 and b["reused_tiles"]==0
    assert [t["sha256"] for t in a["manifest"]["tiles"]]==[t["sha256"] for t in b["manifest"]["tiles"]]
    assert [t["schem_sha256"] for t in a["manifest"]["tiles"]]!=[t["schem_sha256"] for t in b["manifest"]["tiles"]]

def test_compound_crossing_512_region_boundary_matches_dense():
    from changan_engine.voxel import build_tile
    spec=replace(CitySpec(),width=768,length=256,courtyards=(Courtyard(510,79),))
    dense=build_scene(spec)
    for x in (448,512):
        assert build_tile(spec,x,64,64,64).voxels==dense.extract(x,64,64,64).voxels

def test_manifest_and_spec_use_canonical_lf(tmp_path):
    from changan_engine.incremental import build_tiled
    out=tmp_path/"lf"
    build_tiled(CitySpec(),out,5023)
    for name in ("city.json","manifest.json"):
        assert b"\r\n" not in (out/name).read_bytes()
