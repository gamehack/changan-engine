"""P3 acceptance contract. Run against an isolated HPX Paper instance.
This checks that the importer fails against an empty world, imports the
16 schematics, then verifies the persisted 2,097,152 block materials after
a fresh JVM start. Nothing is written to a production server.
"""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import time

def run(root, mode, expected, heap):
    (root / "p3-mode.txt").write_text(mode, encoding="ascii")
    with (root / f"p3-{mode}.log").open("wb") as out:
        with subprocess.Popen(
            ["java", "-Xms512m", f"-Xmx{heap}m", "-XX:ActiveProcessorCount=4",
             "-Dterminal.jline=false", "-Dterminal.ansi=false", "-jar", "paper-26.3-278.jar", "nogui"],
            cwd=root, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT,
        ) as proc:
            try:
                code = proc.wait(timeout=480)
            except subprocess.TimeoutExpired:
                proc.terminate()
                proc.wait(timeout=30)
                raise
    log = (root / f"p3-{mode}.log").read_text(encoding="utf-8", errors="replace")
    marker = f"P3_RESULT {mode} {expected}"
    if code != 0 or marker not in log or "Paper Watchdog Thread/ERROR" in log or "The server has not responded for" in log:
        raise AssertionError(f"{mode}: expected {marker}; exit={code}; inspect p3-{mode}.log")
    print(marker, flush=True)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("--mode", choices=("all", "negative", "import", "verify", "delta"), default="all")
    p.add_argument("--heap-mib", type=int, choices=(1024, 1152, 1536, 2048, 3072), default=1536)
    args = p.parse_args()
    root = args.root.resolve()
    props = (root / "server.properties").read_text(encoding="ascii")
    if not all(line in props.splitlines() for line in (
        "server-ip=127.0.0.1", "server-port=25575", "level-name=changan-fixture",
        "online-mode=true", "enable-rcon=false"
    )):
        raise ValueError("Refusing non-isolated Paper configuration")
    if not (root / "plugins" / "changan-p3-adapter.jar").is_file():
        raise AssertionError("Missing P3 adapter: integration fails before implementation")
    if args.mode in ("all", "negative"):
        run(root, "negative", "EXPECTED_MISMATCH", args.heap_mib)
    if args.mode in ("all", "import"):
        run(root, "import", "PASS blocks=2097152 mismatches=0", args.heap_mib)
    if args.mode=="delta":
        run(root, "delta", "PASS blocks=2097152 mismatches=0", args.heap_mib)
    if args.mode in ("all", "verify"):
        run(root, "verify", "PASS blocks=2097152 mismatches=0", args.heap_mib)
    print("P3 completed:", args.mode)

if __name__ == "__main__":
    main()
