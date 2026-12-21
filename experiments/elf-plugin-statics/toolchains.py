"""Compare the same relocatable objects across ELF linkers on Linux/glibc."""
import argparse
from pathlib import Path
import re
import subprocess as sp
import tempfile

from run import ENV, ROOT, capture, require

LINKERS = {"bfd": "GNU ld", "gold": "GNU gold", "lld": "LLD", "mold": "mold"}
COMPILERS = ("g++", "clang++")
FLAGS = ("-std=c++17", "-O2", "-fPIC", "-Wall", "-Wextra")


def binding(path, dynamic=False):
    table = "--dyn-syms" if dynamic else "--syms"
    lines = capture("readelf", "--wide", table, "--demangle", path).splitlines()
    rows = [s.split() for s in lines if "counter<" in s and "::value" in s]
    require(len(rows) == 3, f"expected three template statics in {path}: {rows}")
    bindings = {r[4] for r in rows}
    require(len(bindings) == 1, f"inconsistent binding in {path}")
    return bindings.pop()


def compile_inputs(cxx, work):
    def compile_one(file, name, *flags):
        capture(cxx, *FLAGS, "-c", file, *flags, "-o", work / name)

    # Reuse the diamond's single-image control with hidden template statics.
    src = ROOT.parent / "phase-1-elf-diamond"
    for name in ("common", "main"):
        compile_one(src / (name + ".cpp"), name + ".o", "-fvisibility=hidden")
    compile_one(ROOT / "plugin.cpp", "hidden.o", "-DID=0", "-fvisibility=hidden")
    if cxx == "g++":
        compile_one(ROOT / "plugin.cpp", "weak.o", "-DID=0", "-fno-gnu-unique")
    for i in range(2):
        compile_one(src / "client.cpp", f"client{i}.o", "-fvisibility=hidden",
                    "-DFIRST" if i == 0 else "-UFIRST")
        compile_one(ROOT / "plugin.cpp", f"default{i}.o", f"-DID={i}")
        compile_one(ROOT / "plugin.cpp", f"host{i}.o", f"-DID={i}",
                    "-DUSE_HOST", "-fvisibility=hidden")


def trial(host, objects, linker, work):
    # Hold the driver and host fixed. Verify the linker's own version banner.
    driver = ["g++", "-fuse-ld=" + linker]
    control = work / "control"
    proc = sp.run([*driver, "-Wl,-v", *(objects / (n + ".o") for n in
                   ("main", "common", "client0", "client1")), "-o", control],
                  env=ENV, check=True, text=True, stdout=sp.PIPE, stderr=sp.STDOUT)
    # Distributions can add a prefix, for example "Ubuntu LLD 18.1.3".
    name = re.compile(r"(?:^|\s)" + re.escape(LINKERS[linker]) + r"(?=\s|$)")
    banner = next((s for s in proc.stdout.splitlines() if name.search(s)), None)
    require(banner, f"could not confirm {linker}: {proc.stdout}")
    print(banner)
    print("single image", capture(control))

    for variant in ("default", "host"):
        folder = work / variant
        folder.mkdir()
        for i in range(2):
            capture(*driver, "-shared", "-Wl,--as-needed", "-Wl,-z,defs",
                    objects / f"{variant}{i}.o", "-o", folder / f"p{i:02}.so")

    # The registration plugin can need libc for stack checks. Fill namespaces
    # using a separate dependency-free library so TLS cannot mask the limit.
    for variant in ("default0", "hidden", "weak"):
        obj = objects / (variant + ".o")
        if not obj.exists():
            continue  # -fno-gnu-unique is specific to GCC.
        directory = work / ("reuse-" + variant)
        directory.mkdir()
        so = directory / "p00.so"
        capture(*driver, "-shared", "-nostdlib", "-Wl,-z,defs", obj, "-o", so)
        require("(NEEDED)" not in capture("readelf", "-d", so),
                "the namespace control must have no DT_NEEDED entries")
        if variant == "hidden":
            (work / "host/probe.so").write_bytes(so.read_bytes())
        print("reuse", variant, capture(host, "reuse", "1", "direct", cwd=directory))

    def run(mode, variant="default"):
        # A fresh process prevents a prior GNU unique provider from affecting this run.
        return capture(host, mode, "2", variant, cwd=work / variant)

    def cells(line):
        return int(dict(item.split("=", 1) for item in line.split())["cells"])

    output = binding(work / "default/p00.so", dynamic=True)
    require(binding(work / "default/p01.so", dynamic=True) == output, "binding mismatch")
    local, glob, isolated = (cells(run(mode)) for mode in ("local", "global", "isolated"))
    require(isolated == 2, "independent namespaces unexpectedly shared a template counter")
    require(cells(run("isolated", "host")) == 1, "host storage split across namespaces")
    budget, after = run("capacity", "host").splitlines()
    require("base_dlopen=ok" in budget and cells(after) == 1 and "extra=0" in after,
            "host sharing failed after namespace creation failed")
    print("budget", budget)
    print("host after exhaustion", after)
    print(f"binding={output} local={local} global={glob} isolated={isolated} "
          f"host_isolated=1 host_after_exhaustion=1 reload={run('reload')}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", choices=COMPILERS)
    parser.add_argument("--linker", choices=LINKERS)
    args = parser.parse_args()
    print(capture("getconf", "GNU_LIBC_VERSION"))
    with tempfile.TemporaryDirectory() as tmp:
        host = Path(tmp) / "host"
        capture("g++", *FLAGS, ROOT / "host.cpp", "-ldl", "-o", host)
        for cxx in ([args.compiler] if args.compiler else COMPILERS):
            objects = Path(tmp) / cxx
            objects.mkdir()
            print(capture(cxx, "--version").splitlines()[0])
            compile_inputs(cxx, objects)
            print("object binding", binding(objects / "default0.o"))
            for linker in ([args.linker] if args.linker else LINKERS):
                work = objects / linker
                work.mkdir()
                print(f"=== {cxx} + {linker} ===", flush=True)
                trial(host, objects, linker, work)


if __name__ == "__main__":
    main()
