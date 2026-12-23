# Ordinary Rust statics across crates, CGUs and LTO

Does a local static in a generic function always get LLVM `internal` linkage? Can two crates observe one address and one initialization without a `weak_odr` definition of the cell? See [Phase 1 evidence](../../../docs/phases/phase-1.md#existing-evidence) for the corresponding prototype checks.

## Reproduce

From the repository root, use Python 3 and a Rust compiler with the LLVM backend. Set `RUSTC` to choose a compiler. The runner builds in temporary directories and prints the results without changing the saved log.

```sh
python3 -B experiments/per-monomorphization-probes/ordinary/run.py
```

[Recorded output](results.txt) comes from Linux x86-64, rustc `995a63205` and LLVM 23.1.7. The [driver](run.py) builds three `rlib`s in order, then one executable. All crates use edition 2021, `-O`, embedded bitcode and the requested CGU count. The libraries use `-Clto=off`. The final executable uses `-Clto=off`, `thin` or `fat` with the same library inputs.

1. [Storage](storage.rs) defines two ordinary `OnceLock<u32>` statics in generic functions. The public inline `slot<T>` returns `SHARED`. The private `local<T>` returns `PRIVATE` through a non-generic wrapper.
2. [Two clients](../downstream.rs) compile as `left` and `right`. Each returns `slot::<u32>()`. The `many` layout also calls through 16 modules in the storage crate.
3. [The executable](main.rs) checks that the clients, the optional module functions, a constant reference and `slot::<f32>()` all point at one cell. Two threads start together and call `get_or_init` without panicking. Exactly one closure must run. The separate declaration must have a different address and remain empty.

## Observations

| Layout | Requested CGUs | Storage IR modules | External cell declarations | Passing final links and runs |
| --- | --- | --- | --- | --- |
| Minimal | 1, 2, 16 | 1, 1, 1 | 0, 0, 0 | 9 of 9 |
| 16 additional callers | 1, 2, 16 | 1, 2, 16 | 0, 1, 15 | 9 of 9 |

The storage crate’s LLVM IR contained one definition each of `SHARED` with default external linkage and `PRIVATE` with `internal` linkage. The extra external declarations refer to the same `SHARED` definition. The counts describe pre-link IR in this toolchain. Other compilers may choose different symbol names or linkage. The runtime checks depend only on observable behavior.

This control exercises [ordinary Rust](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics). In particular, `u32` and `f32` **must share** the same ordinary declaration. The [proposed attribute](../../../PRE-RFC.md#what-changes) would require separate cells for those arguments. These runs cannot establish that the proposed key works, test dynamic linking or measure the cost of a hidden argument.
