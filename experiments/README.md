# Experiment index

Choose a group or run `python3 route.py inline` from the repository root for one case. The command only prints locations and reproduction instructions.

| Group | Coverage |
| --- | --- |
| [Rust](index/rust.md) | Ordinary behavior, type errors, draft examples, inlining and the separate Phase 2 prototype tests |
| [Linking](index/linking.md) | C++ diamond, LLVM archives, code generation, relocations and bare-metal emulation |
| [Plugins](index/plugins.md) | ELF namespaces, Rust host and shared registries |

## Running a case

1. [Search prior work and record the case](../docs/phases/README.md#before-an-experiment) before writing or running a probe. Each row points to the relevant question or prior evidence. Add a case under [the appropriate phase](../docs/phases/README.md) if one is missing.
2. Check the target and toolchain in the linked guide. Commands in the indexes run from the repository root. [The Linux runner](../README.md#reproduce-the-linux-runs) covers seven suites. Standalone Rust controls, the prototype and QEMU have separate commands.
3. [Save results and limitations](../docs/agents/experiments.md#reporting-the-run). Update the case, its experiment README and the relevant index row together. Keep ordinary Rust, models and prototype results distinct.

For a new experiment, reuse an existing suite when possible. Keep sources, reproduction steps and evidence together. Add one row to the relevant [index module](../docs/routes/README.md#maintain-the-indexes).
