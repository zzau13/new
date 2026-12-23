# Rust controls and proposed compiler checks

The first four rows use ordinary Rust. The last row needs an experimental compiler with **both** Phase 2 extensions. All commands start at the repository root.

| Topic | Scope | Case | Guide | Log | Run |
| --- | --- | --- | --- | --- | --- |
| inline | Ordinary Rust, four inline settings and three LTO modes | [Open question](../../docs/phases/open-questions.md#cross-crate-inlining) | [IR and counters](../per-monomorphization-probes/inline/README.md#reproduce) | [12 runs](../per-monomorphization-probes/inline/results.txt) | `python3 -B experiments/per-monomorphization-probes/inline/run.py` |
| ordinary | OnceLock addresses, CGUs, LTO and contention | [Baseline](../../docs/phases/phase-1.md#existing-evidence) | [Two clients](../per-monomorphization-probes/ordinary/README.md#reproduce) | [18 runs](../per-monomorphization-probes/ordinary/results.txt) | `python3 -B experiments/per-monomorphization-probes/ordinary/run.py` |
| diagnostics | E0401, invariance, Send and Sync | [Checks](../../docs/phases/phase-2.md#draft-verification) | [Driver](../per-monomorphization-probes/README.md#rust-tests) | [Eight rejections](../per-monomorphization-probes/current-results.txt) | `python3 -B experiments/per-monomorphization-probes/rust_tests.py` |
| examples | Draft controls including regex and explicit pointers | [Verification](../../docs/phases/phase-1.md#draft-example-controls) | [Examples](../per-monomorphization-probes/examples/README.md#pre-rfc-example-controls) | [Six checks](../per-monomorphization-probes/examples/results.txt) | `cargo test --locked --manifest-path experiments/per-monomorphization-probes/examples/Cargo.toml --test controls -- --test-threads=1` |
| matrix | Phase 2 only, requires a prototype rustc | [Deferred tests](../../docs/phases/phase-2.md#evidence-and-proposed-tests) | [Requirements](../per-monomorphization-probes/README.md#rust-tests) | Pending | `python3 -B experiments/per-monomorphization-probes/rust_tests.py --matrix` |
