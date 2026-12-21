"""Select the active Rust toolchain's LLVM for all handwritten IR tests."""
import ctypes
import os
from pathlib import Path
import re
import subprocess
import sys


def settings(env=None):
    if env is None:
        env = os.environ.copy()
        env.setdefault("RUSTUP_TOOLCHAIN", "nightly")
    rustc = subprocess.check_output(["rustc", "-vV"], env=env, text=True)
    print(rustc, end="", file=sys.stderr)
    expected = next(line.split(": ")[1] for line in rustc.splitlines()
                    if line.startswith("LLVM version: "))
    lib = Path(subprocess.check_output(
        ["rustc", "--print", "target-libdir"], env=env, text=True).strip())
    tools = lib.parent / "bin"
    paths = {"RUST_LLVM_BIN": str(tools)}
    for tool in ("opt", "llc"):
        exe = tools / (tool + ".exe" if os.name == "nt" else tool)
        if not exe.is_file():
            sys.exit(f"Missing {exe}. Install llvm-tools-preview for the selected Rust toolchain.")
        banner = subprocess.check_output([exe, "--version"], env=env, text=True)
        version = re.search(r"LLVM version ([0-9.]+)", banner)
        if not version or version[1] != expected:
            sys.exit(f"{exe} does not match rustc's LLVM {expected}\n{banner}")

    if sys.platform == "linux":
        # libLLVM-*-rust-*.so can be a linker script. Load the ELF library itself.
        libraries = list(lib.glob("libLLVM.so*"))
        if len(libraries) != 1:
            sys.exit(f"Expected one libLLVM.so* in {lib}, found {len(libraries)}")
        library = libraries[0]
        llvm = ctypes.CDLL(str(library))
        parts = [ctypes.c_uint() for _ in range(3)]
        llvm.LLVMGetVersion.restype = None
        llvm.LLVMGetVersion(*(ctypes.byref(part) for part in parts))
        actual = ".".join(str(part.value) for part in parts)
        if actual != expected:
            sys.exit(f"{library} reports LLVM {actual}, rustc uses {expected}")
        paths.update(LIBLLVM=str(library), LLVM_LIBRARY=str(library))
    return paths


if __name__ == "__main__":
    lines = [f"{key}={path}" for key, path in settings().items()]
    print(*lines, sep="\n")
    if "GITHUB_ENV" in os.environ:
        with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as output:
            print(*lines, sep="\n", file=output)
