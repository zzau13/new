# Experiments for per-monomorphization statics in Rust

Can two libraries agree on the address of a static for the same generic arguments? The [Phase 1 pre-RFC](PRE-RFC.md) describes when Rust should guarantee a single storage cell. You can [join the discussion and vote in the four polls on Rust Internals](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886).

These experiments use C++ templates and hand-written LLVM IR to test storage identity. The Rust attribute `#[per_monomorphization]` is proposed syntax.

**The shortest counterexample** is the [diamond dependency](experiments/phase-1-elf-diamond/). Two shared libraries both depend on the same `libcommon.so`. They observe 0 then 1 for an ordinary counter defined there. When each library privately instantiates the same template, both observe 0. Moving the specializations into the common provider restores 0 then 1 across all tested link orders and LTO settings.

## Contribute an experiment

Have a question the current tests miss? **You’re welcome to add any experiment that explores the proposal.** Try a different linker, reproduce a result on another target, or show where the proposed rules break down. A counterexample or a failed attempt is useful too.

Open a pull request with a new folder under [`experiments/`](experiments/) or extend an existing test. Include the question you tested, the platform and toolchain, the commands to run it, and what you expected and observed. A small, self-contained example is enough.

If you only have an idea or a surprising result, [open an issue](https://github.com/zzau13/rust-generic-statics-experiments/issues/new). You can also share the output of an existing test on your platform.

## Continuous integration

[GitHub Actions](.github/workflows/ci.yml) runs on pushes, pull requests and manual dispatch. The four jobs run independently. Each desktop job checks stable Rust, including one run-pass binary, five expected compiler errors and a Rust host that loads LLVM plugins with `libloading`.

| Target | Tests |
| --- | --- |
| Linux x86-64 | All seven Linux suites, including the ELF loader, glibc namespaces, GNU linkage and LLVM 19 |
| Windows x64 | MSVC host and DLLs, plus native PE/COFF execution of the LLVM models |
| macOS arm64 | Apple Clang host and dynamic libraries, plus native Mach-O execution of the LLVM models |
| [Cortex-M3](experiments/cortex-m3/) | Bare-metal Rust and C++ on QEMU, booted twice with opposite object orders |

On Windows and macOS, the native LLVM tests compare two users in one image, two clients importing a single owner and two plugins receiving storage from their host. They check pointer identity, independent keys, counter wraparound and the number of resolver calls. The Linux-only loader tests stay on glibc. CI checks the assertions without requiring machine-specific logs to match the original recordings.

## Reproduce the Linux runs

The original six suites were recorded on Linux x86-64, glibc 2.41, GCC 14.2, GNU binutils 2.44 and LLVM 19.1.7. Use Python 3, GCC and G++ with C++20 and LTO support, GNU binutils, `getconf` and the LLVM 19 shared library with X86 and AArch64 targets. The runner uses only the Python standard library. If necessary, set `LIBLLVM` to the absolute path of the library. The [libloading experiment](experiments/libloading-llvm/) also needs stable Rust, Cargo and Clang.

```sh
python3 -B run.py
python3 -B run.py --suite elf-plugin-statics
python3 -B run.py --suite libloading-llvm
python3 -B run.py --check-recorded
```

The first command runs all seven suites in temporary directories. Use `--suite` to select one experiment. The last command also compares the output logs, CSV, symbol listings, loader trace, optimized IR and assembly with the recorded files. Toolchain versions and loader settings can change these comparisons. Some tests pass by reproducing a failure, such as a split counter or an invalid LLVM initializer.

## Experiments and recorded results

| Experiment | What it checks | Evidence |
| --- | --- | --- |
| [Rust libloading host](experiments/libloading-llvm/) | LLVM plugins with private counters, shared and independent Rust registries, rejected bindings and reopening on glibc | [Log](experiments/libloading-llvm/results.txt) |
| [ELF plugins](experiments/elf-plugin-statics/) | 32 plugins, local and global loading, GNU unique and weak symbols, hidden visibility, a shared provider, host registration, unloading, reloading and namespace limits | [Matrix](experiments/elf-plugin-statics/matrix.csv) · [Log](experiments/elf-plugin-statics/results.txt) · [Loader trace](experiments/elf-plugin-statics/loader-trace.txt) |
| [Diamond dependency](experiments/phase-1-elf-diamond/) | Three storage layouts, two link orders and LTO on or off | [12 runs](experiments/phase-1-elf-diamond/results.txt) |
| [Host registry](experiments/generic-static-owner-probe/) | Fixed and extensible registries, reverse key order, two concurrent writers, and isolated namespaces | [Log](experiments/generic-static-owner-probe/results.txt) |
| [LLVM code generation](experiments/generic-static-llvm/) | Local definitions, imported data and pointers installed at load time across three targets | [Log](experiments/generic-static-llvm/results.txt) |
| [Edge cases](experiments/generic-static-edge-cases/) | Independent owners with matching keys, ELF data relocations and an invalid constant initializer | [Log](experiments/generic-static-edge-cases/results.txt) |
| [Linkage and Rust probes](experiments/per-monomorphization-probes/) | LLVM linkage, two static archives, 16 users, separate shared objects and Rust type-system test cases | [Linkage log](experiments/per-monomorphization-probes/elf-results.txt) |

## What the plugin tests show

In the base namespace, 32 plugins loaded with `dlopen` and `RTLD_LOCAL` shared one counter with GCC's GNU unique binding. Hidden definitions produced 32 counters. Across two separate `dlmopen` namespaces, only the variant given pointers by the executable shared a counter. The host resolved the keys during setup and received zero calls during increments. This measures call counts, not latency.

Two simultaneous processes each created 15 extra namespaces with a minimal library. Libraries depending on libc reached 12 with the default static TLS budget on this machine. The tests use extra namespaces to study isolation. Ordinary loading of the 32 plugins used the initial namespace alone.

A shared counter can outlive a plugin when the host owns it. A cached function pointer into unloaded code would still be unsafe. The experiments assume agreed keys and compatible layouts. They leave Rust type identity, lifetime equivalence and safe unloading of arbitrary Rust values open.

## Reproduce the desktop checks

The archived results above cover native execution on Linux only. For the other platforms, use the job logs for the commit being tested. Run the following commands on Windows x64 or macOS arm64 with Python 3, stable Rust, a C++20 compiler supporting `std::atomic_ref` and Clang. Use an x64 Visual Studio developer shell on Windows. The Rust checks also work on Linux.

```sh
python -B experiments/per-monomorphization-probes/rust_tests.py
python -B experiments/generic-static-owner-probe/run.py
python -B experiments/generic-static-llvm/test_native.py
cargo run --locked --manifest-path experiments/libloading-llvm/Cargo.toml
```

The [experimental Rust checks](experiments/per-monomorphization-probes/#rust-tests) require a compiler implementing the proposed attribute. They include tests for higher-ranked lifetimes, const arguments, cross-crate code generation and LTO.

An LLM assisted with the experiment design, implementation, test runs and documentation.
