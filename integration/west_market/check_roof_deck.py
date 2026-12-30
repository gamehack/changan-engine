"""Independent WM4 verification of finished native-lit northeast shop roof underlayers."""
from pathlib import Path
import argparse, json, sys
from functools import lru_cache
import numpy as np
sys.path[:0]=['src','integration/paper','integration/west_market']
from verify_anvil import parse
from export_sample import unpack
from changan_engine.daming_attachment import chunks_in_region
from changan_engine.west_market import TYPES,_transform

def run(stage):
    stage=Path(stage)
    root=stage/'WM3_Market_Lit_Candidate'/'dimensions/minecraft/overworld/region'
    m=json.loads((stage/'wm3-raw-audit.json').read_text())['integrated'][0]
    a=json.loads((stage/'wm4-material-audit.json').read_text())
    assert a['chunks']==3770 and a['raw_unchanged'] and a['runtime_unchanged']
    @lru_cache(maxsize=8)
    def region(rx,rz):
        return dict(chunks_in_region(root/f'r.{rx}.{rz}.mca'))
    @lru_cache(maxsize=64)
    def chunk(cx,cz):return parse(region(cx//32,cz//32)[(cx,cz)])
    def block(x,y,z):
        c=chunk(x//16,z//16);s=next(q for q in c['sections'] if q['Y']==y//16);ps=s['block_states'];p=ps['palette'];i=(y%16)*256+(z%16)*16+x%16
        k=int(unpack(ps['data'],4096,max(4,(len(p)-1).bit_length()))[i]) if 'data' in ps else 0
        v=p[k];return v if isinstance(v,str) else v.get('',v.get('id'))
    x0,z0,_,_=m['bounds'];records=[]
    for r in m['shops']:
        k=next(i for i,v in enumerate(TYPES) if v[0]==r['kind'])
        house=9 if r['kind']=='warehouse' else 6+k%3
        w=r['width'];start,front=r['front'];levels=[]
        coords=[_transform(r['side'],u,d,start,front) for u in range(w) for d in range(house+1)]
        for y in (72,73):
            found=[block(x0+x,y,z0+z) for x,z in coords]
            levels.append(dict(y=y,deck_cells=sum(v=='minecraft:dark_oak_planks' for v in found),expected=len(found)))
        best=max(levels,key=lambda q:q['deck_cells']);assert best['deck_cells']==best['expected'],(r['id'],levels)
        records.append(dict(id=r['id'],program=r['kind'],roof=r['roof_orientation'],deck=best))
    out=dict(state='native_lit_roof_deck_verified',shops=len(records),deck_cells=sum(r['deck']['expected'] for r in records),holes=0,records=records,limitation='Full blocks prove continuous timber underlayer only; surface stairs/slabs may look irregular and visual/actual player acceptance remains pending.')
    (stage/'wm4-actual-roof-deck-audit.json').write_text(json.dumps(out,indent=2));return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('stage');a=p.parse_args()
    print({k:v for k,v in run(a.stage).items() if k!='records'})
