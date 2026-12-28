"""Export this exact closed Paper 26.3 P3 fixture as a separate vanilla save.
The original server world is never changed. Fail closed on unknown settings.
"""
import argparse
import gzip
import hashlib
from pathlib import Path
import shutil
import struct
from verify_anvil import parse

def nbt_string(value):
    b=value.encode("utf-8")
    return struct.pack(">H",len(b))+b

def export(src, dst, level_name="Changan P3 Synthetic 26.3"):
    src,dst=src.resolve(),dst.resolve()
    if src==dst or dst.exists() or src in dst.parents or dst in src.parents:
        raise ValueError("Destination must be new and separate from source")
    raw=gzip.decompress((src/"level.dat").read_bytes())
    data=parse(raw)["Data"]
    assert data["DataVersion"]==5023 and data["LevelName"]=="changan-fixture"
    assert data["DataPacks"]["Enabled"]==["vanilla","paper"]
    assert data["spawn"]["pos"]==[128,69,128]
    generation=src/"dimensions/minecraft/overworld/data/minecraft/world_gen_settings.dat"
    worldgen=parse(gzip.decompress(generation.read_bytes()))
    assert worldgen["DataVersion"]==5023
    assert worldgen["data"]["dimensions"]["minecraft:overworld"]["generator"]["type"]=="minecraft:flat"
    old_name=b"\x08"+nbt_string("LevelName")+nbt_string("changan-fixture")
    new_name=b"\x08"+nbt_string("LevelName")+nbt_string(level_name)
    old_packs=b"\x09"+nbt_string("Enabled")+b"\x08"+struct.pack(">i",2)+nbt_string("vanilla")+nbt_string("paper")
    new_packs=b"\x09"+nbt_string("Enabled")+b"\x08"+struct.pack(">i",1)+nbt_string("vanilla")
    assert raw.count(old_name)==1 and raw.count(old_packs)==1
    converted=raw.replace(old_name,new_name).replace(old_packs,new_packs)
    changed=parse(converted)["Data"]
    assert changed["DataPacks"]["Enabled"]==["vanilla"] and changed["LevelName"]==level_name
    dst.mkdir()
    for rel in ("dimensions","data","datapacks"):
        if (src/rel).exists():
            shutil.copytree(src/rel,dst/rel)
    (dst/"level.dat").write_bytes(gzip.compress(converted,mtime=0))
    root_settings=dst/"data/minecraft/world_gen_settings.dat"
    root_settings.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(generation,root_settings)
    for p in (dst/"dimensions").rglob("*.mca"):
        assert hashlib.sha256(p.read_bytes()).digest()==hashlib.sha256((src/p.relative_to(dst)).read_bytes()).digest()
    assert root_settings.read_bytes()==generation.read_bytes()
    print("VANILLA_EXPORT_OK",dst)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("destination",type=Path)
    a=p.parse_args()
    export(a.source,a.destination)
