# ADR-0002 — M0 engineering acceptance and M1 gate

Status: **core synthetic generation-to-playable-world path verified** on
2026-12-28. P6 review complete; not the historical city or a production release.
Supersedes the stale implementation-limit statements of ADR-0001.

## Decisions
- Preserve platform-neutral city parameters / material semantics and an isolated
  Minecraft adapter. Keep Python tile compilation based on measured performance.
- Keep canonical compiler outputs immutable; a played world is a separate copy.
- Keep evidence registry operator-controlled; AI proposals cannot run code. Use
  reproducible offline outputs, with identity/sampling provenance explicitly
  unknown for the current Dot capture. Do not confuse grade D engineering inputs
  with historical claims.
- Paper/WorldEdit is the verified canonical save path. FAWE was independently
  verified in P3; no claim of FAWE delta performance or direct Anvil writing.
- Start M1 using real source registration, time scope and licensing; do not start
  construction of all 108 wards or buy hardware based on synthetic performance.

## M0 acceptance ledger
| Phase | Evidence | Status |
|---|---|---|
| P0 | HPX Python/JDK/Paper and WorldEdit/FAWE pinned by version and JAR hashes, isolated startup/save/stop | Core verified |
| P1 | Local metre coordinates, CitySpec, D-only evidence and typed proposal input; 256x256 test with measured 12m avenues/3m wall/4 gates/56m compounds | Core verified; different from illustrative initial 10m/2-gate fixture. Full city JSON Schema and negative world placement, GeoJSON/GPKG/real CRS deferred |
| P2 | Deterministic material-semantic tile compiler, Sponge v3; terrain, wall, gates, courtyards, pillars and simple gabled roof; top/south/east orthographic projections | Core verified; full researched architectural grammar (windows/eaves/roof curvature etc.) and independent glTF model deferred |
| P3 | WorldEdit and FAWE full import, fresh JVM and independent disk audits; actual vanilla 26.3 client | Verified for material IDs and relevant chunks |
| P4 | 256/1024m repeat benchmarks, affected tiles only, corruption refusal, interrupted staging/retry, exact replay; actual WorldEdit delta | Core verified; partial per-tile crash resumption, physical dedup and larger full-city performance deferred |
| P5 | Two live Dot-authored JSON turns, evidence rules, false/unsafe input refusal, roof rise 12 to 8, offline artifact replay | Core verified; automatic model API orchestration and actual evidence extraction deferred |
| P6 | New isolated P5 actual Paper baseline+delta, fresh JVM restart, independent disk and vanilla copy audit, actual client play/save, packaging | Verified |

No complete historic reconstruction, arbitrary city validity, real CRS/negative
world placement, general non-overlap solver, all blockstates/entity/lighting
or water simulations, long gameplay stability, FPS/MSPT/TPS benchmark, full
12km scale benchmark, or comprehensive distribution license review is claimed.
These are recorded gaps rather than hidden passes. M0 minimal technical
path is ready to inform M1; do not assert every original stretch criterion passed.

## Fresh P6 evidence
P5 first and corrected synthetic proposals were compiled at prior P5; P6
independently reverified manifests and exact geometry, then imported first
16 tiles into a fresh localhost-only Paper world, ran independent disk read,
imported exactly 4 changed tiles, and started a new JVM for full verification.
All three material audits (first, corrected after restart, exported vanilla)
read 256 chunks and 2,097,152 cells with zero mismatch. Final voxel hash:
598fc8583f4b68d4c1531d58e58bbcd7121b8e2efc53876435beaae341e8cec2.
Geometry audit independently surveyed two 12-block street sections, four wall
gaps, 3-block wall, four 56x56 non-overlapping stone platforms and clear spawn
floor. Exactly 1,924 material changes, 962 air-to-tile and 962 tile-to-air,
all within the revised compound; no unrelated changes. Cold manifest equal.

The fresh export was duplicated into HMCL as Changan M0 P6 Synthetic 26.3
(56 files verified identical before play). Real vanilla 26.3 local singleplayer
loaded at 22:59:42 BJT; screenshot at 22:59:53, save/stop at 23:00:18 and game
exit 23:00:26. Actual after-play disk audit: zero material mismatches.
No teleport test: commands disabled, not changed. This is a short rendering
and save test, not a long stability or whole-map visual survey.

## Failures/limits
- P3 synchronous 16-tile import triggered watchdog. One tile/tick and bounded
  verify fixed; watchdog left enabled.
- P3 server-to-vanilla first copy lacked generator metadata and included
  Paper datapack; dedicated export fixed. 9,012 grass changes in P3 play;
  corrected substrate in P4, only three observed during P4 run, zero in short P6.
- P4 CRLF serialization fixed, measurements replayed. P5 initial roof 65%
  failed independent target, revised once to 45%; not a historic judgement.
- No benchmark between FAWE and WorldEdit under equal resources. No load test.
- Source only, private generated data; no third-party jar or linked plugin
  binary distributed. Paper project license includes GPLv3 and permissive
  component terms: https://github.com/PaperMC/Paper/blob/main/LICENSE.md .
  WorldEdit 7.4.6 license: https://github.com/EngineHub/WorldEdit/blob/7.4.6/LICENSE.txt .
  FAWE 2.16.3 license includes WorldEdit GPLv3 and component terms:
  https://github.com/IntellectualSites/FastAsyncWorldEdit/blob/2.16.3/LICENSE.txt .
  Exact release artifact hashes in version-lock.json, not a full legal review.
  Minecraft client usage remains subject to Mojang EULA and Usage Guidelines.
  Keep real historical source/data licenses separate from code licensing.

## Reproduce
Use Python 3.12.13 and the test dependency versions recorded in version-lock.json.
See P3 integration README for official Paper download, EULA and isolated
configuration (127.0.0.1:25575, online-mode=true, no RCON, flat creative world).
P5 source is commit 0e2731691623e37b32b768e8bc143324afe3cab8.
P6 uses exactly these compiler bytes unchanged.

1. Run python -m pytest -q (39 tests).
2. Follow docs/P5-evidence-feedback.md to reproduce first, second and replay
   in new output dirs. Use actual filenames in the next command.
3. python benchmarks/p4_benchmark.py --output build/benchmark-new
4. python benchmarks/m0_review.py --first build/p5-first/tileset --second build/p5-second/tileset --replay build/p5-replay/tileset --benchmark build/benchmark-new/benchmark.json --output build/m0-geometry.json
5. Create fresh isolated changan-test-p6 test root with pinned Paper/WE,
   verified local dependencies, copied clean test settings. Build adapter:
   powershell -File integration/paper/build-adapter.ps1 -Root <test-root>
6. python integration/paper/p6_runtime.py <test-root> build/p5-first/tileset build/p5-second/tileset build/vanilla-demo-new
7. Open a separate copy of the demo in Java 26.3 singleplayer with legitimate
   account and save/quit. Never use a production map. Independent disk:
   python integration/paper/verify_anvil.py <test-root> --world <played-copy> --report-differences

P4 recorded medians from 3 independent processes: 256m 0.335s cold / 0.181s
delta, 12/16 reuse; 1024m 5.482s cold / 1.968s delta, 252/256 reuse.
Prior benchmark JSON retained; not repeated as a comparable game benchmark.
P6 reviewed actual prior benchmark file. Full M0 performance not extrapolated.

M1 gate: choose epoch and ward count interpretation; register exact sources,
units, georeferencing and uncertainty; establish coordinates before building.
