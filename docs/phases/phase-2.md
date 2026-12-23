# Phase 2 — Generic storage types and constant initializers

**Status** — The [Phase 2 Pre-RFC](../../PRE-RFC-PHASE-2.md) explores two independent extensions. Both are deferred from [Phase 1](phase-1.md). Neither draft assumes the other has been accepted.

## Why defer capture

A fixed `OnceLock<u32>` allows a short-lived borrow to select storage without storing that borrow. The initializer always creates the same empty lock. Its first caller can compute the value at runtime using the enclosing arguments.

Consider an FFT table. Phase 1 can give each length its own `OnceLock<Vec<Complex>>`. A table stored directly in `OnceLock<[Complex; N]>` would also require the declaration to capture `N` in its type. The array length determines the storage layout. A declaration such as `static LEN: usize = N;` keeps the layout fixed and captures `N` only in its initializer.

## Questions for a separate RFC

| Deferred declaration | Additional work for a future RFC |
| --- | --- |
| `static CELL: OnceLock<T> = OnceLock::new();` | Allow type capture and prove the concrete cell is `Sync + 'static`. For [`OnceLock<T>`](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#impl-Sync-for-OnceLock%3CT%3E) that requires `T: Send + Sync + 'static`. A parameter used only to select a cell needs none of these bounds. |
| `static CELL: OnceLock<T::Item> = OnceLock::new();` | Resolve the associated type under the enclosing bounds. Prove that all uses of a key agree on the normalized type, including uses through aliases or other crates. Equal size and alignment alone cannot justify exchanging values. |
| `static TABLE: OnceLock<[Complex; N]> = OnceLock::new();` | Allow const capture in a type. Instantiate the layout and check the initializer against that type for each length. The initializer mentions no enclosing parameter, yet its inferred type changes. |
| `static LEN: usize = N;` | Allow capture inside a constant initializer independently of type capture. When should `rustc` diagnose `1024 / N` for `N = 0`, even if optimization removes the access? Initializers containing references would also need consistent relocations across providers. |

## Why a lifetime bound alone is insufficient

[ais523 raised two concerns](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575/23). If a cell could hold a short borrow and a later caller could read it back as `&'static u8`, the result could outlive its referent. Requiring the stored type to satisfy `'static` rules that out. Even two `'static` types can make different promises about bound lifetimes.

```rust
type A = for<'a> fn(&'a u8, &'a u8) -> &'a u8;
type B = for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8;
```

A function returning its second argument fits `A`. In `B` the second argument may expire before the result. Rust [allows a `B` where an `A` is expected](https://doc.rust-lang.org/reference/subtyping.html#higher-ranked). The [compiler checks](../../experiments/per-monomorphization-probes/current-results.txt) reject the reverse conversion and also reject viewing a `&OnceLock<B>` as a `&OnceLock<A>`. Otherwise a writer could put an `A` into a cell that readers trust to contain a `B`.

[`OnceLock` is invariant in its argument](https://github.com/rust-lang/rust/blob/995a63205eff9820d50bcdd66137a222c8f67cc2/library/std/src/sync/once_lock.rs#L109-L113), consistent with the [variance of `UnsafeCell`](https://doc.rust-lang.org/reference/subtyping.html#variance). The proposed key already distinguishes `A` and `B` while allowing bound lifetimes to be renamed. This example rules out erasing the relationships between those lifetimes. It leaves open which generic captures could be supported safely.

[The reply to ais523](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575/24) proposed keeping the declared type and initializer independent of the enclosing arguments. A later extension would have to prove that all accesses sharing a key agree on a valid stored type and initial value.

## What could carry over

The [Phase 1 implementation plan](../technical-notes.md#a-possible-implementation-in-rustc) already needs to preserve the declaration and its arguments through MIR and constant references, record providers in metadata and reject conflicting allocations. A future implementation could reuse the same lookup, diagnostics and [address identity tests](phase-1.md#prototype-cases) across crates, inlining, codegen units and LTO. It would still need to validate each new kind of capture.

## Evidence and proposed tests

- **Current Rust.** The [control](../../experiments/per-monomorphization-probes/current.rs) checks subtyping and storage bounds. The [saved diagnostics](../../experiments/per-monomorphization-probes/current-results.txt) show separate [E0401](https://doc.rust-lang.org/error_codes/E0401.html) failures for `OnceLock<T>`, `OnceLock<[u8; N]>` and `static LEN: usize = N;`. The [concrete array example](../../experiments/per-monomorphization-probes/examples/tests/controls.rs) uses a generic `const fn` without capturing an enclosing parameter in the static.
- **Future compiler.** The [experimental fixture](../../experiments/per-monomorphization-probes/proposed.rs) assumes support for both extensions. Its [driver](../../experiments/per-monomorphization-probes/README.md#rust-tests) cannot demonstrate that either extension is sound. For an isolated test, vary one capture at a time and keep the other fixed.
- **Pending cases.** See [type agreement](open-questions.md#type-agreement-after-normalization) and [initializer failures](open-questions.md#constant-evaluation-failures). Record the planned comparison there before running it.

### Draft verification

**Expected result.** Check that the [Phase 2 draft](../../PRE-RFC-PHASE-2.md) separates current behavior from its proposed examples. Rerun the [current Rust driver](../../experiments/per-monomorphization-probes/rust_tests.py) without proposal flags. Expect the positive checks to pass and all eight negative cases to fail, including three separate capture errors. Compare the diagnostics to the [saved output](../../experiments/per-monomorphization-probes/current-results.txt). A changed result requires reviewing the corresponding claim. The [six example controls](phase-1.md#draft-example-controls) cover the concrete array and lifetime examples separately.

**Observed result.** On 2026-12-23, `rustc 995a63205` on Linux x86-64 passed the positive controls and rejected all eight negative cases, including all three captures. The [diagnostics](../../experiments/per-monomorphization-probes/current-results.txt) matched after shortening absolute source paths and trimming trailing blank lines. This run used ordinary Rust. The extension still needs a prototype.
