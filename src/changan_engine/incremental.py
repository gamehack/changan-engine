"""P4 tile-only incremental compiler with fail-closed artifact reuse.

A successful publication is an atomic directory rename. Interrupted staging
directories are never treated as complete and can be inspected/retried; an
existing verified output is a no-op. Dense assembly is a verification helper,
not part of the normal build path.
"""
from __future__ import annotations
from dataclasses import asdict
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

from .model import CitySpec, read_spec, save_spec
from .voxel import VoxelScene, build_tile, intersects
from .schematic import save_schematic

SCHEMA="changan-tiled-manifest-v1"

def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def canonical(value) -> bytes:
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")

def renderer_digest() -> str:
    # Cross-platform identity; changing grammar, substrate or adapter
    # automatically invalidates reuse even if a developer forgets a version bump.
    p=Path(__file__).parent
    return digest(canonical({n:digest((p/n).read_bytes().replace(b"\r\n",b"\n"))
                             for n in ("model.py","voxel.py","schematic.py","incremental.py")}))

def tile_layout(spec, tile_size):
    if tile_size<16 or tile_size>256 or tile_size%16:
        raise ValueError("tile_size must be 16..256 and a multiple of 16")
    for z in range(0,spec.length,tile_size):
        for x in range(0,spec.width,tile_size):
            yield x,z,min(tile_size,spec.width-x),min(tile_size,spec.length-z)

def dependency(spec,x,z,w,l,data_version,renderer):
    # All global geometry/terrain parameters invalidate all tiles. Only
    # ordered compounds intersecting a tile participate in its local key.
    glob=spec.to_dict()
    del glob["courtyards"]
    local=[asdict(c) for c in spec.courtyards if intersects(c,x,z,x+w,z+l)]
    return digest(canonical({"global":glob,"local":local,"bounds":[x,z,w,l],
                             "data_version":data_version,"renderer":renderer}))

def tile_record(spec,x,z,w,l,data_version,renderer):
    stem=f"tiles/tile_x{x:04d}_z{z:04d}"
    return {"x":x,"z":z,"width":w,"length":l,"raw":stem+".bin","schem":stem+".schem",
            "dependency":dependency(spec,x,z,w,l,data_version,renderer)}

def checked_file(root,relative):
    p=(root/relative).resolve()
    if root.resolve() not in p.parents or not p.is_file():
        raise ValueError("Missing or unsafe artifact: "+str(relative))
    return p

def verify_manifest(root):
    root=Path(root).resolve()
    try:
        m=json.loads((root/"manifest.json").read_text(encoding="utf-8"))
        if m.get("schema")!=SCHEMA:
            raise ValueError("Unsupported baseline manifest schema")
        spec=read_spec(checked_file(root,"city.json"))
        if digest((root/"city.json").read_bytes())!=m["spec_sha256"]:
            raise ValueError("Spec digest mismatch")
        if m["size"]!={"x":spec.width,"y":spec.height,"z":spec.length}:
            raise ValueError("Manifest size mismatch")
        if type(m["data_version"]) is not int or m["data_version"]<=0:
            raise ValueError("Invalid DataVersion")
        layout=list(tile_layout(spec,m["tile_size"]))
        if len(layout)!=len(m["tiles"]):
            raise ValueError("Tile count mismatch")
        for bounds,record in zip(layout,m["tiles"]):
            expected=tile_record(spec,*bounds,m["data_version"],m["renderer"])
            if any(record.get(k)!=v for k,v in expected.items()):
                raise ValueError("Tile metadata or dependency mismatch")
            raw=checked_file(root,record["raw"]).read_bytes()
            if len(raw)!=record["width"]*record["length"]*spec.height or digest(raw)!=record["sha256"]:
                raise ValueError("Raw tile digest mismatch: "+record["raw"])
            if digest(checked_file(root,record["schem"]).read_bytes())!=record["schem_sha256"]:
                raise ValueError("Schematic digest mismatch: "+record["schem"])
        return spec,m
    except (KeyError,TypeError,OSError,AttributeError) as exc:
        raise ValueError("Invalid tiled baseline manifest") from exc

