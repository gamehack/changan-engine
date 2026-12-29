from copy import deepcopy
from pathlib import Path
import pytest
from test_architecture import catalog
from changan_engine.architecture import resolve_variant
from changan_engine.voxel import AIR, SOIL, WALL, GATE, WOOD, TILE, STONE
from changan_engine.modules import compile_module, compose_wall_gate, project_view, build_gallery

def module(family):
    d,l=catalog()
    return compile_module(resolve_variant(d,l,family+"-test"))

@pytest.mark.parametrize("family",["courtyard","ward_wall","ward_gate","roof","timber_frame"])
def test_module_is_deterministic_and_private(family):
    a=module(family);b=module(family)
    assert a.scene.sha256()==b.scene.sha256()
    assert a.manifest==b.manifest
    assert a.manifest["classification"]=="D_SYNTHETIC_FIXTURE"
    assert a.manifest["publishable_geometry"] is False
    assert a.manifest["historical_ready"] is False
    assert a.manifest["voxel_sha256"]==a.scene.sha256()
    for v in ("top","front","side"):
        w,h,rows=project_view(a.scene,v)
        assert len(rows)==w*h
        assert any(rows) and all(0<=i<=8 for i in rows)

def test_courtyard_clear_entrance_to_hall():
    a=module("courtyard");s=a.scene
    assert (s.width,s.length)==(40,44)
    x=s.width//2
    assert all(s.get(x,0,z)==STONE for z in range(s.length))
    assert all(s.get(x,y,z)==AIR for z in range(8,s.length) for y in (1,2))
    assert s.histogram()["tile"]>0 and s.histogram()["wood"]>0

def test_wall_material_and_height():
    a=module("ward_wall");s=a.scene
    assert (s.width,s.height,s.length)==(48,5,2)
    assert s.get(12,1,1)==SOIL
    assert s.get(12,4,1)==SOIL
    d,l=catalog(); v=resolve_variant(d,l,"ward_wall-test")
    v["parameters"]["material"]="brick"
    assert compile_module(v).scene.get(12,1,1)==WALL

def test_gate_clear_exact_opening():
    a=module("ward_gate");s=a.scene
    assert (s.width,s.length)==(13,7)
    for z in range(7):
        for x in range(4,9):
            for y in range(1,5):assert s.get(x,y,z)==AIR
        assert all(s.get(x,5,z)!=AIR for x in range(4,9))
        assert s.get(3,2,z)==GATE and s.get(9,2,z)==GATE

def test_roof_profile_dimensions_and_symmetry():
    a=module("roof");s=a.scene
    assert (s.width,s.length)==(19,15)
    assert all(s.get(x,y,z)==s.get(x,y,s.length-1-z) for z in range(s.length) for x in range(s.width) for y in range(s.height))
    roof=[y for y in range(s.height) if s.get(9,y,7)==TILE]
    eave=[y for y in range(s.height) if s.get(9,y,0)==TILE]
    assert max(roof)>max(eave)

def test_frame_column_and_beam_interface():
    a=module("timber_frame");s=a.scene
    assert (s.width,s.length)==(16,9)
    for x in (0,5,10,15):
        for z in (0,8):
            assert all(s.get(x,y,z)==WOOD for y in range(1,6))
    assert all(s.get(x,5,0)==WOOD for x in range(16))
    assert s.get(8,2,4)==AIR

def test_wall_gate_composition_clear_and_connected():
    w=module("ward_wall");g=module("ward_gate")
    a=compose_wall_gate(w,g);s=a.scene
    assert s.width==48*2+13 and s.length==7
    for x in range(52,57):
        for z in range(7):
            assert s.get(x,1,z)==AIR and s.get(x,2,z)==AIR
    assert s.get(47,1,3)==SOIL and s.get(48,1,3)==GATE
    assert s.get(60,1,3)==GATE and s.get(61,1,3)==SOIL
    assert a.manifest["source_module_hashes"]==[w.scene.sha256(),g.scene.sha256()]

@pytest.mark.parametrize("bad",["historical","extra","bad_hash","bad_family","bad_size","changed_claim"])
def test_reject_untrusted_records(bad):
    d,l=catalog();v=resolve_variant(d,l,"roof-test")
    if bad=="historical":v["classification"]="HISTORICAL"
    if bad=="extra":v["references"]=[]
    if bad=="bad_hash":v["ledger_sha256"]="invalid"
    if bad=="bad_family":v["family"]="other"
    if bad=="bad_size":v["parameters"]["length"]=99999
    if bad=="changed_claim":v["parameters"]["claim_id"]="C1"
    with pytest.raises(ValueError):compile_module(v)

