# Choosing and reporting experiments

## Before writing or running an experiment

Look up the topic in the [experiment index](../../experiments/README.md) or run `python3 route.py inline` with the relevant topic. Read just the applicable case, guide, sources and prior evidence. Follow the [case workflow](../phases/README.md#before-an-experiment) before writing or running a test.

## Reporting the run

Record the question, expected and observed behavior, platform, architecture, loader, toolchain versions, flags, object layout, visibility, linkage, CGUs, LTO, and link order where relevant. Report addresses per key and counter values. Cite the log or matrix and distinguish archived results from new runs.

Save source, commands and results under `experiments/`. Link the experiment README to the case and update the [index row](../../experiments/README.md). Add the result and log link to the same case, and update any affected claims. Keep previous results identifiable when configurations differ. Record failed runs and limits that affect the interpretation. Distinguish requested CGUs from observed IR modules.

## Existing suites

Choose the [Rust](../../experiments/index/rust.md), [linking](../../experiments/index/linking.md) or [plugin](../../experiments/index/plugins.md) module. Each row includes the scope, prior case or evidence, guide, log and reproduction command.

The [experimental `--matrix` tests](../../experiments/per-monomorphization-probes/proposed.rs) explore [deferred generic types and initializers](../phases/phase-2.md#evidence-and-proposed-tests). A compiler implementing storage selection alone should reject those captures. Keep the [first RFC checks](../phases/phase-1.md#prototype-cases) separate from that suite and from the ordinary Rust baseline.

Distinguish native execution, assembly inspection, emulation, C++ or LLVM models, ordinary Rust controls, and proposed compiler tests. Zero resolver calls during a loop do not establish latency. For a Rust prototype, compare 1 and 16 CGUs, reversed link order, incremental rebuilds, and LTO off, thin, and fat. Include inlining, constant references, shared providers, conflicting prebuilt libraries, and unrelated dynamic dependencies.
