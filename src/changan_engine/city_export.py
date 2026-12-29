"""Stage and export a complete synthetic city without retaining all chunk NBT."""
from copy import deepcopy
from pathlib import Path
import hashlib,json,os,tempfile
from .history import check
from .architecture import SYNTHETIC
from .streaming_city import region_positions,compile_region,audit_seams
from .composition import write_chunk_regions
from .incremental import canonical

def export_city(spec,destination,on_tile=None,on_region=None):
    positions=region_positions(spec)  # validate before touching destination
    dest=Path(destination).resolve()
    check(not dest.exists(),"Choose a new city output")
    dest.parent.mkdir(parents=True,exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix="."+dest.name+".incomplete-",dir=dest.parent))
    region_dir=stage/"region";region_dir.mkdir()
    regions={};audits={};count=0
    for rx,rz in positions:
        chunks,r=compile_region(spec,rx,rz,on_tile=on_tile)
        expected=256*min(2,spec["rows"]-rz*2)*min(2,spec["cols"]-rx*2)
        check(len(chunks)==r["chunks"]==expected,"Incorrect partial region chunk count")
        check(all(x//32==rx and z//32==rz for x,z in chunks),"Region coordinate mismatch")
        audits.update(r["audits"]);count+=expected
        scratch=stage/f"region-{rx}-{rz}"
        hashes=write_chunk_regions(chunks,scratch);name=f"r.{rx}.{rz}.mca"
        check(set(hashes)=={name},"Region output mismatch")
        os.rename(scratch/name,region_dir/name);scratch.rmdir()
        file=region_dir/name
        check(hashlib.sha256(file.read_bytes()).hexdigest()==hashes[name],"Region digest mismatch")
        info=dict(chunks=expected,sha256=hashes[name],size=file.stat().st_size)
        regions[name]=info
        del chunks,r
        if on_region:on_region(rx,rz,deepcopy(info))
    seams=audit_seams(spec,audits)
    wards=[]
    for key in sorted(audits):
        a=audits[key]
        wards.append({k:deepcopy(v) for k,v in a.items() if k not in ("edge_clear","edge_centers","halo_requirements")})
    check(count==spec["rows"]*spec["cols"]*256 and len(wards)==spec["rows"]*spec["cols"],"Incomplete full city")
    m=dict(schema="changan-streaming-city-export-v1",classification=SYNTHETIC,explicit_spec=deepcopy(spec),
        dimensions=[spec["cols"]*256,32,spec["rows"]*256],ward_count=len(wards),court_count=len(wards)*16,
        gate_count=len(wards)*4,chunks=count,regions=regions,seams=seams,wards=wards,
        historical_ready=False,publishable_geometry=False,origin_approved=False,
        max_ward_voxels=256*32*256,max_region_chunks=max(x["chunks"] for x in regions.values()))
    (stage/"manifest.json").write_bytes(canonical(m)+b"\n")
    check(not dest.exists(),"Destination appeared")
    os.rename(stage,dest)
    return m
