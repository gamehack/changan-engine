"""WM3 isolated batched Paper runtime audit; never touches an existing world."""
from pathlib import Path
import json,shutil,re,subprocess,time,os,datetime
P=Path(os.environ.get('WM_STAGE','build/west-market-wm-20261230'));ROOT=Path('C:/Minecraft/changan-test-west-market-wm');WORLD=os.environ.get('WM_WORLD','wm3-market-world');SOURCE=P/'WM3_Market_Raw'
JAR='paper-26.3-278.jar';JAVA=r'C:\Program Files\Microsoft\jdk-25.0.5.103-hotspot\bin\java.exe'
m=json.loads((P/'wm3-raw-audit.json').read_text()); NX,NZ=m['chunk_dims'];pts=json.loads((P/'wm3-points.json').read_text())
assert not (ROOT/WORLD).exists();shutil.copytree(SOURCE,ROOT/WORLD)
props={'server-ip':'127.0.0.1','server-port':'25576','online-mode':'true','enable-rcon':'false','enable-query':'false','allow-nether':'false','generate-structures':'false','level-type':'minecraft:flat','level-name':WORLD,'gamemode':'creative','difficulty':'peaceful','view-distance':'3','simulation-distance':'3','max-players':'1','spawn-protection':'0','enable-command-block':'false','motd':'Private WM3 market verification'}
(ROOT/'server.properties').write_text(''.join(k+'='+v+'\n' for k,v in props.items()),encoding='ascii')
log=P/'wm3-paper.log'; progress=P/'wm3-paper-progress.json';passed=set(); loaded=set();misses=[]
with log.open('wb') as out:
    proc=subprocess.Popen([JAVA,'-Xms256m','-Xmx'+os.environ.get('WM_HEAP','1408m'),'-XX:ActiveProcessorCount=2','-Dterminal.jline=false','-Dterminal.ansi=false','-jar',JAR,'nogui'],cwd=ROOT,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    def read(off=0):
        with log.open('rb') as f:f.seek(off);return f.read().decode('utf8',errors='replace')
    def wait(pattern,off=0,timeout=180):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if re.search(pattern,read(off)):return
            if proc.poll() is not None:raise RuntimeError(read(off)[-4000:])
            time.sleep(.25)
        raise TimeoutError(pattern+' '+read(off)[-3000:])
    def cmd(s):proc.stdin.write((s+'\n').encode());proc.stdin.flush()
    def state(batch,mode):
        progress.write_text(json.dumps(dict(when=datetime.datetime.now().astimezone().isoformat(),batch=batch,state=mode,loaded=len(loaded),chunks=NX*NZ,passed=len(passed),points=len(pts),misses=len(misses)),indent=2))
    try:
        wait(r'Done \([^)]+\)!');batch=0
        for bz in range(0,NZ,10):
            for bx in range(0,NX,10):
                batch+=1;X=min(NX,bx+10);Z=min(NZ,bz+10);ids={z*NX+x for z in range(bz,Z) for x in range(bx,X)}
                state(batch,'loading');cmd(f'forceload add {bx*16} {bz*16} {X*16-1} {Z*16-1}')
                todo=ids.copy()
                for attempt in range(8):
                    time.sleep(5);off=log.stat().st_size
                    for i in sorted(todo):cmd(f'execute if loaded {i%NX*16} 69 {i//NX*16} run say WM3_LOADED_{i}')
                    marker=f'WM3_LOAD_END_{batch}_{attempt}';cmd('say '+marker);wait(marker,off)
                    got={int(i) for i in re.findall(r'WM3_LOADED_(\d+)\b',read(off))};todo-=got;loaded|=got
                    if not todo:break
                if todo:raise RuntimeError(f'Batch {batch} unloaded {sorted(todo)}')
                local=[(i,(x,y,z,b)) for i,(x,y,z,b) in enumerate(pts) if bx<=x//16<X and bz<=z//16<Z]
                off=log.stat().st_size
                for i,(x,y,z,b) in local:cmd(f'execute if block {x} {y} {z} {b} run say WM3_OK_{i}')
                marker=f'WM3_CHECK_END_{batch}';cmd('say '+marker);wait(marker,off)
                got={int(i) for i in re.findall(r'WM3_OK_(\d+)\b',read(off))};passed|=got
                misses.extend([{'index':i,'point':p} for i,p in local if i not in got])
                off=log.stat().st_size;cmd('save-all flush');wait('Saved the game',off,timeout=180)
                cmd('forceload remove all');state(batch,'saved');time.sleep(2)
        cmd('stop');assert proc.wait(timeout=180)==0
        report=dict(passed=len(passed),total=len(pts),loaded=len(loaded),expected_chunks=NX*NZ,exit=proc.returncode,misses=misses,runtime=str(ROOT/WORLD))
        (P/'wm3-paper-audit.json').write_text(json.dumps(report,indent=2));state(batch,'done' if not misses else 'block_misses');print({k:v for k,v in report.items() if k!='misses'},flush=True)
        assert loaded==set(range(NX*NZ)) and len(passed)==len(pts)
    finally:
        if proc.poll() is None:
            try:cmd('stop');proc.wait(timeout=90)
            except Exception:proc.terminate();proc.wait(timeout=30)
