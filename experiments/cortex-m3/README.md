# Static storage on an emulated Cortex-M3

The [LM3S6965EVB](https://www.qemu.org/docs/master/system/arm/stellaris.html) runs a single bare-metal ELF image. There is no operating system or dynamic loader. The probe checks static linking across independent translation units. It makes no claim about physical hardware, plugin loading or concurrent interrupt handlers.

- Rust uses one ordinary function-local static for all three combinations of type and const arguments. The calls return 0, 1 and 2.
- Clang compiles one freestanding C++ source twice. The two objects must agree on each template static even for aliases and equivalent const expressions. Changing either the type or the const argument must change the address. Both callers increment each counter and observe 0 then 1.
- Rust compares the returned pointers. The C++ helper performs all accesses to the C++ counters. Each boot starts with zeroed storage.

## Reproduce on Ubuntu 24.04

Install Python 3, Clang, QEMU and Rust nightly with the Cortex-M3 target. From the repository root run the following commands.

```sh
sudo apt-get install --no-install-recommends clang qemu-system-arm python3
rustup toolchain install nightly --profile minimal --target thumbv7m-none-eabi
RUSTUP_TOOLCHAIN=nightly python3 -B experiments/cortex-m3/run.py
```

The runner links the objects in both orders with Rust's bundled linker. The reset handler initializes the stack through the vector table, clears BSS and transfers control to Rust. The firmware uses [Arm semihosting](https://docs.rust-embedded.org/book/start/qemu.html) to report its result. Both QEMU processes must exit successfully and print `PASS cortex-m3` within 20 seconds each. No experimental Rust features are required.