def build_tiled(spec:CitySpec,output:Path,data_version:int,tile_size:int=64,baseline:Path|None=None):
    spec.validate()
    if type(data_version) is not int or data_version<=0:
        raise ValueError("Invalid DataVersion")
    output=Path(output).resolve()
    renderer=renderer_digest()
    layout=list(tile_layout(spec,tile_size))
    if output.exists():
        prior,m=verify_manifest(output)
        if (prior!=spec or m["data_version"]!=data_version or m["tile_size"]!=tile_size or m["renderer"]!=renderer):
            raise ValueError("Existing output differs; choose a new output directory")
        return {"manifest":m,"built_tiles":0,"reused_tiles":len(layout),"existing":True}
    cache={}
    if baseline is not None:
        baseline=Path(baseline).resolve()
        _,old=verify_manifest(baseline)
        cache={(t["x"],t["z"]):t for t in old["tiles"]}
    output.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix="."+output.name+".incomplete-",dir=output.parent))
    (stage/"tiles").mkdir()
    save_spec(spec,stage/"city.json")
    tiles=[]
    built=reused=0
    for bounds in layout:
        x,z,w,l=bounds
        t=tile_record(spec,*bounds,data_version,renderer)
        old=cache.get((x,z))
        if old is not None and all(old.get(k)==v for k,v in t.items()):
            for key,hash_key in (("raw","sha256"),("schem","schem_sha256")):
                shutil.copyfile(checked_file(baseline,old[key]),stage/t[key])
                if digest((stage/t[key]).read_bytes())!=old[hash_key]:
                    raise ValueError("Baseline changed while copying")
                t[hash_key]=old[hash_key]
            reused+=1
        else:
            part=build_tile(spec,x,z,w,l)
            (stage/t["raw"]).write_bytes(part.voxels)
            save_schematic(part,stage/t["schem"],data_version,Path(t["schem"]).stem)
            t["sha256"]=part.sha256()
            t["schem_sha256"]=digest((stage/t["schem"]).read_bytes())
            built+=1
        tiles.append(t)
    m={"schema":SCHEMA,"classification":spec.classification,"renderer":renderer,
       "data_version":data_version,"tile_size":tile_size,"size":{"x":spec.width,"y":spec.height,"z":spec.length},
       "spec_sha256":digest((stage/"city.json").read_bytes()),"tiles":tiles}
    (stage/"manifest.json").write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
    verify_manifest(stage)
    if output.exists():
        raise ValueError("Output appeared during compilation; staging preserved")
    os.rename(stage,output)
    return {"manifest":m,"built_tiles":built,"reused_tiles":reused,"existing":False}

def assemble(root):
    """Dense QA reconstruction only, used for byte-for-byte cold comparison."""
    root=Path(root).resolve()
    spec,m=verify_manifest(root)
    scene=VoxelScene.empty(spec.width,spec.height,spec.length)
    for t in m["tiles"]:
        raw=(root/t["raw"]).read_bytes()
        w,l=t["width"],t["length"]
        for y in range(spec.height):
            for z in range(l):
                a=y*w*l+z*w
                b=y*spec.width*spec.length+(t["z"]+z)*spec.width+t["x"]
                scene.voxels[b:b+w]=raw[a:a+w]
    return scene

def main():
    p=argparse.ArgumentParser(description="Compile synthetic fixture into independent tiles")
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--spec",type=Path)
    p.add_argument("--baseline",type=Path)
    p.add_argument("--data-version",type=int,required=True)
    p.add_argument("--tile-size",type=int,default=64)
    a=p.parse_args()
    r=build_tiled(read_spec(a.spec) if a.spec else CitySpec(),a.output,a.data_version,a.tile_size,a.baseline)
    print(json.dumps({k:v for k,v in r.items() if k!="manifest"},indent=2))
if __name__=="__main__":
    main()
