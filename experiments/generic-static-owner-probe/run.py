"""Build the two plugins and the host in a temporary directory, then run them."""
from pathlib import Path
import os
import platform
import subprocess
import sys
import tempfile

src = Path(__file__).resolve().parent
windows = sys.platform == "win32"
mac = sys.platform == "darwin"
suffix = ".dll" if windows else ".dylib" if mac else ".so"
plugins = ["a" + suffix, "b" + suffix]
compiler = os.environ.get("CXX", "cl" if windows else "c++")

with tempfile.TemporaryDirectory() as tmp:
    def run(*cmd):
        subprocess.run(cmd, check=True, cwd=tmp)

    if windows:
        common = [compiler, "/nologo", "/std:c++20", "/EHsc", "/O2"]
        for index, name in enumerate(plugins):
            run(*common, "/LD", f"/DREVERSE_ORDER={index}", src/"plugin.cpp", "/Fe:" + name)
    else:
        common = [compiler, "-std=c++20", "-O2", "-Wall", "-Wextra", "-pthread"]
        for index, name in enumerate(plugins):
            run(*common, "-dynamiclib" if mac else "-shared", "-fPIC",
                "-fvisibility=hidden", f"-DREVERSE_ORDER={index}", src/"plugin.cpp", "-o", name)

    for mode, name in enumerate(("closed", "open")):
        print(f"Manifest: {name}", flush=True)
        host = name + (".exe" if windows else "")
        if windows:
            run(*common, f"/DOPEN_MANIFEST={mode}", src/"host.cpp", "/Fe:" + host)
        else:
            run(*common, f"-DOPEN_MANIFEST={mode}", src/"host.cpp", "-o", host, *([] if mac else ["-ldl"]))
        args = [Path(tmp)/host, *(Path(tmp)/p for p in plugins)]
        print("Ordinary loading", flush=True)
        run(*args)
        if sys.platform.startswith("linux") and platform.libc_ver()[0] == "glibc":
            print("Two isolated glibc namespaces", flush=True)
            run(*args, "isolated")
