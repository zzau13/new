# Linking and code generation

Use the [Linux setup](../../README.md#reproduce-the-linux-runs) for the first four commands. The Cortex-M3 control requires QEMU. The [desktop checks](../../README.md#reproduce-the-desktop-checks) cover native Windows and macOS execution.

| Topic | Scope | Case | Guide | Log | Run |
| --- | --- | --- | --- | --- | --- |
| diamond | C++ model, two libraries and one shared provider | [Ownership](../../docs/phases/open-questions.md#how-should-rustc-identify-a-provider) | [ELF layouts](../phase-1-elf-diamond/README.md#reproduce) | [12 runs](../phase-1-elf-diamond/results.txt) | `python3 -B run.py --suite phase-1-elf-diamond` |
| linkage | LLVM archives, weak_odr and linkonce_odr | [Identity](../../docs/technical-notes.md#linkage-and-storage-identity) | [Symbol retention](../per-monomorphization-probes/README.md#elf-results) | [Symbols](../per-monomorphization-probes/elf-results.txt) | `python3 -B run.py --suite per-monomorphization-probes` |
| llvm | LLVM IR, local definitions, imports and cached pointers | [Implementation](../../docs/technical-notes.md#a-possible-implementation-in-rustc) | [Three targets](../generic-static-llvm/README.md#reproduction) | [Linux](../generic-static-llvm/results.txt) | `python3 -B run.py --suite generic-static-llvm` |
| relocations | LLVM model, duplicate owners and constant data | [Provider checks](../../docs/phases/open-questions.md#how-should-rustc-identify-a-provider) | [Failure cases](../generic-static-edge-cases/README.md#what-is-checked) | [ELF results](../generic-static-edge-cases/results.txt) | `python3 -B run.py --suite generic-static-edge-cases` |
| cortex | QEMU Cortex-M3, no_std Rust and C++ link order | [Coverage](../../docs/technical-notes.md#native-and-embedded-coverage) | [Boot](../cortex-m3/README.md#reproduce-on-ubuntu-2404) | [CI report](../../docs/technical-notes.md#native-and-embedded-coverage) | `RUSTUP_TOOLCHAIN=nightly python3 -B experiments/cortex-m3/run.py` |
