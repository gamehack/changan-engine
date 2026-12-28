"""Sponge Schematic v3 writer, pure Python with stdlib NBT encoding.

Reference: https://github.com/SpongePowered/Schematic-Specification/blob/master/versions/schematic-3.md
Does not assume or emulate a complete Anvil chunk/world writer.
"""
from __future__ import annotations
import gzip
import io
import struct
from pathlib import Path
from .voxel import VoxelScene, PALETTE_ROLES

BLOCK_PALETTE: dict[str, str] = {
    "air": "minecraft:air",
    "soil": "minecraft:dirt",
    "grass": "minecraft:grass_block",
    "road": "minecraft:gravel",
    "wall": "minecraft:stone_bricks",
    "gate": "minecraft:polished_andesite",
    "wood": "minecraft:oak_log",
    "tile": "minecraft:deepslate_tiles",
    "stone": "minecraft:stone",
}


def _utf(text: str) -> bytes:
    payload = text.encode("utf-8")
    return struct.pack(">H", len(payload)) + payload


def _tag(type_id: int, name: str, payload: bytes) -> bytes:
    return bytes([type_id]) + _utf(name) + payload


def _num(value: int, size: str) -> bytes:
    return struct.pack(">" + size, value)


def _compound(name: str, fields: list[bytes]) -> bytes:
    return _tag(10, name, b"".join(fields) + b"\x00")


def _int(name: str, value: int) -> bytes:
    return _tag(3, name, _num(value, "i"))


def _short(name: str, value: int) -> bytes:
    return _tag(2, name, _num(value, "h"))


def _string(name: str, value: str) -> bytes:
    return _tag(8, name, _utf(value))


def _bytes(name: str, value: bytes) -> bytes:
    return _tag(7, name, _num(len(value), "i") + value)


def _ints(name: str, values: tuple[int, ...]) -> bytes:
    return _tag(11, name, _num(len(values), "i") + b"".join(_num(i, "i") for i in values))


def _empty_list(name: str) -> bytes:
    return _tag(9, name, b"\x0a" + _num(0, "i"))


def _varint(value: int) -> bytes:
    if value < 0:
        raise ValueError("Palette indexes must be nonnegative")
    out = bytearray()
    while True:
        bits = value & 0x7f
        value >>= 7
        if value:
            out.append(bits | 0x80)
        else:
            out.append(bits)
            break
    return bytes(out)


def encode_schematic(scene: VoxelScene, data_version: int, name: str = "Changan PoC") -> bytes:
    if data_version <= 0:
        raise ValueError("Provide target Minecraft's real DataVersion")
    if any(dim > 32767 or dim <= 0 for dim in (scene.width, scene.height, scene.length)):
        raise ValueError("Schematic dimensions must fit unsigned NBT short within positive signed range")
    if max(scene.voxels) >= len(PALETTE_ROLES):
        raise ValueError("Unknown semantic material in voxel array")
    palette = _compound("Palette", [
        _int(BLOCK_PALETTE[role], i) for i, role in enumerate(PALETTE_ROLES)
    ])
    data = bytes(scene.voxels)
    fields = [
        _int("Version", 3),
        _int("DataVersion", data_version),
        _short("Width", scene.width), _short("Height", scene.height), _short("Length", scene.length),
        _ints("Offset", (0, 0, 0)),
        _compound("Metadata", [_string("Name", name), _string("Author", "changan-engine")]),
        _compound("Blocks", [palette, _bytes("Data", data), _empty_list("BlockEntities")]),
    ]
    raw = _compound("", [_compound("Schematic", fields)])
    buffer = io.BytesIO()
    with gzip.GzipFile(fileobj=buffer, mode="wb", mtime=0, filename="") as gz:
        gz.write(raw)
    return buffer.getvalue()


def save_schematic(scene: VoxelScene, path: Path, data_version: int, name: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encode_schematic(scene, data_version=data_version, name=name))
