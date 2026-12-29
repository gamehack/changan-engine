"""M2.2 engineering-only procedural modules. No historical dimensions or layout.

x is east/right, z is south/front, y is up. All module origins are local;
y=0 is floor/foundation, heights are blocks above it. Orientation/geometry
are deliberately synthetic. No historical reference card is a compile input.
"""
from __future__ import annotations

from dataclasses import dataclass
from copy import deepcopy
import re
from .architecture import SYNTHETIC, RULES, _parameters
from .history import check, keys, identifier
from .voxel import VoxelScene, AIR, SOIL, WALL, GATE, WOOD, TILE, STONE
from .incremental import canonical, digest

@dataclass(frozen=True)
class Module:
    scene: VoxelScene
    manifest: dict

def _result(scene,fields):
    return Module(scene,{"schema":"changan-procedural-module-v1","classification":SYNTHETIC,
        "historical_ready":False,"publishable_geometry":False,"coordinates":"local x-right y-up z-front",
        **fields,"dimensions":[scene.width,scene.height,scene.length],
        "voxel_sha256":scene.sha256(),"histogram":scene.histogram()})

def _record(v):
    keys(v,["schema","catalog_sha256","ledger_sha256","id","family","classification","parameters"])
    check(v["schema"]=="changan-architecture-parameters-v1" and v["classification"]==SYNTHETIC,
          "Only synthetic engineering records")
    identifier(v["id"])
    for k in ("catalog_sha256","ledger_sha256"):
        check(type(v[k]) is str and bool(re.fullmatch(r"[0-9a-f]{64}",v[k])),"Invalid binding digest")
    f=v["family"]
    check(type(f) is str and f in RULES,"Unknown family")
    _parameters(f,v["parameters"])
    return f,v["parameters"]

def _floor(s):
    s.fill(0,s.width,0,1,0,s.length,STONE)

