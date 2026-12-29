# M3.4 — 108-ward synthetic scale benchmark

Use a 9-row × 12-column layout of independent synthetic 256-cell ward tiles
(3072×2304 blocks, 108 wards). Includes 1,728 synthetic courtyards and 432
synthetic gates, not a historically surveyed 108-ward layout. The nine rows
exercise half-full edge Regions; the final row has no fabricated padding wards.
The staged city exporter writes one Region at a time with verified chunk counts
and coordinates, publishes a manifest only after all halo/adjacency checks,
and refuses an existing destination. An interrupted run leaves an explicitly
incomplete new staging directory, never overwrites previous worlds.

This is a scale and compatibility proof only. All sizes/layout/count choices
are synthetic, despite the target number matching the project name.
Vanilla Minecraft's border is square: the independent rectangular prototype
uses a containing square border solely for local technical testing. A future
real rectangular play-area guard needs explicit data and separate verification.
