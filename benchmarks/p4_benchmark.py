"""P4 controlled 256/1024 m synthetic workload; separate worker JVM-free
Python processes, three repetitions, same input for delta and cold changed.
Results are host-specific, not production-scale forecasts."""
from __future__ import annotations
import argparse
import ctypes
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
from dataclasses import replace
from changan_engine.model import CitySpec,Courtyard
from changan_engine.incremental import build_tiled,assemble
from changan_engine.voxel import build_scene

def peak_bytes():
    if sys.platform=="win32":
        class PMC(ctypes.Structure):
            _fields_=[("cb",ctypes.c_uint32),("PageFaultCount",ctypes.c_uint32)]+[(s,ctypes.c_size_t) for s in (
                "PeakWorkingSetSize","WorkingSetSize","QuotaPeakPagedPoolUsage","QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage","QuotaNonPagedPoolUsage","PagefileUsage","PeakPagefileUsage")]
        k=ctypes.windll.kernel32
        k.GetCurrentProcess.restype=ctypes.c_void_p
        q=ctypes.windll.psapi.GetProcessMemoryInfo
        q.argtypes=[ctypes.c_void_p,ctypes.POINTER(PMC),ctypes.c_uint32]
        p=PMC();p.cb=ctypes.sizeof(p)
        if not q(k.GetCurrentProcess(),ctypes.byref(p),p.cb):raise ctypes.WinError()
        return int(p.PeakWorkingSetSize)
    import resource
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=="darwin" else 1024))

def fixture(size,changed=False):
    centers=list(range(79,size-28-8,98))
    spec=replace(CitySpec(),width=size,length=size,
                 courtyards=tuple(Courtyard(x,z) for z in centers for x in centers))
    if changed:spec=replace(spec,courtyards=(replace(spec.courtyards[0],roof_pitch_percent=40),*spec.courtyards[1:]))
    return spec

def worker(args):
    spec=fixture(args.size,args.changed)
    begin=time.perf_counter()
    result=build_tiled(spec,args.output,5023,baseline=args.baseline)
    elapsed=time.perf_counter()-begin
    total=sum(p.stat().st_size for p in args.output.rglob("*") if p.is_file())
    print(json.dumps({"seconds":elapsed,"peak_rss_bytes":peak_bytes(),"disk_bytes":total,
                      "built_tiles":result["built_tiles"],"reused_tiles":result["reused_tiles"]}))

def suite(args):
    root=args.output.resolve()
    root.mkdir(parents=True)
    all_rows=[]
    for size in (256,1024):
        for rep in range(1,4):
            paths={n:root/f"s{size}-r{rep}-{n}" for n in ("base","delta","cold")}
            for mode in paths:
                cmd=[sys.executable,__file__,"--worker","--size",str(size),"--output",str(paths[mode])]
                if mode!="base":cmd+=["--changed"]
                if mode=="delta":cmd+=["--baseline",str(paths["base"])]
                p=subprocess.run(cmd,check=True,capture_output=True,text=True)
                row=json.loads(p.stdout);row.update(size=size,repeat=rep,mode=mode)
                all_rows.append(row)
                print(row,flush=True)
            assert (paths["delta"]/"manifest.json").read_bytes()==(paths["cold"]/"manifest.json").read_bytes()
            if rep==1:
                expected=build_scene(fixture(size,True))
                assert assemble(paths["delta"]).voxels==expected.voxels
                print(f"FULL_RECONSTRUCTION_MATCH {size}x{size} {len(expected.voxels)} blocks sha256={expected.sha256()}",flush=True)
    report={"python":platform.python_version(),"platform":platform.platform(),"rows":all_rows,"summaries":[]}
    for size in (256,1024):
        rows=[r for r in all_rows if r["size"]==size]
        out={"size":size,"courtyards":len(fixture(size).courtyards),"blocks":size*size*32}
        for mode in ("base","delta","cold"):
            group=[r for r in rows if r["mode"]==mode]
            times=[r["seconds"] for r in group]
            out[mode]={"median_seconds":statistics.median(times),"min_seconds":min(times),"max_seconds":max(times),
                       "median_peak_rss_mib":statistics.median(r["peak_rss_bytes"] for r in group)/2**20,
                       "disk_bytes":group[0]["disk_bytes"],"built_tiles":group[0]["built_tiles"],
                       "reused_tiles":group[0]["reused_tiles"]}
        out["delta_speedup_vs_cold"]=out["cold"]["median_seconds"]/out["delta"]["median_seconds"]
        report["summaries"].append(out)
    (root/"benchmark.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report["summaries"],indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--worker",action="store_true")
    p.add_argument("--size",type=int)
    p.add_argument("--changed",action="store_true")
    p.add_argument("--baseline",type=Path)
    args=p.parse_args()
    worker(args) if args.worker else suite(args)
