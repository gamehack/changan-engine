from pathlib import Path
import json,sys,collections
sys.path[:0]=["src","integration/paper"]
from changan_engine.daming_attachment import chunks_in_region
from verify_anvil import parse
root=Path(sys.argv[1])/"dimensions/minecraft/overworld/region"
NX=int(sys.argv[2]) if len(sys.argv)>2 else 8
NZ=int(sys.argv[3]) if len(sys.argv)>3 else 8
rows=[]
for p in root.glob("*.mca"):
    for (cx,cz),raw in chunks_in_region(p):
        if not (0<=cx<NX and 0<=cz<NZ):continue
        ch=parse(raw)
        s=[s for s in ch["sections"] if s["Y"] in (4,5)]
        rows.append(dict(x=cx,z=cz,light=ch.get("isLightOn"),starlight=ch.get("starlight.light_version"),sky=[len(k.get("SkyLight",[])) for k in s],sky_nonzero=[any(k.get("SkyLight",[])) for k in s]))
assert len(rows)==NX*NZ
print(json.dumps(dict(chunks=len(rows),is_light_on=sum(bool(r["light"]) for r in rows),native_starlight_version_11=sum(r["starlight"]==11 for r in rows),upper_sky_nonzero=sum(any(r["sky_nonzero"]) for r in rows),first=rows[0]),indent=2))
assert all((r["light"] or r["starlight"]==11) and any(r["sky_nonzero"]) for r in rows)


