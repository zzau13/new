"""Verify the model with the LLVM C API, optimize and emit PIC assembly."""
import ctypes as C
import os
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
library = os.getenv("LIBLLVM") or os.getenv("LLVM_LIBRARY")
if not library:
    # Standalone runs use the same Rust toolchain as the repository runner.
    sys.path.insert(0, str(ROOT.parents[1]))
    import rust_llvm
    library = rust_llvm.settings()["LIBLLVM"]
LLVM = C.CDLL(library)
P, B, I = C.c_void_p, C.c_char_p, C.c_int
PP, PB = C.POINTER(P), C.POINTER(B)
ref = C.byref
TARGETS = [["linux-x86_64","x86_64-unknown-linux-gnu","x86-64","X86"],["windows-x86_64","x86_64-pc-windows-msvc","x86-64","X86"],["macos-arm64","arm64-apple-macosx14.0.0","apple-m1","AArch64"]]
MODULES = ("local_owner", "local_user", "shared_owner", "shared_user", "plugin")


def api(name, result, *args):
    f = getattr(LLVM, "LLVM" + name)
    f.restype, f.argtypes = result, args
    return f


def checked(status, err):
    if status:
        raise RuntimeError(err.value.decode() if err.value else str(status))


def verify(mod):
    err = B()
    checked(api("VerifyModule", I, P, I, PB)(mod, 2, ref(err)), err)


def emit(tm, mod, kind, path):
    err, out = B(), P()
    checked(api("TargetMachineEmitToMemoryBuffer", I, P, P, I, PB, PP)(
        tm, mod, kind, ref(err), ref(out)), err)
    ptr = api("GetBufferStart", P, P)(out)
    size = api("GetBufferSize", C.c_size_t, P)(out)
    path.write_bytes(C.string_at(ptr, size))
    api("DisposeMemoryBuffer", None, P)(out)


def compile_one(tm, path, objects):
    data = path.read_bytes()
    err, mod = B(), P()
    ctx = api("ContextCreate", P)()
    buf = api("CreateMemoryBufferWithMemoryRangeCopy", P, B, C.c_size_t, B)(
        data, len(data), path.name.encode())
    checked(api("ParseIRInContext", I, P, P, PP, PB)(ctx, buf, ref(mod), ref(err)), err)
    td = api("CreateTargetDataLayout", P, P)(tm)
    api("SetModuleDataLayout", None, P, P)(mod, td)
    api("DisposeTargetData", None, P)(td)
    verify(mod)
    options = api("CreatePassBuilderOptions", P)()
    failure = api("RunPasses", P, P, B, P, P)(mod, b"default<O2>", tm, options)
    if failure:
        raise RuntimeError(api("GetErrorMessage", B, P)(failure).decode())
    api("DisposePassBuilderOptions", None, P)(options)
    verify(mod)
    printed = api("PrintModuleToString", P, P)(mod)
    path.with_suffix(".opt.ll").write_bytes(C.string_at(printed))
    api("DisposeMessage", None, P)(printed)
    # Use distinct clones for assembly and object generation.
    for kind, dest in [(0, path.with_suffix(".s")), (1, objects / (path.stem + ".o"))]:
        clone = api("CloneModule", P, P)(mod)
        emit(tm, clone, kind, dest)
        api("DisposeModule", None, P)(clone)
    api("DisposeModule", None, P)(mod)
    api("ContextDispose", None, P)(ctx)


def build(root):
    major, minor, patch = I(), I(), I()
    api("GetVersion", None, C.POINTER(I), C.POINTER(I), C.POINTER(I))(
        ref(major), ref(minor), ref(patch))
    print(f"LLVM {major.value}.{minor.value}.{patch.value}  O2 PIC")
    for cpu in ("X86", "AArch64"):
        for suffix in ("TargetInfo", "Target", "TargetMC", "AsmPrinter"):
            api("Initialize" + cpu + suffix, None)()
    for folder, triple, cpu, _ in TARGETS:
        err, tgt = B(), P()
        checked(api("GetTargetFromTriple", I, B, PP, PB)(
            triple.encode(), ref(tgt), ref(err)), err)
        tm = api("CreateTargetMachine", P, P, B, B, B, I, I, I)(
            tgt, triple.encode(), cpu.encode(), b"", 2, 2, 0)
        if not tm:
            raise RuntimeError(triple)
        out = root / folder
        out.mkdir()
        for module in MODULES:
            compile_one(tm, ROOT / folder / (module + ".ll"), out)
        print(f"PASS {triple} [{cpu}] checked {len(MODULES)} IR modules before and after O2")
        api("DisposeTargetMachine", None, P)(tm)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        build(Path(tmp))
