# Typed per-monomorphization statics — probes

These sources accompany the Pre-RFC. The archived results cover the LLVM experiment and an ordinary Rust control. CI also runs the current-language Rust checks on Linux, macOS and Windows. The proposed attribute still needs a compiler implementation. No compiler outputs are bundled.

## ELF results

Follow the [Linux setup](../../README.md#reproduce-the-linux-runs) and run `python3 -B run.py --suite per-monomorphization-probes` from the repository root. The script builds in a temporary directory, invokes the LLVM C API and links with `ld.bfd` through GCC.

The observed output in [elf-results.txt](elf-results.txt) came from Rust `nightly-2026-12-15`'s LLVM 23.1.7, GCC 16.2.1 and GNU ld 2.47. The optimizer uses `default<O2>`. Each symbol corresponds to one hypothetical key. The test deliberately uses two keys with the same initial value.

- An owner module without local callers lost its `linkonce_odr` definition before linking. Its external user failed to link. `weak_odr` survived and linked.
- Each of two archives held an owner object and eight external users. Both archive orders and forced inclusion of all objects yielded one address per key. A write through one caller was visible to all 16 users of that key and left the other key unchanged.
- Two separately linked ELF shared objects with hidden cells preserved independent state when loaded together.
- Cross-target assembly was generated for COFF and Mach-O. Neither target was linked or executed.

This experiment assumes matching symbol names and zero integer initializers. It does not test Rust key construction, initializers containing relocations, a Rust compiler backend or link-time optimization.

## Pre-RFC examples

The [ordinary Rust examples](examples/) check the counter, regex cache, constant reference, higher-ranked types and explicit pointer argument. A separate control uses a generic `const fn` for a concrete array. The [recorded run](examples/results.txt) passed all six tests.

## Ordinary Rust linkage and LTO

Run `python3 -B experiments/per-monomorphization-probes/ordinary/run.py` from the repository root. This standalone [ordinary Rust control](ordinary/) compares two linkage choices, verifies actual module counts and checks one `OnceLock` address across crates, constant data and concurrent callers. All [18 configurations](ordinary/results.txt) passed. This uses the current semantics in which two type arguments share the same declaration.

## Rust tests

Use Python 3 and a recent Rust compiler for your platform. Set `RUSTC` to choose a compiler binary. The driver prints the compiler version, checks a positive build first, then enables each negative case separately. It checks that an error points into the expected declaration and prints the diagnostic for review. Exact UI diagnostics depend on the implementation.

| Command | Scope |
|---|---|
| `python3 rust_tests.py` | Existing Rust only. Checks binder identity, one-way subtyping, invariance, lifetime bounds, `Sync`, shared ordinary statics and E0401. |
| `python3 rust_tests.py --proposed` | Adds proposed syntax, rejection cases and a run-pass test using two downstream crates. |
| `python3 rust_tests.py --matrix` | Repeats the experimental link test with 1, 2 and 16 codegen units and LTO off, thin and fat. |

Both experimental commands use [proposed.rs](proposed.rs) to explore possible extensions beyond the first RFC. Their positive cases assume a static type or initializer may refer to enclosing generic parameters. A compiler implementing the [first RFC](../../PRE-RFC.md#four-design-decisions) alone should reject such captures. See the [storage selection tests](../../docs/technical-notes.md#what-i-would-test-in-a-rust-prototype) for the intended behavior. Set `PROPOSAL_FLAGS` for any feature gate required by a prototype.

The future run-pass test checks independent specializations, alias and projection normalization, higher-ranked signatures, equal and unequal const values, short borrows in size calculations and concurrent initialization. It checks that the `B` cell stays empty without ever calling a function through a potentially incorrect signature. Incremental edits, cross-image inlining, nontrivial relocations and native Windows and macOS links still need integration tests.
