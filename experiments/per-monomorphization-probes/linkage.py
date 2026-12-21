"""Model per-crate storage with LLVM IR and GNU binutils on x86-64 Linux.

All compiler output goes in a fresh temporary directory. Uses the LLVM C API.
Run with ordinary Python 3 (assertions enabled).
"""
import ctypes as c
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile

if not __debug__:
    raise SystemExit("Run Python without -O so the checks are enabled.")

library = os.getenv("LLVM_LIBRARY") or os.getenv("LIBLLVM")
if not library:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    import rust_llvm
    library = rust_llvm.settings()["LLVM_LIBRARY"]
llvm = c.CDLL(library)
Ptr, Str, Int, UInt = c.c_void_p, c.c_char_p, c.c_int, c.c_uint
ELF = b"x86_64-unknown-linux-gnu"


def api(name, result, types, *args):
    function = getattr(llvm, "LLVM" + name)
    function.restype = result
    function.argtypes = types
    return function(*args)


def initialize():
    for name in ("TargetInfo", "Target", "TargetMC", "AsmPrinter"):
        api("InitializeX86" + name, None, [])
    version = [UInt() for _ in range(3)]
    api("GetVersion", None, [c.POINTER(UInt)] * 3, *map(c.byref, version))
    print("LLVM", ".".join(str(x.value) for x in version))
    print(output("ld.bfd", "--version").splitlines()[0])


def output(*args):
    return sp.check_output(args, text=True)


def emit(name, ir, triple=ELF, assembly=False):
    """Parse, verify, optimize with default<O2>, and emit an object or assembly."""
    data = b'target triple = "' + triple + b'"\n' + ir.encode()
    msg, target, module = Str(), Ptr(), Ptr()
    assert not api("GetTargetFromTriple", Int, [Str, Ptr, Ptr], triple,
                   c.byref(target), c.byref(msg)), msg.value
    # Default code generation optimization, PIC relocation, default code model.
    tm = api("CreateTargetMachine", Ptr, [Ptr, Str, Str, Str, Int, Int, Int],
             target, triple, b"generic", b"", 2, 2, 0)
    assert tm
    ctx = api("ContextCreate", Ptr, [])
    buf = api("CreateMemoryBufferWithMemoryRangeCopy", Ptr,
              [Str, c.c_size_t, Str], data, len(data), name.encode())
    assert not api("ParseIRInContext", Int, [Ptr, Ptr, Ptr, Ptr], ctx,
                   buf, c.byref(module), c.byref(msg)), msg.value
    layout = api("CreateTargetDataLayout", Ptr, [Ptr], tm)
    api("SetModuleDataLayout", None, [Ptr, Ptr], module, layout)
    assert not api("VerifyModule", Int, [Ptr, Int, Ptr], module, 2, c.byref(msg)), msg.value
    opts = api("CreatePassBuilderOptions", Ptr, [])
    err = api("RunPasses", Ptr, [Ptr, Str, Ptr, Ptr], module, b"default<O2>", tm, opts)
    if err:
        raise RuntimeError(api("GetErrorMessage", Str, [Ptr], err))
    filename = name + (".s" if assembly else ".o")
    assert not api("TargetMachineEmitToFile", Int, [Ptr, Ptr, Str, Int, Ptr],
                   tm, module, filename.encode(), 0 if assembly else 1, c.byref(msg)), msg.value
    for kind, resource in (("DisposePassBuilderOptions", opts), ("DisposeModule", module),
                           ("ContextDispose", ctx), ("DisposeTargetMachine", tm),
                           ("DisposeTargetData", layout)):
        api(kind, None, [Ptr], resource)


def owner(linkage="weak_odr", symbol="cell", comdat=True):
    group = f"${symbol} = comdat any\n" if comdat else ""
    section = ", comdat" if comdat else ""
    return group + f"@{symbol} = {linkage} hidden global i64 0{section}, align 8\n"


def use(name, symbol="cell", declaration=True):
    decl = f"@{symbol} = external hidden global i64\n" if declaration else ""
    return decl + f"define ptr @{name}() {{ ret ptr @{symbol} }}\n"


