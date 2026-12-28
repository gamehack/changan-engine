"""Deterministic material-semantic voxel raster, without Minecraft dependencies."""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
import hashlib
import math
from .model import CitySpec, Courtyard

AIR = 0
SOIL = 1
GRASS = 2
ROAD = 3
WALL = 4
GATE = 5
WOOD = 6
TILE = 7
STONE = 8
PALETTE_ROLES = ("air", "soil", "grass", "road", "wall", "gate", "wood", "tile", "stone")


@dataclass
class VoxelScene:
    width: int
    height: int
    length: int
    voxels: bytearray

    @classmethod
    def empty(cls, width: int, height: int, length: int) -> "VoxelScene":
        return cls(width, height, length, bytearray(width * height * length))

    def _index(self, x: int, y: int, z: int) -> int:
        if not (0 <= x < self.width and 0 <= y < self.height and 0 <= z < self.length):
            raise IndexError((x, y, z))
        return x + z * self.width + y * self.width * self.length

    def get(self, x: int, y: int, z: int) -> int:
        return self.voxels[self._index(x, y, z)]

    def put(self, x: int, y: int, z: int, role: int) -> None:
        if not (0 <= role < len(PALETTE_ROLES)):
            raise ValueError("Unknown material role")
        self.voxels[self._index(x, y, z)] = role

    def fill(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int, role: int) -> None:
        if not (0 <= x0 <= x1 <= self.width and 0 <= y0 <= y1 <= self.height
                and 0 <= z0 <= z1 <= self.length):
            raise ValueError("Out-of-bounds box")
        data = bytes([role]) * (x1 - x0)
        stride = self.width
        plane = self.width * self.length
        for y in range(y0, y1):
            for z in range(z0, z1):
                start = x0 + z * stride + y * plane
                self.voxels[start:start + len(data)] = data

    def extract(self, x0: int, z0: int, size_x: int, size_z: int) -> "VoxelScene":
        if not (0 <= x0 and 0 <= z0 and x0 + size_x <= self.width and z0 + size_z <= self.length):
            raise ValueError("Tile outside scene")
        part = VoxelScene.empty(size_x, self.height, size_z)
        for y in range(self.height):
            for z in range(size_z):
                src = x0 + (z0 + z) * self.width + y * self.width * self.length
                dst = z * size_x + y * size_x * size_z
                part.voxels[dst:dst + size_x] = self.voxels[src:src + size_x]
        return part

    def histogram(self) -> dict[str, int]:
        values = Counter(self.voxels)
        return {PALETTE_ROLES[k]: values[k] for k in sorted(values)}

    def sha256(self) -> str:
        return hashlib.sha256(self.voxels).hexdigest()


@dataclass
class _Raster:
    """Global-coordinate raster with clipping; owns only its local tile."""
    spec: CitySpec
    x0: int
    z0: int
    x1: int
    z1: int
    local: VoxelScene

    def put(self, x: int, y: int, z: int, role: int) -> None:
        if not (0 <= x < self.spec.width and 0 <= z < self.spec.length and 0 <= y < self.spec.height):
            raise ValueError("Global point outside scene")
        if self.x0 <= x < self.x1 and self.z0 <= z < self.z1:
            self.local.put(x-self.x0, y, z-self.z0, role)

    def fill(self, x0: int, x1: int, y0: int, y1: int, z0: int, z1: int, role: int) -> None:
        if not (0 <= x0 <= x1 <= self.spec.width and 0 <= z0 <= z1 <= self.spec.length
                and 0 <= y0 <= y1 <= self.spec.height):
            raise ValueError("Global box outside scene")
        a,b=max(x0,self.x0),min(x1,self.x1)
        c,d=max(z0,self.z0),min(z1,self.z1)
        if a<b and c<d:
            self.local.fill(a-self.x0,b-self.x0,y0,y1,c-self.z0,d-self.z0,role)


def intersects(c: Courtyard, x0: int, z0: int, x1: int, z1: int) -> bool:
    """Compound renders entirely inside this footprint, including its roofs."""
    a=c.center_x-c.width//2
    b=c.center_z-c.depth//2
    return a<x1 and x0<a+c.width and b<z1 and z0<b+c.depth


def _terrain_y(x: int, z: int, spec: CitySpec) -> int:
    inside = spec.wall_inset <= x < spec.width - spec.wall_inset and spec.wall_inset <= z < spec.length - spec.wall_inset
    return spec.ground_y if inside else spec.ground_y + int(math.sin(x / 13.0) * math.cos(z / 15.0) > 0.8)


def _terrain(scene: _Raster, spec: CitySpec) -> None:
    for z in range(scene.z0,scene.z1):
        for x in range(scene.x0,scene.x1):
            top = _terrain_y(x, z, spec)
            for y in range(top):
                scene.put(x, y, z, SOIL)
            scene.put(x, top, z, GRASS)


def _roads(scene: _Raster, spec: CitySpec) -> None:
    c_x, c_z = spec.width // 2, spec.length // 2
    r = spec.road_width // 2
    for x in range(max(c_x-r,scene.x0),min(c_x+r,scene.x1)):
        for z in range(scene.z0,scene.z1):
            scene.put(x, _terrain_y(x, z, spec), z, ROAD)
    for z in range(max(c_z-r,scene.z0),min(c_z+r,scene.z1)):
        for x in range(scene.x0,scene.x1):
            scene.put(x, _terrain_y(x, z, spec), z, ROAD)


