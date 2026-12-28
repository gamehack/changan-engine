# P5 — evidence-bound AI proposal and deterministic feedback

## Scope
This phase is a **D_SYNTHETIC_FIXTURE** engineering experiment, not Tang-history evidence. The 256 × 256 × 32 scene contains four independent synthetic compounds. The operator controls the trusted base and evidence registry; the AI can only propose one integer roof pitch for one existing courtyard. No arbitrary code, shell, filesystem paths, URL fetching, renderer replacement, or historical classification can be selected by proposal. The registry is an explicitly designated trusted input, not a proof of source authenticity; its digest binds a snapshot rather than authenticating an author.

## Protocol
- Envelope: changan-proposal-v1 (classification, base and evidence canonical SHA-256, one change).
- Allowed edit: set_roof_pitch, target (zero-based courtyard index), value (integer percent), evidence_ids (all applicable evidence IDs). Unknown fields, booleans, duplicate keys/IDs, invalid ranges, stale hashes, omitted/conflicting evidence, off-scope units and unrecognized operators are rejected before output creation.
- Registry: changan-evidence-v1; source, page, epoch, grade, target, parameter, units, min/max; all applicable intervals must intersect and the proposed value must lie in that intersection. The boundary is currently synthetic grade D only.
- Hard bounds: input JSON 128 KiB, registry 128 records, dense QA 32 Mi voxels. Operator-chosen output path and optional baseline; outputs are staged, verified, and renamed atomically.
- P4 compiler creates independent tiles. Dense QA independently assembles and compares bytes; P5 measures the actual main-hall roof cross-section. Three orthographic material views (whole map top, edited courtyard south/east), not photorealistic or historical renders.

## Real two-turn capture
The live Dot wrote the two JSON candidates in this conversation; there was no separate model API call, cost, or automated model connector. The exact model ID/sampling controls are not exposed. examples/p5 contains the two prompt snapshots, outputs, evidence, feedback and capture hashes. This is a manual handoff between AI and CLI; the compiler itself needs no AI. The first prompt asks for a steeper roof, and the second is prepared from measured output rather than a canned rating. The independent QA target is 7–8 blocks of ridge rise, an engineering target only.

| Stage | Roof pitch | Measured eave / ridge | Rise | QA |
|---|---:|---:|---:|---|
| First proposal | 65% | 12 / 24 | 12 blocks | Fail |
| AI revision | 45% | 12 / 20 | 8 blocks | Pass |
| Offline cold replay | 45% | 12 / 20 | 8 blocks | Pass |

Incremental revision rebuilds 4/16 tiles and reuses 12/16; 40 artifact SHA-256 values match fresh offline replay, and on-disk hashes were independently checked. The full revised semantic voxel digest is 598fc8583f4b68d4c1531d58e58bbcd7121b8e2efc53876435beaae341e8cec2. Both roof profiles are symmetric. This is not evidence of structural load-bearing, actual Tang architecture, or a new Paper/real-client validation; P3/P4 already separately validated the adapter. Actual prompt-response orchestration through other model providers is deferred.

## Reproduce with Python (no network or AI)
From repository root, using fresh output folders:

```sh
python -m changan_engine.proposal --base examples/p5/base.json --evidence examples/p5/evidence.json --proposal examples/p5/proposal-1.json --output build/p5-first
python -m changan_engine.proposal --base build/p5-first/tileset/city.json --evidence examples/p5/evidence.json --proposal examples/p5/proposal-2.json --output build/p5-second --baseline build/p5-first/tileset
python -m changan_engine.proposal --base build/p5-first/tileset/city.json --evidence examples/p5/evidence.json --proposal examples/p5/proposal-2.json --output build/p5-replay
python -m pytest -q
```

Compare feedback.json artifact_sha256 across second/replay (build/reuse counts differ by design). The first geometry may be published only as a synthetic candidate, not a QA-passed result. Neither the evidence nor the proposal is a source for actual historical reconstruction. P6 overall integration acceptance is next; M1 historical source acquisition and validated registration remain separate.

