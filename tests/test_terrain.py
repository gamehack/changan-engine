from pathlib import Path
import sys,struct,zlib
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'integration'/'paper'))
from verify_anvil import parse
from changan_engine.terrain import engineering_heights,encode_chunk,write_regions,PALETTE,pack_values


def test_quantization_preserves_modern_surface_only():
    dem=np.full((16,16),400.0);dem[0,0]=400.5;dem[0,1]=401.5
    h=engineering_heights(dem,400,64)
    assert h.dtype==np.int16 and list(h[0,:3])==[65,66,64]
    assert np.max(np.abs(h-64-(dem-400)))<=.5

@pytest.mark.parametrize('bad',[np.zeros((15,16)),np.full((16,16),np.nan),np.full((16,16),-9999),np.full((16,16),10000),np.full((16,16),1000)])
def test_engineering_heights_fail_closed(bad):
    with pytest.raises(ValueError):engineering_heights(bad,400,64)


def unpack(arr,bits,index):return (arr[index//(64//bits)]>>((index%(64//bits))*bits))&((1<<bits)-1)


def block(chunk,x,y,z):
    sec=next(s for s in chunk['sections'] if s['Y']==y//16);bs=sec['block_states'];p=bs['palette'];i=(y%16)*256+z*16+x
    return p[unpack(bs['data'],max(4,(len(p)-1).bit_length()),i)] if 'data' in bs else p[0]


def test_chunk_5023_xy_height_and_material():
    h=np.full((16,16),65,dtype=np.int16);h[2,7]=80;role=np.zeros_like(h,dtype=np.uint8);role[2,7]=3;role[3,8]=4
    c=parse(encode_chunk(-1,32,h,role));assert c['DataVersion']==5023 and c['xPos']==-1 and c['zPos']==32 and c['yPos']==-4
    assert len(c['sections'])==24 and all(s['biomes']['palette']==['minecraft:plains'] for s in c['sections'])
    for x,z in [(7,2),(8,3),(0,0),(15,15)]:
        y=int(h[z,x]);assert block(c,x,y,z)==PALETTE[4+int(role[z,x])];assert block(c,x,y+1,z)==PALETTE[0];assert block(c,x,y-1,z)==PALETTE[3];assert block(c,x,-64,z)==PALETTE[1];assert block(c,x,0,z)==PALETTE[2]
        assert unpack(c['Heightmaps']['WORLD_SURFACE'],9,z*16+x)==y+65
    assert c['isLightOn']==0 and c['Status']=='minecraft:full'

@pytest.mark.parametrize('bad',['shape','role','height','float'])
def test_chunk_rejects_bad_data(bad):
    h=np.full((16,16),64,dtype=np.int16);r=np.zeros((16,16),dtype=np.uint8)
    if bad=='shape':h=h[:15];
    elif bad=='role':r[3,3]=10
    elif bad=='height':h[0,0]=320
    else:h=h.astype(float)
    with pytest.raises(ValueError):encode_chunk(0,0,h,r)


def test_region_coordinates_negative_and_crossing(tmp_path):
    h=np.full((32,32),64,dtype=np.int16);r=np.zeros_like(h,dtype=np.uint8)
    out=tmp_path/'region';result=write_regions(h,r,out,chunk_origin=(-1,31));assert result['chunks']==4 and result['regions']==4
    for x,z in [(-1,31),(0,31),(-1,32),(0,32)]:
      p=out/f'r.{x//32}.{z//32}.mca';b=p.read_bytes();index=(z%32)*32+x%32;offset=int.from_bytes(b[index*4:index*4+3],'big');assert offset>=2;pos=offset*4096;size=struct.unpack('>I',b[pos:pos+4])[0];assert b[pos+4]==2;c=parse(zlib.decompress(b[pos+5:pos+4+size]));assert (c['xPos'],c['zPos'])==(x,z)
    with pytest.raises(ValueError):write_regions(h,r,out)


def test_padded_words_have_no_cross_word_spill():
    v=np.arange(256,dtype=np.uint64);packed=pack_values(v,9);assert len(packed)==37*8
    w=struct.unpack('>'+('q'*37),packed);assert all(unpack(w,9,i)==i for i in range(256))