def _wall(scene: _Raster, spec: CitySpec) -> None:
    i = spec.wall_inset
    x0, x1, z0, z1 = i, spec.width - i, i, spec.length - i
    base = spec.ground_y + 1
    h = spec.wall_height
    thickness = 3
    scene.fill(x0, x1, base, base + h, z0, z0 + thickness, WALL)
    scene.fill(x0, x1, base, base + h, z1 - thickness, z1, WALL)
    scene.fill(x0, x0 + thickness, base, base + h, z0, z1, WALL)
    scene.fill(x1 - thickness, x1, base, base + h, z0, z1, WALL)
    c_x, c_z = spec.width // 2, spec.length // 2
    r = spec.road_width // 2
    for x in range(c_x - r, c_x + r):
        scene.fill(x, x + 1, base, base + h, z0, z0 + thickness, AIR)
        scene.fill(x, x + 1, base, base + h, z1 - thickness, z1, AIR)
    for z in range(c_z - r, c_z + r):
        scene.fill(x0, x0 + thickness, base, base + h, z, z + 1, AIR)
        scene.fill(x1 - thickness, x1, base, base + h, z, z + 1, AIR)
    for x in (c_x - r - 1, c_x + r):
        scene.fill(x, x + 1, base, base + h + 2, z0, z0 + thickness, GATE)
        scene.fill(x, x + 1, base, base + h + 2, z1 - thickness, z1, GATE)
    for z in (c_z - r - 1, c_z + r):
        scene.fill(x0, x0 + thickness, base, base + h + 2, z, z + 1, GATE)
        scene.fill(x1 - thickness, x1, base, base + h + 2, z, z + 1, GATE)


def _roof(scene: _Raster, x0: int, x1: int, z0: int, z1: int, eave_y: int, pitch: int) -> None:
    for x in range(max(x0,scene.x0),min(x1,scene.x1)):
        rise = min(x - x0, x1 - 1 - x)
        y = eave_y + max(0, round(rise * pitch / 100))
        for z in range(max(z0,scene.z0),min(z1,scene.z1)):
            scene.put(x, y, z, TILE)


def _hall(scene: _Raster, x0: int, x1: int, z0: int, z1: int, floor_y: int, pitch: int) -> None:
    scene.fill(x0, x1, floor_y, floor_y + 1, z0, z1, STONE)
    for x in range(x0 + 2, x1 - 1, 6):
        for z in (z0 + 2, z1 - 3):
            scene.fill(x, x + 1, floor_y + 1, floor_y + 6, z, z + 1, WOOD)
    for z in range(z0 + 2, z1 - 1, 6):
        for x in (x0 + 2, x1 - 3):
            scene.fill(x, x + 1, floor_y + 1, floor_y + 6, z, z + 1, WOOD)
    _roof(scene, x0, x1, z0, z1, floor_y + 6, pitch)


def _compound(scene: _Raster, c: Courtyard, base: int) -> None:
    x0 = c.center_x - c.width // 2
    x1 = x0 + c.width
    z0 = c.center_z - c.depth // 2
    z1 = z0 + c.depth
    scene.fill(x0, x1, base, base + 1, z0, z1, STONE)
    scene.fill(x0, x1, base + 1, base + 4, z0, z0 + 1, WALL)
    scene.fill(x0, x1, base + 1, base + 4, z1 - 1, z1, WALL)
    scene.fill(x0, x0 + 1, base + 1, base + 4, z0, z1, WALL)
    scene.fill(x1 - 1, x1, base + 1, base + 4, z0, z1, WALL)
    mid = c.center_x
    scene.fill(mid - 3, mid + 3, base + 1, base + 4, z1 - 1, z1, AIR)
    _hall(scene, x0 + 9, x1 - 9, z0 + 3, z0 + 17, base + 1, c.roof_pitch_percent)
    _hall(scene, x0 + 5, x0 + 18, z0 + 20, z1 - 9, base + 1, c.roof_pitch_percent)
    _hall(scene, x1 - 18, x1 - 5, z0 + 20, z1 - 9, base + 1, c.roof_pitch_percent)


def build_tile(spec: CitySpec, x: int, z: int, width: int, length: int) -> VoxelScene:
    """Compile an independent tile; terrain and object positions stay global."""
    spec.validate()
    if width<=0 or length<=0 or not (0<=x<x+width<=spec.width and 0<=z<z+length<=spec.length):
        raise ValueError("Tile outside scene")
    part=VoxelScene.empty(width,spec.height,length)
    raster=_Raster(spec,x,z,x+width,z+length,part)
    _terrain(raster,spec)
    _roads(raster,spec)
    _wall(raster,spec)
    for c in spec.courtyards:
        if intersects(c,x,z,x+width,z+length):
            _compound(raster,c,spec.ground_y+1)
    # Structural substrate, not a light simulation: directly covered grass
    # under walls/foundations is soil from the outset (no hidden turf).
    plane=width*length
    for top in (spec.ground_y,spec.ground_y+1):
        for i in range(top*plane,(top+1)*plane):
            if part.voxels[i]==GRASS and part.voxels[i+plane] in (WALL,GATE,STONE,WOOD,TILE):
                part.voxels[i]=SOIL
    return part


def build_scene(spec: CitySpec) -> VoxelScene:
    """Dense reference / legacy full export. Production tiling calls build_tile."""
    return build_tile(spec,0,0,spec.width,spec.length)
