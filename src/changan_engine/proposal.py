"""P5 bounded, evidence-aware proposal gateway. Untrusted JSON is data only.

The trusted evidence registry is supplied separately by the operator. A digest
binds a proposal to its exact snapshot; it is not a signature or proof of truth.
Only synthetic fixtures are allowed, with one narrowly typed geometry edit.
"""
from __future__ import annotations
import argparse
from dataclasses import replace
import json
import os
from pathlib import Path
import struct
import tempfile
import zlib

from .incremental import assemble, build_tiled, canonical, digest
from .model import CitySpec, read_spec, save_spec
from .preview import COLORS, _chunk, save_topdown
from .voxel import TILE, build_scene

CLASSIFICATION = "D_SYNTHETIC_FIXTURE"
MAX_JSON_BYTES = 128 * 1024
MAX_VOXELS = 32 * 1024 * 1024
TARGET_RISE = (7, 8)


def strict_json(raw: str) -> dict:
    if len(raw.encode("utf-8")) > MAX_JSON_BYTES:
        raise ValueError("JSON exceeds input limit")
    def pairs(entries):
        result = {}
        for key,value in entries:
            if key in result:
                raise ValueError("Duplicate JSON key: " + key)
            result[key] = value
        return result
    def reject(value):
        raise ValueError("Non-finite JSON value: " + value)
    try:
        result = json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)
    except (RecursionError, UnicodeError) as exc:
        raise ValueError("Invalid JSON encoding or nesting") from exc
    if type(result) is not dict:
        raise ValueError("JSON object required")
    return result


def _keys(obj, expected):
    if type(obj) is not dict or set(obj) != set(expected):
        raise ValueError("Unknown or missing fields")


def _text(value):
    if type(value) is not str or not value.strip() or len(value) > 256:
        raise ValueError("Invalid evidence text")


def _integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError("Integer outside permitted range")


def validate_proposal(base: CitySpec, evidence: dict, proposal: dict) -> CitySpec:
    base.validate()
    if base.width * base.height * base.length > MAX_VOXELS:
        raise ValueError("P5 dense preview/QA budget exceeded")
    _keys(evidence, ("schema","classification","records"))
    _keys(proposal, ("schema","classification","base_sha256","evidence_sha256","change"))
    if evidence["schema"] != "changan-evidence-v1" or proposal["schema"] != "changan-proposal-v1":
        raise ValueError("Unknown schema")
    if evidence["classification"] != CLASSIFICATION or proposal["classification"] != CLASSIFICATION:
        raise ValueError("Synthetic evidence only")
    if proposal["base_sha256"] != digest(canonical(base.to_dict())):
        raise ValueError("Stale base")
    if proposal["evidence_sha256"] != digest(canonical(evidence)):
        raise ValueError("Stale evidence")
    records=evidence["records"]
    if type(records) is not list or not 1 <= len(records) <= 128:
        raise ValueError("Evidence registry must contain 1..128 records")
    seen=set()
    relevant=[]
    change=proposal["change"]
    _keys(change, ("op","target","value","evidence_ids"))
    if change["op"] != "set_roof_pitch":
        raise ValueError("Operator not allowlisted")
    target,value,refs=change["target"],change["value"],change["evidence_ids"]
    _integer(target,0,len(base.courtyards)-1)
    _integer(value,20,80)
    if type(refs) is not list or not refs or len(refs)>128:
        raise ValueError("Evidence citations required")
    for ref in refs: _text(ref)
    if len(set(refs)) != len(refs):
        raise ValueError("Duplicate evidence citation")
    for entry in records:
        _keys(entry,("id","source","page","epoch","grade","target","parameter","unit","min","max"))
        for key in ("id","source","page"): _text(entry[key])
        if entry["id"] in seen:
            raise ValueError("Duplicate registry ID")
        seen.add(entry["id"])
        if (entry["epoch"],entry["grade"],entry["parameter"],entry["unit"]) != ("synthetic","D","roof_pitch_percent","percent"):
            raise ValueError("Evidence scope, grade, parameter or unit mismatch")
        _integer(entry["target"],0,len(base.courtyards)-1)
        _integer(entry["min"],20,80)
        _integer(entry["max"],entry["min"],80)
        if entry["target"] == target: relevant.append(entry)
    if set(refs) != {row["id"] for row in relevant}:
        raise ValueError("Must cite all relevant registry records, not cherry-pick")
    lo=max(row["min"] for row in relevant)
    hi=min(row["max"] for row in relevant)
    if lo>hi:
        raise ValueError("Conflicting evidence; no intersection")
    if not lo<=value<=hi:
        raise ValueError("Value unsupported by evidence intersection")
    if value==base.courtyards[target].roof_pitch_percent:
        raise ValueError("No-op proposal")
    compounds=list(base.courtyards)
    compounds[target]=replace(compounds[target],roof_pitch_percent=value)
    result=replace(base,courtyards=tuple(compounds))
    result.validate()
    return result


