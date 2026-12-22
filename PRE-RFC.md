# [Pre-RFC] Opt-in per-monomorphization storage for local statics

## Summary

If two separately linked libraries each allocate a counter for `next::<u32, 4>()`, two successive increments can both return `0`. I propose `#[per_monomorphization]` on local statics. Each annotated declaration gets one cell per combination of type and const arguments within one loaded instance of the Rust dependency graph checked by `rustc`. If `rustc` cannot guarantee this, it must reject the link. Even a private call added to a dependency could then break a downstream build.

## Motivation

[Rust today](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics) gives a local `static` one allocation across all instantiations of a generic function. Nesting the declaration limits where its name is visible. For example, [a local `Once`](https://github.com/rust-lang/rfcs/issues/2130) runs its initializer once across all types.

In [`v_escape`](https://github.com/zzau13/v_escape), I can choose between AVX2, SSE2 and a scalar fallback once for all writers. The selected function still depends on `W: Write`. I cannot pass a `File` to `escape_avx2::<Vec<u8>>`. With a separate `AtomicPtr<()>` for each `W`, I could cache the specialized function on first use and avoid branching on the CPU feature level on later calls. [Calling through that pointer still requires a safety argument](#lifetimes-and-unsafe-code).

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

The [associated statics Pre-RFC](https://internals.rust-lang.org/t/pre-rfc-associated-statics/9092) deferred generic cases in part because it was unclear which arguments should select storage. In [`visit_schema<S, F>`](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870/2), should a new callback type `F` split a cache used only for `S`? Phase 1 includes both. This makes the key predictable even when the declaration mentions neither parameter. Moving the cache into a helper generic only over `S` lets callers share it across callbacks.

## What changes?

```rust
use std::sync::atomic::{AtomicUsize, Ordering};

pub fn next<T, const N: usize>() -> usize {
    #[per_monomorphization] // proposed
    static COUNT: AtomicUsize = AtomicUsize::new(0);

    COUNT.fetch_add(1, Ordering::Relaxed)
}

fn main() {
    type Word = u32;
    let values = [
        next::<u32, 4>(),
        next::<Word, { 2 + 2 }>(),
        next::<f32, 4>(),
        next::<u32, 8>(),
    ];
    assert_eq!(values, [0, 1, 0, 0]);
}
```

Without the proposed attribute the calls return `[0, 1, 2, 3]`. With it, the first two calls share a counter because `Word` is an alias for `u32` and `2 + 2` evaluates to `4`. The last two calls each change one argument and get a fresh counter. Ordinary statics keep their current behavior.

The static’s type and initializer stay fixed. For example, a parser can cache a compiled expression for each pattern type without unsafe code.

```rust
use regex::Regex;
use std::sync::OnceLock;

trait Pattern {
    const SOURCE: &'static str;
}

fn matches<P: Pattern>(input: &str) -> bool {
    #[per_monomorphization] // proposed
    static COMPILED: OnceLock<Regex> = OnceLock::new();

    let re = COMPILED.get_or_init(|| Regex::new(P::SOURCE).expect("invalid pattern"));
    re.is_match(input)
}
```

The static initializer creates an empty lock. The closure reads `P::SOURCE` at runtime. Suppose `Digits` matches only digits and `Letters` only letters. With an ordinary static, calling `matches::<Digits>("123")` first would cause `matches::<Letters>("abc")` to fail. With the attribute both calls succeed.

## Reference-level explanation

### Where the attribute applies

Allow `#[per_monomorphization]` on a local, non-`mut` static in a function or method with at least one type or const parameter. The name is provisional. The compiler must diagnose unsupported uses. Associated statics and `static mut` are excluded.

The stored type must satisfy `Sync + 'static`. Interior mutability is allowed. The parameters selecting storage need no new bounds. The [nested item rules](https://doc.rust-lang.org/error_codes/E0401.html) still prevent the type and constant initializer from capturing enclosing parameters. Both `static SLOT: OnceLock<T> = OnceLock::new();` and `static LEN: usize = N;` remain errors.

### Which calls share storage?

The key consists of the **static declaration in its defining crate instance** and **all enclosing type and const arguments in declaration order**.

- Include unused parameters, inherited `impl` and trait parameters, generic `Self` and anonymous type parameters from argument-position `impl Trait`.
- Normalize aliases and associated type projections. Preserve nominal identities, including each type’s defining crate instance. Compare const arguments by type and evaluated value.
- Erase free lifetimes, including free `'static`. Preserve [bound lifetime relationships](https://doc.rust-lang.org/nightly/nightly-rustc/src/rustc_middle/ty/erase_regions.rs.html) up to renaming.

Within the guarantee, equal keys designate one allocation. Distinct keys have independent storage. References to the same nonzero-sized cell must agree on its address. [Zero-sized statics](https://doc.rust-lang.org/reference/items/static-items.html) can share an address even when their keys differ. Concurrent calls to `OnceLock::get_or_init` on one cell share a single successful initialization. The [existing rules for panic, retry and reentrancy](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#method.get_or_init) apply.

Inlining, sharing a function body, splitting code across codegen units (CGUs) and applying LTO must all preserve these observations.

### Proposed link check

The proposed language guarantee covers **one loaded instance** of the final Rust artifact and its transitive Rust dependencies checked together by `rustc`, including linked Rust `dylib`s.

At link time, `rustc` must follow imports for each key and count distinct allocations. Two paths to one allocation count once. A reference is fixed if the current link cannot redirect it. One [possible implementation](docs/technical-notes.md#a-possible-implementation-in-rustc) records each crate’s definitions, required keys and fixed bindings in its metadata.

| What `rustc` finds for a key | Required outcome |
| --- | --- |
| All references can be redirected | Choose one definition and bind every reference to it. |
| One allocation is fixed | Reuse it if every other reference can reach it. A private cell used only by its owner is fine. |
| Two distinct allocations are fixed, a required binding is impossible, or essential metadata is missing | Reject the affected link even if the native linker would accept it. Identify the key and relevant dependency paths. |

In the diamond, `common` could own the only cell and export an operation that both clients call. If both clients have already bound private cells, the diagnostic could look like this.

```text
error: two private allocations for common::next::<u32, 4>::COUNT
  first owner: app -> left
  second owner: app -> right
  help: rebuild both clients as rlibs or use one shared provider
```

A first implementation could restrict direct references to each key to a single linked image. Unrelated dynamic dependencies remain usable.

Plugins loaded independently with `dlopen` or its equivalents, separate loader namespaces and foreign links combining independently built `cdylib` or `staticlib` artifacts fall outside the guarantee. Across these boundaries callers can rely on neither sharing nor isolation.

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

`counter::<&'a u8>()` and `counter::<&'static u8>()` select the same `AtomicUsize`. Sharing that cell gives no proof that the argument types are interchangeable. In `v_escape`, I must justify [ABI compatibility](https://doc.rust-lang.org/std/primitive.fn.html#abi-compatibility), arguments, results, [target features](https://doc.rust-lang.org/reference/attributes/codegen.html#the-target_feature-attribute) and code lifetime for every caller that recovers a function pointer from the slot.

The [lifetime objection](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575?page=2) also matters for types satisfying `'static`.

```rust
type A = for<'a> fn(&'a u8, &'a u8) -> &'a u8;
type B = for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8;
```

Both types satisfy `'static`. A function that always returns its second argument fits `A`. In `B`, the second argument may expire while the caller still uses the result. The proposed keys distinguish these [higher-ranked signatures](https://doc.rust-lang.org/reference/subtyping.html#higher-ranked). Renaming a bound lifetime preserves the key.

## Drawbacks

**A private change can break a downstream build.** Suppose only `left` has a private counter. A new release of `right` adds a call to `next::<u32, 4>()` and binds its own counter. Under this proposal `app` now fails to link even though every public signature is unchanged. This is a narrower version of the [compatibility concern raised about banning generic statics in Rust `dylib`s](https://internals.rust-lang.org/t/generic-type-dependent-static-data/8602/7). Rebuilding both clients as `rlib`s could put their definitions in one link. Users of prebuilt libraries may have to wait for their providers to coordinate.

**Sharing code requires preserving the key.** A [shared function body](docs/technical-notes.md#sharing-a-function-body) could take a hidden pointer to the cell. Generic callers might have to forward it through several layers. An `#[inline]` body can carry that requirement into another crate. Keeping those functions monomorphized could increase code size and compilation time. The cost of both approaches in `rustc` remains unmeasured.

**The scope excludes useful cases.** A plugin author cannot count on process-wide sharing. A cache can use `OnceLock<Vec<Complex>>` for FFT tables of different lengths, but `OnceLock<[Complex; N]>` and an initializer such as `detect::<W>` remain out of scope.

## Rationale and alternatives

- **Keep current Rust.** A synchronized map keyed by `TypeId` works for `'static` types at the cost of a lookup. SIMD code can branch on a cached CPU feature level on every call.
- **Allow duplicates.** My [first draft](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870) allowed them. That can suit idempotent caches. I prefer a single meaning that also works for locks. A separate cache opt-in could allow duplicates.
- **Declare generic statics explicitly.** [RFC PR #1520](https://github.com/rust-lang/rfcs/pull/1520) explored generic items. A declaration such as `SCHEMA<S>` would avoid splitting the cache by callback type. It would still need a cross-crate identity rule.
- **Use a host registry.** [Cooperating plugins](docs/technical-notes.md#plugin-loading) can register once and retain a common address. The host must coordinate layout, initialization and lifetime. Registration comes too late to fix a private address embedded in constant data. Phase 1 requires neither a registry nor new loader namespaces.

## Prior art

[C++ templates](https://eel.is/c++draft/temp.fct.spec.general#2) give each specialization its own static. [Explicit instantiation](https://gcc.gnu.org/onlinedocs/gcc/Template-Instantiation.html) can put known specializations in one provider. A library cannot generally predict downstream types. [Nim](https://nim-lang.org/docs/manual.html#pragmas-global-pragma) shows how a declaration can opt in, [C#](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/generics/generics-in-the-run-time) illustrates sharing code across distinct cells, and [D](https://dlang.org/spec/const3.html#shared_global) makes thread sharing a separate choice. The [worked examples](docs/technical-notes.md#prior-art) compare the same counter across languages.

## Unresolved questions

The [four informal polls on Rust Internals](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886) cover these decisions.

1. **Independent plugins.** Leave sharing and isolation unspecified, guarantee private storage per image, offer a host registry or require one process-wide registry and reject incompatible loads?
2. **One executable.** Require `0, 1`, permit `0, 0` or offer separate opt-ins for unique storage and caches that tolerate duplicates?
3. **Two prebuilt Rust `dylib`s.** Reject conflicting allocations at the final link, guarantee uniqueness per image or require both libraries to import from a common provider up front?
4. **First RFC.** Allow storage selection alone, add generic constant initializers, allow generic storage types as well or keep Rust’s current rules?

Which rule would prevent a bug or break a build you rely on? I would especially welcome a small example where a successful link could still expose two cells.

Before stabilization I would want a [Rust prototype](docs/technical-notes.md#what-i-would-test-in-a-rust-prototype) to test address identity, diagnostics and the cost of preserving keys across crates.

## Future possibilities

I would leave Phase 2 to a separate RFC. It could consider generic constant initializers such as `size_of::<T>()` for a fixed `usize` separately from generic storage types. Allowing `OnceLock<T>` would require showing that every access uses a compatible type.

---

I welcome issues and pull requests in the [experiments repository](https://github.com/zzau13/rust-generic-statics-experiments/tree/main), including contributions made with LLM assistance.

> I used an LLM to help research and draft this proposal and to write and run the experiments.
