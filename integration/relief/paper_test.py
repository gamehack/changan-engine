import sys,time,subprocess,shutil,json,hashlib,socket,re
from pathlib import Path
import numpy as np
sys.path[:0]=['src','integration/paper']
from changan_engine.composition import PALETTE
from changan_engine.daming_attachment import chunks_in_region
from verify_anvil import parse
p=Path('build/m8-4-20261229').resolve();src=Path('C:/Minecraft/changan-test-m22');root=Path('C:/Minecraft/changan-test-m84')
assert not root.exists()
acc=json.loads((p/'acceptance.json').read_text());x,z,X,Z=acc['grid']['bounds'];h=np.load('build/m8-3-20261229/solver-v1/height.npy',mmap_mode='r')
source=Path('build/m7-2-20261229/Changan_M7_2_Tower_Landmarks_Candidate/dimensions/minecraft/overworld/region')
with socket.socket() as s:s.bind(('127.0.0.1',25575))
root.mkdir();jar='paper-26.3-278.jar';assert hashlib.sha256((src/jar).read_bytes()).hexdigest()=='4f241ca112ac83c862ef6ccb06fa9b6f89a2e65a3ca20d0d3e0ab90815683a80'
for f in (jar,'eula.txt'):shutil.copy2(src/f,root/f)
for d in ('cache','libraries','versions'):shutil.copytree(src/d,root/d)
world='m84-world';shutil.copytree(p/'Changan_M8_4_City_Modern_Relief_Study',root/world)
props={'server-ip':'127.0.0.1','server-port':'25575','online-mode':'true','enable-rcon':'false','enable-query':'false','motd':'M8.4 private city relief','level-name':world,'level-type':'minecraft\\:flat','generate-structures':'false','gamemode':'creative','difficulty':'peaceful','view-distance':'3','simulation-distance':'3','max-players':'1','allow-nether':'false','spawn-protection':'0','enable-command-block':'false','enable-status':'true'}
(root/'server.properties').write_text(''.join(k+'='+v+'\n' for k,v in props.items()),encoding='ascii')
points={}
def add(raw,sx,sz,levels):
 c=parse(raw);i,j=sx%16,sz%16;index=lambda y:(y%16)*256+j*16+i
 blocks={s['Y']:s['block_states'] for s in c['sections']}
 def get(y):
  s=blocks[y//16];ids=s['palette'];bits=max(4,(len(ids)-1).bit_length());per=64//bits;k=index(y)
  return ids[((s['data'][k//per]%(1<<64))>>(bits*(k%per)))&((1<<bits)-1)] if 'data' in s else ids[0]
 top=max(y for y in range(68,180) if get(y)!='minecraft:air')
 g=int(h[sz-z,sx-x])
 for v in set([68,top,top+1,*levels]):points[sx,v+g,sz]=get(v)
landmarks=[(2255,7233),(247,4841),(2368,-32),(2368,-642),(0,1483),(0,8650)]
for f in sorted(source.glob('*.mca')):
 entries=list(chunks_in_region(f));cx,cz=entries[len(entries)//2][0];add(entries[len(entries)//2][1],cx*16+8,cz*16+8,[])
 for sx,sz in landmarks:
  if f.name==f'r.{sx//512}.{sz//512}.mca':
   entry=next((r for c,r in entries if c==(sx//16,sz//16)),None)
   if entry is not None:add(entry,sx,sz,[69,70])
chunks=sorted({(sx//16,sz//16) for sx,y,sz in points});assert 352<=len(chunks)<370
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
    cmd(f'say M84_FORCE_{bidx}');wait(f'M84_FORCE_{bidx}',80,offset);time.sleep(5)
    indexes=[]
    for i,((x,y,z),b) in enumerate(entries):
     if (x//16,z//16) in group:cmd(f'execute if block {x} {y} {z} {b} run say M84_OK_{i}');indexes.append(i)
    for i in indexes:wait(r'M84_OK_'+str(i)+r'\b',100,offset)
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
