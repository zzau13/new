"""C++17 template statics in real dlopen and dlmopen plugins on Linux/glibc."""
import concurrent.futures
import csv
import os
from pathlib import Path
import platform
import re
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parent
ENV = os.environ.copy()
ENV["LC_ALL"] = "C"
for var in ("LD_PRELOAD", "LD_AUDIT", "LD_LIBRARY_PATH", "LD_DEBUG", "LD_DEBUG_OUTPUT", "GLIBC_TUNABLES"):
    ENV.pop(var, None)
COUNT = 32
FLAGS = ["g++", "-std=c++17", "-O2", "-fPIC", "-Wall", "-Wextra", "-Werror"]
VARIANTS = {
    "gcc": [],
    "stdcpp": ["-DNEED_STDCXX", "-DNEED_LIBC"],
    "weak": ["-fno-gnu-unique"],
    "hidden": ["-fvisibility=hidden"],
    "provider": ["-DUSE_PROVIDER", "-fvisibility=hidden"],
    "host": ["-DUSE_HOST", "-fvisibility=hidden"],
}

def capture(*args, cwd=None, timeout=40):
    return sp.check_output(args, cwd=cwd, env=ENV, text=True, timeout=timeout).strip()

def require(test, msg):
    if not test:
        raise RuntimeError(msg)

