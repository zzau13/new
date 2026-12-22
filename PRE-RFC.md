# [Pre-RFC] Opt-in per-monomorphization storage for local statics

## Summary

If two libraries each allocate a counter for `next::<u32, 4>()`, two successive increments can both return `0`. I propose `#[per_monomorphization]` on local statics. The enclosing type and const arguments select the cell. Its type and initializer stay fixed. Ordinary statics keep their current behavior. Within the Rust graph it checks, `rustc` must guarantee one cell per key or reject the link. Even a private call added to a dependency could then break a downstream build.

## Motivation

[Rust today](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics) gives a local `static` one allocation across all instantiations of a generic function. Nesting the declaration limits where its name is visible. For example, [a local `Once`](https://github.com/rust-lang/rfcs/issues/2130) runs its initializer once across all types.

In [`v_escape`](https://github.com/zzau13/v_escape), I can choose between AVX2, SSE2 and a scalar fallback once for all writers. The selected function still depends on `W: Write`. I cannot pass a `File` to `escape_avx2::<Vec<u8>>`. With a separate `AtomicPtr<()>` for each `W`, I could cache the specialized function on first use and avoid branching on the CPU feature level on later calls. [Calling through that pointer still requires a safety argument](#lifetimes-and-unsafe-code).

## What changes?

Today all calls to `next` share `COUNT`. The proposed attribute gives each `(T, N)` pair its own counter.

```rust
use std::sync::atomic::{AtomicUsize, Ordering};

pub fn next<T, const N: usize>() -> usize {
    #[per_monomorphization] // proposed
    static COUNT: AtomicUsize = AtomicUsize::new(0);
    COUNT.fetch_add(1, Ordering::Relaxed)
}
```

With `type Word = u32;`, the first two calls select the same pair.

| Call in order | Today | With the attribute |
| --- | ---: | ---: |
| `next::<u32, 4>()` | 0 | 0 |
| `next::<Word, { 2 + 2 }>()` | 1 | 1 |
| `next::<f32, 4>()` | 2 | 0 |
| `next::<u32, 8>()` | 3 | 0 |

A [regex cache](experiments/per-monomorphization-probes/examples/tests/controls.rs) could give each pattern type its own empty `OnceLock<Regex>` and compile the pattern on first use.

### The diamond case

Suppose `app` links two Rust dynamic libraries, `left` and `right`. Both depend on one copy of `common`. Each instantiates `common::next::<u32, 4>()`, which returns a counter’s old value and increments it.

```text
        app
       /   \
    left   right
       \   /
       common
```

On a fresh counter, calling `left` and then `right` should yield **`0, 1`**. If each library binds its own counter, the result is **`0, 0`**. Duplicating a cache can waste work. Duplicating a lock can let two callers enter the same critical section.

In [RFC PR #1520](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-190783781), arielb1 pointed out that giving each crate an `internal` copy of a monomorphized item would duplicate the proposed static. [comex suggested weak symbols](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-190944565) so a linker could merge definitions. In an [LLVM archive test](experiments/per-monomorphization-probes/elf-results.txt), an unused `linkonce_odr` definition disappeared before the final link while `weak_odr` survived. [The proposed guarantee concerns observable storage identity](docs/technical-notes.md#linkage-and-storage-identity) regardless of linkage.

A remaining obstacle is [dynamic linking](https://internals.rust-lang.org/t/how-about-generic-global-variables/8351/8). Once `left` and `right` have bound private references, linking `app` cannot redirect them. [Selecting one copy of each crate](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_metadata/dependency_format/index.html) still leaves two counters.

In a [Linux C++ model](experiments/phase-1-elf-diamond/results.txt), private copies gave `0, 0`. Linking both clients into one image or importing the same specialization from one provider gave `0, 1`. Reversing link order and toggling GCC link-time optimization (LTO) left those results unchanged. The provider had to know the specializations in advance.

The [associated statics Pre-RFC](https://internals.rust-lang.org/t/pre-rfc-associated-statics/9092) deferred generic cases in part because it was unclear which arguments should select storage. In [`visit_schema<S, F>`](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870/2), should a new callback type `F` split a cache used only for `S`? The key includes both. This makes the key predictable even when the declaration mentions neither parameter. Moving the cache into a helper generic only over `S` lets callers share it across callbacks.

### Why can’t `rustc` guarantee one cell across independent plugins at link time?

**The plugin-loading library must enforce the application’s sharing policy.** If the host loads plugins directly, it takes on that responsibility. `rustc` still enforces uniqueness inside each checked graph.

Build the host once. On Monday it loads plugin A. On Tuesday a user installs plugin B, which did not exist on Monday, and configures the same executable to load both. A and B each contain a private counter for the same key.

On Monday there is one counter. On Tuesday there are two. **The inputs to the compiler were identical.** Any check based solely on those inputs must give the same answer for both runs. It is impossible to determine at host link time which plugins an unrestricted future load will bring together. Compiling B separately cannot tell `rustc` which hosts will load it either.

A compiler could generate code for a registration protocol. That code would still have to run when the loading library sees the actual request. If the application requires one counter, the library must bind both plugins to a common provider or reject an incompatible plugin before it can use the counter. If the application requires isolation, the library must enforce that instead. Rust guarantees neither across independent loads.

Opening a library with [`libloading`](https://docs.rs/libloading/latest/libloading/struct.Library.html) does not establish this contract automatically. In our [two-plugin experiment](experiments/libloading-llvm/results.txt), A and B each returned `0` with private counters. When the host supplied one counter, A returned `0` and B returned `1`.

### Can two crates in one executable ever use separate cells for the same key?

**No.** If the two crates call `common::next::<u32, 4>()` in sequence on a fresh counter, they must get `0, 1`. The compiler can emit several copies of the increment instructions. Every copy must access the same counter.

Even a cache can expose its address or register a callback during initialization. Two copies of a `OnceLock` could register it twice while each lock individually behaved correctly. The same uniqueness rule applies to every annotated static, including caches.

### What if two prebuilt Rust libraries already own private cells for one key?

**`rustc` must reject the final link if it cannot establish uniqueness.** Here both libraries are known at link time and belong to the checked graph. Accepting one private cell per library would allow the `0, 0` result that the previous rule forbids. Picking a winning symbol cannot change references already bound to private storage.

In the diamond, the build succeeds if `left` and `right` both call an operation on a single cell owned by `common`. If each has already bound its own copy, the diagnostic should identify the key and both providers.

```text
error: two private allocations for common::next::<u32, 4>::COUNT
  first owner: app -> left
  second owner: app -> right
  help: rebuild both clients as rlibs or use one shared provider
```

A mandatory common provider would have to know downstream specializations in advance. Checking each key at the final link also lets libraries use private storage when they are the only user of that key.

### What belongs in the first RFC, and why require an attribute?

**The first RFC changes only which calls share storage.** All enclosing type and const arguments select the cell. The static’s type and constant initializer stay fixed.

```rust
use std::sync::OnceLock;

fn slot<T, const N: usize>() -> &'static OnceLock<u32> {
    #[per_monomorphization] // proposed
    static CELL: OnceLock<u32> = OnceLock::new();
    &CELL
}
```

`slot::<u8, 4>()`, `slot::<u16, 4>()` and `slot::<u8, 8>()` select three cells. Each starts as an empty `OnceLock<u32>`. The closure passed to `get_or_init` can use `T` and `N` at runtime.

**Why stop here?** In this example every caller stores a `u32`. Storing `T` would also require proving that callers sharing a key after lifetime erasure can safely exchange values of their respective types. Even a fixed `usize` initialized with `N` would require changing which parameters a nested initializer can capture. Both extensions can be evaluated separately once the storage rule is established.

**The attribute preserves compatibility.** An existing generic function might use an ordinary `static INIT: Once` to register one process hook across all its callers. Automatically splitting it by type would silently register the hook multiple times. Only `#[per_monomorphization]` opts a declaration into the new behavior.

## Reference-level explanation

### Where the attribute applies

Allow `#[per_monomorphization]` on a local, non-`mut` static in a function or method with at least one type or const parameter. The name is provisional. The compiler must diagnose unsupported uses. Associated statics and `static mut` are excluded.

The stored type must satisfy `Sync + 'static`. Interior mutability is allowed. Selecting storage imposes no new bounds on the function’s type arguments.

The [nested item capture rules](https://doc.rust-lang.org/error_codes/E0401.html) and [constant evaluation rules](https://doc.rust-lang.org/reference/const_eval.html#const-context) still apply. Even with the attribute, `static CELL: OnceLock<T> = OnceLock::new();` and `static LEN: usize = N;` remain errors. The former captures `T` in the type and the latter captures `N` in the initializer.

### Which calls share storage?

The key consists of the **static declaration in its defining crate instance** and **all enclosing type and const arguments in declaration order**.

- Include unused parameters, inherited `impl` and trait parameters, generic `Self` and anonymous type parameters from argument-position `impl Trait`.
- Normalize aliases and associated type projections. Preserve nominal identities, including each type’s defining crate instance. Compare const arguments by type and evaluated value.
- Erase free lifetimes, including free `'static`. Preserve [bound lifetime relationships](https://doc.rust-lang.org/nightly/nightly-rustc/src/rustc_middle/ty/erase_regions.rs.html) up to renaming.

Within the guarantee, equal keys designate one allocation. Distinct keys have independent storage. References to the same nonzero-sized cell must agree on its address. [Zero-sized statics](https://doc.rust-lang.org/reference/items/static-items.html) can share an address even when their keys differ. Concurrent calls to `OnceLock::get_or_init` on one cell share a single successful initialization. The [existing rules for panic, retry and reentrancy](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#method.get_or_init) apply.

Inlining, sharing a function body, splitting code across codegen units (CGUs) and applying LTO must all preserve these observations. A function that accesses an annotated static must not be inlined across a crate boundary unless the mechanism that carries the key also crosses that boundary. The [technical notes](docs/technical-notes.md#sharing-a-function-body) describe the options; the current default is to keep those functions monomorphized.

### Proposed link check

The proposed language guarantee covers **one loaded instance** of the final Rust artifact and its transitive Rust dependencies checked together by `rustc`, including linked Rust `dylib`s. Every successful link must resolve each used key to exactly one cell, including keys used only for caching.

At link time, `rustc` must follow imports for each key and count distinct allocations. Two paths to one allocation count once. A reference is fixed if the current link cannot redirect it. One [possible implementation](docs/technical-notes.md#a-possible-implementation-in-rustc) records each crate’s definitions, required keys and fixed bindings in its metadata.

| What `rustc` finds for a key | Required outcome |
| --- | --- |
| All references can be redirected | Choose one definition and bind every reference to it. |
| One allocation is fixed | Reuse it if every other reference can reach it. A private cell used only by its owner is fine. |
| Two distinct allocations are fixed, a required binding is impossible, or essential metadata is missing | Reject the affected link even if the native linker would accept it. Identify the key and relevant dependency paths. |

The guarantee excludes independent plugin loads, separate loader namespaces and foreign links combining independently built `cdylib` or `staticlib` artifacts. Missing metadata cannot move a linked Rust dependency outside the checked graph.

### Addresses in constant initializers

A use of an annotated static implicitly uses the enclosing arguments. For example, an ordinary `static REF: &AtomicUsize = &COUNT;` inside `next` would be rejected. It cannot capture `T` and `N`. A fully specified call from another initializer has a known key.

```rust
use std::sync::atomic::AtomicUsize;

const fn counter<T>() -> &'static AtomicUsize {
    #[per_monomorphization] // proposed
    static C: AtomicUsize = AtomicUsize::new(0);
    &C
}

static REF: &AtomicUsize = counter::<u32>();
```

At runtime, `std::ptr::eq(REF, counter::<u32>())` must hold. The link check must cover data relocations as well as code. A resolver called after loading comes too late to supply an address already embedded in `REF`. Reject this combination if the target cannot represent the required binding.

### Lifetimes and unsafe code

> This could be a problem, so we would have to set the types to have a lifetime outside the scope.

`counter::<&'a u8>()` and `counter::<&'static u8>()` select the same `AtomicUsize`. Sharing that cell gives no proof that the argument types are interchangeable. In `v_escape`, I must justify [ABI compatibility](https://doc.rust-lang.org/std/primitive.fn.html#abi-compatibility), arguments, results, [target features](https://doc.rust-lang.org/reference/attributes/codegen.html#the-target_feature-attribute) and code lifetime for every caller that recovers a function pointer from the slot.

The [lifetime objection](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575?page=2) also explains why the key must preserve relationships between bound lifetimes. Consider two possible type arguments to `slot`.

```rust
type A = for<'a> fn(&'a u8, &'a u8) -> &'a u8;
type B = for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8;
```

Both types satisfy `'static`. A function that always returns its second argument fits `A`. In `B`, the second argument may expire while the caller still uses the result. The proposed keys distinguish these [higher-ranked signatures](https://doc.rust-lang.org/reference/subtyping.html#higher-ranked). Renaming a bound lifetime preserves the key.

## Drawbacks

**A private change can break a downstream build.** Suppose only `left` has a private counter. A new release of `right` adds a call to `next::<u32, 4>()` and binds its own counter. Under this proposal `app` now fails to link even though every public signature is unchanged. This is a narrower version of the [compatibility concern raised about banning generic statics in Rust `dylib`s](https://internals.rust-lang.org/t/generic-type-dependent-static-data/8602/7). Rebuilding both clients as `rlib`s could put their definitions in one link. Users of prebuilt libraries may have to wait for their providers to coordinate.

**Sharing code requires preserving the key.** A [shared function body](docs/technical-notes.md#sharing-a-function-body) could take a hidden pointer to the cell. Generic callers might have to forward it through several layers. An `#[inline]` body can carry that requirement into another crate. Keeping those functions monomorphized could increase code size and compilation time. The cost of both approaches in `rustc` remains unmeasured.

**Inlining is the hardest case.** An `#[inline]` body copied into another crate must still reach the same cell for its key. Two approaches are on the table, and neither is settled:

- **Hidden pointer to the cell.** The shared body receives the cell address as an implicit argument. This preserves identity across crate and inline boundaries in principle, but it has many implementation problems. The pointer must be forwarded through every layer of generic calls that reaches the declaration, including functions that never mention the static. Code sharing across crates must thread it through signatures that do not otherwise carry it. Specialization, CGU partitioning and LTO must keep the pointer attached to the correct key. The ABI of generic functions changes even when callers cannot observe the static. `rustc` already passes hidden pointers for indirect arguments, so the mechanism exists, but the cost in compiler complexity and code generation is unmeasured.
- **Forbid inlining of affected functions.** Functions that access an annotated static stay monomorphized. No copy of the body can escape to another crate without carrying its key, because no copy is emitted. The storage identity rule holds trivially. The trade-off is code size and compilation time, and callers lose an inlining opportunity they would otherwise have.

Until one approach is validated, the conservative default is to **forbid inlining** on functions that access an annotated static. The [Rust prototype](docs/technical-notes.md#what-i-would-test-in-a-rust-prototype) should compare both approaches against code size, compilation time and the number of generated calls. A counterexample where inlining under either approach reaches a different cell for the same key would be valuable.

**Typed caches remain out of scope.** An FFT can cache a `Vec<Complex>` in a fixed `OnceLock<Vec<Complex>>` and use `N` when building the table at runtime. Storing `[Complex; N]` directly would require a generic storage type.

## Prior art

[C++ templates](https://eel.is/c++draft/temp.fct.spec.general#2) give each specialization its own static. [Explicit instantiation](https://gcc.gnu.org/onlinedocs/gcc/Template-Instantiation.html) can put known specializations in one provider. A library cannot generally predict downstream types. [Nim](https://nim-lang.org/docs/manual.html#pragmas-global-pragma) shows how a declaration can opt in, [C#](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/generics/generics-in-the-run-time) illustrates sharing code across distinct cells, and [D](https://dlang.org/spec/const3.html#shared_global) makes thread sharing a separate choice. The [worked examples](docs/technical-notes.md#prior-art) compare the same counter across languages.

## Remaining work

Before stabilization, a [Rust prototype](docs/technical-notes.md#what-i-would-test-in-a-rust-prototype) should test key equality after lifetime erasure, address identity under optimization and diagnostics for conflicting libraries. I would welcome a counterexample where two accesses with the same key reach different cells.

The inlining question is open. The prototype should compare forbidding inlining against threading a hidden pointer through shared bodies, and measure code size, compilation time and generated calls across `#[inline]`, CGU partitioning and LTO. The goal is to find the optimal solution, not to commit to either mechanism in advance.

---

I welcome issues and pull requests in the [experiments repository](https://github.com/zzau13/rust-generic-statics-experiments/tree/main), including contributions made with LLM assistance.

> I used an LLM to help research and draft this proposal and to write and run the experiments.