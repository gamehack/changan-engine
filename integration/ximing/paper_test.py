import sys,time,subprocess,shutil,json,hashlib,socket,re
from pathlib import Path
import numpy as np
sys.path[:0]=['src','integration/paper']
from changan_engine.composition import PALETTE
from changan_engine.daming_attachment import chunks_in_region
from verify_anvil import parse
p=Path('build/m10-2-20261229').resolve();src=Path('C:/Minecraft/changan-test-m22');root=Path('C:/Minecraft/changan-test-m102')
assert not root.exists()
acc=json.loads((p/'acceptance.json').read_text())
source=Path('build/m7-2-20261229/Changan_M7_2_Tower_Landmarks_Candidate/dimensions/minecraft/overworld/region')
with socket.socket() as s:s.bind(('127.0.0.1',25576))
root.mkdir();jar='paper-26.3-278.jar';assert hashlib.sha256((src/jar).read_bytes()).hexdigest()=='4f241ca112ac83c862ef6ccb06fa9b6f89a2e65a3ca20d0d3e0ab90815683a80'
for f in (jar,'eula.txt'):shutil.copy2(src/f,root/f)
for d in ('cache','libraries','versions'):shutil.copytree(src/d,root/d)
world='m102-world';shutil.copytree(p/'Changan_M10_2_Ximing_Courtyard_Study',root/world)
props={'server-ip':'127.0.0.1','server-port':'25576','online-mode':'true','enable-rcon':'false','enable-query':'false','motd':'M10.2 private courtyard study','level-name':world,'level-type':'minecraft\\:flat','generate-structures':'false','gamemode':'creative','difficulty':'peaceful','view-distance':'3','simulation-distance':'3','max-players':'1','allow-nether':'false','spawn-protection':'0','enable-command-block':'false','enable-status':'true'}
(root/'server.properties').write_text(''.join(k+'='+v+'\n' for k,v in props.items()),encoding='ascii')
a=np.load(p/'scene.npz')['a'];points={}
for sx,sz in acc['plan']['route_points'][::4]:
 for y in (68,69,70):points[sx,y,sz]=PALETTE[a[y+64,sz,sx]]
for x,z,X,Z in acc['plan']['corridor_rects']:
 for sx,sz in [(x,z),(X-1,Z-1),((x+X)//2,(z+Z)//2)]:
  top=int(np.nonzero(a[:,sz,sx])[0][-1])-64
  for y in (68,69,top,top+1):points[sx,y,sz]=PALETTE[a[y+64,sz,sx]]
for sx,sz in acc['plan']['hall_centers']:
 for dx,dz in [(0,0),(4,0),(0,4),(-6,-4)]:
  x,z=sx+dx,sz+dz;top=int(np.nonzero(a[:,z,x])[0][-1])-64
  for y in (68,69,top,top+1):points[x,y,z]=PALETTE[a[y+64,z,x]]
chunks=sorted({(sx//16,sz//16) for sx,y,sz in points})
# Confirm both an east edge chunk and the western reserved quarter.
for sx,sz in [(520,240),(24,24),(16,9),(530,250)]:
 for y in (68,69,70):points[sx,y,sz]=PALETTE[a[y+64,sz,sx]]
chunks=sorted({(sx//16,sz//16) for sx,y,sz in points})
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
    cmd(f'say M102_FORCE_{bidx}');wait(f'M102_FORCE_{bidx}',80,offset);time.sleep(5)
    indexes=[]
    for i,((x,y,z),b) in enumerate(entries):
     if (x//16,z//16) in group:cmd(f'execute if block {x} {y} {z} {b} run say M102_OK_{i}');indexes.append(i)
    for i in indexes:wait(r'M102_OK_'+str(i)+r'\b',100,offset)
    cmd('forceload remove all')
   offset=len(read());cmd('forceload remove all');cmd('save-all flush');wait('Saved the game',90,offset)
   cmd('stop');assert proc.wait(timeout=120)==0
   for err in ('Failed to read chunk','Exception loading chunk','Paper Watchdog Thread/ERROR'):assert err not in read()
   result.append(dict(round=round,startup_seconds=startup,checks=len(points),sampled_chunks=len(chunks),regions=2,exit=0));print(result[-1],flush=True)
  finally:
   if proc.poll() is None:
    try:cmd('stop');proc.wait(timeout=30)
    except Exception:proc.terminate();proc.wait(timeout=20)
(p/'paper-runtime-audit.json').write_text(json.dumps(dict(checks=result,server='Paper 26.3 #278'),indent=2))


