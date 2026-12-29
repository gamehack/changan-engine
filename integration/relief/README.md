# Private relief study M8.3/M8.4

The modern DSM is an unregistered analog, not a historical ground model. Run the
pipeline only with private M7.2 inputs and the attributed M8.1 reference data.
The scripts refer to the prior build directories by their known project names;
the input datasets and prior acceptance manifests are required.

1. Solve the full global grid with solve_grid.py. This uses memory-mapped arrays
   and rigid rectangular pads. A failed or existing output must not be replaced.
2. verify_grid.py independently scans every cell, checks every rectangle, and
   archives the height array, audit and attribution.
3. export_city.py streams source Anvil regions into a distinct M8.4 folder;
   pass a cumulative region limit for a pilot. Completed regions are hash-checked
   on resume, and each region is verified on disk before recording progress.
4. paper_test.py uses a local, loopback-only test copy with official Paper jar,
   never the formal server. It performs two runtime rounds and saves/stops.
The files under build are excluded from Git; private project Drive contains
corresponding artifacts and source inputs. Never treat this output as an approved
historical reconstruction or use modern DSM as proof of Tang-period elevations.
