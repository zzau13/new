"""Small rustc driver for existing and proposed Rust behavior."""
import argparse
import json
import os
from pathlib import Path
import shlex
import subprocess as sp
import tempfile

RUSTC = os.environ.get("RUSTC", "rustc")
SOURCE = Path(__file__).resolve().parent


def compile_rust(file, *options, fail=None):
    cmd = [RUSTC, "--edition=2021", str(SOURCE / file), *options]
    if fail is None:
        sp.run(cmd, check=True)
        return
    cmd.extend(["--cfg", "fail_" + fail, "--emit=metadata", "--error-format=json"])
    result = sp.run(cmd, capture_output=True, encoding="utf-8")
    diagnostics = [json.loads(line) for line in result.stderr.splitlines() if line.startswith("{")]
    errors = [d for d in diagnostics if d.get("level") == "error"
              and any(s.get("is_primary") for s in d.get("spans", []))]
    if result.returncode != 1 or not errors or "internal compiler error" in result.stderr:
        raise RuntimeError(f"Expected a type or const error in {file} ({fail})\n{result.stderr}")
    source = (SOURCE / file).read_text().splitlines()
    start = source.index(f"#[cfg(fail_{fail})]") + 2
    end = next((i for i, line in enumerate(source, 1)
                if i > start and line.startswith("#[cfg(")), len(source) + 1)
    if not any(start <= span["line_start"] < end for d in errors
               for span in d["spans"] if span["is_primary"]):
        raise RuntimeError(f"Error outside expected declaration in {file} ({fail})\n{result.stderr}")
    print(f"{file} fail_{fail} rejected as expected")
    for error in errors:
        print(error.get("rendered") or error["message"])


def executable(name):
    return Path.cwd() / (name + ".exe" if os.name == "nt" else name)


def check_current():
    compile_rust("current.rs", "-o", executable("current"))
    sp.run([executable("current")], check=True)
    print("Ordinary Rust run-pass checks passed")
    for case in ("reverse", "invariant", "capture", "argument", "sync",
                 "array", "initializer", "send"):
        compile_rust("current.rs", fail=case)


def external(name):
    return ["--extern", f"{name}=lib{name}.rlib"]


def check_proposal(matrix):
    # Supply an actual experimental feature gate via PROPOSAL_FLAGS if required.
    flags = shlex.split(os.environ.get("PROPOSAL_FLAGS", ""))
    library = ["--crate-type=rlib", "--crate-name=storage", *flags]
    compile_rust("proposed.rs", *library, "--emit=metadata")
    for case in ("lifetime", "outlives", "runtime", "nonconst", "unsync"):
        compile_rust("proposed.rs", *library, fail=case)
    for count in ([1, 2, 16] if matrix else [1]):
        for lto in (["off", "thin", "fat"] if matrix else ["off"]):
            common = ["-O", f"-Ccodegen-units={count}", "-Cembed-bitcode=yes"]
            compile_rust("proposed.rs", *library, *common)
            for name in ("left", "right"):
                compile_rust("downstream.rs", "--crate-type=rlib", "--crate-name", name,
                             *external("storage"), *common)
            compile_rust("run.rs", "-L", "dependency=.", *external("storage"),
                         *external("left"), *external("right"), *common, f"-Clto={lto}",
                         "-o", executable("run"))
            sp.run([executable("run")], check=True)
            print(f"Proposed behavior passed for {count} codegen units, LTO {lto}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--proposed", action="store_true", help="Also test an experimental rustc")
    parser.add_argument("--matrix", action="store_true", help="Run the full proposed CGU/LTO matrix")
    args = parser.parse_args()
    sp.run([RUSTC, "--version", "--verbose"], check=True)
    previous = Path.cwd()
    with tempfile.TemporaryDirectory() as work:
        try:
            os.chdir(work)
            check_current()
            if args.proposed or args.matrix:
                check_proposal(args.matrix)
        finally:
            os.chdir(previous)
