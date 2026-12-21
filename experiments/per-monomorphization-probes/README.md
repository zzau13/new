# Typed per-monomorphization statics — probes

These sources accompany the Pre-RFC. The archived results cover the LLVM experiment. CI also runs the current-language Rust checks on Linux, macOS and Windows. The proposed attribute still needs a compiler implementation. No compiler outputs are bundled.

## ELF results

Run `python3 linkage.py` on x86-64 Linux with Python 3, LLVM 19, GCC and GNU binutils. The default library name is `libLLVM.so.19.1`. Set `LLVM_LIBRARY` to the path of a compatible LLVM 19 shared library if necessary. The script builds in a temporary directory, invokes the LLVM C API and links with `ld.bfd` through GCC.

The observed output in `elf-results.txt` came from LLVM 19.1.7, GCC 14.2 and GNU ld 2.44. The optimizer uses `default<O2>`. Each symbol corresponds to one hypothetical key. The test deliberately uses two keys with the same initial value.

- An owner module without local callers lost its `linkonce_odr` definition before linking. Its external user failed to link. `weak_odr` survived and linked.
- Each of two archives held an owner object and eight external users. Both archive orders and forced inclusion of all objects yielded one address per key. A write through one caller was visible to all 16 users of that key and left the other key unchanged.
- Two separately linked ELF shared objects with hidden cells preserved independent state when loaded together.
- Cross-target assembly was generated for COFF and Mach-O. Neither target was linked or executed.

This experiment assumes matching symbol names and zero integer initializers. It does not test Rust key construction, initializers containing relocations, a Rust compiler backend or link-time optimization.

## Rust tests

Use Python 3 and a recent Rust compiler for your platform. Set `RUSTC` to choose a compiler binary. The driver prints the compiler version, checks a positive build first, then enables each negative case separately. It checks that an error points into the expected declaration and prints the diagnostic for review. Exact UI diagnostics depend on the implementation.

| Command | Scope |
|---|---|
| `python3 rust_tests.py` | Existing Rust only. Checks binder identity, one-way subtyping, invariance, lifetime bounds, `Sync`, shared ordinary statics and E0401. |
| `python3 rust_tests.py --proposed` | Adds proposed syntax, rejection cases and a run-pass test using two downstream crates. |
| `python3 rust_tests.py --matrix` | Repeats the experimental link test with 1, 2 and 16 codegen units and LTO off, thin and fat. |

The two experimental commands assume a prototype where `#[per_monomorphization]` is enabled. If needed, set `PROPOSAL_FLAGS` to the prototype’s rustc options for the storage crate. No feature gate name is assumed. The proposed tests follow the no-marker option in the Pre-RFC.

The future run-pass test checks independent specializations, alias and projection normalization, higher-ranked signatures, equal and unequal const values, short borrows in size calculations, and concurrent initialization. It checks that the `B` cell stays empty without ever calling a function through a potentially incorrect signature. Incremental edits, cross-image inlining, nontrivial relocations and native Windows and macOS links still need integration tests.
