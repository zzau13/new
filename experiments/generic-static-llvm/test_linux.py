"""Rebuild IR and exercise linked x86-64 Linux code, including an isolated namespace."""
from pathlib import Path
import platform
import subprocess as sp
import tempfile

from build import build, ROOT
from runtime_checks import ENTRY_POINTS, check, check_local, check_plugins, check_shared


def command(*args):
    return sp.run(args, check=True, stdout=sp.PIPE, text=True).stdout


def linux_test(work):
    arch = work / "linux-x86_64"
    def link(dst, *args):
        command("gcc", "-shared", "-Wl,-z,defs", "-o", work/dst, *args)

    # Build a second user object. Rename only its four entry points, leaving
    # references to the two owner symbols unchanged.
    local = arch/"local_owner.o"
    user = arch/"local_user.o"
    second = arch/"second_user.o"
    command("objcopy", *[f"--redefine-sym={s}=b_{s}" for s in ENTRY_POINTS], user, second)
    link("local.so", local, user, second)
    check_local(work / "local.so")
    bad = sp.run(["gcc", "-shared", "-Wl,-z,defs", local, local, user,
                  "-o", work/"bad.so"], capture_output=True, text=True)
    check(bad.returncode and "COUNT_u32" in bad.stderr, "duplicate owner was not rejected")
    print("PASS two strong local owners rejected by linker")

    # Two client DSOs, one imported owner with one SONAME.
    link("libcells.so", arch/"shared_owner.o", "-Wl,-soname,libcells.so")
    for x in ("a", "b"):
        link(x+".so", arch/"shared_user.o", "-L"+str(work), "-lcells", "-Wl,-rpath,$ORIGIN")
    check_shared([work / "a.so", work / "b.so"])

    # Specializations in the plugin use installed pointers without type dispatch.
    paths = [work/"plugin_a.so", work/"plugin_b.so"]
    for path in paths:
        link(path, arch/"plugin.o")
    check_plugins(paths)

    # Invoke the type-tagged C interface from the earlier C++ host.
    for variant in (0, 1):
        exe = work / f"host{variant}"
        command("g++", "-std=c++20", "-pthread", "-O2",
                f"-DOPEN_MANIFEST={variant}", ROOT/"host.cpp", "-ldl", "-o", exe)
        for options in ([], ["isolated"]):
            line = command(exe, *paths, *options).strip()
            check("u32=200002 f32=1 hot_resolutions=0" in line, line)
            print(f"host open={variant} {line}")


if __name__ == "__main__":
    check(platform.system() == "Linux" and platform.machine() == "x86_64"
          and platform.libc_ver()[0] == "glibc", "Requires x86-64 Linux with glibc")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        build(work)
        linux_test(work)
