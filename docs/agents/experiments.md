# Choosing and reporting experiments

## Before writing or running an experiment

Follow the [case workflow](../phases/README.md#before-an-experiment). Search the relevant phase, [open questions](../phases/open-questions.md), [technical notes](../technical-notes.md), [source catalog](sources.md) and existing suites. Read the relevant primary sources and earlier results. Record the question, gap, comparison, expected observations and planned location in the appropriate document under `docs/phases/`. For a repeat run, reuse the case and document what the run will verify.

Use the [reproduction instructions](../../README.md) and the relevant suite below. Read only the logs needed for the claim.

## Reporting the run

Record the question, expected and observed behavior, platform, architecture, loader, toolchain versions, flags, object layout, visibility, linkage, CGUs, LTO, and link order where relevant. Report addresses per key and counter values. Cite the log or matrix and distinguish archived results from new runs.

Save source, commands and results under `experiments/`. Link the experiment README to the case. Add the result and log link to the same case, and update any affected claims. Keep previous results identifiable when configurations differ. Record failed runs and limits that affect the interpretation. Distinguish requested CGUs from observed IR modules.

## Existing suites

| Local experiment | Evidence to inspect |
| --- | --- |
| [ELF diamond](../../experiments/phase-1-elf-diamond/) | [Twelve runs](../../experiments/phase-1-elf-diamond/results.txt) comparing one image, private definitions, and a common provider |
| [Linkage and Rust probes](../../experiments/per-monomorphization-probes/) | [Archive and symbol results](../../experiments/per-monomorphization-probes/elf-results.txt) for `linkonce_odr` and `weak_odr` |
| [Ordinary Rust `OnceLock`](../../experiments/per-monomorphization-probes/ordinary/) | [18 runs](../../experiments/per-monomorphization-probes/ordinary/results.txt) comparing linkage, actual IR modules, address identity and initialization across two clients |
| [Cross-crate inlining](../../experiments/per-monomorphization-probes/inline/) | [12 runs](../../experiments/per-monomorphization-probes/inline/results.txt) comparing pre-link calls and runtime identity across four inline settings and three LTO modes |
| [Type and capture checks](../../experiments/per-monomorphization-probes/current.rs) | [Eight expected diagnostics](../../experiments/per-monomorphization-probes/current-results.txt) for subtyping, invariance, bounds and captures |
| [Pre-RFC examples](../../experiments/per-monomorphization-probes/examples/) | [Six controls](../../experiments/per-monomorphization-probes/examples/results.txt) for the counter, regex, constant reference, higher-ranked types, generic initializer and explicit pointers |
| [ELF plugins](../../experiments/elf-plugin-statics/) | [Matrix](../../experiments/elf-plugin-statics/matrix.csv), [loader trace](../../experiments/elf-plugin-statics/loader-trace.txt), and [results](../../experiments/elf-plugin-statics/results.txt) |
| [Rust host and LLVM plugins](../../experiments/libloading-llvm/) | [Private, shared, and independent registries](../../experiments/libloading-llvm/results.txt) |
| [Host registry](../../experiments/generic-static-owner-probe/) | [Concurrency and resolver calls](../../experiments/generic-static-owner-probe/results.txt) |
| [LLVM code generation](../../experiments/generic-static-llvm/) | [Local definitions, imports, and cached pointers](../../experiments/generic-static-llvm/results.txt) |
| [Edge cases](../../experiments/generic-static-edge-cases/) | [Duplicate owners and constant relocations](../../experiments/generic-static-edge-cases/results.txt) |
| [Cortex-M3](../../experiments/cortex-m3/) | Bare-metal control under QEMU with reversed link order |

The [experimental `--matrix` tests](../../experiments/per-monomorphization-probes/proposed.rs) explore [deferred generic types and initializers](../phases/phase-2.md#evidence-and-proposed-tests). A compiler implementing storage selection alone should reject those captures. Keep the [first RFC checks](../phases/phase-1.md#prototype-cases) separate from that suite and from the ordinary Rust baseline.

Distinguish native execution, assembly inspection, emulation, C++ or LLVM models, ordinary Rust controls, and proposed compiler tests. Zero resolver calls during a loop do not establish latency. For a Rust prototype, compare 1 and 16 CGUs, reversed link order, incremental rebuilds, and LTO off, thin, and fat. Include inlining, constant references, shared providers, conflicting prebuilt libraries, and unrelated dynamic dependencies.
