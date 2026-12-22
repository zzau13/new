"""Observe ordinary Rust static linkage and OnceLock identity across three rlibs."""
import os
from pathlib import Path
import subprocess as sp
import tempfile

RUSTC = os.environ.get("RUSTC", "rustc")
SOURCE = Path(__file__).resolve().parent


def check(work, units, layout):
    cfg = ["--cfg", "many_users"] if layout == "many" else []

    def build(source, *opts):
        sp.run([RUSTC, "--edition=2021", "-O", f"-Ccodegen-units={units}", "-Cembed-bitcode=yes",
                str(SOURCE / source), *opts], cwd=work, check=True)

    # Record the provider's IR before the final link. Linkage is an observation,
    # so the assertions in main.rs only check behavior visible to callers.
    rlib = ["--crate-type=rlib", "-Clto=off"]
    build("storage.rs", *cfg, *rlib, "--emit=llvm-ir,link")
    ir = sorted(work.glob("*.ll"))
    print(f"layout={layout} requested_cgus={units} storage_ir_modules={len(ir)}")
    imports = 0
    for path in ir:
        for line in path.read_text().splitlines():
            if line.startswith("@") and ("SHARED =" in line or "PRIVATE =" in line):
                if " = external " in line:
                    imports += 1
                else:
                    print(line.split(", !guid")[0])
    print(f"external_cell_declarations={imports}")

    storage = ["--extern", "storage=libstorage.rlib"]
    clients = []
    for side in ("left", "right"):
        build("../downstream.rs", *rlib, f"--crate-name={side}", *storage)
        clients.extend(["--extern", f"{side}=lib{side}.rlib"])
    for lto in ("off", "thin", "fat"):
        exe = work / ("run.exe" if os.name == "nt" else "run")
        build("main.rs", *cfg, "-Ldependency=.", *storage, *clients, f"-Clto={lto}", "-o", str(exe))
        result = sp.check_output([exe], cwd=work, text=True)
        print(f"PASS layout={layout} requested_cgus={units} final_lto={lto} {result.strip()}", flush=True)


if __name__ == "__main__":
    sp.run([RUSTC, "-Vv"], check=True)
    for layout in ("minimal", "many"):
        for count in (1, 2, 16):
            with tempfile.TemporaryDirectory() as directory:
                check(Path(directory), count, layout)
