"""Link and run the Windows x64 and macOS arm64 LLVM models on their hosts."""
import os
from pathlib import Path
import platform
import subprocess as sp
import sys
import tempfile

from runtime_checks import ENTRY_POINTS, check_local, check_plugins, check_shared

WINDOWS = sys.platform == "win32"
SUFFIX = ".dll" if WINDOWS else ".dylib"
ROOT = Path(__file__).resolve().parent


def build(work):
    arch = ROOT / ("windows-x86_64" if WINDOWS else "macos-arm64")
    for module in ("local_owner", "local_user", "shared_owner", "shared_user", "plugin"):
        source = arch / (module + ".ll")
        compile_ir(source, work / (module + ".o"))
    # Keep both users in the same image, renaming just the public entry points.
    other = (arch / "local_user.ll").read_text()
    for name in ENTRY_POINTS:
        other = other.replace("@" + name + "(", "@b_" + name + "(")
    (work / "second.ll").write_text(other)
    compile_ir(work / "second.ll", work / "second.o")

    def link(name, *objects):
        output = name + SUFFIX
        if WINDOWS:
            # Pure IR modules have no C runtime or DllMain.
            cmd = ["link.exe", "/nologo", "/dll", "/noentry", "/out:" + output,
                   "/implib:" + name + ".lib"]
        else:
            cmd = ["clang", "-dynamiclib", "-o", output,
                   "-Wl,-install_name,@loader_path/" + output]
        sp.run([*cmd, *objects], cwd=work, check=True)

    link("local", "local_owner.o", "local_user.o", "second.o")
    link("cells", "shared_owner.o")
    for name in ("a", "b"):
        link(name, "shared_user.o", "cells.lib" if WINDOWS else "cells.dylib")
        link("plugin_" + name, "plugin.o")


def compile_ir(source, output):
    if "RUST_LLVM_BIN" in os.environ:
        tools = Path(os.environ["RUST_LLVM_BIN"])
        bitcode = output.with_suffix(".bc")
        sp.run([tools / "opt", "-passes=default<O2>", source, "-o", bitcode], check=True)
        sp.run([tools / "llc", "-O2", "-filetype=obj", "-relocation-model=pic",
                bitcode, "-o", output], check=True)
    else:
        sp.run(["clang", "-O2", "-c", source, "-o", output], check=True)


def exercise(work):
    check_local(work / ("local" + SUFFIX))
    check_shared([work / (name + SUFFIX) for name in ("a", "b")])
    check_plugins([work / ("plugin_" + name + SUFFIX) for name in ("a", "b")])


if __name__ == "__main__":
    if (sys.platform, platform.machine().lower()) not in {
        ("win32", "amd64"), ("win32", "x86_64"), ("darwin", "arm64")
    }:
        sys.exit("Use Windows x64 or macOS arm64. Linux has its own test_linux.py driver.")
    if sys.argv[1:] == ["--exercise"]:
        exercise(Path.cwd())
    else:
        with tempfile.TemporaryDirectory() as tmp:
            build(Path(tmp))
            # Release loaded DLLs by exiting the child before removing its directory.
            sp.run([sys.executable, "-B", Path(__file__).resolve(), "--exercise"],
                   cwd=tmp, check=True)
