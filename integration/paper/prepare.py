from pathlib import Path
import shutil,sys
from changan_engine.model import CitySpec
from changan_engine.voxel import PALETTE_ROLES,build_scene
from changan_engine.schematic import BLOCK_PALETTE
from changan_engine.cli import build
target=Path(sys.argv[1]).resolve()
assert target.name=="changan-test" and (target/"server.properties").exists()
out=target/"p3-fixture"
build(out,5023)
(out/"expected.bin").write_bytes(bytes(build_scene(CitySpec()).voxels))
(out/"palette.txt").write_text("\n".join(BLOCK_PALETTE[x] for x in PALETTE_ROLES)+"\n",encoding="ascii")
print("Fixture ready: 16 tiles, 2,097,152 expected blocks")