def build(work):
    capture(*FLAGS, ROOT/"host.cpp", "-ldl", "-o", work/"host-exe")
    for mode in [*VARIANTS, "libc"]:
        (work/mode).mkdir()
    common = FLAGS+["-shared", "-Wl,-z,defs", "-Wl,--as-needed"]
    capture(*common, "-fvisibility=hidden", ROOT/"provider.cpp", "-Wl,-soname,libowner.so",
            "-o", work/"provider"/"libowner.so")

    def one(spec):
        mode, i, flags = spec
        opts = ["-L.", "-lowner", "-Wl,-rpath,$ORIGIN"] if mode=="provider" else []
        capture(*common, *flags, "-DID="+str(i), ROOT/"plugin.cpp", *opts,
                "-o", f"p{i:02}.so", cwd=work/mode)
    jobs = [(mode, i, flags) for mode, flags in VARIANTS.items() for i in range(COUNT)]
    jobs.append(("libc", 0, ["-fvisibility=hidden","-DNEED_LIBC"]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(one,jobs))

def inspect(work):
    examples = []
    for mode in [*VARIANTS, "libc"]:
        p = work/mode/"p00.so"
        text = capture("readelf","-Ws","--demangle",p)
        binds = {l.split()[4] for l in text.splitlines() if "::value" in l and "counter<" in l}
        need = re.findall(r'Shared library: \[([^\]]+)\]',capture("readelf","-d",p))
        examples.append(f"--- {mode}/p00.so ---")
        examples.extend(l.strip() for l in text.splitlines() if "::value" in l and "counter<" in l)
        examples.extend(l.strip() for l in capture("readelf","-d",p).splitlines() if "(NEEDED)" in l)
        print(f"{mode:9} binding={','.join(sorted(binds)) or '-'} needed={','.join(need) or '-'}")
        if mode=="hidden":
            require(not need, "Use a compiler with --as-needed. The minimal plugin must have no DT_NEEDED.")
        if mode=="libc":
            require("libc.so.6" in need, "libc.so.6 not linked")
        if mode=="provider":
            require("libowner.so" in need, "missing owner")
        if mode=="stdcpp":
            require("libstdc++.so.6" in need and "libc.so.6" in need, "missing C++ runtime or libc")
        if mode=="weak":
            require(binds=={"WEAK"}, "weak symbols expected")
        if mode=="gcc" and binds!={"UNIQUE"}:
            print("Note: this GCC toolchain does not emit GNU UNIQUE by default.")
    examples.append("--- provider/libowner.so ---")
    examples.extend(l.strip() for l in capture("readelf","-Ws","--demangle",work/"provider"/"libowner.so").splitlines() if "::value" in l and "counter<" in l)
    (ROOT/"symbols.txt").write_text("\n".join(examples)+"\n")
    print("Counter symbols shown for plugin 0. Bindings checked with readelf -Ws --demangle.")

def test_matrix(work):
    rows = []
    for mode in VARIANTS:
        for case in ("local","reverse","global","group","isolated","reload"):
            n = {"isolated":2,"reload":1}.get(case, COUNT)
            out = capture(work/"host-exe",case,str(n),mode,cwd=work/mode)
            print(f"{mode:9} {case:8} {out}")
            fields = dict(v.split("=",1) for v in out.split())
            rows.append({"variant":mode,"case":case,**fields})
            if case!="reload":
                require(int(fields["hot"])==0, "unexpected access-time lookup")
                if mode=="host":
                    require(int(fields["cells"])==1,"shared host must be unique")
                if mode=="provider":
                    require(int(fields["cells"])==(2 if case=="isolated" else 1),"provider mismatch")
                if mode=="hidden":
                    require(int(fields["cells"])==n,"private storage mismatch")
    with (ROOT/"matrix.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f, fieldnames="variant case images namespaces extra cells setup hot resident values".split())
        writer.writeheader()
        writer.writerows(rows)

def capacity(work, mode, nns=None, processes=1):
    env=ENV.copy()
    if nns is not None:
        env["GLIBC_TUNABLES"]=f"glibc.rtld.nns={nns}"
    procs=[]
    try:
        for _ in range(processes):
            procs.append(sp.Popen([work/"host-exe","capacity","0","direct"],
                cwd=work/mode, text=True,stdin=sp.PIPE,stdout=sp.PIPE,env=env))
        results = [p.stdout.readline().strip() for p in procs]
        require(all(p.poll() is None for p in procs),"child exited before barrier")
        for i,line in enumerate(results):
            require("base_dlopen=ok" in line, "probe failed")
            print(f"capacity {mode:7} nns={str(nns or 'default'):7} process={i+1}/{processes} {line}")
        for p in procs:
            p.stdin.write("x\n")
            p.stdin.flush()
        for p in procs:
            require(p.wait(timeout=15)==0,"child failure")
    finally:
        for p in procs:
            if p.poll() is None:
                p.kill()
                p.wait()

def trace(work):
    # Re-run only the single-plugin reload case with the loader's diagnostics.
    # This run is separate from all measurements.
    lines = []
    for mode in ("gcc", "weak", "hidden", "host"):
        env = ENV.copy()
        env.pop("LD_DEBUG_OUTPUT", None)
        env["LD_DEBUG"] = "bindings,files"
        proc = sp.run([work/"host-exe","reload","1",mode], cwd=work/mode,
                      env=env, text=True, capture_output=True, check=True, timeout=20)
        lines.append(f"--- {mode}: {proc.stdout.strip()} ---")
        for line in proc.stderr.splitlines():
            if "p00.so" in line and any(s in line for s in ("NODELETE","calling init:","calling fini:","destroying link map","opening file=")):
                line = re.sub(r"^\s*\d+:\s*", "",line)
                lines.append(line)
    (ROOT/"loader-trace.txt").write_text("\n".join(lines)+"\n")

def main():
    require(platform.system()=="Linux" and platform.libc_ver()[0]=="glibc","requires Linux/glibc")
    print(platform.system(),platform.machine(),capture("getconf","GNU_LIBC_VERSION"))
    for cmd in ("g++","ld"):
        print(capture(cmd,"--version").splitlines()[0])
    with tempfile.TemporaryDirectory() as td:
        work=Path(td)
        build(work)
        inspect(work)
        test_matrix(work)
        trace(work)
        capacity(work,"hidden",processes=2)
        capacity(work,"libc")
        capacity(work,"libc",16)
        capacity(work,"stdcpp")
        capacity(work,"stdcpp",16)
        print("PASS: handle, namespace, address, key separation and increment checks.")

if __name__=="__main__":
    main()
