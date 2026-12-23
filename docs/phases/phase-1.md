# Phase 1 — Storage selection

**Status** — Proposed in the [Phase 1 Pre-RFC](../../PRE-RFC.md#what-changes). The attribute still needs a compiler implementation. The cases below specify the behavior to check.

## What changes

[Current Rust](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics) gives a local static one allocation across all instantiations. With `#[per_monomorphization]`, the enclosing type and const arguments would select a cell. In the [counter example](../../PRE-RFC.md#what-changes), the ordinary sequence is `[0, 1, 2, 3]`. The proposed sequence is `[0, 1, 0, 0]`.

The [fixed `OnceLock<u32>`](../../PRE-RFC.md#what-belongs-in-the-first-rfc-and-why-require-an-attribute) always starts empty. A closure passed to [`get_or_init`](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#method.get_or_init) can use `T` and `N` at runtime. The same approach gives each pattern type a separate regex cache.

In [`v_escape`](https://github.com/zzau13/v_escape), CPU detection can be shared, but the selected SIMD function for `Vec<u8>` cannot be called with a `File`. A fixed `AtomicPtr<()>` per writer could cache a specialized pointer. Compare with [`memchr`’s dispatch](https://github.com/BurntSushi/memchr/blob/9a179612d1a534ccd33546b9b21b44cc4ab3dfa6/src/arch/x86_64/memchr.rs). The [safety argument](#lifetimes-and-unsafe-code) remains the library’s responsibility.

## Attribute and storage rules

- Allow a local, non-`mut` static in a function or method with at least one type or const parameter. The stored type must satisfy `Sync + 'static`. Interior mutability is allowed. Associated statics and `static mut` are excluded.
- Keep the type and constant initializer independent of enclosing generics. Even with the attribute, [nested items cannot capture](https://doc.rust-lang.org/error_codes/E0401.html) `T` in `OnceLock<T>` or `N` in `static LEN: usize = N;`. See [deferred captures](phase-2.md).
- Form the key from the declaration in its defining crate instance and **all ordered type and const arguments**. Include unused parameters, inherited `impl` and trait parameters, generic `Self`, and anonymous argument-position `impl Trait` parameters.
- Normalize aliases and associated-type projections. Preserve nominal identities, including the defining crate of each type. Compare consts by type and evaluated value. Erase free lifetimes, including free `'static`, and preserve bound lifetime relationships up to renaming.

## Guarantee and link check

The proposed guarantee covers one loaded instance of the final Rust artifact and its transitive Rust dependencies checked together by `rustc`, including linked Rust `dylib`s. Follow imports to the actual allocation. Count multiple paths to one provider once.

| State for one key | Proposed action |
| --- | --- |
| All references can be redirected | Choose one definition for every user. |
| One allocation is already fixed | Reuse it if all remaining references can reach it. A private cell used only by its owner is fine. |
| Two distinct allocations are fixed, a required binding is impossible, or essential metadata is missing | Reject the affected link. Identify the declaration, concrete arguments, and conflicting dependency paths. |

Check both code and data relocations. For nonzero-sized storage, a reference formed during constant evaluation and a runtime access with the same key must agree on the address. Distinct keys have independent storage, although [zero-sized statics](https://doc.rust-lang.org/reference/items/static-items.html) may share an address. Concurrent users of one `OnceLock` must observe at most one successful initialization under its existing panic, retry, and reentrancy rules.

The [initial prototype](../technical-notes.md#sharing-a-function-body) would disable inlining of functions that access an annotated static. The same storage rule applies to every emitted copy. [When to allow inlining](open-questions.md#cross-crate-inlining) remains open.

Never permit duplicate cells for a key inside the checked graph, even in a cache. A prebuilt dependency with insufficient metadata must cause a diagnostic if it prevents verification. Unrelated dynamic dependencies remain usable.

The [same binary may load different plugins on different runs](../../PRE-RFC.md#why-cant-rustc-guarantee-one-cell-across-independent-plugins-at-link-time). Enforcing the application’s policy belongs to the plugin-loading library or to the host if it handles loading itself. A shared resolver works only for cooperating modules. Across independent loads, separate loader namespaces and foreign links combining independently built `cdylib` or `staticlib` artifacts, Rust guarantees neither sharing nor isolation.

## Lifetimes and unsafe code

The fixed stored type ensures every access to a declaration uses the same type. A shared key after free lifetime erasure supplies no proof that the selecting types are interchangeable. Selecting storage imposes no `T: 'static` bound. See the [lifetime objection and response](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575?page=2).

`for<'a> fn(&'a u8, &'a u8) -> &'a u8` and `for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8` both satisfy `'static`. Only the first permits always returning the second argument. Their keys must remain distinct. Any typed call through an erased pointer must respect the [arguments, return type, calling convention, target features and code lifetime](../../PRE-RFC.md#lifetimes-and-unsafe-code).

## Existing evidence

| Question | Saved evidence | What remains to check |
| --- | --- | --- |
| Can a single ordinary lock retain its address across crates? | [18 ordinary Rust runs](../../experiments/per-monomorphization-probes/ordinary/results.txt) agreed on one address and one successful initialization. | Different keys must also stay independent with the attribute. |
| Can two out-of-line copies use one counter? | [12 Rust runs](../../experiments/per-monomorphization-probes/inline/results.txt) saw one counter. Both clients emitted a body with `#[inline(never)]`. | Check that inlining keeps the callee’s key in a prototype. |
| Can a shared dependency still leave two counters? | The [C++ diamond](../../experiments/phase-1-elf-diamond/results.txt) returned `0, 0` for two private copies and `0, 1` for one provider. | Test Rust link diagnostics for both dependency paths. |
| Which captures does ordinary Rust reject? | [Compiler diagnostics](../../experiments/per-monomorphization-probes/current-results.txt) include `T` in a type and `N` in an array length or initializer. | Confirm the attribute preserves those rejections. |

### Draft example controls

**Verification after editing the draft.** The [six example controls](../../experiments/per-monomorphization-probes/examples/README.md) previously passed on ordinary Rust. After separating the phase documents, check that the [counter and regex examples](../../PRE-RFC.md#what-changes), the [constant reference](../../PRE-RFC.md#addresses-in-constant-initializers) and the [supporting examples](phase-2.md#evidence-and-proposed-tests) still match the controls.

**Expected result.** Rerun the locked [test suite](../../experiments/per-monomorphization-probes/examples/tests/controls.rs) and compare with the [saved run](../../experiments/per-monomorphization-probes/examples/results.txt). The ordinary counter must return `[0, 1, 2, 3]` and the first regex must remain cached. A different result or a failing control requires reviewing the affected example.

**Observed result.** On 2026-12-23 all six controls passed on Linux x86-64 with `rustc 995a63205`. The [offline repeat](../../experiments/per-monomorphization-probes/examples/README.md#repeat-run) matched the [archived output](../../experiments/per-monomorphization-probes/examples/results.txt). These controls exercise ordinary Rust. They cannot validate the proposed attribute.

**Two-draft verification.** The repeat run for the two forum drafts on 2026-12-23 matched the [saved output](../../experiments/per-monomorphization-probes/examples/results.txt). The four controls for the counter, regex, constant address and shared body passed, as did the two controls for higher-ranked types and concrete array initialization. See also the [Phase 2 diagnostic checks](phase-2.md#draft-verification).

## Prototype cases

**Planned.** Compare an ordinary declaration with an otherwise identical annotated one. The [ordinary control](../../experiments/per-monomorphization-probes/ordinary/main.rs) expects all type arguments to share its declaration. The [experimental matrix](../../experiments/per-monomorphization-probes/proposed.rs) assumes deferred captures and cannot serve as the Phase 1 acceptance suite. [Record the specific comparison](README.md#before-an-experiment) here or in the relevant [open question](open-questions.md) before implementing or running it.

| Test | Expected result |
| --- | --- |
| Alias, normalized projection or equivalent const expression | Same cell for the same key |
| Initialize `slot::<u8, 4>()` from the draft with `7` | `slot::<u8, { 2 + 2 }>()` observes `7`. The cells for `u16, 4` and `u8, 8` stay empty. |
| Annotate `static CELL: OnceLock<T> = OnceLock::new();`, `static TABLE: OnceLock<[u8; N]> = OnceLock::new();` or `static LEN: usize = N;` | Reject the enclosing parameter capture just as for an ordinary static. |
| Select a fixed `OnceLock<u32>` with `&'a u8` and `&'static u8` | Same cell. The selector may contain a short borrow. |
| Select with the [two signatures above](#lifetimes-and-unsafe-code), including a renamed copy of the first | Renaming a bound lifetime preserves the key. Independent lifetimes select a different cell. |
| Runtime argument, non-const call, non-`Sync` type or borrowed storage that may expire | Reject the annotated static. |
| Newtype, distinct declaration, different const value, distinct defining crate instance or different concrete `Self` | Independent cells |
| Distinct closure types or function items with the same signature | Separate keys. If both coerce to the same function pointer type before the generic call, that type selects one key. |
| A cross-crate call, an inlined copy and a reference formed during constant evaluation | Same address for a nonzero-sized cell |
| Inline `next::<u32, 4>()` into `relay<F>()` for two different `F`s | Both calls share the original counter. Calling `next::<u32, 8>()` directly reaches another counter. |
| Multiple threads calling `OnceLock::get_or_init` | One shared cell with the [existing panic and retry rules](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#method.get_or_init) |
| Conflicting private definitions in prebuilt Rust libraries | A diagnostic naming both providers, even if the native linker would accept them |

Repeat the tests with 1 and 16 codegen units, reversed link order, incremental rebuilds and LTO disabled, thin or fat. Include a shared provider, an unrelated dynamic dependency and a constant reference on each supported platform.

Measure the cost of [sharing a function body](../technical-notes.md#sharing-a-function-body) on the same configurations. A successful C++ or LLVM model cannot establish how a Rust implementation handles keys.
