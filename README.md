# Experiments for per-monomorphization statics in Rust

Can two libraries agree on the address of a static for the same generic arguments? These experiments accompany the [Rust Internals pre-RFC discussion](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870). They use C++ templates and hand-written LLVM IR to test storage identity. The Rust attribute `#[per_monomorphization]` is proposed syntax.

**The shortest counterexample** is the [diamond dependency](experiments/phase-1-elf-diamond/). Two shared libraries both depend on the same `libcommon.so`. They observe 0 then 1 for an ordinary counter defined there. When each library privately instantiates the same template, both observe 0. Moving the specializations into the common provider restores 0 then 1 across all tested link orders and LTO settings.

## Reproduce the Linux runs

The recorded environment was Linux x86-64, glibc 2.41, GCC 14.2, GNU binutils 2.44 and LLVM 19.1.7. Use Python 3, GCC and G++ with C++20 and LTO support, GNU binutils, `getconf` and the LLVM 19 shared library with X86 and AArch64 targets. The runner uses only the Python standard library. If necessary, set `LIBLLVM` to the absolute path of the library.

```sh
python3 -B run.py
python3 -B run.py --suite elf-plugin-statics
python3 -B run.py --check-recorded
```

The first command runs all six suites in temporary directories. The second runs just the plugin tests. The last also compares the output logs, CSV, symbol listings, loader trace, optimized IR and assembly with the recorded files. Toolchain versions and loader settings can change these comparisons. Some tests pass by reproducing a failure, such as a split counter or an invalid LLVM initializer.

## Experiments and recorded results

| Experiment | What it checks | Evidence |
| --- | --- | --- |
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

## Rust test cases and platform coverage

The Linux runs exercised the C++ and LLVM models. The Windows and macOS results cover LLVM code generation only. The Rust cases are included separately and were not executed here. With an installed Rust compiler, run the existing-language checks from the repository root.

```sh
python3 experiments/per-monomorphization-probes/rust_tests.py
```

The [experimental Rust checks](experiments/per-monomorphization-probes/#rust-tests) require a compiler implementing the proposed attribute. They include tests for higher-ranked lifetimes, const arguments, cross-crate code generation and LTO.

An LLM assisted with the experiment design, implementation, test runs and documentation.
