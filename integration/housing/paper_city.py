import sys,time,subprocess,shutil,json,hashlib,socket,re
from pathlib import Path
import numpy as np
sys.path[:0]=['src','integration/paper']
from changan_engine.composition import PALETTE
from changan_engine.daming_attachment import chunks_in_region
from verify_anvil import parse
p=Path('build/m9-2-20261229').resolve();src=Path('C:/Minecraft/changan-test-m22');root=Path('C:/Minecraft/changan-test-m92')
assert not root.exists()
acc=json.loads((p/'acceptance.json').read_text());x,z,X,Z=acc['grid']['bounds'];h=np.load('build/m8-3-20261229/solver-v1/height.npy',mmap_mode='r')
source=Path('build/m9-2-20261229/Changan_M9_2_Diverse_City_Study/dimensions/minecraft/overworld/region')
with socket.socket() as s:s.bind(('127.0.0.1',25575))
root.mkdir();jar='paper-26.3-278.jar';assert hashlib.sha256((src/jar).read_bytes()).hexdigest()=='4f241ca112ac83c862ef6ccb06fa9b6f89a2e65a3ca20d0d3e0ab90815683a80'
for f in (jar,'eula.txt'):shutil.copy2(src/f,root/f)
for d in ('cache','libraries','versions'):shutil.copytree(src/d,root/d)
world='m92-world';shutil.copytree(p/'Changan_M9_2_Diverse_City_Study',root/world)
props={'server-ip':'127.0.0.1','server-port':'25575','online-mode':'true','enable-rcon':'false','enable-query':'false','motd':'M9.2 private diverse city','level-name':world,'level-type':'minecraft\\:flat','generate-structures':'false','gamemode':'creative','difficulty':'peaceful','view-distance':'3','simulation-distance':'3','max-players':'1','allow-nether':'false','spawn-protection':'0','enable-command-block':'false','enable-status':'true'}
(root/'server.properties').write_text(''.join(k+'='+v+'\n' for k,v in props.items()),encoding='ascii')
points={}
def add(raw,sx,sz,levels):
 c=parse(raw);i,j=sx%16,sz%16;index=lambda y:(y%16)*256+j*16+i
 blocks={s['Y']:s['block_states'] for s in c['sections']}
 def get(y):
  s=blocks[y//16];ids=s['palette'];bits=max(4,(len(ids)-1).bit_length());per=64//bits;k=index(y)
  return ids[((s['data'][k//per]%(1<<64))>>(bits*(k%per)))&((1<<bits)-1)] if 'data' in s else ids[0]
 top=max(y for y in range(0,240) if get(y)!='minecraft:air')
 g=0;floor=68+int(h[sz-z,sx-x])
 for v in set([floor,top,top+1,*levels]):points[sx,v+g,sz]=get(v)
landmarks=[(2255,7233),(247,4841),(2368,-32),(2368,-642),(0,1483),(0,8650)]
for f in sorted(source.glob('*.mca')):
 entries=list(chunks_in_region(f));cx,cz=entries[len(entries)//2][0];add(entries[len(entries)//2][1],cx*16+8,cz*16+8,[])
 for sx,sz in landmarks:
  if f.name==f'r.{sx//512}.{sz//512}.mca':
   entry=next((r for c,r in entries if c==(sx//16,sz//16)),None)
   if entry is not None:add(entry,sx,sz,[69+int(h[sz-z,sx-x]),70+int(h[sz-z,sx-x])])
from changan_engine.housing_typologies import build_enclosed
wards=json.loads(Path('build/m5-2-20261229/plans.json').read_text());spec={c['id']:c['spec'] for w in wards for c in w['courts']}
seen=set()
for c in json.loads((p/'layouts.json').read_text()):
 ward=c['id'].split(':')[0];key=(ward,c['type'])
 if key in seen:continue
 seen.add(key);x0,z0,x1,z1=c['box'];s=spec[c['id']];a=build_enclosed(x1-x0,z1-z0,c['type'],s['wall_height'],s['roof_pitch_percent'])
 sx,sz=c['target'];floor=c['floor'];i,j=sx-x0,sz-z0
 for dy in (0,1,2):points[sx,floor+dy,sz]=PALETTE[a[dy,j,i]]
 clay=PALETTE.index('minecraft:terracotta');roof=PALETTE.index('minecraft:deepslate_tiles')
 for material in (clay,roof):
  ys,zs,xs=np.nonzero(a==material);k=len(ys)//2;points[x0+int(xs[k]),floor+int(ys[k]),z0+int(zs[k])]=PALETTE[material]
assert 275<=len(seen)<=297
chunks=sorted({(sx//16,sz//16) for sx,y,sz in points});assert 352<=len(chunks)<1250
(p/'paper-points.json').write_text(json.dumps({'points':[[*k,v] for k,v in points.items()],'chunks':chunks},indent=2))
result=[]
for round in (1,2):
 log=p/f'paper-{round}.log';start=time.perf_counter()
 with log.open('wb') as out:
  proc=subprocess.Popen([r'C:\Program Files\Microsoft\jdk-25.0.5.103-hotspot\bin\java.exe','-Xms256m','-Xmx2048m','-XX:ActiveProcessorCount=4','-Dterminal.jline=false','-Dterminal.ansi=false','-jar',jar,'nogui'],cwd=root,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
  def read():return log.read_text(encoding='utf8',errors='replace')
  def wait(pat,timeout=120,offset=0):
   end=time.monotonic()+timeout
   while time.monotonic()<end:
    t=read()
    if re.search(pat,t[offset:]):return
    if proc.poll() is not None:raise RuntimeError(t[-3000:])
    time.sleep(.25)
   raise TimeoutError(pat+' '+read()[-2000:])
  def cmd(s):proc.stdin.write((s+'\n').encode());proc.stdin.flush()
  try:
   wait(r'Done \([^)]+\)!',150);startup=time.perf_counter()-start
   cmd('gamerule minecraft:random_tick_speed 0');wait(r'random_tick_speed.*0',10)
   entries=list(points.items())
   for bidx in range(0,len(chunks),80):
    group=set(chunks[bidx:bidx+80]);offset=len(read())
    for cx,cz in group:cmd(f'forceload add {cx*16} {cz*16}')
    cmd(f'say M92_FORCE_{bidx}');wait(f'M92_FORCE_{bidx}',80,offset);time.sleep(5)
    indexes=[]
    for i,((x,y,z),b) in enumerate(entries):
     if (x//16,z//16) in group:cmd(f'execute if block {x} {y} {z} {b} run say M92_OK_{i}');indexes.append(i)
    for i in indexes:wait(r'M92_OK_'+str(i)+r'\b',100,offset)
    cmd('forceload remove all')
   offset=len(read());cmd('forceload remove all');cmd('save-all flush');wait('Saved the game',90,offset)
   cmd('stop');assert proc.wait(timeout=120)==0
   for err in ('Failed to read chunk','Exception loading chunk','Paper Watchdog Thread/ERROR'):assert err not in read()
   result.append(dict(round=round,startup_seconds=startup,checks=len(points),sampled_chunks=len(chunks),regions=352,exit=0));print(result[-1],flush=True)
  finally:
   if proc.poll() is None:
    try:cmd('stop');proc.wait(timeout=30)
    except Exception:proc.terminate();proc.wait(timeout=20)
(p/'paper-runtime-audit.json').write_text(json.dumps(dict(checks=result,server='Paper 26.3 #278'),indent=2))

