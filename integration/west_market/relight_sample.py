"""Independent Paper relight and live command verification for WM1."""
from pathlib import Path
import json,hashlib,shutil,re,subprocess,time,sys,os
P=Path("build/west-market-wm-20261230")
ROOT=Path("C:/Minecraft/changan-test-west-market-wm")
SOURCE=P/(sys.argv[1] if len(sys.argv)>1 else "WM1_NE_Raw")
WORLD=sys.argv[2] if len(sys.argv)>2 else "wm1-world"
BASE=Path("C:/Minecraft/changan-test-m220-final")
JAR="paper-26.3-278.jar"
JAVA=r"C:\Program Files\Microsoft\jdk-25.0.5.103-hotspot\bin\java.exe"
if not ROOT.exists():
    ROOT.mkdir()
    for f in (JAR,"eula.txt"):shutil.copy2(BASE/f,ROOT/f)
    for d in ("cache","libraries","versions"):shutil.copytree(BASE/d,ROOT/d)
assert not (ROOT/WORLD).exists()
shutil.copytree(SOURCE,ROOT/WORLD)
props={"server-ip":"127.0.0.1","server-port":"25576","online-mode":"true","enable-rcon":"false","enable-query":"false","allow-nether":"false","generate-structures":"false","level-type":"minecraft:flat","level-name":WORLD,"gamemode":"creative","difficulty":"peaceful","view-distance":"3","simulation-distance":"3","max-players":"1","spawn-protection":"0","enable-command-block":"false","motd":"Private WM1 rendering verification"}
(ROOT/"server.properties").write_text("".join(k+"="+v+"\n" for k,v in props.items()),encoding="ascii")
pts=json.loads((P/"wm1-points.json").read_text())
log=P/"wm1-paper.log"
with log.open("wb") as out:
    proc=subprocess.Popen([JAVA,"-Xms256m","-Xmx"+os.environ.get("WM_HEAP","1536m"),"-XX:ActiveProcessorCount="+os.environ.get("WM_CPU","3"),"-Dterminal.jline=false","-Dterminal.ansi=false","-jar",JAR,"nogui"],cwd=ROOT,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
    def read(off=0):
        with log.open("rb") as f:f.seek(off);return f.read().decode("utf8",errors="replace")
    def wait(pattern,timeout=150,off=0):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if re.search(pattern,read(off)):return
            if proc.poll() is not None:raise RuntimeError(read(off)[-4000:])
            time.sleep(.25)
        raise TimeoutError(pattern+" "+read(off)[-3000:])
    def cmd(s):proc.stdin.write((s+"\n").encode());proc.stdin.flush()
    try:
        wait(r"Done \([^)]+\)!")
        cmd("forceload add 0 0 127 127")
        time.sleep(10)
        off=log.stat().st_size
        for i,(x,y,z,b) in enumerate(pts):cmd(f"execute if block {x} {y} {z} {b} run say WM1_OK_{i}")
        for z in range(8):
            for x in range(8):cmd(f"execute if loaded {x*16} 69 {z*16} run say WM1_LOADED_{z*8+x}")
        cmd("say WM1_END");wait("WM1_END",120,off)
        passed={int(i) for i in re.findall(r"WM1_OK_(\d+)\b",read(off))}
        loaded={int(i) for i in re.findall(r"WM1_LOADED_(\d+)\b",read(off))}
        if len(loaded)!=64 or len(passed)!=len(pts):
            (P/"wm1-paper-misses.json").write_text(json.dumps({"missing":[pts[i] for i in sorted(set(range(len(pts)))-passed)],"chunks_loaded":len(loaded)},indent=2))
        cmd("save-all flush");wait("Saved the game",120,off)
        cmd("forceload remove all")
        cmd("stop");assert proc.wait(timeout=120)==0
        report={"passed":len(passed),"total":len(pts),"loaded":len(loaded),"runtime":str(ROOT/WORLD),"exit":proc.returncode}
        (P/"wm1-paper-audit.json").write_text(json.dumps(report,indent=2))
        print(report,flush=True)
        assert len(loaded)==64 and len(passed)==len(pts)
    finally:
        if proc.poll() is None:
            try:cmd("stop");proc.wait(timeout=60)
            except Exception:proc.terminate();proc.wait(timeout=30)



