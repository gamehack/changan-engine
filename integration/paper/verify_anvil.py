"""Independent, read-only audit of the closed P3 world's Anvil/NBT data."""
from pathlib import Path
import argparse
import gzip
import io
import json
import struct
import zlib
from collections import Counter

def parse(raw):
    f=io.BytesIO(raw)
    def num(fmt):
        return struct.unpack(">"+fmt, f.read(struct.calcsize(">"+fmt)))[0]
    def string():
        return f.read(num("H")).decode("utf8", errors="replace")
    def value(t):
        if t in (1,2,3,4,5,6):
            return num("bhiqfd"[t-1])
        if t == 7: return f.read(num("i"))
        if t == 8: return string()
        if t == 9:
            subtype, size = num("B"), num("i")
            assert 0 <= size < 10_000_000
            return [value(subtype) for _ in range(size)]
        if t == 10:
            result={}
            while (tag := num("B")):
                key=string()
                result[key]=value(tag)
            return result
        if t in (11,12):
            size=num("i")
            assert 0 <= size < 10_000_000
            return [num("i" if t==11 else "q") for _ in range(size)]
        raise ValueError(t)
    assert num("B")==10
    string()
    result=value(10)
    assert not f.read(1)
    return result

def verify(root, world=None, report_differences=False):
    expected=(root/"p3-fixture"/"expected.bin").read_bytes()
    palette=(root/"p3-fixture"/"palette.txt").read_text().splitlines()
    assert len(expected)==256*256*32
    world=world if world is not None else root/"changan-fixture"
    level=parse(gzip.decompress((world/"level.dat").read_bytes()))
    assert level["Data"]["DataVersion"]==5023
    candidates=[world/"region"/"r.0.0.mca",world/"dimensions"/"minecraft"/"overworld"/"region"/"r.0.0.mca"]
    region=next(p for p in candidates if p.is_file())
    checked=0
    diffs=Counter()
    samples=[]
    with region.open("rb") as f:
        header=f.read(8192)
        assert len(header)==8192
        sectors=set()
        for cz in range(16):
            for cx in range(16):
                i=cz*32+cx
                offset=int.from_bytes(header[4*i:4*i+3],"big")
                count=header[4*i+3]
                assert offset>=2 and count>0
                assert offset+count<=region.stat().st_size//4096
                span=set(range(offset,offset+count))
                assert not (sectors & span)
                sectors.update(span)
                f.seek(offset*4096)
                size=struct.unpack(">I",f.read(4))[0]
                assert 1<=size<=count*4096-4
                mode=f.read(1)[0]
                payload=f.read(size-1)
                decompress={1:gzip.decompress,2:zlib.decompress,3:lambda b:b}
                chunk=parse(decompress[mode](payload))
                assert (chunk["xPos"],chunk["zPos"],chunk["DataVersion"])==(cx,cz,5023)
                sections={s["Y"]:s for s in chunk["sections"]}
                for sy in (4,5):
                    states=sections.get(sy,{}).get("block_states",{})
                    names=[p.split("[",1)[0] if isinstance(p,str) else p["Name"] for p in states.get("palette",["minecraft:air"])]
                    words=states.get("data",[])
                    bits=max(4,(len(names)-1).bit_length())
                    per=64//bits
                    for j in range(4096):
                        x,z,y=j%16,j//16%16,j//256
                        index=(cx*16+x)+(cz*16+z)*256+((sy-4)*16+y)*65536
                        pid=(words[j//per]>>((j%per)*bits))&((1<<bits)-1) if words else 0
                        got=names[pid]
                        want=palette[expected[index]]
                        if got!=want:
                            detail=(cx*16+x,sy*16+y,cz*16+z,got,want)
                            if not report_differences: raise AssertionError(detail)
                            diffs[(want,got)]+=1
                            if len(samples)<10: samples.append(detail)
                        checked+=1
    return {"data_version":5023,"chunks":256,"blocks":checked,"mismatches":sum(diffs.values()),"changes":{f"{old} -> {new}":n for (old,new),n in diffs.items()},"samples":samples,"region":str(region.relative_to(world))}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--world",type=Path)
    p.add_argument("--report-differences",action="store_true")
    args=p.parse_args()
    result=verify(args.root,args.world,args.report_differences)
    print(json.dumps(result,indent=2))
