"""Produce a PNG top-down render using only Python's standard library."""
from __future__ import annotations
import struct
import zlib
from pathlib import Path
from .voxel import VoxelScene

COLORS = (
    (230, 235, 242),
    (126, 91, 62),
    (143, 174, 112),
    (188, 171, 149),
    (185, 170, 147),
    (105, 109, 108),
    (105, 72, 46),
    (74, 87, 110),
    (178, 173, 156),
)


def _chunk(tag: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body) & 0xffffffff)


def save_topdown(scene: VoxelScene, path: Path, scale: int = 2) -> None:
    if not 1 <= scale <= 8:
        raise ValueError("Scale must be between 1 and 8")
    rows = bytearray()
    plane = scene.width * scene.length
    for z in range(scene.length):
        row = bytearray()
        for x in range(scene.width):
            color = COLORS[0]
            for y in range(scene.height - 1, -1, -1):
                block = scene.voxels[x + z * scene.width + y * plane]
                if block:
                    color = COLORS[block]
                    break
            row += bytes(color) * scale
        scanline = b"\x00" + row
        rows += scanline * scale
    width = scene.width * scale
    height = scene.length * scale
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">2I5B", width, height, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(bytes(rows), level=6))
    png += _chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)
