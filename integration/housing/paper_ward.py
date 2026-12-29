import sys,time,subprocess,shutil,json,hashlib,socket,re
from pathlib import Path
import numpy as np
sys.path.insert(0,'src')
from changan_engine.composition import PALETTE
p=Path('build/m9-1-20261229').resolve();src=Path('C:/Minecraft/changan-test-m22');root=Path('C:/Minecraft/changan-test-m91');assert not root.exists()
with socket.socket() as s:s.bind(('127.0.0.1',25575))
root.mkdir();jar='paper-26.3-278.jar';assert hashlib.sha256((src/jar).read_bytes()).hexdigest()=='4f241ca112ac83c862ef6ccb06fa9b6f89a2e65a3ca20d0d3e0ab90815683a80'
for f in (jar,'eula.txt'):shutil.copy2(src/f,root/f)
for d in ('cache','libraries','versions'):shutil.copytree(src/d,root/d)
world='m91-world';shutil.copytree(p/'Changan_M9_1_Housing_Diversity_Study',root/world)
props={'server-ip':'127.0.0.1','server-port':'25575','online-mode':'true','enable-rcon':'false','enable-query':'false','motd':'M9.1 private diverse ward','level-name':world,'level-type':'minecraft\\:flat','generate-structures':'false','gamemode':'creative','difficulty':'peaceful','view-distance':'3','simulation-distance':'3','max-players':'1','allow-nether':'false','spawn-protection':'0','enable-command-block':'false','enable-status':'true'}
(root/'server.properties').write_text(''.join(k+'='+v+'\n' for k,v in props.items()),encoding='ascii')
acc=json.loads((p/'acceptance.json').read_text());sample=np.load(p/'sample.npz');h=sample['heights'];a=sample['original'];x,z,X,Z=acc['bounds']
w=next(w for w in json.loads(Path('build/m5-2-20261229/plans.json').read_text()) if w['id']==acc['ward'])
points={}
def add(sx,sz,ys):
 col=a[:,sz-z,sx-x];floor=int(68+h[sz-z,sx-x])
 for v in ys:points[sx,floor+v,sz]=PALETTE[col[v]]
for c in w['courts']:
 sx,sz=c['target'];add(sx,sz,(0,1,2))
 u,v,U,V=c['box'];sx,sz=(u+U)//2,(v+V)//2;top=int(np.where(a[:,sz-z,sx-x]!=0)[0][-1]);add(sx,sz,(0,top,min(top+1,31)))
for sx,sz in w['gates']:add(sx,sz,(0,1,2))
for name in acc['regions']:
 rx,rz=map(int,name[2:-4].split('.'));sx,sz=(max(x,rx*512)+min(X,(rx+1)*512))//2,(max(z,rz*512)+min(Z,(rz+1)*512))//2
 top=int(np.where(a[:,sz-z,sx-x]!=0)[0][-1]);add(sx,sz,(0,top,min(top+1,31)))
# sample grade extremes and a set of route points
for r in w['routes'][::8]:
 for sx,sz in r:add(sx,sz,(0,1,2))
chunks=sorted({(x//16,z//16) for x,y,z in points});assert len(chunks)<500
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
   cmd('gamerule minecraft:random_tick_speed 0');wait(r'random_tick_speed.*0',10);offset=len(read())
   entries=list(points.items())
   for bidx in range(0,len(chunks),160):
    group=set(chunks[bidx:bidx+160]);offset=len(read())
    for cx,cz in group:cmd(f'forceload add {cx*16} {cz*16}')
    cmd(f'say M91_FORCE_{bidx}');wait(f'M91_FORCE_{bidx}',80,offset);time.sleep(4)
    indexes=[]
    for i,((x,y,z),b) in enumerate(entries):
     if (x//16,z//16) in group:cmd(f'execute if block {x} {y} {z} {b} run say M91_OK_{i}');indexes.append(i)
    for i in indexes:wait(r'M91_OK_'+str(i)+r'\b',90,offset)
    cmd('forceload remove all')
   offset=len(read());cmd('forceload remove all');cmd('save-all flush');wait('Saved the game',90,offset)
   cmd('stop');assert proc.wait(timeout=120)==0
   for err in ('Failed to read chunk','Exception loading chunk','Paper Watchdog Thread/ERROR'):assert err not in read()
   result.append(dict(round=round,startup_seconds=startup,checks=len(points),sampled_chunks=len(chunks),regions=6,exit=0));print(result[-1],flush=True)
  finally:
   if proc.poll() is None:
    try:cmd('stop');proc.wait(timeout=30)
    except Exception:proc.terminate();proc.wait(timeout=20)
(p/'paper-runtime-audit.json').write_text(json.dumps(dict(checks=result,server='Paper 26.3 #278'),indent=2))


