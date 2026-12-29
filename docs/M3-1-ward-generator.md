# M3.1 — repeatable synthetic ward

The first full ward prototype uses a 224×224 block project envelope in a 256×32×256 fixture.
It creates a complete enclosing two-cell wall, four rotated copies of the M2.2
gate module, a connected orthogonal street grid, and 16 independently seeded
M2.6-style courtyard buildings. Grid resolution, street width, wall height,
housing dimensions and entrances are explicit D-class choices, NOT a claim about
the dimensions, gate count, or shape of historic Chang'an wards. The default
4×4 plot layout may be replaced by a 2×2 layout under the same constraints.

Each plot uses a stable independent hash of seed and ID. Overriding one plot
must leave the other module hashes and all ward gates unchanged; compare
independent full builds at chunk granularity to identify affected regions.
This is a change-locality test, not yet a persistent incremental compilation cache.
The route graph connects all four external approaches and every court interior.
Each three-cell-wide route center requires a 3×3 solid-floor and two-air-block
window. Invalid dimensions, incorrect classification, obstructed routes and
out-of-range plot overrides fail closed.

No original archaeological plan or georeference is consumed. Ten unknown
historical fields remain empty. The old study sites and production game servers
are never modified.
