# P4: independent tile compiler, exact incremental output, isolated game acceptance

This is still **D_SYNTHETIC_FIXTURE**, not historical reconstruction.
The P3 artifacts and existing HMCL save remain intact.

## Implementation

* Deterministic global-coordinate clipped tile raster: no dense full-city
  array for normal builds. Terrain/roads iterate local tile bounds; the
  wall and ordered intersecting courtyard primitives clip at exact edges.
* Each tile's dependency key includes global city parameters, bounds,
  DataVersion, normalized renderer source digest, and ordered intersecting
  courtyard parameters. Changing a courtyard roof pitch affects only its
  footprint. Moving/removing an object invalidates both old/new footprint
  tiles. Changes to globals, adapter or compiler invalidate all tiles.
* Raw tile and Sponge v3 hashes verified before use; invalid/corrupt baseline
  fails closed. The output is assembled in a unique same-volume staging
  directory; only a verified manifest becomes a published directory. A crash
  leaves an incomplete staging directory, never a valid target. A clean
  retry recomputes; existing exact verified target is a no-op. Partial
  per-tile crash resumption and deduplicated physical storage are future work.
* Grass directly underneath structural blocks is soil at generation time.
  This is a platform-neutral substrate rule, not a claim to simulate lighting.
  P3's original 14,860 buried grass cells are the only default material
  changes (9,012 were observed decaying in the P3 client session).
* Independent dense reconstruction is a QA helper (not a build dependency).
  Local coordinates begin at 0 in this PoC; negative world-origin placement
  remains a later adapter test, not a verified capability.

## Reproduction

From the project Python 3.12 environment:
    python -m changan_engine.incremental --output build/base --data-version 5023
    python -m changan_engine.incremental --output build/next --data-version 5023 --spec changed.json --baseline build/base
    python benchmarks/p4_benchmark.py --output build/benchmark-new
    python -m pytest -q

The tile-only output contains city.json and manifest.json, uncompressed
material byte arrays plus individual schematic files. No vendor binaries
or generated maps are committed. Use the recorded P3 isolated Paper 26.3
configuration with a fresh changan-test-p4 directory and WorldEdit 7.4.6.
Build the test adapter with integration/paper/build-adapter.ps1. Then:
    python integration/paper/p4_runtime.py <test-root> <256m-base> <256m-delta>

The P4 test imports the fresh baseline's 16 tiles, confirms saved Anvil
blocks, then imports just four changed tiles and verifies all 2,097,152
materials, including the unchanged twelve tile regions, after a fresh JVM
restart and independent disk readback. No production world is touched.

## HPX measured performance (2026-12-28)

Python 3.12.13, Windows 11, Ryzen 7 PRO 6850HS. Three separate-process
repetitions for baseline, local roof edit and cold changed build at each
size; includes artifact writing, copy/hash verification and atomic publish.
Each delta manifest byte-identical to corresponding cold manifest. Independent
assembled world comparison against dense reference at each size identical.
No Java import, model inference, render, or user/game load included.

| Size | Courtyards | Voxels | Cold changed median | Delta median | Reused | Peak RSS delta median |
|---|---:|---:|---:|---:|---:|---:|
| 256x256x32 | 4 | 2,097,152 | 0.335s | 0.181s | 12/16 | 23.00 MiB |
| 1024x1024x32 | 100 | 33,554,432 | 5.482s | 1.968s | 252/256 | 23.83 MiB |

1024m delta time reduction ~64.1%, 2.78x speedup; tile recomputation only
4/256. 1024m complete output 33,874,271 bytes; copies currently duplicate
bytes, not an incremental disk-space saving. No reason to replace the
Python tile renderer with Rust yet; measure at larger sizes and real terrain
before picking a technology. Benchmarks not full-city performance guarantees.

P4 runtime comparison: genuine WorldEdit 7.4.6 / Paper #278,
negative-control PASS, 16 baseline tiles, 4 actual delta tiles
(0,0), (64,0), (0,64), (64,64); both complete 256-chunk worlds'
disk audits 2,097,152 materials, 0 mismatches after saved/restarted.
P3's WorldEdit and FAWE independent acceptance remains unchanged; P4
incremental runtime test uses WorldEdit only.

## Final serialization and client runtime evidence

The initial Windows JSON outputs were CRLF despite platform-independent
paths. A new regression first failed, then city/manifest output switched to
explicit LF. Final benchmark was repeated three times; all 256 and 1024
raw/schematic hashes match the pre-LF versions, preserving the exact
materials validated by the actual Paper server. The final table above
uses that repeat; 1024 delta range 1.435–2.100s and cold changed range
5.454–5.589s. OS file cache was not cleared.

Real vanilla client 26.3 loaded the exported P4 delta world at 22:13:55
BJT, rendered normally, and saved/quit at 22:15:50. Two screenshots.
Strict disk comparison of the 2,097,152 cells after 115 seconds of actual
play found 3 grass_block->dirt changes (vs 9,012 P3 changes after 71s).
All 14,860 initially buried grass locations were corrected before generation;
none of the three remaining changed columns were covered. Paper had
isLightOn=0 with saved skylight 15; vanilla after save isLightOn=1 and
skylight 15. A transient relighting effect is possible but not proven.
No other material or structural change. This is an observed 99.97%
reduction, not a controlled long-term lighting benchmark or a promise of
zero runtime simulation changes. Keep canonical compiler outputs separate
from played worlds; investigate the residual during larger-map QA.

Final Python suite: 16/16. Entire P4 runtime and offline verification
passed except the explicitly recorded three normal/runtime grass changes;
strict pre-play and server verification remain zero mismatches.
