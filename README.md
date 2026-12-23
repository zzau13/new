# Experiments for per-monomorphization statics in Rust

Can two libraries agree on the address of a static for the same generic arguments? The two Pre-RFCs address separate parts of this question.

| Draft for Rust Internals | Scope | Research notes |
| --- | --- | --- |
| [Phase 1 · Per-monomorphization storage](PRE-RFC.md) | Select one cell per key with a fixed type and initializer. | [Storage rules and prototype cases](docs/phases/phase-1.md) |
| [Phase 2 · Generic types and constant initializers](PRE-RFC-PHASE-2.md) | Explore whether the type or initializer may capture enclosing arguments. | [Safety and evaluation](docs/phases/phase-2.md) |

The [four design decisions](PRE-RFC.md#what-changes) address the [original polls on Rust Internals](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886).

These experiments use C++ templates and hand-written LLVM IR to test storage identity. The Rust attribute `#[per_monomorphization]` is proposed syntax.

Start with the [phase index](docs/phases/README.md) to find existing cases and [open questions](docs/phases/open-questions.md).

**The shortest counterexample** is the [diamond dependency](experiments/phase-1-elf-diamond/). Two shared libraries both depend on the same `libcommon.so`. They observe 0 then 1 for an ordinary counter defined there. When each library privately instantiates the same template, both observe 0. Moving the specializations into the common provider restores 0 then 1 across all tested link orders and LTO settings.

## Investigate the compiler

The optional `rust/` submodule points to the [Rust fork](https://github.com/zzau13/rust). The initial revision `995a63205` matches the compiler used for the recorded Linux experiments. To inspect the pinned sources in a fresh checkout, run `git submodule update --init -- rust`. The standalone experiments work without this checkout.

See [compiler research](docs/agents/compiler.md) for the branch workflow, source locations and how to record a compiler change alongside its experiment.

## Contribute an experiment

Have a question the current tests miss? **You’re welcome to add any experiment that explores the proposal.** Try a different linker, reproduce a result on another target, or show where the proposed rules break down. A counterexample or a failed attempt is useful too.

Before writing or running an experiment, [search the documentation and record the case](docs/phases/README.md#before-an-experiment). Reuse an existing entry when it covers your question. State what you expect and which observation would challenge it.

Open a pull request with a new folder under [`experiments/`](experiments/) or extend an existing test. Include the platform, toolchain, commands, observations and limitations. Link the experiment to the documented case and add the results to that entry.

If you only have an idea or a surprising result, [open an issue](https://github.com/zzau13/rust-generic-statics-experiments/issues/new). You can also share the output of an existing test on your platform.

## Continuous integration

[GitHub Actions](.github/workflows/ci.yml) runs on pushes, pull requests and manual dispatch. It also checks the [Rust nightly manifest](https://static.rust-lang.org/dist/channel-rust-nightly.toml) at 04:17 and 16:17 UTC. The first scheduled check to see a new nightly date starts the four test jobs. A cache entry for that date skips repeat scheduled tests. Pushes, pull requests and manual runs always run the tests.

All four jobs install the same dated `nightly-YYYY-MM-DD`. Each desktop job checks ordinary statics, [eight expected compiler errors](experiments/per-monomorphization-probes/current-results.txt) and a Rust host that loads LLVM plugins with `libloading`. The [LLVM setup](rust_llvm.py) checks that `opt`, `llc` and the Linux shared library from `llvm-tools-preview` match the LLVM version reported by `rustc -vV`. These tools compile the handwritten IR. The C++ and linker comparisons still use the platform toolchains.

| Target | Tests |
| --- | --- |
| Linux x86-64 | All seven Linux suites, including the ELF loader, glibc namespaces, GNU linkage and nightly Rust's LLVM |
| Windows x64 | MSVC host and DLLs, plus native PE/COFF execution of the LLVM models |
| macOS arm64 | Apple Clang host and dynamic libraries, plus native Mach-O execution of the LLVM models |
| [Cortex-M3](experiments/cortex-m3/) | Bare-metal Rust and C++ on QEMU, booted twice with opposite object orders |

On Windows and macOS, the native LLVM tests compare two users in one image, two clients importing a single owner and two plugins receiving storage from their host. They check pointer identity, independent keys, counter wraparound and the number of resolver calls. The Linux-only loader tests stay on glibc. CI checks the assertions without requiring machine-specific logs to match the original recordings.

## Reproduce the Linux runs

Use Python 3, GCC and G++ with C++20 and LTO support, GNU binutils, `getconf`, Clang and rustup. Run the following from the repository root to use the recorded nightly. Set `RUSTUP_TOOLCHAIN=nightly` for the latest build.

```sh
export RUSTUP_TOOLCHAIN=nightly-2026-12-15
rustup toolchain install "$RUSTUP_TOOLCHAIN" --profile minimal --component llvm-tools-preview
python3 -B run.py
python3 -B run.py --suite elf-plugin-statics
python3 -B run.py --suite libloading-llvm
```

The runner finds LLVM in the selected Rust toolchain. It runs all seven suites in temporary directories or selects one with `--suite`. Some tests pass by reproducing a failure, such as a split counter or an invalid LLVM initializer.

## Experiments and recorded results

**All seven Linux suites passed with Rust `nightly-2026-12-15` and its bundled LLVM 23.1.7.** The run used `rustc 1.102.0-nightly` (`995a63205`) on Arch Linux x86-64 with glibc 2.44, GCC 16.2.1 and GNU binutils 2.47.

LLVM verified five modules per target before and after optimization for Linux x86-64, Windows x64 and macOS arm64. On Linux, the Rust host loaded two plugins with `libloading` and ran the four calls from the pre-RFC. Private counters returned `[0, 0, 0, 0]`. With a shared Rust registry the same calls returned **`[0, 1, 0, 0]`**, with zero resolver calls during increments.

| Experiment | What it checks | Evidence |
| --- | --- | --- |
| [Rust libloading host](experiments/libloading-llvm/) | LLVM plugins with private counters, shared and independent Rust registries, rejected bindings and reopening on glibc | [Log](experiments/libloading-llvm/results.txt) |
| [ELF plugins](experiments/elf-plugin-statics/) | 32 plugins, local and global loading, GNU unique and weak symbols, hidden visibility, a shared provider, host registration, unloading, reloading and namespace limits | [Matrix](experiments/elf-plugin-statics/matrix.csv) · [Log](experiments/elf-plugin-statics/results.txt) · [Loader trace](experiments/elf-plugin-statics/loader-trace.txt) |
| [Diamond dependency](experiments/phase-1-elf-diamond/) | Three storage layouts, two link orders and LTO on or off | [12 runs](experiments/phase-1-elf-diamond/results.txt) |
| [Host registry](experiments/generic-static-owner-probe/) | Fixed and extensible registries, reverse key order, two concurrent writers, and isolated namespaces | [Log](experiments/generic-static-owner-probe/results.txt) |
| [LLVM code generation](experiments/generic-static-llvm/) | Local definitions, imported data and pointers installed at load time across three targets | [Log](experiments/generic-static-llvm/results.txt) |
| [Edge cases](experiments/generic-static-edge-cases/) | Independent owners with matching keys, ELF data relocations and an invalid constant initializer | [Log](experiments/generic-static-edge-cases/results.txt) |
| [Linkage and Rust probes](experiments/per-monomorphization-probes/) | LLVM linkage, two static archives, 16 users, separate shared objects and Rust type-system test cases | [Linkage log](experiments/per-monomorphization-probes/elf-results.txt) and [Rust diagnostics](experiments/per-monomorphization-probes/current-results.txt) |
| [Rust inlining](experiments/per-monomorphization-probes/inline/) | Two clients, four inlining settings and three final LTO modes | [IR and runtime results](experiments/per-monomorphization-probes/inline/results.txt) |

A separate [ordinary Rust control](experiments/per-monomorphization-probes/ordinary/) checks `OnceLock` address identity and initialization across crates. All [18 runs](experiments/per-monomorphization-probes/ordinary/results.txt) passed with LTO off, thin or fat. Run it from the repository root with `python3 -B experiments/per-monomorphization-probes/ordinary/run.py`. The [six example controls](experiments/per-monomorphization-probes/examples/) check the draft’s code samples separately.

## What the plugin tests show

In the base namespace, 32 plugins loaded with `dlopen` and `RTLD_LOCAL` shared one counter with GCC's GNU unique binding. Hidden definitions produced 32 counters. Across two separate `dlmopen` namespaces, only the variant given pointers by the executable shared a counter. The host resolved the keys during setup and received zero calls during increments. This measures call counts, not latency.

Two simultaneous processes each created 15 extra namespaces with a minimal library. Libraries depending on libc reached 13 with the default static TLS budget on this machine. The tests use extra namespaces to study isolation. Ordinary loading of the 32 plugins used the initial namespace alone.

A shared counter can outlive a plugin when the host owns it. A cached function pointer into unloaded code would still be unsafe. The experiments assume agreed keys and compatible layouts. They leave Rust type identity, lifetime equivalence and safe unloading of arbitrary Rust values open.

## Reproduce the desktop checks

The archived results above cover native execution on Linux only. For the other platforms, use the job logs for the commit being tested. Run the following commands on Windows x64 or macOS arm64 with Python 3, Rust nightly, a C++20 compiler supporting `std::atomic_ref` and Clang. Use an x64 Visual Studio developer shell on Windows. Set `RUST_LLVM_BIN` to the `bin` directory next to `rustc --print target-libdir` to use Rust's LLVM tools as in CI. Without it, the desktop drivers use Clang to compile IR.

```sh
python -B experiments/per-monomorphization-probes/rust_tests.py
python -B experiments/generic-static-owner-probe/run.py
python -B experiments/generic-static-llvm/test_native.py
cargo run --locked --manifest-path experiments/libloading-llvm/Cargo.toml
```

The [experimental Rust checks](experiments/per-monomorphization-probes/#rust-tests) explore [deferred captures](docs/phases/phase-2.md#evidence-and-proposed-tests). The [first RFC](PRE-RFC.md#what-belongs-in-the-first-rfc-and-why-require-an-attribute) keeps both fixed and uses the enclosing type and const arguments only to select storage.

An LLM assisted with the experiment design, implementation, test runs and documentation.