def _roof(s,x0,x1,z0,z1,eave,pitch,shape):
    """Length along x; rise from both z eaves. Hip-gable is simplified:
    the lower end planes rise along x, upper central ridge stays gabled.
    Every column carries a two-block maximum solid stepped skin."""
    length,span=x1-x0,z1-z0
    for z in range(z0,z1):
        for x in range(x0,x1):
            run=min(z-z0,z1-1-z)
            if shape=="hip_gable":
                end=min(x-x0,x1-1-x)
                run=min(run,end+max(1,span//4))
            rise=(run*pitch+50)//100
            y=eave+rise
            s.put(x,y,z,TILE)
            if rise and y>eave:
                s.put(x,y-1,z,TILE)

def _courtyard(p):
    w,d,t=p["width"],p["depth"],p["wall_thickness"]
    hw,hd=p["hall_width"],p["hall_depth"]
    s=VoxelScene.empty(w,16,d);_floor(s)
    for a,b,c,e in ((0,w,0,t),(0,w,d-t,d),(0,t,t,d-t),(w-t,w,t,d-t)):
        s.fill(a,b,1,4,c,e,WALL)
    middle=w//2
    s.fill(middle-1,middle+2,1,4,d-t,d,AIR)
    # Derived hall engineering dimensions, not an unvalidated join of presets.
    x0=(w-hw)//2; x1=x0+hw
    z0=t+2;z1=z0+hd
    for x in sorted({x0,x1-1,x0+hw//4,x1-1-hw//4}):
        for z in (z0,z1-1):
            s.fill(x,x+1,1,6,z,z+1,WOOD)
    for z in (z0,z1-1):
        s.fill(x0,x1,5,6,z,z+1,WOOD)
    for x in (x0,x1-1):
        s.fill(x,x+1,5,6,z0,z1,WOOD)
    # One-block eaves; separate from catalog roof variants.
    _roof(s,x0-1,x1+1,z0-1,z1+1,6,40,"gable")
    return s,{"entrance":{"x":[middle-1,middle+2],"z":[d-t,d],"clear_y":[1,4]},
              "derived_hall":{"bearing_width":hw,"bearing_depth":hd,"eave_overhang":1,"pitch_percent":40,"column_height":4,
                              "origin":[x0,1,z0],"roof_axis":"x","source":"courtyard engineering fixture only"}}

def _wall(p):
    s=VoxelScene.empty(p["length"],p["height"]+1,p["thickness"]);_floor(s)
    s.fill(0,s.width,1,s.height,0,s.length,SOIL if p["material"]=="earth" else WALL)
    return s,{"join_faces":["x=0","x=width"],"material_proxy": "minecraft:dirt" if p["material"]=="earth" else "minecraft:stone_bricks"}

def _gate(p):
    w,d,h=p["width"],p["depth"],p["height"]
    a=(w-p["opening_width"])//2;b=a+p["opening_width"]
    s=VoxelScene.empty(w,h+1,d);_floor(s)
    s.fill(0,w,1,h+1,0,d,GATE)
    s.fill(a,b,1,p["opening_height"]+1,0,d,AIR)
    s.fill(0,w,h,h+1,0,d,TILE)
    # inset decorative beam above clear opening, never crosses it.
    if p["opening_height"]+2<h:
        s.fill(0,w,h-1,h,0,1,WOOD)
        s.fill(0,w,h-1,h,d-1,d,WOOD)
    return s,{"opening":{"x":[a,b],"z":[0,d],"clear_y":[1,p["opening_height"]+1]},
              "join_faces":["x=0","x=width"]}

def _roof_module(p):
    w=p["length"];over=p["eave_overhang"];d=p["span"]+2*over
    s=VoxelScene.empty(w,6+((d//2)*p["pitch_percent"]+50)//100,d);_floor(s)
    # support specimen: only bearing edge columns; not a historic timber calculation.
    for x in (0,w-1):
        for z in (over,d-over-1):
            s.fill(x,x+1,1,5,z,z+1,WOOD)
    for z in (over,d-over-1):s.fill(0,w,4,5,z,z+1,WOOD)
    _roof(s,0,w,0,d,5,p["pitch_percent"],p["shape"])
    return s,{"bearing_span":p["span"],"envelope_depth":d,"length_includes_end_edges":True,"roof_axis":"x",
              "profile":"stepped gable" if p["shape"]=="gable" else "simplified hip-gable specimen"}

def _frame(p):
    w=p["bays"]*p["bay_width"]+p["column_width"];d=p["depth"]
    c=p["column_width"];h=p["column_height"]
    check(d>=2*c+2,"Frame requires clearance between front and rear column lines")
    s=VoxelScene.empty(w,h+2,d);_floor(s)
    for x in range(0,w-c+1,p["bay_width"]):
        for z in (0,d-c):s.fill(x,x+c,1,h+2,z,z+c,WOOD)
        s.fill(x,x+c,h+1,h+2,0,d,WOOD)
    for z in (0,d-c):s.fill(0,w,h+1,h+2,z,z+c,WOOD)
    return s,{"bearing_width":w,"bearing_depth":d,"beam_y":h+1,"bays_along":"x","roof_included":False}

_RENDER={"courtyard":_courtyard,"ward_wall":_wall,"ward_gate":_gate,"roof":_roof_module,"timber_frame":_frame}

def compile_module(v):
    f,p=_record(v);s,interface=_RENDER[f](p)
    return _result(s,{"id":v["id"],"family":f,"catalog_sha256":v["catalog_sha256"],
                       "ledger_sha256":v["ledger_sha256"],"parameter_sha256":digest(canonical(v)),
                       "parameters":deepcopy(p),"interface":interface})

def _verified(m):
    check(isinstance(m,Module) and m.manifest["classification"]==SYNTHETIC
        and m.manifest["historical_ready"] is False and m.manifest["publishable_geometry"] is False
        and m.scene.sha256()==m.manifest["voxel_sha256"],"Incompatible or mutated module")
    return m

def _paste(dst,src,x0,z0):
    check(0<=x0<=dst.width-src.width and 0<=z0<=dst.length-src.length and src.height<=dst.height,"Module outside fixture")
    for y in range(src.height):
        for z in range(src.length):
            i=src._index(0,y,z);j=dst._index(x0,y,z0+z)
            dst.voxels[j:j+src.width]=src.voxels[i:i+src.width]

def compose_wall_gate(w,g):
    _verified(w);_verified(g)
    check(w.manifest["family"]=="ward_wall" and g.manifest["family"]=="ward_gate","Expected wall and gate")
    for k in ("catalog_sha256","ledger_sha256"):
        check(w.manifest[k]==g.manifest[k],"Different parameter bindings")
    a,b=w.scene,g.scene
    check(a.length<=b.length and a.height<=b.height,"Wall does not fit gate interface")
    z=(b.length-a.length)//2
    s=VoxelScene.empty(2*a.width+b.width,b.height,b.length);_floor(s)
    _paste(s,a,0,z);_paste(s,b,a.width,0);_paste(s,a,a.width+b.width,z)
    return _result(s,{"id":"wall-gate-assembly","family":"assembly",
        "catalog_sha256":w.manifest["catalog_sha256"],"ledger_sha256":w.manifest["ledger_sha256"],
        "source_module_hashes":[a.sha256(),b.sha256()],
        "source_modules":[w.manifest["id"],g.manifest["id"]],
        "interface":{"join_x":[a.width,a.width+b.width],"wall_z":z,
                     "opening_x":[a.width+i for i in g.manifest["interface"]["opening"]["x"]],
                     "opening_y":g.manifest["interface"]["opening"]["clear_y"]}})

def project_view(s,view):
    """Opaque orthographic nearest visible voxel. Front views from the south (z=length-1),
    side from x=0; the vertical image axis is top to bottom."""
    if view=="top":
        w,h=s.width,s.length
        rays=lambda u,v: (s.get(u,y,v) for y in range(s.height-1,-1,-1))
    elif view=="front":
        w,h=s.width,s.height
        rays=lambda u,v: (s.get(u,s.height-1-v,z) for z in range(s.length-1,-1,-1))
    elif view=="side":
        w,h=s.length,s.height
        rays=lambda u,v: (s.get(x,s.height-1-v,u) for x in range(s.width))
    else:raise ValueError("Unknown projection")
    return w,h,bytes(next((i for i in rays(x,y) if i!=AIR),AIR) for y in range(h) for x in range(w))

def build_gallery(modules):
    mods=sorted((_verified(m) for m in modules),key=lambda m:(m.manifest["family"],m.manifest["id"]))
    check(5<=len(mods)<=10 and len({m.manifest["id"] for m in mods})==len(mods),"Choose 5-10 distinct bounded modules")
    check({m.manifest["family"] for m in mods}==set(RULES),"Five families required")
    for k in ("catalog_sha256","ledger_sha256"):
        check(len({m.manifest[k] for m in mods})==1,"Mixed parameter binding")
    s=VoxelScene.empty(256,32,256);_floor(s);placement=[]
    for i,m in enumerate(mods):
        check(max(m.scene.width,m.scene.length)<=56 and m.scene.height<=32,"Gallery module exceeds slot; do not silently crop")
        x=4+(i%4)*64;z=4+(i//4)*64
        _paste(s,m.scene,x,z)
        placement.append({"id":m.manifest["id"],"x":x,"z":z,"dimensions":m.manifest["dimensions"],"sha256":m.scene.sha256()})
    wall=next((m for m in mods if m.manifest["family"]=="ward_wall" and m.manifest["parameters"]["material"]=="earth"),
              next(m for m in mods if m.manifest["family"]=="ward_wall"))
    gate=next(m for m in mods if m.manifest["family"]=="ward_gate")
    a=compose_wall_gate(wall,gate)
    check(a.scene.width<=248 and a.scene.length<=56,"Assembly exceeds dedicated row")
    _paste(s,a.scene,4,196)
    placement.append({"id":a.manifest["id"],"x":4,"z":196,"dimensions":a.manifest["dimensions"],"sha256":a.scene.sha256()})
    return _result(s,{"id":"architecture-gallery","family":"gallery","catalog_sha256":mods[0].manifest["catalog_sha256"],
                     "ledger_sha256":mods[0].manifest["ledger_sha256"],"placements":placement,
                     "assembly":a.manifest,"spawn":[128,1,128]})


def save_view(scene,name,path,scale=5):
    import struct,zlib
    from .preview import COLORS,_chunk
    check(type(scale) is int and 1<=scale<=8,"Invalid preview scale")
    w,h,data=project_view(scene,name)
    rows=bytearray()
    for y in range(h):
        row=b"\x00"+b"".join(bytes(COLORS[i])*scale for i in data[y*w:(y+1)*w])
        rows.extend(row*scale)
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+_chunk(b"IHDR",struct.pack(">2I5B",w*scale,h*scale,8,2,0,0,0))
                     +_chunk(b"IDAT",zlib.compress(rows,6))+_chunk(b"IEND",b""))

def export_modules(catalog,ledger,output):
    from pathlib import Path
    import tempfile,os
    from .architecture import validate_catalog,resolve_variant
    from .schematic import save_schematic,BLOCK_PALETTE
    from .voxel import PALETTE_ROLES
    a=validate_catalog(catalog,ledger)
    modules=[compile_module(resolve_variant(catalog,ledger,v["id"])) for v in catalog["variants"]]
    gal=build_gallery(modules)
    byid={m.manifest["id"]:m for m in modules}
    w,g=gal.manifest["assembly"]["source_modules"]
    assembly=compose_wall_gate(byid[w],byid[g])
    output=Path(output).resolve();check(not output.exists(),"Choose new output")
    output.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix="."+output.name+".incomplete-",dir=output.parent))
    def save_json(p,v):p.write_bytes(canonical(v)+b"\n")
    manifests=[]
    for m in sorted(modules+[assembly],key=lambda m:m.manifest["id"]):
        folder=stage/"modules"/m.manifest["id"];folder.mkdir(parents=True)
        save_schematic(m.scene,folder/"module.schem",5023,m.manifest["id"]+" D_SYNTHETIC_FIXTURE")
        save_json(folder/"manifest.json",m.manifest)
        for view in ("top","front","side"):save_view(m.scene,view,folder/(view+".png"))
        manifests.append(m.manifest)
    for view in ("top","front","side"):save_view(gal.scene,view,stage/("gallery-"+view+".png"),3)
    fixture=stage/"paper-fixture"; tiles=fixture/"tiles"; tiles.mkdir(parents=True)
    (fixture/"expected.bin").write_bytes(gal.scene.voxels)
    (fixture/"palette.txt").write_bytes(("\n".join(BLOCK_PALETTE[k] for k in PALETTE_ROLES)+"\n").encode("ascii"))
    for z in range(0,256,64):
        for x in range(0,256,64):
            save_schematic(gal.scene.extract(x,z,64,64),tiles/f"tile_x{x:04}_z{z:04}.schem",5023,
                           f"M2.2 synthetic gallery {x},{z}")
    report={"schema":"changan-module-export-v1","classification":SYNTHETIC,
            "historical_ready":False,"publishable_geometry":False,"catalog_sha256":a["catalog_sha256"],
            "ledger_sha256":a["ledger_sha256"],"module_count":len(modules),"assembly_count":1,
            "modules":manifests,"gallery":gal.manifest,
            "artifacts":{p.relative_to(stage).as_posix():{"bytes":p.stat().st_size,"sha256":digest(p.read_bytes())}
                         for p in sorted(stage.rglob("*")) if p.is_file()}}
    save_json(stage/"manifest.json",report)
    check(not output.exists(),"Output appeared")
    os.rename(stage,output)
    return report

def main():
    import argparse,json
    from pathlib import Path
    from .history import strict_load
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalog",type=Path,required=True);p.add_argument("--ledger",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    r=export_modules(strict_load(a.catalog),strict_load(a.ledger),a.output)
    print(json.dumps({k:r[k] for k in ("module_count","assembly_count","classification","historical_ready","publishable_geometry")},indent=2))
if __name__=="__main__":main()

