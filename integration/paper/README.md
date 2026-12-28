# P3: isolated Paper integration, synthetic fixture

This test harness is NOT a production plugin. It uses only the original
D_SYNTHETIC_FIXTURE data. It independently verifies all block material IDs
(not lighting, block-state properties, entity data or historical accuracy).
No server auth downgrade, production map edits or public test port.

Target: Python 3.12, JDK 25, Paper 26.3 build 278 (DataVersion 5023
confirmed by both the server JAR and its Mojang cache), WorldEdit 7.4.6
and FAWE 2.16.3. The original data-version 3700 remains an offline example,
not the P3 export version.

## Reproduce

1. Create a fresh, isolated directory named changan-test. Obtain [Paper
   build 278](https://fill.papermc.io/v3/projects/paper/versions/26.3/builds/278),
   verify SHA-256 4f241ca112ac83c862ef6ccb06fa9b6f89a2e65a3ca20d0d3e0ab90815683a80.
   Download the official [WorldEdit 7.4.6 Bukkit release](https://modrinth.com/plugin/worldedit/version/7.4.6)
   and place the jar in plugins/. Accept Minecraft EULA yourself before
   starting Paper. Populate the local libraries via Paper startup.
2. Set server.properties: server-ip=127.0.0.1, server-port=25575,
   online-mode=true, level-name=changan-fixture,
   level-type=minecraft:flat, generate-structures=false,
   gamemode=creative, difficulty=peaceful, view-distance=3,
   simulation-distance=3, max-players=1, enable-rcon=false. Do not use
   an existing map or connect a proxy.
3. From the repo, run with the pinned Python environment:
   python integration/paper/prepare.py <isolated-root>
   powershell -File integration/paper/build-adapter.ps1 -Root <isolated-root>
   python integration/paper/acceptance.py <isolated-root>
   python integration/paper/verify_anvil.py <isolated-root>
4. For FAWE, use a different empty changan-test-fawe directory, same
   configuration and base runtime, copy the prepared fixture and adapter,
   replace WorldEdit with the official FAWE 2.16.3 Paper jar (never load both).
   Only run one server at a time. The acceptance script uses the same input
   and checks the same negative control, import and fresh-JVM verification.
5. The initial blank-world negative control must fail the content match;
   use --mode verify to recheck an existing test result without pasting.
   The independent Anvil readback runs after stopping the server.

## Evidence (HPX, 2026-12-28)

- 6/6 Python tests, including a new Windows/Linux POSIX manifest path test.
- WorldEdit and FAWE: 16 tiles, 256x256x32, 2,097,152 exact material IDs,
  zero differences at import, after full JVM restart and independent
  Anvil readback (256 chunks, DataVersion 5023), per engine.
- First WorldEdit attempt pasted the full map in one main-thread tick,
  yielding 16 tile successes but watchdog exit 70. A tile per scheduled
  tick and bounded chunk checks corrected it; watchdog remained enabled.
- The first on-disk audit exposed the 26.3 block palette string format;
  the audit now recognizes both string and compound palette entries.
- WorldEdit tested at 1536 MiB maximum heap; FAWE at 1152 MiB because
  HPX had limited available RAM. Not a controlled performance comparison.
- User-client rendering not yet observed. A separate HMCL singleplayer
  save was prepared; first-person/screenshot verification remains pending.

Source only: do not commit vendor jars, runtime data, credentials or
generated worlds. Check GPL obligations before distributing a combined
WorldEdit/FAWE-linked binary; Apache-2.0 core remains independent.

## Vanilla client follow-up (HPX, 2026-12-28 21:55)

The first naive server-world copy failed to load because 26.3 Paper stores
worldgen settings in dimension-local data and the vanilla client expects
root data/minecraft/world_gen_settings.dat; the server-only paper pack was
also enabled. export_vanilla.py makes a fresh standalone copy, using the
actual fixture's generator metadata and removing only the Paper pack from
the enabled list. All MCA files are verified unchanged before launch.

Actual Minecraft Java 26.3, launched by HMCL with the user's existing
Microsoft account, entered the newly exported singleplayer world at
(126.5,69,122.5), rendered the roads, wall and building roofs, moved to
(126.5,70.0364,124.2209), then saved and exited normally. Two in-game F2
screenshots retained. No client mods or network server were required.
The integrated world session ran 21:55:09–21:56:20 BJT.

A fresh independent on-disk audit of the played copy found 9,012 of
2,097,152 cells had changed, all grass_block -> dirt at relative y=4
under covered columns. This is consistent with ordinary grass decay below
opaque blocks; no other material IDs changed. Both unopened original
server worlds still match exactly. Strict verification is the default;
--report-differences allows an explicit non-passing diagnostic of runtime
changes. Treat this semantic correction as a P4 rule design/validation item,
not an unexplained import failure.

Reproduce the conversion using:
python integration/paper/export_vanilla.py <closed-paper-world> <new-save-folder>

Do not overwrite an existing user save.