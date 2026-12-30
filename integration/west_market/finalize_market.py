"""WM4 independent audit: trim halo, verify material differences, retain native lighting."""
from pathlib import Path
import sys,hashlib,json,shutil,gzip,struct,os,collections
import numpy as np
sys.path[:0]=['src','integration/paper','integration/west_market']
from verify_anvil import parse
from export_sample import unpack
from changan_engine.daming_attachment import chunks_in_region
from changan_engine import composition
P=Path(os.environ.get('WM_STAGE','build/west-market-wm-20261230'));RAW=P/'WM3_Market_Raw';LIT=Path('C:/Minecraft/changan-test-west-market-wm')/os.environ.get('WM_WORLD','wm3-market-world');OUT=P/'WM3_Market_Lit_Candidate';REL=Path('dimensions/minecraft/overworld/region')
M=json.loads((P/'wm3-raw-audit.json').read_text());NX,NZ=M['chunk_dims'];AUDIT=json.loads((P/'wm3-paper-audit.json').read_text());LIGHT=json.loads((P/'wm3-light-audit.json').read_text(encoding='utf-8-sig'))
assert AUDIT['passed']==AUDIT['total']==M['points'] and AUDIT['loaded']==NX*NZ and AUDIT['exit']==0
assert LIGHT['chunks']==LIGHT['native_starlight_version_11']==LIGHT['upper_sky_nonzero']==NX*NZ
assert not OUT.exists()

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ns(s):return struct.pack('>H',len(s.encode()))+s.encode()
def manifest(root):return {str(f.relative_to(root)):sha(f) for f in sorted(root.rglob('*')) if f.is_file()}
# Shared name ID table with no normalization beyond block base ID; exact states have separate count.
base={};names=[]
def nameid(n):
    if n not in base:base[n]=len(names);names.append(n)
    return base[n]
def state_name(n):
    if isinstance(n,str):return n
    if '' in n:return n['']
    return n['id']+('['+','.join(f'{k}={v}' for k,v in sorted(n['properties'].items()))+']' if 'properties' in n else '')
def arrays(ch):
    v=np.zeros((384,16,16),np.uint16);assert nameid('minecraft:air')==0
    for s in ch['sections']:
        sy=s['Y'];bs=s.get('block_states');
        if not bs or not -4<=sy<20:continue
        ids=np.array([nameid(state_name(n).split('[',1)[0]) for n in bs['palette']],np.uint16)
        v[(sy+4)*16:(sy+5)*16]=ids[unpack(bs['data'],4096,max(4,(len(ids)-1).bit_length()))].reshape(16,16,16) if 'data' in bs else ids[0]
    return v
raw_hash=manifest(RAW);source_hash=manifest(LIT)
# Preserve original level/worldgen metadata and exact 3770 native-lit chunk payloads.
for f in RAW.rglob('*'):
    if f.is_file() and REL not in f.relative_to(RAW).parents:
        dst=OUT/f.relative_to(RAW);dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dst)
(OUT/REL).mkdir(parents=True)
changed=collections.Counter();n=0;matches=0;raw_out_hashes={}
for raw_file in sorted((RAW/REL).glob('*.mca')):
    actual=dict(chunks_in_region(LIT/REL/raw_file.name));chunks={}
    for pos,b in chunks_in_region(raw_file):
        c=actual[pos];ch=parse(c);assert ch.get('starlight.light_version')==11,pos
        original=arrays(parse(b));current=arrays(ch);diff=original!=current
        if diff.any():
            pairs=np.stack((original[diff],current[diff]),axis=1);values,counts=np.unique(pairs,axis=0,return_counts=True)
            for (x,z),count in zip(values,counts):changed[(names[int(x)],names[int(z)])]+=int(count)
        matches+=int((~diff).sum());h=hashlib.sha256(c).hexdigest();chunks[pos]=(h,h,c);n+=1
    stage=OUT/('merge-'+raw_file.name);raw_out_hashes.update(composition.write_chunk_regions(chunks,stage));del chunks
    for f in stage.glob('*.mca'):os.replace(f,OUT/REL/f.name)
    stage.rmdir()
assert n==NX*NZ and manifest(RAW)==raw_hash and manifest(LIT)==source_hash
# Source metadata retains the study spawn; turn on commands solely for QA copy.
meta=gzip.decompress((OUT/'level.dat').read_bytes());d=parse(meta)['Data'];old=b'\x08'+ns('LevelName')+ns(d['LevelName']);new=b'\x08'+ns('LevelName')+ns('Changan West Market WM3.2 - Lit Study' if os.environ.get('WM_WORLD')=='wm3-market-world-v2' else 'Changan West Market WM3 - Lit Study');assert meta.count(old)==1;meta=meta.replace(old,new)
(OUT/'level.dat').write_bytes(gzip.compress(meta,mtime=0))
# Decode target chunk records and ensure no halo and byte-for-byte identical native NBT.
count=0
for f in sorted((OUT/REL).glob('*.mca')):
    actual=dict(chunks_in_region(LIT/REL/f.name))
    for (x,z),payload in chunks_in_region(f):
        assert 0<=x<NX and 0<=z<NZ and payload==actual[x,z];count+=1
assert count==NX*NZ
report=dict(chunks=n,expected_chunks=NX*NZ,matching_base_blocks=matches,changes=[dict(before=k[0],after=k[1],count=v) for k,v in sorted(changed.items())],raw_unchanged=True,runtime_unchanged=True,lit_region_hashes=raw_out_hashes,final_sha256=manifest(OUT),historical_ready=False,real_gameplay_verified=False)
(P/'wm4-material-audit.json').write_text(json.dumps(report,indent=2));print({k:v for k,v in report.items() if k not in ('lit_region_hashes','final_sha256')},flush=True)
# Exact expected benign differences are documented; any other material change must be investigated.
assert all(k in {('minecraft:grass_block','minecraft:dirt'),('minecraft:dirt_path','minecraft:dirt')} for k in changed),changed
