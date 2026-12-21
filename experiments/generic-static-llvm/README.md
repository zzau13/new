# LLVM IR for one static per specialization

This package models the code a compiler could emit **after** determining the identity and owner of each cell. The input IR is handwritten. LLVM 23.1.7 from Rust `nightly-2026-12-15` verified and optimized the modules and generated the assembly. The Rust feature is still a proposal.

## Quick reading

Start with `linux-x86_64/local_user.ll` and `linux-x86_64/plugin.ll`. Compare the `increment_u32` functions in the corresponding `.s` files. The inputs use a test ABI compatible with the C++ host. The names are illustrative.

```rust
// Proposed syntax to illustrate the operation on 64-bit targets.
use std::sync::atomic::{AtomicUsize, Ordering};

fn counter<T>() -> usize {
    #[per_monomorphization]
    static COUNT: AtomicUsize = AtomicUsize::new(0);
    COUNT.fetch_add(1, Ordering::Relaxed).wrapping_add(1)
}
```

The `u32` and `f32` keys correspond to two values of `T`. The stored data is a 64-bit integer in both cases. `atomicrmw add ... monotonic` returns the previous value. The `add` that follows returns the new value with modular arithmetic. Neither `nsw` nor `nuw` has been used.

## Variants

| Input | What it represents |
|---|---|
| `local_owner.ll` | A code-generation unit defines the two cells via strong symbols. |
| `local_user.ll` | Another unit in the same image references those definitions. `hidden` is used on ELF and Mach-O and `dso_local` on COFF. |
| `shared_owner.ll` | A shared library provides the data symbols. On Windows, `dllexport` is used. |
| `shared_user.ll` | The consumer imports the data from the provider. On Windows, `dllimport` is used. The ELF test chooses a single provider with the same SONAME for both clients. |
| `plugin.ll` | Each plugin keeps two internal pointers and binds them in `bind_slots` before being published. It can use a closed-key host or a host with open registration. |

For each input there is a `.opt.ll` file after `default<O2>` and a `.s` file with PIC assembly. The assembly corresponds to object generation before linking. The linker could still relax some accesses.

| Target | Local access | Imported data | Installed pointer |
|---|---|---|---|
| Linux x86-64 | RIP-relative operand | `movq` from GOT | `movq` from cache |
| Windows x86-64 | RIP-relative operand | `movq` from `__imp_…` | `movq` from cache |
| macOS arm64, Apple M1 | `adrp` and `add` | `adrp` and `ldr` from GOT | `adrp` and `ldr` from cache |

The count refers to obtaining the address. The atomic operation on the counter exists in all three cases. The table describes these builds, without assuming a fixed number of cycles.

## How to interpret the plugin functions

- `bind_slots` accepts a host resolver. It verifies the two addresses and rejects a second binding. The example assumes serialized installation, no reentrancy, and synchronized publication before use. The pointers remain stable throughout worker access.
- `increment(tag)` preserves the interface with type selection and pointer checking from the previous C++ prototype. `address_of(tag)` is used to check identity.
- `increment_u32()` and `increment_f32()` represent the specialized functions. **They can only be called after binding the plugin correctly.** The selection was made at compile time. The host retains the memory and no thread changes the pointers after installation. Concurrent installation would require its own publication protocol.
- The small tags are part of the test. In a real compiler, the full key, type and initializer compatibility, the owner, and relocations of constant references would have to be verified. Identity between independent libraries that do not participate in the protocol is outside the scope of this test.

## Reproduction

Follow the [Linux setup](../../README.md#reproduce-the-linux-runs) and run `python3 -B run.py --suite generic-static-llvm` from the repository root. The recorded run used glibc 2.44, GCC 16.2.1 and GNU binutils 2.47. To regenerate the files in this directory directly, set `LIBLLVM` to the shared library in `rustc --print target-libdir` and run

```sh
python3 -B build.py
python3 -B test_linux.py
```

The first command regenerates the optimized files and the assembly for the three targets. The second repeats compilation, links, and runs the native tests on Linux. It requires `gcc`, `g++`, and `objcopy`. Objects and executables are created in a temporary folder. The checked results are in `results.txt`.

The tests compare addresses, key independence, modular arithmetic, and rejection of a double owner in the same link. The tagged interface is also run from the C++ host with two modules and two threads, first with ordinary loading and then with two glibc namespaces. The archived results for Windows and macOS correspond to code generation. CI also runs `python -B test_native.py` on Windows x64 and macOS arm64. It sets `RUST_LLVM_BIN` to use Rust nightly's `opt` and `llc` before linking the libraries with the native linker. Local runs without this variable compile IR with Clang. No rustc modification has been implemented.

## References

- [LLVM LangRef, atomicrmw](https://llvm.org/docs/LangRef.html#atomicrmw-instruction)
- [LLVM LangRef, DLL storage classes](https://llvm.org/docs/LangRef.html#dll-storage-classes)
- [LLVM, atomic instructions](https://llvm.org/docs/Atomics.html)
- [Rust Reference, statics in generic scopes](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics)
