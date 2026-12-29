# M2.2 — procedural architecture specimens, private engineering only

## Gates and scope

Input is a validated M2.1 catalog + source ledger. The compiler resolves only
D_SYNTHETIC_FIXTURE variants with exact keys, parameter validation and bound
catalog/ledger digests. No archaeological dimensions, accepted claims, actual
city coordinates, historical material authenticity or commercial/publication
approval enter geometry. **All 24 historic parameters remain unresolved.**

Build with:
```sh
python -m changan_engine.modules --catalog <private-catalog.json> --ledger <private-ledger.json> --output <new-directory>
```

No output overwrite. The output contains individual Sponge v3 schematics
(DataVersion 5023), byte hashes, three orthographic PNGs per module, gallery
projections and 16 tiled schematics for a pinned local Paper test fixture.

## Engineering contracts

- x right/east, z south/front; y=0 foundation. All integer blocks local; heights
  above foundation distinguish dimensions from building height. Front
  projection views from +z toward north, side from x=0, vertical imagery
  top-to-bottom. Gallery is a synthetic 256×32×256 fixture with a continuous
  walkable stone baseline, not a city or georeferenced map.
- Courtyard: perimeter and south three-block entrance, a single open hall
  built from the courtyard's own engineering bearing dimensions, one-block
  eaves, synthetic 40% pitch. This is a layout specimen, not a complete
  historical dwelling or detailed doors/windows.
- Ward wall: full solid length, thickness and height with earth or brick
  proxy (Minecraft dirt or stone bricks); no collapse simulation.
- Ward gate: exact clear rectangular passage; solid piers and lintel,
  decorative band and flat cap. No eave/bracket authenticity implied.
- Roof: length along x (including end edges), bearing span along z with
  overhang both sides; stepped gable and simplified hip-gable silhouettes
  on a test support. These are not a traditional joinery/rafter model.
- Timber frame: x bay pitch, two column lines, beam layer, clear central
  volume. Reject overlapping column lines. Roof and frame independent;
  unlike a courtyard-derived roof, mismatched catalogue variants are never
  silently snapped together.
- Wall/gate composition validates common digests, dimensions and alignment.
  Two same wall modules join the gate's x faces, centered in gate depth.
  Gate passage remains open through all z. Gallery rejects mixed provenance,
  duplicates, mutated geometry, oversized slots; order deterministic.
- Current Minecraft materials inherited from the existing block palette.
  All coordinates, elevations, proportions, colors and modules are synthetic.
  PNGs represent opaque voxel projection; not physical architectural drawings.
  The private contact sheet is rendered directly from the same block data.

## Acceptance

- Local pytest: 200 passing including 24 new module tests (RED observed for
  missing compiler, missing exporter, overlapping frame columns and reversed
  front projection; then green). Includes corrupt inputs, gate clearance,
  wall/gate alignment, frame beams, projection orientation, bound modules,
  deterministic export and no overwrite.
- Actual ten private catalog presets plus one wall/gate assembly: independent
  replay of 77 files byte-identical, every standalone schematic independently
  decoded and matched to its gallery footprint; all occupied blocks in each
  module belong to a single face-connected component. 33 module views,
  3 gallery views; independent PNG checks, material palettes and hashes.
- Local Paper 26.3 #278 + WorldEdit 7.4.6 + existing pinned P3 test adapter:
  negative empty-world mismatch correctly rejected; 16 tiles imported, all
  2,097,152 blocks match; fresh JVM restart same 0 differences; independent
  Anvil disk readback and separate vanilla save each all 2,097,152 block
  materials match. Same geometry hashes after projection-only repair.
- New independent HMCL save copied and all 56 files hash-verified; actual
  client opening and subjective visual review still pending user. No formal
  Paper, Altare, server world, M1 data or main branch changed.
- Author self-review: scope, input boundaries, compatibility, output staging,
  opaque projection directions, module-to-gallery readback, and reproducible
  archive. Not an independent human review. No historical gate lifted.

Next M2.3: terrain-adaptive composition of synthetic modules on standalone
test terrain, placement and clipping/collision validation, reproducible chunk
updates. Historical geometry remains gated separately.
