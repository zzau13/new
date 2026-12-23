# [Pre-RFC] Generic types and constant initializers for per-monomorphization statics (Phase 2)

## Summary

Two callers can agree on the address of a cache and still disagree about what they may safely read from it. I propose letting a local `#[per_monomorphization]` static use enclosing type and const parameters in its declared type, its constant initializer, or both. Every use of one storage key must agree on one valid type and initial value. This would allow an inline table of length `N`, at the cost of checking layouts and constant evaluation for individual instantiations.

This is a follow-up to the [Phase 1 Pre-RFC](PRE-RFC.md). Both proposals are experimental. The two extensions here can be considered independently.

## Motivation

Suppose an FFT implementation caches a table for each transform length. With a fixed `OnceLock<Vec<Complex>>`, the first caller can build a vector of length `N`. Storing the table directly in `OnceLock<[Complex; N]>` would avoid a separate heap allocation and make the length part of the type.

Here is the same problem with a byte table. Only the declared type needs to mention `N`.

```rust
use std::sync::OnceLock;

fn table<const N: usize>() -> &'static OnceLock<[u8; N]> {
    #[per_monomorphization] // proposed
    static TABLE: OnceLock<[u8; N]> = OnceLock::new();
    &TABLE
}
```

If `table::<4>().set([1, 2, 3, 4])` succeeds, `table::<{ 2 + 2 }>().get()` must see that array. A fresh `table::<8>()` stays empty. Both locks start empty, but their payloads have different sizes.

A second use case needs only the initializer to capture a parameter.

```rust
fn width<const N: usize>() -> &'static usize {
    #[per_monomorphization] // proposed
    static WIDTH: usize = N;
    &WIDTH
}
```

Here every cell holds a `usize`. The two calls `width::<4>()` and `width::<8>()` should return references to values `4` and `8` respectively.

[Current Rust](https://doc.rust-lang.org/error_codes/E0401.html) rejects both captures in ordinary nested statics. [Phase 1](PRE-RFC.md#where-the-attribute-applies) deliberately retains that rule. A generic `const fn` can already initialize a [concrete array of locks](experiments/per-monomorphization-probes/examples/tests/controls.rs) when the static supplies concrete arguments.

## Proposed rules

**Keep the same storage key.** The key consists of the declaration in its defining crate instance and all enclosing type and const arguments in declaration order. Normalize aliases and associated types, compare consts by type and value, erase free lifetimes and preserve bound lifetime relationships up to renaming. Two instances with the same resulting storage type can still have different keys.

**Allow capture only on the annotated declaration.** Ordinary local statics keep their [existing sharing behavior](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics). The attribute remains limited to local, non-`mut` statics in generic functions or methods. Runtime parameters and local variables cannot be captured. Associated statics remain excluded. Calls in an initializer must obey the [constant evaluation rules](https://doc.rust-lang.org/reference/const_eval.html#const-context).

| Capture | Example inside the enclosing generic function | Required check |
| --- | --- | --- |
| Type only | `static CELL: OnceLock<T> = OnceLock::new();` | Prove the stored type satisfies `Sync + 'static` under the enclosing bounds. |
| Initializer only | `static WIDTH: usize = N;` | Evaluate a valid `usize` for the key. |
| Both | `static BYTES: [u8; N] = [0; N];` | Check the initializer against the instantiated array type and layout. |

For [`OnceLock<T>`](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#impl-Sync-for-OnceLock%3CT%3E), the storage requirement implies `T: Send + Sync + 'static`. A parameter used only to select a cell acquires no such bound. A projection such as `T::Item` would have to resolve to the same stored type for every use of a key. The compiler must reject a capture if it cannot establish that agreement.

**Preserve one allocation per key.** Within one loaded Rust artifact and the Rust dependencies checked with it, including linked Rust `dylib`s, all uses must reach one cell or the link must fail. A constant reference and an inlined access must agree on the address of the same nonzero-sized cell. Independent plugin loads remain the responsibility of the loading library or host. The [link check](PRE-RFC.md#proposed-link-check) applies even when two providers compute identical initial values.

## Why lifetime erasure matters

[ais523 pointed out](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575/23) that a shared cell could let one caller store a short borrow and another read it back as a longer one. Requiring the stored type to satisfy `'static` rules out that direct escape. Two types that satisfy `'static` can still make different promises.

```rust
type A = for<'a> fn(&'a u8, &'a u8) -> &'a u8;
type B = for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8;
```

A function returning its second argument fits `A`. With `B`, the second argument may expire before the caller finishes using the result. If a writer could put an `A` into a lock read as `OnceLock<B>`, safe code could rely on a promise the function never made.

The proposed key distinguishes these two signatures. Rust [allows a `B` where an `A` is expected](https://doc.rust-lang.org/reference/subtyping.html#higher-ranked), but the [ordinary compiler checks](experiments/per-monomorphization-probes/current-results.txt) reject viewing a `&OnceLock<B>` as a `&OnceLock<A>`. A one-way conversion or identical layout cannot establish the type agreement required for shared storage.

## Drawbacks and alternatives

- **Storage size.** Each used length can reserve space for an entire array before the lock is initialized. A fixed `OnceLock<Vec<Complex>>` lets the application defer allocating the payload until first use.
- **Diagnostics.** An initializer such as `1024 / N` may fail only for a particular instantiation. The diagnostic should identify the static and the arguments that caused evaluation to fail.
- **Implementation cost.** The compiler could reuse the [Phase 1 machinery for locating a cell](docs/technical-notes.md#a-possible-implementation-in-rustc). It would also have to check the instantiated type, layout and constant references. The build-time cost is unmeasured.

One narrower alternative would permit constant initializers first and keep storage types fixed. That would cover `width` while leaving the inline table and `OnceLock<T>` for a later decision.

## Questions for review

1. Can the [same key](PRE-RFC.md#which-calls-share-storage) ever yield incompatible normalized storage types under different enclosing bounds? A concrete example involving an associated type would help.
2. When must an invalid initializer be diagnosed if its only access is optimized away? Which rule would give the same answer across optimization levels?
3. Is there a use case that needs both captures in one declaration and cannot reasonably use a fixed cell with runtime initialization?

The [experimental tests](experiments/per-monomorphization-probes/proposed.rs) describe behavior to check with a future compiler. The [current Rust controls](experiments/per-monomorphization-probes/current.rs) establish the baseline. Neither establishes the soundness of this extension.

---

I welcome examples and counterexamples in the [experiments repository](https://github.com/zzau13/rust-generic-statics-experiments/tree/main).

> I used an LLM to help research and draft this proposal and to write and run the experiments.
