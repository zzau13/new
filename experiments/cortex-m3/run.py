"""Cross-compile the same firmware with both object orders and run it in QEMU."""
import os
from pathlib import Path
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parent
CLANG = os.getenv("CLANG", "clang")
RUSTC = os.getenv("RUSTC", "rustc")
ARM = [CLANG, "--target=arm-none-eabi", "-mcpu=cortex-m3", "-mthumb", "-c"]


def test(work):
    sp.run([*ARM, ROOT / "reset.S", "-o", "reset.o"], cwd=work, check=True)
    for name, flags in (("left", ["-DFIRST"]), ("right", [])):
        sp.run([*ARM, "-std=c++17", "-O2", "-ffreestanding", "-fno-exceptions",
                "-fno-rtti", *flags, ROOT / "client.cpp", "-o", name + ".o"],
               cwd=work, check=True)
    for a, b in (("left", "right"), ("right", "left")):
        print(f"Link order: {a}, {b}", flush=True)
        sp.run([RUSTC, "--edition=2021", "--target=thumbv7m-none-eabi", "-O",
                "-Cpanic=abort", "-Clink-arg=-T" + str(ROOT / "link.x"),
                "-Clink-arg=reset.o", f"-Clink-arg={a}.o", f"-Clink-arg={b}.o",
                ROOT / "firmware.rs", "-o", "firmware.elf"], cwd=work, check=True)
        result = sp.run(["qemu-system-arm", "-machine", "lm3s6965evb", "-cpu", "cortex-m3",
                         "-nographic", "-monitor", "none", "-serial", "none",
                         "-semihosting-config", "enable=on,target=native", "-kernel", "firmware.elf"],
                        cwd=work, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, timeout=20)
        print(result.stdout, end="", flush=True)
        result.check_returncode()
        if "PASS cortex-m3" not in result.stdout.splitlines():
            raise RuntimeError("The firmware did not report success")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        test(work)
