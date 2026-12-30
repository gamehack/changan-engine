import importlib
import pytest

def test_geometry_and_evidence_not_equal_thirds():
    mod = importlib.import_module("changan_engine.west_market")
    p = mod.evidence_plan()
    assert p["bounds"] == [0,0,927,1031]
    assert p["axes_x"] == [325,634] and p["axes_z"] == [336,663]
    assert p["road_width"] == 16 and p["wall_base"] == 4 and p["ring_width"] == 14
    assert len(p["districts"]) == 9 and len(p["gates"]) == 8
    assert p["sample_bounds"] == [570,272,698,400]
    assert p["absolute_origin"] is None and p["historical_ready"] is False

def test_uncertainty_never_becomes_historical_geometry():
    mod = importlib.import_module("changan_engine.west_market")
    p = mod.evidence_plan()
    assert p["unresolved"]["north_cross_distance_m"] == [305,309]
    assert p["unresolved"]["channel_width_m"] == [3.4,34]
    assert p["unresolved"]["pool_shape"] is None
    assert p["unresolved"]["gate_elevation"] is None
    assert p["unresolved"]["office_position"] is None
    assert p["chronology"]["750"]["gutter"] == "early_timber_candidate"
    assert "late_brick" in p["chronology"]["excluded"]
    assert all(c["sources"] and c["grade"] in "ABCD" and c["qualification"] for c in p["claims"])
    assert all(c["source"] in p["sources"] for c in p["reference_assets"])

def test_sample_is_full_street_scene_with_accessible_varied_shops():
    from changan_engine.west_market import sample_scene
    import numpy as np
    vox,palette,manifest = sample_scene()
    assert vox.shape == (32,128,128)
    assert np.array_equal(vox,sample_scene()[0])
    assert len(manifest["shops"]) == 32
    assert len({s["kind"] for s in manifest["shops"]}) >= 8
    assert len({s["signature"] for s in manifest["shops"]}) >= 20
    assert all(4 <= s["width"] <= 10 for s in manifest["shops"])
    for s in manifest["shops"]:
        assert len(s["route"]) >= 9
        for x,z in s["route"]:
            assert vox[9,z,x] == vox[10,z,x] == 0
            assert vox[8,z,x] != 0
    # Both excavation-based streets remain unobstructed for a pedestrian.
    assert not vox[9:11,:,56:72].any()
    assert not vox[9:11,56:72,:].any()
    assert any("stairs[" in v for v in palette)
    assert any("slab[" in v for v in palette)
    assert len(manifest["shops"]) == len({s["id"] for s in manifest["shops"]})
    assert manifest["historical_ready"] is False and manifest["absolute_origin"] is None

def test_stateful_palette_uses_nbt_compounds_not_bracket_resources():
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path("integration/paper").resolve()))
    from verify_anvil import parse
    from changan_engine.west_market import encode_state_chunk
    import numpy as np
    a=np.zeros((384,16,16),np.uint8)
    a[0]=1;a[130,1,1]=2
    palette=("minecraft:air","minecraft:bedrock","minecraft:deepslate_tile_stairs[facing=north,half=bottom,shape=straight,waterlogged=false]")
    ch=parse(encode_state_chunk(0,0,a,palette))
    s=next(b for b in ch["sections"] if b["Y"]==4)
    entries=s["block_states"]["palette"]
    assert entries[0]=={"":"minecraft:air"}
    assert entries[1]=={"id":"minecraft:deepslate_tile_stairs","properties":{"facing":"north","half":"bottom","shape":"straight","waterlogged":"false"}}


def test_market_sample_back_network_and_distinct_courts():
    from changan_engine.west_market import sample_scene
    import numpy as np
    a,pal,m=sample_scene()
    assert len(m["service_courts"])==4
    assert len({c["program"] for c in m["service_courts"]})==4
    assert all(c["signature"] for c in m["service_courts"])
    assert len({c["signature"] for c in m["service_courts"]})==4
    assert np.count_nonzero(a[9:,2:32,2:32])>100
    for s in m["shops"]:
        assert len(s["service_route"])>=2
        path=s["route"]+s["service_route"]
        for x,z in path:
            assert a[8,z,x]!=0 and a[9,z,x]==a[10,z,x]==0
        assert all(abs(x-X)+abs(z-Z)==1 for (x,z),(X,Z) in zip(path,path[1:]))
    for c in m["service_courts"]:
        for x,z in c["walk_path"]:
            assert a[8,z,x]!=0 and a[9,z,x]==a[10,z,x]==0

def test_sample_roof_forms_supported_and_corner_frontage_varied():
    from changan_engine.west_market import sample_scene
    import numpy as np
    a,pal,m=sample_scene()
    assert set(s["roof_orientation"] for s in m["shops"])=={"parallel","perpendicular"}
    assert len(m["corner_stations"])==4
    for s in m["corner_stations"]:
        assert s["grade"]=="D"
        x0,z0,x1,z1=s["bounds"]
        assert not (x0<72 and x1>56) and not (z0<72 and z1>56)
        assert a[9:13,z0:z1,x0:x1].any()
    assert a[8,64,64]==pal.index("minecraft:packed_mud")
    for s in m["shops"]:
        assert s["roof_orientation"]=="parallel" or s["width"]>=8
        for x,z in s["route"]+s["service_route"]:
            assert a[9,z,x]==a[10,z,x]==0

def test_wm2_bone_industry_preserves_two_evidence_areas_and_unknown_coordinates():
    from changan_engine.west_market import workshop_evidence
    p=workshop_evidence()
    assert p["target_year"]==750 and p["historical_ready"] is False
    assert len(p["findings"])==2
    assert {x["relative_area"] for x in p["findings"]}=={"north of southern avenue","east of western avenue, middle-south"}
    assert all(x["absolute_coordinate"] is None and x["centroid"] is None for x in p["findings"])
    assert {"raw storage","cutting","grinding","waste sorting","retail"}<=set(p["program_sequence"])
    assert p["sample_placement"]["grade"]=="D"
