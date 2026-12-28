"""Apply a P4 baseline and then ONLY the changed tiles to a fresh isolated
Paper fixture. Verify the complete world against the new deterministic
compiler both in server and after restart/on-disk. Never run on production."""
from pathlib import Path
import argparse
import json
import shutil
import subprocess
import sys
from changan_engine.incremental import assemble,verify_manifest
from changan_engine.voxel import PALETTE_ROLES
from changan_engine.schematic import BLOCK_PALETTE
from verify_anvil import verify

def prepare(root,source,dirty=None):
    fixture=root/"p3-fixture"
    expected=assemble(source)
    assert (expected.width,expected.height,expected.length)==(256,32,256)
    (fixture/"tiles").mkdir(parents=True,exist_ok=True)
    _,m=verify_manifest(source)
    for t in m["tiles"]:
        shutil.copyfile(source/t["schem"],fixture/t["schem"])
    (fixture/"expected.bin").write_bytes(expected.voxels)
    (fixture/"palette.txt").write_text("\n".join(BLOCK_PALETTE[r] for r in PALETTE_ROLES)+"\n",encoding="ascii")
    if dirty is not None:
        (fixture/"dirty-tiles.txt").write_text("\n".join(map(str,dirty))+"\n",encoding="ascii")

def run(root,mode):
    subprocess.run([sys.executable,str(Path(__file__).with_name("acceptance.py")),str(root),"--mode",mode],check=True)
    log=(root/f"p3-{mode}.log").read_text(errors="replace")
    return [line.split("P3_TILE imported ",1)[1].strip() for line in log.splitlines() if "P3_TILE imported " in line]

def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("base",type=Path)
    p.add_argument("delta",type=Path)
    a=p.parse_args()
    root=a.root.resolve()
    if root.name!="changan-test-p4" or (root/"changan-fixture").exists() or (root/"p3-fixture").exists():
        raise ValueError("Require a fresh dedicated P4 runtime")
    _,b=verify_manifest(a.base)
    _,d=verify_manifest(a.delta)
    assert b["size"]==d["size"]=={"x":256,"y":32,"z":256}
    assert b["data_version"]==d["data_version"]==5023
    assert b["tile_size"]==d["tile_size"]==64
    dirty=[i for i,(old,new) in enumerate(zip(b["tiles"],d["tiles"])) if old["sha256"]!=new["sha256"]]
    assert dirty==[0,1,4,5]
    prepare(root,a.base)
    assert run(root,"negative")==[]
    imported=run(root,"import")
    assert len(imported)==16
    base_result=verify(root)
    assert base_result["mismatches"]==0
    prepare(root,a.delta,dirty)
    changed=run(root,"delta")
    assert changed==["0,0","64,0","0,64","64,64"]
    assert run(root,"verify")==[]
    final_result=verify(root)
    assert final_result["mismatches"]==0
    report={"baseline_imported":len(imported),"delta_imported":changed,"baseline_disk":base_result,"delta_disk_after_restart":final_result}
    (root/"p4-runtime-result.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
