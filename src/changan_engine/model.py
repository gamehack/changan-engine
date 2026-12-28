"""Platform-neutral test-fixture city model. Units are metres, X east, Z south.

These are synthetic design parameters and MUST NOT be mistaken for Tang evidence.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
import json
from pathlib import Path


@dataclass(frozen=True)
class Courtyard:
    center_x: int
    center_z: int
    width: int = 56
    depth: int = 56
    orientation: str = "south"
    roof_pitch_percent: int = 55

    def validate(self, width: int, length: int) -> None:
        if type(self.roof_pitch_percent) is not int or not 20 <= self.roof_pitch_percent <= 80:
            raise ValueError("Roof pitch percent must be an integer between 20 and 80")
        if self.orientation != "south":
            raise ValueError("MVP grammar supports south-facing compounds only")
        if min(self.width, self.depth) < 32 or self.width % 2 or self.depth % 2:
            raise ValueError("Compound widths and depths must be even and >= 32")
        if not (8 <= self.center_x - self.width // 2 and self.center_x + self.width // 2 < width - 8):
            raise ValueError("Compound out of X bounds")
        if not (8 <= self.center_z - self.depth // 2 and self.center_z + self.depth // 2 < length - 8):
            raise ValueError("Compound out of Z bounds")


@dataclass(frozen=True)
class CitySpec:
    width: int = 256
    length: int = 256
    height: int = 32
    ground_y: int = 4
    wall_inset: int = 24
    road_width: int = 12
    wall_height: int = 5
    seed: int = 108
    classification: str = "D_SYNTHETIC_FIXTURE"
    courtyards: tuple[Courtyard, ...] = (
        Courtyard(79, 79), Courtyard(177, 79), Courtyard(79, 177), Courtyard(177, 177)
    )

    def validate(self) -> None:
        if self.classification != "D_SYNTHETIC_FIXTURE":
            raise ValueError("This generator only accepts clearly marked synthetic fixtures")
        if self.width < 128 or self.length < 128 or max(self.width, self.length, self.height) > 32767:
            raise ValueError("Unsupported synthetic world dimensions")
        if self.height < 24 or self.ground_y < 3 or self.ground_y + 15 >= self.height:
            raise ValueError("Insufficient build height")
        if self.wall_height < 1 or self.ground_y + self.wall_height + 3 > self.height:
            raise ValueError("Wall height exceeds scene")
        if self.wall_inset < 12 or self.road_width < 6 or self.road_width % 2:
            raise ValueError("Invalid street or wall widths")
        if self.wall_inset >= min(self.width, self.length) // 3:
            raise ValueError("Wall inset too large")
        if not self.courtyards:
            raise ValueError("At least one courtyard required")
        for compound in self.courtyards:
            compound.validate(self.width, self.length)
            max_rise = round(((compound.width - 19) // 2) * compound.roof_pitch_percent / 100)
            if self.ground_y + 8 + max_rise >= self.height:
                raise ValueError("Compound roof height exceeds scene")

    def to_dict(self) -> dict:
        return asdict(self)


def save_spec(spec: CitySpec, target: Path) -> None:
    target.write_text(json.dumps(spec.to_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def read_spec(path: Path) -> CitySpec:
    values = json.loads(path.read_text(encoding="utf-8"))
    values["courtyards"] = tuple(Courtyard(**c) for c in values["courtyards"])
    spec = CitySpec(**values)
    spec.validate()
    return spec
