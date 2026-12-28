package org.qjai.changan.p3;

import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;
import org.bukkit.Bukkit;
import org.bukkit.Chunk;
import org.bukkit.Material;
import org.bukkit.World;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitRunnable;
import com.sk89q.worldedit.WorldEdit;
import com.sk89q.worldedit.EditSession;
import com.sk89q.worldedit.bukkit.BukkitAdapter;
import com.sk89q.worldedit.extent.clipboard.Clipboard;
import com.sk89q.worldedit.extent.clipboard.io.ClipboardFormat;
import com.sk89q.worldedit.extent.clipboard.io.ClipboardFormats;
import com.sk89q.worldedit.extent.clipboard.io.ClipboardReader;
import com.sk89q.worldedit.function.operation.Operations;
import com.sk89q.worldedit.math.BlockVector3;
import com.sk89q.worldedit.session.ClipboardHolder;

/** Integration-test adapter. Not intended for deployment on a live server. */
public final class P3Adapter extends JavaPlugin {
    private static final int SIZE = 256, HEIGHT = 32, TILE = 64, Y = 64;
    @Override public void onEnable() {
        Bukkit.getScheduler().runTaskLater(this, this::executeFixture, 20L);
    }
    private void executeFixture() {
        String mode = "unknown";
        try {
            if (!"127.0.0.1".equals(Bukkit.getIp()) || Bukkit.getPort() != 25575
                    || Bukkit.getUnsafe().getDataVersion() != 5023
                    || !Bukkit.getOnlineMode()) throw new IllegalStateException("Wrong test runtime");
            World world = Bukkit.getWorld("changan-fixture");
            if (world == null || Bukkit.getOnlinePlayers().size() != 0)
                throw new IllegalStateException("Missing isolated fixture or active player");
            Path root = Path.of("p3-fixture").toAbsolutePath();
            mode = Files.readString(Path.of("p3-mode.txt")).trim();
            if (!List.of("negative", "import", "verify", "delta").contains(mode))
                throw new IllegalArgumentException("Unknown test mode");
            final String selectedMode = mode;
            final List<Integer> imports;
            if (mode.equals("delta")) {
                imports=Files.readAllLines(root.resolve("dirty-tiles.txt")).stream()
                    .filter(line->!line.isBlank()).map(String::trim).map(Integer::parseInt).toList();
                if (imports.isEmpty() || imports.size()!=imports.stream().distinct().count()
                    || imports.stream().anyMatch(i->i<0||i>=16))
                    throw new IllegalArgumentException("Invalid dirty tile list");
            } else if(mode.equals("import")) {
                imports=java.util.stream.IntStream.range(0,16).boxed().toList();
            } else {
                imports=List.of();
            }
            final byte[] expected = Files.readAllBytes(root.resolve("expected.bin"));
            if (expected.length != SIZE*SIZE*HEIGHT) throw new IllegalStateException("Unexpected expected array");
            Material[] materials=Files.readAllLines(root.resolve("palette.txt"))
                .stream().map(Material::matchMaterial).toArray(Material[]::new);
            for (Material material: materials) if (material==null) throw new IllegalStateException("Invalid palette");
            // Yield between tiles and verification batches. A whole-map paste in
            // a single tick triggered Paper's watchdog even on the small fixture.
            new BukkitRunnable() {
                int tile=0;
                int chunk=0;
                long mismatches=0;
                boolean saved=imports.isEmpty();
                @Override public void run() {
                    try {
                        if (Bukkit.getOnlinePlayers().size() != 0) throw new IllegalStateException("Active player");
                        if(tile<imports.size()) {
                            int i=imports.get(tile);
                            importTile(world, root, i%4*TILE, i/4*TILE);
                            tile++;
                            return;
                        }
                        if (!saved) {
                            world.setSpawnLocation(128, Y+5, 128);
                            world.save();
                            saved=true;
                            return;
                        }
                        for (int j=0;j<4 && chunk<256;j++,chunk++) {
                            mismatches+=verifyChunk(world, expected, materials, chunk%16, chunk/16,selectedMode.equals("negative"));
                            if(selectedMode.equals("negative") && mismatches>0) break;
                        }
                        if(selectedMode.equals("negative") && mismatches>0) {
                            getLogger().info("P3_RESULT negative EXPECTED_MISMATCH");
                        } else if(chunk<256) {
                            return;
                        } else if(!selectedMode.equals("negative") && mismatches==0) {
                            getLogger().info("P3_RESULT " + selectedMode + " PASS blocks=" + (SIZE*SIZE*HEIGHT) + " mismatches=0");
                        } else {
                            throw new IllegalStateException("mismatches="+mismatches);
                        }
                        cancel();
                        Bukkit.getScheduler().runTaskLater(P3Adapter.this, Bukkit::shutdown, 2L);
                    } catch (Throwable e) {
                        cancel();
                        getLogger().severe("P3_RESULT "+selectedMode+" FAIL "+e);
                        e.printStackTrace();
                        Bukkit.getScheduler().runTaskLater(P3Adapter.this, Bukkit::shutdown, 2L);
                    }
                }
            }.runTaskTimer(this, 1L, 1L);
        } catch (Throwable e) {
            getLogger().severe("P3_RESULT " + mode + " FAIL " + e);
            e.printStackTrace();
            Bukkit.shutdown();
        }
    }
    private void importTile(World world, Path root, int x, int z) throws Exception {
            Path file = root.resolve("tiles").resolve(String.format(Locale.ROOT,"tile_x%04d_z%04d.schem",x,z));
            ClipboardFormat format = ClipboardFormats.findByFile(file.toFile());
            if (format == null) throw new IllegalStateException("Unknown schematic: " + file);
            Clipboard clip;
            try (InputStream stream=Files.newInputStream(file); ClipboardReader reader=format.getReader(stream)) {
                clip=reader.read();
            }
            if (!clip.getDimensions().equals(BlockVector3.at(TILE,HEIGHT,TILE))
                || !clip.getOrigin().equals(BlockVector3.ZERO))
                throw new IllegalStateException("Unexpected schematic dimensions/origin: " + file);
            try (EditSession session=WorldEdit.getInstance().newEditSessionBuilder()
                    .world(BukkitAdapter.adapt(world)).maxBlocks(TILE*TILE*HEIGHT).build()) {
                Operations.complete(new ClipboardHolder(clip).createPaste(session)
                    .to(BlockVector3.at(x,Y,z)).ignoreAirBlocks(false).copyEntities(false).build());
            }
            getLogger().info("P3_TILE imported " + x + "," + z);
    }
    private long verifyChunk(World world, byte[] expected, Material[] materials, int cx, int cz, boolean failFast) {
        long mismatches=0;
        Chunk chunk=world.getChunkAt(cx,cz);
        for (int y=0;y<HEIGHT;y++) for(int z=0;z<16;z++) for(int x=0;x<16;x++) {
            int index=(cx*16+x)+(cz*16+z)*SIZE+y*SIZE*SIZE;
            Material want=materials[Byte.toUnsignedInt(expected[index])];
            Material actual=chunk.getBlock(x,Y+y,z).getType();
            if (actual!=want) {
                if (mismatches<5) getLogger().warning("P3_MISMATCH "+(cx*16+x)+","+(Y+y)+","+(cz*16+z)+" "+want+" != "+actual);
                mismatches++;
                if(failFast) return mismatches;
            }
        }
        return mismatches;
    }
}