def test_gallery_no_overlap_ground_and_replay():
    d,l=catalog()
    items=[compile_module(resolve_variant(d,l,v["id"])) for v in d["variants"]]
    result=build_gallery(items)
    assert (result.scene.width,result.scene.height,result.scene.length)==(256,32,256)
    assert result.scene.get(128,0,128)==STONE
    assert result.scene.get(128,1,128)==AIR
    assert len(result.manifest["placements"])==6
    for p in result.manifest["placements"]:
        assert p["x"]>=0 and p["z"]>=0
    assert build_gallery(list(reversed(items))).scene.sha256()==result.scene.sha256()
    with pytest.raises(ValueError):build_gallery(items+[items[0]])

def test_views_axis_orientation():
    from changan_engine.voxel import VoxelScene
    s=VoxelScene.empty(3,4,2)
    s.put(2,3,0,TILE);s.put(2,1,1,WOOD)
    assert project_view(s,"top")==(3,2,bytes([0,0,TILE,0,0,WOOD]))
    assert project_view(s,"front")== (3,4,bytes([0,0,TILE,0,0,0,0,0,WOOD,0,0,0]))
    assert project_view(s,"side")== (2,4,bytes([TILE,0,0,0,0,WOOD,0,0]))
    with pytest.raises(ValueError):project_view(s,"fake")

def test_export_artifacts_replay_new_destination(tmp_path):
    from changan_engine.modules import export_modules
    from changan_engine.schematic import BLOCK_PALETTE
    from changan_engine.voxel import PALETTE_ROLES
    import sys
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"integration/paper"))
    from verify_anvil import parse
    import gzip,struct
    d,l=catalog(); a=tmp_path/"a";b=tmp_path/"b"
    ra=export_modules(d,l,a);rb=export_modules(d,l,b)
    assert ra==rb
    assert ra["module_count"]==5 and ra["assembly_count"]==1
    assert ra["gallery"]["historical_ready"] is False
    assert (a/"paper-fixture"/"expected.bin").stat().st_size==2097152
    assert len(list((a/"paper-fixture"/"tiles").glob("*.schem")))==16
    for p in a.rglob("*"):
        if p.is_file():assert p.read_bytes()==(b/p.relative_to(a)).read_bytes()
    s=parse(gzip.decompress((a/"modules"/"ward_gate-test"/"module.schem").read_bytes()))["Schematic"]
    assert (s["Width"],s["Length"],s["DataVersion"])==(13,7,5023)
    assert s["Blocks"]["Palette"][BLOCK_PALETTE[PALETTE_ROLES[GATE]]]==GATE
    for v in ("top","front","side"):
        raw=(a/"modules"/"ward_gate-test"/(v+".png")).read_bytes()
        assert raw.startswith(b"\x89PNG") and struct.unpack(">I",raw[16:20])[0]>0
    with pytest.raises(ValueError):export_modules(d,l,a)

def test_frame_rejects_overlapping_front_back_columns():
    d,l=catalog();v=resolve_variant(d,l,"timber_frame-test")
    v["parameters"].update(depth=5,column_width=3,bay_width=5)
    with pytest.raises(ValueError):compile_module(v)


def test_front_projection_sees_south_entrance_side_of_fixture():
    from changan_engine.voxel import VoxelScene
    s=VoxelScene.empty(3,2,3)
    s.put(1,1,0,WOOD);s.put(1,1,2,TILE)
    assert project_view(s,"front")[2][1]==TILE

def test_gallery_rejects_mutation_and_mixed_binding():
    d,l=catalog();items=[compile_module(resolve_variant(d,l,v["id"])) for v in d["variants"]]
    items[0].scene.put(0,0,0,AIR)
    with pytest.raises(ValueError):build_gallery(items)
    items[0]=compile_module(resolve_variant(d,l,d["variants"][0]["id"]))
    v=resolve_variant(d,l,"roof-test");v["catalog_sha256"]="1"*64
    items[3]=compile_module(v)
    with pytest.raises(ValueError):build_gallery(items)

def test_incompatible_wall_gate_is_rejected():
    d,l=catalog();v=resolve_variant(d,l,"ward_wall-test")
    v["parameters"]["height"]=16
    with pytest.raises(ValueError):compose_wall_gate(compile_module(v),module("ward_gate"))
