# M4.8: Actual-scale local Minecraft surface

Export the M4.7 independent layout into Anvil, using 1 metre per block
and a flat synthetic engineering foundation at Y=68. The 9701×8652
local rectangle is covered by exact intersecting chunks including partial
edge chunks. Gravel marks hypothetical road space; packed mud denotes
one-block outlines of unverified procedural reservations, not walls.
Uncertain footprints and the northern palace enclosure remain grass.
No historic elevation, reconstructed superstructure or geographical origin
is implied. The Minecraft border is a containing square, not a historical
city wall or rectangular enforcement boundary.

Each Region is written to a private staging directory. Identical surfaces
reuse an uncompressed NBT template with exact coordinate-tag substitution;
the independent disk audit checks each coordinate, sector, region hash,
surface and heightmap by decoding unique normalized NBT patterns. Cache
identity uses the exact 256 palette-byte surface pattern, not a fuzzy key.
Existing worlds are never overwritten.
