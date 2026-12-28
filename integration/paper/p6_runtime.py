"""P6 acceptance of actual P5 proposals in a newly prepared local Paper world."""
from pathlib import Path
import argparse
import hashlib
import json
from p4_runtime import prepare,run
from changan_engine.incremental import verify_manifest,assemble
from verify_anvil import verify
from export_vanilla import export

def main():
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("first",type=Path)
    p.add_argument("second",type=Path)
    p.add_argument("vanilla",type=Path)
    a=p.parse_args()
    root=a.root.resolve()
    if root.name!="changan-test-p6" or (root/"changan-fixture").exists() or (root/"p3-fixture").exists():
        raise ValueError("Require fresh dedicated P6 test runtime")
    if a.vanilla.exists(): raise ValueError("Require new vanilla destination")
    expected={"paper-26.3-278.jar":("sha256","4f241ca112ac83c862ef6ccb06fa9b6f89a2e65a3ca20d0d3e0ab90815683a80"),"plugins/worldedit-bukkit-7.4.6.jar":("sha512","1fe3975132857093f971fed9efc601299bfa76fa7885f52a542fee41e7a0165ca9cb3cbcf5ae244474887d774d650b0db6f8f79aa80f98b245dea44f1c1b4152")}
    for name,(alg,want) in expected.items():
        if hashlib.new(alg,(root/name).read_bytes()).hexdigest()!=want: raise ValueError("Unexpected pinned dependency")
    _,b=verify_manifest(a.first)
    _,d=verify_manifest(a.second)
    assert b["size"]==d["size"]=={"x":256,"y":32,"z":256}
    assert b["data_version"]==d["data_version"]==5023
    assert b["tile_size"]==d["tile_size"]==64
    dirty=[i for i,(old,new) in enumerate(zip(b["tiles"],d["tiles"])) if old["sha256"]!=new["sha256"]]
    assert dirty==[0,1,4,5]
    prepare(root,a.first)
    assert run(root,"negative")==[]
    imported=run(root,"import")
    assert len(imported)==16
    base_result=verify(root)
    assert base_result["mismatches"]==0
    prepare(root,a.second,dirty)
    changed=run(root,"delta")
    assert changed==["0,0","64,0","0,64","64,64"]
    assert run(root,"verify")==[]
    final_result=verify(root)
    assert final_result["mismatches"]==0
    export(root/"changan-fixture",a.vanilla,"Changan M0 P6 Synthetic 26.3")
    vanilla_result=verify(root,a.vanilla)
    assert vanilla_result["mismatches"]==0
    report={"classification":"D_SYNTHETIC_FIXTURE","baseline_imported":len(imported),
            "delta_imported":changed,"first_voxel_sha256":assemble(a.first).sha256(),
            "second_voxel_sha256":assemble(a.second).sha256(),
            "baseline_disk":base_result,"delta_disk_after_restart":final_result,"vanilla_disk":vanilla_result}
    (root/"p6-runtime-result.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
