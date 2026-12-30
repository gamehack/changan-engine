"""Generate a closed isolated 26.3 world from the WM1 sample.
Usage: python integration/west_market/export_sample.py OUTPUT_DIR TEMPLATE_WORLD.
It refuses to overwrite. Source is original procedural and world is private.
"""
import sys,gzip,json,hashlib,struct,shutil
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image
sys.path[:0]=["src","integration/paper"]
from verify_anvil import parse
from changan_engine import composition
from changan_engine.west_market import sample_scene,encode_state_chunk
from changan_engine.daming_attachment import chunks_in_region

def unpack(words,n,bits):
    i=np.arange(n,dtype=np.int64);per=64//bits;w=np.asarray(words,np.int64).view(np.uint64)
    return ((w[i//per]>>(i%per*bits).astype(np.uint64))&((1<<bits)-1)).astype(np.int32)

def generate(out,template):
    assert not out.exists(),out
    a,pal,m=sample_scene()
    assert len(pal)<256
    composition.PALETTE=pal
    # Ground y60, bedrock at -64. Preserve upper 32 literal blocks.
    v=np.zeros((384,128,128),np.uint8)
    palette=list(pal)
    for n in ("minecraft:bedrock","minecraft:stone"):
        if n not in palette:palette.append(n)
    composition.PALETTE=tuple(palette)
    v[0]=palette.index("minecraft:bedrock");v[1:124]=palette.index("minecraft:stone");v[124:156]=a
    chunks={}
    for z in range(8):
        for x in range(8):
            raw=encode_state_chunk(x,z,v[:,z*16:z*16+16,x*16:x*16+16],palette)
            h=hashlib.sha256(raw).hexdigest();chunks[x,z]=(h,h,raw)
    rel=Path("dimensions/minecraft/overworld/region")
    hashes=composition.write_chunk_regions(chunks,out/rel)
    count=0;checks=0;names=set()
    for file in (out/rel).glob("*.mca"):
        for (x,z),data in chunks_in_region(file):
            ch=parse(data);arr=np.zeros((384,16,16),np.uint8)
            assert ch["DataVersion"]==5023
            for s in ch["sections"]:
                sy=s["Y"];ps=s["block_states"]; psnames=[n if isinstance(n,str) else (n[""] if "" in n else n["id"]+("["+",".join(f"{k}={val}" for k,val in sorted(n["properties"].items()))+"]" if "properties" in n else "")) for n in ps["palette"]]; ids=np.array([palette.index(n) for n in psnames],np.uint8);names.update(psnames)
                vals=ids[unpack(ps["data"],4096,max(4,(len(ids)-1).bit_length()))].reshape(16,16,16) if "data" in ps else ids[0]
                arr[(sy+4)*16:(sy+5)*16]=vals
            assert np.array_equal(arr,v[:,z*16:z*16+16,x*16:x*16+16]),(x,z)
            count+=1;checks+=arr.size
    assert count==64
    raw=gzip.decompress((template/"level.dat").read_bytes())
    meta=parse(raw)["Data"];ns=lambda s:struct.pack(">H",len(s.encode()))+s.encode()
    spawn=[64,69,64]
    for aa,bb in ((b'\x08'+ns("LevelName")+ns(meta["LevelName"]),b'\x08'+ns("LevelName")+ns("West Market WM1 - Northeast Study")),
        (b'\x0b'+ns("pos")+struct.pack(">iiii",3,*meta["spawn"]["pos"]),b'\x0b'+ns("pos")+struct.pack(">iiii",3,*spawn))):
        assert raw.count(aa)==1;raw=raw.replace(aa,bb)
    (out/"level.dat").write_bytes(gzip.compress(raw,mtime=0))
    for r in ("dimensions/minecraft/overworld/data/minecraft/world_gen_settings.dat","data/minecraft/world_gen_settings.dat"):
        dest=out/r;dest.parent.mkdir(exist_ok=True,parents=True);shutil.copy2(template/r,dest)
    bf="dimensions/minecraft/overworld/data/minecraft/world_border.dat"
    border=gzip.decompress((template/bf).read_bytes());bd=parse(border)["data"]
    for key,val in (("center_x",64.),("center_z",64.),("size",124.),("lerp_target",124.)):
        aa=b'\x06'+ns(key)+struct.pack(">d",bd[key]);bb=b'\x06'+ns(key)+struct.pack(">d",val);assert border.count(aa)==1;border=border.replace(aa,bb)
    (out/bf).write_bytes(gzip.compress(border,mtime=0))
    (out/"README-RESEARCH.txt").write_text("Original independent West Market candidate targeting 750 CE; relative geometry, no accepted exact location or historical shop inventory. WM1. Original city and server not modified.",encoding="utf8")
    # Independent actual NBT data point sample: each shop door, route, floor and roof.
    points=[]
    for s in m["shops"]:
        x,z=s["route"][0]
        points.extend([[x,68,z,palette[v[132,z,x]]],[x,69,z,"minecraft:air"]])
        x,z=s["route"][len(s["route"])//2]
        points.extend([[x,69,z,"minecraft:air"],[x,70,z,"minecraft:air"]])
    for s in m["shops"]:
        for x,z in s["service_route"][::max(1,len(s["service_route"])//3)]:
            points.extend([[x,68,z,palette[v[132,z,x]]],[x,69,z,"minecraft:air"],[x,70,z,"minecraft:air"]])
    for c in m["service_courts"]:
        for x,z in c["walk_path"][::6]:
            points.extend([[x,68,z,palette[v[132,z,x]]],[x,69,z,"minecraft:air"]])
    for c in m.get("corner_stations",[]):
        x,z,X,Z=c["bounds"]
        for y in (9,10,11,12):
            points.append([x,y+60,z,palette[v[y+124,z,x]]])
        points.extend([[x+1,69,z+1,"minecraft:air"],[x+1,70,z+1,"minecraft:air"]])
    props=[n for n in names if "[" in n]
    for n in sorted(props):
        k=palette.index(n);idx=np.argwhere(a==k)
        if idx.size:
            y,z,x=idx[0];points.append([int(x),int(y)+60,int(z),n])
    base=out.parent
    (base/"wm1-points.json").write_text(json.dumps(points),encoding="utf8")
    m.update(dict(chunks=count,blocks_checked=checks,region_hashes=hashes,palette=palette,property_states=len(props),points=len(points),
                  types=dict(Counter(s["kind"] for s in m["shops"]))))
    (base/"wm1-raw-audit.json").write_text(json.dumps(m,indent=2),encoding="utf8")
    print({k:v for k,v in m.items() if k not in {"shops","palette","source_claims"}},flush=True)

if __name__=="__main__":
    generate(Path(sys.argv[1]),Path(sys.argv[2]))


