import gzip
import hashlib
import struct
from changan_engine.model import CitySpec
from changan_engine.voxel import AIR, ROAD, WALL, build_scene
from changan_engine.schematic import encode_schematic
from changan_engine.cli import build


def _nbt_payload_types(raw: bytes):
    """Independent shallow structural inspector for generated NBT."""
    pos = 0
    def name():
        nonlocal pos
        n = int.from_bytes(raw[pos:pos+2], 'big'); pos += 2
        s = raw[pos:pos+n].decode(); pos += n
        return s
    def read(tag):
        nonlocal pos
        if tag == 1:
            v = raw[pos]; pos += 1; return v
        if tag == 2:
            v = struct.unpack_from('>h',raw,pos)[0]; pos += 2; return v
        if tag == 3:
            v = struct.unpack_from('>i',raw,pos)[0]; pos += 4; return v
        if tag == 7:
            n = struct.unpack_from('>i',raw,pos)[0]; pos += 4
            v = raw[pos:pos+n]; pos += n; return v
        if tag == 8:
            return name()
        if tag == 11:
            n=struct.unpack_from('>i',raw,pos)[0]; pos += 4
            arr=struct.unpack_from('>'+str(n)+'i', raw, pos); pos += 4*n; return arr
        if tag == 9:
            elem=raw[pos]; pos += 1
            n=struct.unpack_from('>i',raw,pos)[0]; pos += 4
            return [read(elem) for _ in range(n)]
        if tag == 10:
            obj={}
            while raw[pos]:
                t=raw[pos]; pos+=1
                k=name(); obj[k]=read(t)
            pos+=1
            return obj
        raise AssertionError(f'Unexpected NBT type {tag}')
    root_type=raw[pos]; pos+=1
    assert root_type == 10
    assert name() == ''
    root=read(root_type)
    assert pos==len(raw)
    return root


def test_scene_semantics():
    s=CitySpec(); w=build_scene(s)
    assert (w.width,w.height,w.length)==(256,32,256)
    assert w.get(128,4,128)==ROAD
    assert w.get(24,6,40)==WALL
    assert w.get(128,6,24)==AIR
    assert w.histogram()['tile'] > 1000


def test_reproducible_and_tiles():
    a=build_scene(CitySpec()); b=build_scene(CitySpec())
    assert a.sha256()==b.sha256()
    for z in range(0,256,64):
        for x in range(0,256,64):
            part=a.extract(x,z,64,64)
            for y in (0,4,6,10,16,24):
                for tx,tz in ((0,0),(12,27),(63,63)):
                    assert part.get(tx,y,tz)==a.get(x+tx,y,z+tz)


def test_schem_v3_tree_and_coordinates():
    scene=build_scene(CitySpec())
    data=encode_schematic(scene,3700)
    root=_nbt_payload_types(gzip.decompress(data))
    v=root['Schematic']
    assert (v['Version'],v['DataVersion'],v['Width'],v['Length'],v['Height']) == (3,3700,256,256,32)
    assert v['Offset']==(0,0,0)
    p=v['Blocks']['Palette']
    assert p['minecraft:air']==0 and p['minecraft:gravel']==3
    assert len(v['Blocks']['Data'])==256*256*32
    index=128+128*256+4*256*256
    assert v['Blocks']['Data'][index]==ROAD
    assert v['Blocks']['BlockEntities']==[]
    assert data==encode_schematic(scene,3700)


def test_outputs_and_manifest(tmp_path):
    a=build(tmp_path/'a',3700)
    b=build(tmp_path/'b',3700)
    assert len(a['tiles'])==16
    assert a==b
    assert (tmp_path/'a/preview.png').read_bytes().startswith(b'\x89PNG')
    for item, digest in a['artifacts'].items():
        assert hashlib.sha256((tmp_path/'a'/item).read_bytes()).hexdigest()==digest
    assert a['classification']=='D_SYNTHETIC_FIXTURE'


def test_invalid_spec():
    import pytest
    with pytest.raises(ValueError):
        CitySpec(width=64).validate()
    with pytest.raises(ValueError):
        CitySpec(classification='A_ARCHAEOLOGICAL').validate()

def test_manifest_paths_are_platform_independent(tmp_path):
    manifest = build(tmp_path / "artifact", 5023)
    assert "tiles/tile_x0000_z0000.schem" in manifest["artifacts"]
    assert all("\\" not in key for key in manifest["artifacts"])
    assert manifest["data_version"] == 5023
