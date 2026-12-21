"""Reproduce the Linux experiments without changing the recorded evidence."""
import argparse
import difflib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import rust_llvm

ROOT = Path(__file__).resolve().parent / "experiments"
PYTHON = (sys.executable, "-B")
SUITES = {
    "elf-plugin-statics": (*PYTHON, "run.py"),
    "phase-1-elf-diamond": (*PYTHON, "run.py"),
    "generic-static-owner-probe": (*PYTHON, "run.py"),
    "generic-static-llvm": (*PYTHON, "test_linux.py"),
    "generic-static-edge-cases": (*PYTHON, "check.py"),
    "per-monomorphization-probes": (*PYTHON, "linkage.py"),
    "libloading-llvm": ("cargo", "run", "--quiet", "--locked"),
}


def generated_files(src):
    if src.name == "elf-plugin-statics":
        return [Path(name) for name in ("matrix.csv", "symbols.txt", "loader-trace.txt")]
    if src.name == "generic-static-llvm":
        return sorted(p.relative_to(src) for glob in ("*/*.s", "*/*.opt.ll") for p in src.glob(glob))
    return []


def reproduce(name, check_recorded, env):
    src = ROOT / name
    with tempfile.TemporaryDirectory() as work:
        dst = shutil.copytree(src, Path(work) / name, ignore=shutil.ignore_patterns("target"))
        generated = generated_files(src)
        for path in generated:
            (dst / path).unlink()
        result = subprocess.run(SUITES[name], cwd=dst, env=env,
                                text=True, stdout=subprocess.PIPE)
        print(result.stdout, end="", flush=True)
        result.check_returncode()
        if not check_recorded:
            return True

        log = "elf-results.txt" if name == "per-monomorphization-probes" else "results.txt"
        expected = (src / log).read_text()
        diff = list(difflib.unified_diff(expected.splitlines(), result.stdout.splitlines(),
                                         fromfile=log, tofile="new run"))
        if diff:
            print("\n".join(diff))
        changed = [p for p in generated if not (dst / p).is_file()
                   or (src / p).read_bytes() != (dst / p).read_bytes()]
        for path in changed:
            print(f"Generated file differs or is missing: {path}")
        return not diff and not changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-recorded", action="store_true",
                        help="also compare logs and generated files with this checkout")
    parser.add_argument("--suite", choices=SUITES, help="run only this experiment")
    args = parser.parse_args()
    env = os.environ.copy()
    env.pop("PYTHONOPTIMIZE", None)  # Keep the probes' assertions enabled.
    env["LC_ALL"] = "C"
    for var, other in (("LIBLLVM", "LLVM_LIBRARY"), ("LLVM_LIBRARY", "LIBLLVM")):
        if other in env:
            env.setdefault(var, env[other])
    selected = [args.suite] if args.suite else list(SUITES)
    env.setdefault("RUSTUP_TOOLCHAIN", "nightly")
    llvm_suites = {"generic-static-llvm", "generic-static-edge-cases", "per-monomorphization-probes"}
    need_library = llvm_suites.intersection(selected) and "LIBLLVM" not in env
    need_tools = "libloading-llvm" in selected and "RUST_LLVM_BIN" not in env
    if need_library or need_tools:
        for key, value in rust_llvm.settings(env).items():
            env.setdefault(key, value)
    mismatches = []
    for name in selected:
        print(f"\n=== {name} ===", flush=True)
        if not reproduce(name, args.check_recorded, env):
            mismatches.append(name)
    if mismatches:
        sys.exit("Recorded output differs for " + ", ".join(mismatches))
    print(f"\nPassed {len(selected)} Linux experiment(s).")
    if args.check_recorded:
        print("Logs and regenerated files match the recorded results.")


if __name__ == "__main__":
    main()
