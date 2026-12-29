import pytest
from changan_engine.daming_attachment import candidate_offset,relocate,chunks_in_region,append_north
from changan_engine.schematic import _int
from changan_engine.composition import write_chunk_regions
import hashlib

def test_shift_reversible():
    raw=_int('xPos',-2)+_int('zPos',4)+b'static'
    n=relocate(raw,(-2,4),(146,2))
    assert relocate(n,(146,2),(-2,4))==raw
    with pytest.raises(ValueError):relocate(raw+_int('xPos',-2),(-2,4),(146,2))

def test_north_only(tmp_path):
    src=tmp_path/'src';chunks={}
    for i in range(-1,4):
        raw=_int('xPos',0)+_int('zPos',i);h=hashlib.sha256(raw).hexdigest()
        chunks[0,i]=(h,h,raw)
    write_chunk_regions(chunks,src)
    dst=tmp_path/'dst';report,count=append_north(src,dst,2368,-32)
    assert count==3
    v=dict(chunks_in_region(dst/'r.4.-1.mca'))
    assert set(v)=={(148,-3),(148,-2),(148,-1)}
    assert candidate_offset(2370.321)==(2368,-32)
    with pytest.raises(ValueError):append_north(src,tmp_path/'bad',2369,-32)