def retention():
    emit("caller", use("get_cell"))
    Path("caller.c").write_text("extern void *get_cell(void);\n"
                                 "int main(void) { return !get_cell(); }\n")
    for linkage in ("linkonce_odr", "weak_odr"):
        emit(linkage, owner(linkage))
        obj = linkage + ".o"
        kept = any(s.endswith(" cell") for s in output("nm", obj).splitlines())
        result = sp.run(["gcc", "-fuse-ld=bfd", "-o", "single", "caller.c", "caller.o", obj],
                        capture_output=True, text=True)
        if linkage == "linkonce_odr":
            assert not kept and result.returncode != 0 and "cell" in result.stderr, result
            print("linkonce_odr eliminated, external caller failed to link as expected")
        else:
            assert kept and result.returncode == 0, result
            sp.run(["./single"], check=True)
            print("weak_odr retained, external caller linked")


def archives():
    # Two distinct keys with identical initializers. Force both definitions into
    # the link in the third configuration, independently of archive extraction.
    for index in range(2):
        name = f"owner{index}"
        emit(name, owner() + owner(symbol="other"))
        sections = output("readelf", "--section-groups", name + ".o")
        assert "[cell]" in sections and "[other]" in sections
        clients = []
        for i in range(index * 8, (index + 1) * 8):
            client = f"client{i}"
            emit(client, use(client) + use(client + "b", "other"))
            clients.append(client + ".o")
        sp.run(["ar", "rcs", f"lib{index}.a", name + ".o", *clients], check=True)

    source = "#include <assert.h>\n#include <stdint.h>\n"
    for i in range(16):
        source += f"extern uint64_t *client{i}(void), *client{i}b(void);\n"
    source += "int main(void) { uint64_t *a=client0(), *b=client0b(); assert(a!=b); *a=42;\n"
    for i in range(16):
        source += f"assert(client{i}()==a && client{i}b()==b);\n"
        source += f"assert(*client{i}()==42 && *client{i}b()==0);\n"
    Path("check.c").write_text(source + "return 0;}\n")
    for order in (["lib0.a", "lib1.a"], ["lib1.a", "lib0.a"],
                  ["-Wl,--whole-archive", "lib0.a", "lib1.a", "-Wl,--no-whole-archive"]):
        sp.run(["gcc", "-fuse-ld=bfd", "-O2", "-o", "check", "check.c", *order,
                "-Wl,--gc-sections"], check=True)
        sp.run(["./check"], check=True)
        symbols = output("nm", "check").splitlines()
        for symbol in ("cell", "other"):
            assert sum(s.endswith(" " + symbol) for s in symbols) == 1
        print("16 users, two keys, one allocation per key passed", *order)


def libraries():
    handles = []
    for name in ("a", "b"):
        # Export a distinct getter for each library. The data symbol is hidden.
        emit(name, owner() + use("get_" + name, declaration=False))
        sp.run(["gcc", "-fuse-ld=bfd", "-shared", "-o", name + ".so", name + ".o"], check=True)
        handles.append(c.CDLL("./" + name + ".so", mode=c.RTLD_GLOBAL))
    get_a, get_b = handles[0].get_a, handles[1].get_b
    get_a.restype = get_b.restype = c.POINTER(c.c_uint64)
    assert c.addressof(get_a().contents) != c.addressof(get_b().contents)
    get_a()[0] = 15
    assert get_a()[0] == 15 and get_b()[0] == 0
    print("Separate hidden storage in two ELF shared objects passed")


def assembly_only():
    for name, triple, comdat in (("Mach-O", b"x86_64-apple-darwin", False),
                                  ("COFF", b"x86_64-pc-windows-msvc", True)):
        emit(name, owner(comdat=comdat) + use("ref", declaration=False), triple, True)
        print(name, "assembly only")
        for line in Path(name + ".s").read_text().splitlines():
            if "cell" in line:
                print("   ", line.strip())


if __name__ == "__main__":
    initialize()
    previous = Path.cwd()
    with tempfile.TemporaryDirectory() as work:
        try:
            os.chdir(work)
            retention()
            archives()
            libraries()
            assembly_only()
        finally:
            os.chdir(previous)
