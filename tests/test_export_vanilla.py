"""Regression test: vanilla 26.3 root metadata must be present and Paper's
server-provided datapack must not be required by a standalone client."""
import gzip
from pathlib import Path
import struct
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"integration/paper"))
from export_vanilla import export, nbt_string
from verify_anvil import parse
from changan_engine.schematic import _compound,_int,_ints,_string,_tag

def test_paper_to_vanilla_metadata_export(tmp_path):
    src=tmp_path/"source"
    src.mkdir()
    enabled=_tag(9,"Enabled",b"\x08"+struct.pack(">i",2)+nbt_string("vanilla")+nbt_string("paper"))
    level=_compound("",[_compound("Data",[
        _int("DataVersion",5023),_string("LevelName","changan-fixture"),
        _compound("DataPacks",[enabled]),_compound("spawn",[_ints("pos",(128,69,128))])
    ])])
    original_level=gzip.compress(level)
    (src/"level.dat").write_bytes(original_level)
    generation=src/"dimensions/minecraft/overworld/data/minecraft/world_gen_settings.dat"
    generation.parent.mkdir(parents=True)
    data=_compound("",[_int("DataVersion",5023),_compound("data",[
        _compound("dimensions",[_compound("minecraft:overworld",[
            _compound("generator",[_string("type","minecraft:flat")])
        ])])
    ])])
    generation.write_bytes(gzip.compress(data))
    reg=src/"dimensions/minecraft/overworld/region/r.0.0.mca"
    reg.parent.mkdir()
    reg.write_bytes(b"test-region-unchanged")
    dst=tmp_path/"vanilla"
    export(src,dst)
    assert (dst/"data/minecraft/world_gen_settings.dat").read_bytes()==generation.read_bytes()
    d=parse(gzip.decompress((dst/"level.dat").read_bytes()))["Data"]
    assert d["DataPacks"]["Enabled"]==["vanilla"]
    assert d["LevelName"]=="Changan P3 Synthetic 26.3"
    assert (dst/reg.relative_to(src)).read_bytes()==reg.read_bytes()
    assert (src/"level.dat").read_bytes()==original_level
