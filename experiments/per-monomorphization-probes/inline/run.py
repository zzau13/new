"""Inspect both Rust clients before linking, then check the counter at runtime."""
import os
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
RUSTC = os.environ.get("RUSTC", "rustc")
FLAGS = ["--edition=2021", "-O", "-Ccodegen-units=1", "-Cembed-bitcode=yes",
         "-Csymbol-mangling-version=v0"]
LIB = ["--crate-type=rlib", "--emit=link,llvm-ir", "-Clto=off"]


def run(directory, *args):
    return subprocess.check_output(args, cwd=directory, text=True).strip()


def inspect_client(ir, symbol):
    if f"{symbol} = external global " not in ir:
        raise ValueError(f"expected a declaration of {symbol}")
    bodies = re.findall(r"^define [^\n@]*@(\w+)\([^\n]*\n(.*?)^}", ir, re.M | re.S)
    # Only the test's increment references COUNT via atomicrmw.
    owners = [name for name, body in bodies if f"atomicrmw add ptr {symbol}," in body]
    if len(owners) != 1:
        raise ValueError(f"expected one increment, found {owners}")
    calls = re.findall(r"^ +.*\bcall .*@(\w*7storage4next\w*)\(", ir, re.M)
    return f"increment_in={owners[0]} calls_to_next={len(calls)} COUNT=external"


def probe(directory, mode):
    run(directory, RUSTC, *FLAGS, *LIB, "--cfg", mode, HERE / "storage.rs")
    storage = (directory / "storage.ll").read_text()
    symbol, = re.findall(r"^(@\w+5COUNT) = (?!external ).*\bglobal ", storage, re.M)
    print(f"\ninline={mode} storage_definition={symbol}")
    for client in ("left", "right"):
        run(directory, RUSTC, *FLAGS, *LIB, "--crate-name", client,
            "--extern", "storage=libstorage.rlib", HERE / "client.rs")
        ir = (directory / f"{client}.ll").read_text()
        print(client, inspect_client(ir, symbol))
    for lto in ("off", "thin", "fat"):
        run(directory, RUSTC, *FLAGS, f"-Clto={lto}", "-Ldependency=.",
            "--extern", "left=libleft.rlib", "--extern", "right=libright.rlib",
            HERE / "main.rs", "-o", "check")
        print(f"lto={lto}", run(directory, directory / "check"))


if __name__ == "__main__":
    print(run(HERE, RUSTC, "-Vv"))
    print("flags", *FLAGS)
    print("libraries", *LIB)
    for mode in ("default", "never", "hint", "always"):
        with tempfile.TemporaryDirectory() as tmp:
            probe(Path(tmp), mode)
