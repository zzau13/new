# Choosing and reporting experiments

Use the [reproduction instructions](../../README.md) and the relevant suite below. Read only the logs needed for the claim.

Record the question, expected and observed behavior, platform, architecture, loader, toolchain versions, flags, object layout, visibility, linkage, CGUs, LTO, and link order where relevant. Report addresses per key and counter values. Cite the log or matrix and distinguish archived results from new runs.

Save source, commands and results under `experiments/`. Update the experiment README, the affected claims and the links to the evidence. Keep previous results identifiable when configurations differ. Record failed runs and limits that affect the interpretation. Distinguish requested CGUs from observed IR modules.

| Local experiment | Evidence to inspect |
| --- | --- |
| [ELF diamond](../../experiments/phase-1-elf-diamond/) | [Twelve runs](../../experiments/phase-1-elf-diamond/results.txt) comparing one image, private definitions, and a common provider |
| [Linkage and Rust probes](../../experiments/per-monomorphization-probes/) | [Archive and symbol results](../../experiments/per-monomorphization-probes/elf-results.txt) for `linkonce_odr` and `weak_odr` |
| [Ordinary Rust `OnceLock`](../../experiments/per-monomorphization-probes/ordinary/) | [18 runs](../../experiments/per-monomorphization-probes/ordinary/results.txt) comparing linkage, actual IR modules, address identity and initialization across two clients |
| [Pre-RFC examples](../../experiments/per-monomorphization-probes/examples/) | [Six controls](../../experiments/per-monomorphization-probes/examples/results.txt) for the counter, regex, constant reference, higher-ranked types, generic initializer and explicit pointers |
| [ELF plugins](../../experiments/elf-plugin-statics/) | [Matrix](../../experiments/elf-plugin-statics/matrix.csv), [loader trace](../../experiments/elf-plugin-statics/loader-trace.txt), and [results](../../experiments/elf-plugin-statics/results.txt) |
| [Rust host and LLVM plugins](../../experiments/libloading-llvm/) | [Private, shared, and independent registries](../../experiments/libloading-llvm/results.txt) |
| [Host registry](../../experiments/generic-static-owner-probe/) | [Concurrency and resolver calls](../../experiments/generic-static-owner-probe/results.txt) |
| [LLVM code generation](../../experiments/generic-static-llvm/) | [Local definitions, imports, and cached pointers](../../experiments/generic-static-llvm/results.txt) |
| [Edge cases](../../experiments/generic-static-edge-cases/) | [Duplicate owners and constant relocations](../../experiments/generic-static-edge-cases/results.txt) |
| [Cortex-M3](../../experiments/cortex-m3/) | Bare-metal control under QEMU with reversed link order |

The [experimental `--matrix` tests](../../experiments/per-monomorphization-probes/proposed.rs) explore future generic types and initializers. A compiler implementing storage selection alone should reject those captures. Keep the [first RFC checks](../technical-notes.md#what-i-would-test-in-a-rust-prototype) separate from that suite and from the ordinary Rust baseline.

Distinguish native execution, assembly inspection, emulation, C++ or LLVM models, ordinary Rust controls, and proposed compiler tests. Zero resolver calls during a loop do not establish latency. For a Rust prototype, compare 1 and 16 CGUs, reversed link order, incremental rebuilds, and LTO off, thin, and fat. Include inlining, constant references, shared providers, conflicting prebuilt libraries, and unrelated dynamic dependencies.
