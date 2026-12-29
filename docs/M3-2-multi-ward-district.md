# M3.2 — four-ward synthetic urban district

Four independent seeds generate four M3.1 wards with 64 courts and 16 gates.
Each 256-square semantic ward tile has its own protected 224-square envelope.
Use the shared arterial ring and central cross to connect exterior gate
approaches. Their widths are independent engineering choices, not historic
street dimensions. Every route center is checked against the actual contiguous
512×32×512 semantic volume; no protected ward volume is changed by district
assembly. All 80 court and exterior gate targets must be reachable.

A fixed local y=68 flat foundation is encoded into 512×512 full-height,
DataVersion 5023 Anvil chunks. Semantic tiles are 16×32×16, individually
hashed. The Anvil serialization cache is keyed by coordinate, foundation/
encoder version and semantic checksum, and verifies cached raw NBT digest.
It is in-memory only. A plot override must stay inside its original ward
and allow unaffected chunk bytes to be reused. Historical ward count, origin,
road geometry, gate positions, terrain and phase remain unapproved.

The district is independent of all historical data, real terrain maps,
existing maps and production servers. It is not a reconstruction.
