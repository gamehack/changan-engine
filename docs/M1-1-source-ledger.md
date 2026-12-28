# M1.1 — evidence registry and source conflict ledger

Status: private research metadata/claim staging; not a historical map.
The user has selected 750 CE as the first reconstruction target, not the date
of every item in the database. The original M0 synthetic compiler remains
unchanged. This module accepts a separately supplied private source ledger,
not instructions or historical geometries.

## Model
- sources: stable ID, descriptive bibliography, publication year if known,
  inspected locator, public HTTPS link (or null), access class, license review
  status, file SHA-256 and private archive link where applicable, source lineage.
  A citation-only source cannot support a direct full-text claim. Unknown
  license does not mean free to distribute. A claimed source hash is not a
  proof of truth; archive hashes are independently checked outside the module.
- claims: independently recorded source statement, property, scalar value or
  null, original unit, scope/measurement basis, valid-from/to or null, grade
  A/B/C/D (or null for unknown), uncertainty or null, evidence references
  including locator and relation (direct/cited/metadata), status and note.
  "source_verified" means that a source statement was identified, not that
  the statement is a true 750 CE historical fact.
- conflicts: candidate references for the same subject/property, open/resolved,
  decision and reason. An open group cannot contain an accepted claim; there
  is no automatic average, forced symmetry, or selected value.
- private acceptance is never publication permission. A/B, dated, direct text
  and (for numeric claims) stated uncertainty are necessary for marking
  accepted. Grade A also needs inspected original archaeological report,
  chronology and uncertainty. Later M1 stages must apply actual evidence
  review, coordinate check and license gate; this registry emits no geometry.

The core is stdlib Python + SQLite. Strict envelopes reject duplicate JSON keys,
non-finite values, unrecognized fields, invalid enum types, references to
missing sources, cyclic source lineage, unsupported A claims, invalid validity
intervals, unknown values filled in by guesswork, and accepted open conflicts.
Checks happen before creating output; successful output is an atomic directory
rename. No code execution, network calls, or external messages.

## Reproduce (private workspace)
Create a private changan-historical-ledger-v1 JSON envelope, see synthetic
fixtures in tests/test_history.py. Keep all real research records and original
files in the authorized private project folder (not public Git). From repo:

    python -m changan_engine.history --input <private-ledger.json> --output <new-dir>
    python -m pytest -q

Outputs: canonical ledger.json, audit.json, ledger.sqlite. The SQLite tables
sources/source_lineage, claims/claim_evidence, conflicts/conflict_members and
metadata are linked by foreign keys. Repeated builds should match delivered
canonical hashes and SQL records, not necessarily raw SQLite bytes across
versions. This stage intentionally has no feature geometry, no GIS query
downloader, no coordinate transform, no actual 750 CE city edition, and no
automatic release. M1.2 must validate georeferencing and independent controls,
and resolve use rights before any derived publication.
