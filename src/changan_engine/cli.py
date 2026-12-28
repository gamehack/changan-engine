"""Command-line entry point for reproducible synthetic scene generation."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
from .model import CitySpec, read_spec, save_spec
from .preview import save_topdown
from .schematic import save_schematic
from .voxel import build_scene


def build(output: Path, data_version: int, tile_size: int = 64, spec_path: Path | None = None) -> dict:
    spec = read_spec(spec_path) if spec_path else CitySpec()
    spec.validate()
    if tile_size < 16 or tile_size > 256 or tile_size % 16 != 0:
        raise ValueError("tile-size must be 16..256 and a multiple of 16")
    output.mkdir(parents=True, exist_ok=True)
    save_spec(spec, output / "city.json")
    scene = build_scene(spec)
    save_topdown(scene, output / "preview.png", scale=2)
    save_schematic(scene, output / "full.schem", data_version, "Changan synthetic full fixture")
    pieces: list[dict] = []
    for z in range(0, spec.length, tile_size):
        for x in range(0, spec.width, tile_size):
            size_x = min(tile_size, spec.width - x)
            size_z = min(tile_size, spec.length - z)
            name = f"tile_x{x:04d}_z{z:04d}.schem"
            part = scene.extract(x, z, size_x, size_z)
            save_schematic(part, output / "tiles" / name, data_version, name)
            pieces.append({"file": "tiles/" + name, "x": x, "z": z,
                           "width": size_x, "length": size_z, "sha256": part.sha256()})
    artifacts = sorted(p for p in output.rglob("*") if p.is_file() and p.name != "manifest.json")
    manifest = {
        "schema": "changan-poc-manifest-v1",
        "classification": spec.classification,
        "notice": "SYNTHETIC TECHNICAL FIXTURE, NOT A HISTORICAL RECONSTRUCTION",
        "spec_sha256": hashlib.sha256((output / "city.json").read_bytes()).hexdigest(),
        "voxel_sha256": scene.sha256(),
        "data_version": data_version,
        "size": {"x": scene.width, "y": scene.height, "z": scene.length},
        "roles": scene.histogram(),
        "tiles": pieces,
        "artifacts": {p.relative_to(output).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in artifacts},
    }
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description="Generate original, synthetic, automated changan-engine POC")
    ap.add_argument("--output", type=Path, default=Path("build/poc"))
    ap.add_argument("--spec", type=Path, default=None, help="Path to a CitySpec JSON file")
    ap.add_argument("--tile-size", type=int, default=64)
    ap.add_argument("--data-version", type=int, default=3700,
                    help="Minecraft target DataVersion (default 3700 = MC Java 1.20.4 TEST ONLY)")
    args = ap.parse_args()
    result = build(args.output, args.data_version, args.tile_size, args.spec)
    print(json.dumps({"output": str(args.output), "voxel_sha256": result["voxel_sha256"],
                      "tile_count": len(result["tiles"]), "data_version": result["data_version"]}, indent=2))

if __name__ == "__main__":
    main()