def inspect_roof(scene, spec, target: int) -> dict:
    """Measure main hall geometry from actual compiled voxels, not AI rating."""
    c=spec.courtyards[target]
    x0=c.center_x-c.width//2+9
    x1=c.center_x+c.width//2-9
    z=c.center_z-c.depth//2+9
    heights=[]
    for x in range(x0,x1):
        levels=[y for y in range(scene.height) if scene.get(x,y,z)==TILE]
        if len(levels)!=1:
            raise ValueError("Main hall cross-section must contain exactly one roof tile per column")
        heights.append(levels[0])
    rise=max(heights)-min(heights)
    return {"target":target,"section_z":z,"x0":x0,"x1_exclusive":x1,
            "eave_y":min(heights),"ridge_y":max(heights),"rise_blocks":rise,
            "target_rise_blocks":list(TARGET_RISE),"within_target":TARGET_RISE[0]<=rise<=TARGET_RISE[1],
            "profile":heights,"symmetric":heights==heights[::-1]}


def save_elevation(scene, path: Path, axis: str, scale: int=2) -> None:
    """Orthographic material projection; south/east camera, no perspective."""
    if axis not in ("south","east"):
        raise ValueError("Unknown projection")
    w=scene.width if axis=="south" else scene.length
    depth=scene.length if axis=="south" else scene.width
    rows=bytearray()
    for y in range(scene.height-1,-1,-1):
        row=bytearray()
        for u in range(w):
            role=0
            for v in range(depth-1,-1,-1):
                role=scene.get(u,y,v) if axis=="south" else scene.get(v,y,u)
                if role: break
            row+=bytes(COLORS[role])*scale
        rows+=(b"\0"+row)*scale
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+
        _chunk(b"IHDR",struct.pack(">2I5B",w*scale,scene.height*scale,8,2,0,0,0))+
        _chunk(b"IDAT",zlib.compress(bytes(rows),6))+_chunk(b"IEND",b""))


def _write_json(path, obj):
    path.write_bytes(canonical(obj)+b"\n")


def compile_proposal(base: CitySpec, evidence: dict, proposal: dict, output: Path, baseline: Path|None=None):
    result=validate_proposal(base,evidence,proposal)
    output=Path(output).resolve()
    if output.exists():
        raise ValueError("Choose a new output directory")
    output.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix="."+output.name+".incomplete-",dir=output.parent))
    save_spec(base,stage/"base.json")
    _write_json(stage/"evidence.json",evidence)
    _write_json(stage/"proposal.json",proposal)
    compiled=build_tiled(result,stage/"tileset",5023,baseline=baseline)
    scene=assemble(stage/"tileset")
    if scene.voxels != build_scene(result).voxels:
        raise ValueError("Compiled geometry differs from dense reference")
    roof=inspect_roof(scene,result,proposal["change"]["target"])
    if not roof["symmetric"]:
        raise ValueError("Asymmetric main hall roof")
    save_topdown(scene,stage/"top.png")
    # Crop to the edited compound, so a front city wall cannot hide its facade.
    c=result.courtyards[proposal["change"]["target"]]
    local=scene.extract(c.center_x-c.width//2,c.center_z-c.depth//2,c.width,c.depth)
    for axis in ("south","east"): save_elevation(local,stage/(axis+".png"),axis,4)
    artifacts={p.relative_to(stage).as_posix():digest(p.read_bytes()) for p in sorted(stage.rglob("*")) if p.is_file()}
    report={"schema":"changan-feedback-v1","classification":CLASSIFICATION,
            "roof":roof,"voxel_sha256":scene.sha256(),"built_tiles":compiled["built_tiles"],
            "reused_tiles":compiled["reused_tiles"],"artifact_sha256":artifacts,
            "notice":"Synthetic engineering acceptance only; not historical validation"}
    _write_json(stage/"feedback.json",report)
    if output.exists(): raise ValueError("Output appeared during compilation")
    os.rename(stage,output)
    return report


def main():
    parser=argparse.ArgumentParser(description="Validate and compile a bounded synthetic proposal offline")
    for parameter in ("base","evidence","proposal","output"):
        parser.add_argument("--"+parameter,type=Path,required=True)
    parser.add_argument("--baseline",type=Path)
    args=parser.parse_args()
    def read(path):
        if path.stat().st_size>MAX_JSON_BYTES: raise ValueError("JSON exceeds input limit")
        return strict_json(path.read_text(encoding="utf-8"))
    # The base is an operator-controlled prior compiler artifact, not model output.
    report=compile_proposal(read_spec(args.base),read(args.evidence),read(args.proposal),args.output,args.baseline)
    print(json.dumps({k:v for k,v in report.items() if k!="artifact_sha256"},ensure_ascii=False))

if __name__=="__main__": main()

