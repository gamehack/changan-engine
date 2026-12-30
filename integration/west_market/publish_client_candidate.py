from pathlib import Path
import sys,json,hashlib,shutil,gzip,struct,os
sys.path.insert(0,'integration/paper');from verify_anvil import parse
P=Path(os.environ.get('WM_STAGE','build/west-market-wm-20261230'));SRC=P/'WM3_Market_Lit_Candidate';H=Path('C:/Users/hanbo/Desktop/HMCL-3.15.2/.minecraft/saves');DST=H/os.environ.get('WM_CLIENT_SAVE','Changan_West_Market_WM3_Independent_Lit_QA');M23=Path('build/m23-final-local-acceptance-20261230/final-client-copy-audit.json')
def sha(f):
    with f.open('rb') as r:return hashlib.file_digest(r,'sha256').hexdigest()
def man(p):return {str(f.relative_to(p)):sha(f) for f in sorted(p.rglob('*')) if f.is_file()}
def ns(s):return struct.pack('>H',len(s.encode()))+s.encode()
a=json.loads((P/'wm4-material-audit.json').read_text());m=man(SRC);assert m==a['final_sha256'];assert a['chunks']==3770;assert all((d['before'],d['after']) in [('minecraft:grass_block','minecraft:dirt'),('minecraft:dirt_path','minecraft:dirt')] for d in a['changes'])
old=json.loads(M23.read_text());assert man(Path(old['source']))==old['source_sha256'],'M23 source changed'
assert not DST.exists() and DST.parent.resolve()==H.resolve();st=H/('.'+DST.name+'.staging');assert not st.exists();shutil.copytree(SRC,st);assert man(st)==m
raw=gzip.decompress((st/'level.dat').read_bytes());d=parse(raw)['Data'];n='Changan West Market WM3.2 - Independent Lit QA' if os.environ.get('WM_WORLD')=='wm3-market-world-v2' else 'Changan West Market WM3 - Independent Lit QA';pre=b'\x08'+ns('LevelName')+ns(d['LevelName']);post=b'\x08'+ns('LevelName')+ns(n);allow=b'\x01'+ns('allowCommands')+bytes([d['allowCommands']]);assert raw.count(pre)==raw.count(allow)==1
new=raw.replace(pre,post).replace(allow,b'\x01'+ns('allowCommands')+b'\x01');expected=dict(d,LevelName=n,allowCommands=1);assert parse(new)['Data']==expected
(st/'level.dat').write_bytes(gzip.compress(new,mtime=0));m2=dict(m);m2['level.dat']=sha(st/'level.dat');assert man(st)==m2 and man(SRC)==m;os.rename(st,DST);assert man(DST)==m2
(P/'wm4-client-copy-audit.json').write_text(json.dumps(dict(save_folder=str(DST),level_name=n,source_chunks=3770,source_files=len(m),source_sha256=m,copy_sha256=m2,M23_source_files_preserved=len(old['source_sha256']),real_gameplay_verified=False),indent=2));print(n,len(m),flush=True)
