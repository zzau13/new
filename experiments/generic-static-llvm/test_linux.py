"""Rebuild IR and exercise linked x86-64 Linux code, including an isolated namespace."""
from pathlib import Path
from types import SimpleNamespace
import ctypes as C
import platform
import subprocess as sp
import tempfile
from build import build, ROOT

Word = C.c_uint64
Resolver = C.CFUNCTYPE(C.c_void_p, Word, Word, Word)


def check(test, why):
    if not test:
        raise RuntimeError(why)


def command(*args):
    return sp.run(args, check=True, stdout=sp.PIPE, text=True).stdout


def load(path):
    dll = C.CDLL(str(path), mode=C.RTLD_LOCAL)
    for typ in ("u32", "f32"):
        for name, result in (("address_", C.c_void_p), ("increment_", Word)):
            fn = getattr(dll, name + typ)
            fn.argtypes, fn.restype = [], result
    return dll


def compare(name, a, b):
    check(a.address_u32() == b.address_u32(), "different u32 cells")
    check(a.address_f32() == b.address_f32(), "different f32 cells")
    check(a.address_u32() != a.address_f32(), "colliding cells")
    results = a.increment_u32(), b.increment_u32(), a.increment_f32()
    check(results == (1, 2, 1), f"counter mismatch {results}")
    # Quiescent, single-threaded overflow check on the cell's actual address.
    Word.from_address(a.address_u32()).value = (1 << 64) - 1
    check(b.increment_u32() == 0, "wraparound failed")
    print(f"PASS {name} same addresses per key, distinct keys, counts 1/2/1, wraparound")


def linux_test(work):
    arch = work / "linux-x86_64"
    def link(dst, *args):
        command("gcc", "-shared", "-Wl,-z,defs", "-o", work/dst, *args)

    # Build a second user object. Rename only its four entry points, leaving
    # references to the two owner symbols unchanged.
    local = arch/"local_owner.o"
    user = arch/"local_user.o"
    funcs = ("address_u32", "increment_u32", "address_f32", "increment_f32")
    second = arch/"second_user.o"
    command("objcopy", *[f"--redefine-sym={s}=b_{s}" for s in funcs], user, second)
    link("local.so", local, user, second)
    lib = load(work/"local.so")
    lib2 = SimpleNamespace()
    for name in funcs:
        fn = getattr(lib, "b_" + name)
        fn.argtypes, fn.restype = [], getattr(lib, name).restype
        setattr(lib2, name, fn)
    compare("local owner + two users", lib, lib2)
    bad = sp.run(["gcc", "-shared", "-Wl,-z,defs", local, local, user,
                  "-o", work/"bad.so"], capture_output=True, text=True)
    check(bad.returncode and "COUNT_u32" in bad.stderr, "duplicate owner was not rejected")
    print("PASS two strong local owners rejected by linker")

    # Two client DSOs, one imported owner with one SONAME.
    link("libcells.so", arch/"shared_owner.o", "-Wl,-soname,libcells.so")
    for x in ("a", "b"):
        link(x+".so", arch/"shared_user.o", "-L"+str(work), "-lcells", "-Wl,-rpath,$ORIGIN")
    a, b = load(work/"a.so"), load(work/"b.so")
    check(a._handle != b._handle, "shared clients were not separate")
    compare("two clients + shared owner", a, b)

    # Specializations in the plugin use installed pointers without type dispatch.
    paths = [work/"plugin_a.so", work/"plugin_b.so"]
    for path in paths:
        link(path, arch/"plugin.o")
    cells = {1: Word(), 2: Word()}
    resolutions = []
    @Resolver
    def resolve(decl, typ, abi):
        resolutions.append((decl, typ, abi))
        if (decl, abi) == (17, 1) and typ in cells:
            return C.addressof(cells[typ])
        return None

    a, b = map(load, paths)
    check(a._handle != b._handle, "plugins were not separate")
    for dll in (a, b):
        dll.bind_slots.argtypes = [Resolver]
        dll.bind_slots.restype = C.c_int
        check(dll.bind_slots(resolve) == 1, "initialization failed")
        check(dll.bind_slots(resolve) == 0, "rebinding should fail")
        check(dll.address_u32() == C.addressof(cells[1]), "plugin owner mismatch")
    compare("two plugins + host", a, b)
    check(resolutions == [(17,1,1),(17,2,1)]*2, "wrong resolver count or key")
    print("PASS plugin specialization: four setup lookups, no further lookups")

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
