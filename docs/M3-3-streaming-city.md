# M3.3 — streaming multi-region city

Generate a 4×4 synthetic ward grid at 256-cell pitch (1024×1024), with
16 protected 224-square ward interiors, 256 courts, 64 gates. Each region
contains at most four wards. Only one ward volume and one region's encoded
chunks are compiled at a time; disk exports buffer neither a full-city
voxel array nor a full-city NBT cache. The local compiler supports odd grid
dimensions and partial regions so a subsequent 12×9 engineering benchmark
need not pad extra wards.

The same M3.2 y=68 foundation and coordinate-bound Anvil encoder are
reused. The 2×2 streaming geometry is byte-identical to the prior district.
For each local ward verify every route center, targets and three-wide floor
and two-air clearance. At tile boundaries carry only edge clearance and
center lists plus halo requests. Every adjacent tile pair must have
cardinal crossings and every required adjacent/diagonal halo cell must
be clear. Connected local graphs and all shared edges prove global
connectivity. No historical geometry is inferred.

Region-scoped cache verifies input and encoded NBT hashes, and may re-use
unchanged chunks for a local plot override. The cache is in-memory and
region-scoped, not a persistent city service. No existing world is modified.
