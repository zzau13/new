# Phase 1 technical review

## Problem and motivation

[Current Rust](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics) gives a local `static` one allocation shared by all instantiations. Nesting limits the name's scope. In [`v_escape`](https://github.com/zzau13/v_escape), CPU detection can be shared, but the selected SIMD function for `Vec<u8>` cannot be called with a `File`. Compare caching a specialized pointer per writer with branching on a cached CPU feature level on every call. See the [`memchr` implementation](https://github.com/BurntSushi/memchr/blob/9a179612d1a534ccd33546b9b21b44cc4ab3dfa6/src/arch/x86_64/memchr.rs).

Use a safe example too. An empty `OnceLock<Regex>` can be initialized at runtime from a pattern type. Schema caches and FFT tables in `OnceLock<Vec<Complex>>` work the same way. Separate the fixed static initializer from the closure passed to [`get_or_init`](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#method.get_or_init).

## Phase 1 rules

Describe `#[per_monomorphization]` as proposed syntax. Ordinary statics keep their current behavior.

- Allow a local, non-`mut` static in a function or method with at least one type or const parameter. The stored type must satisfy `Sync + 'static`. Interior mutability is allowed. Associated statics and `static mut` are excluded.
- Keep the type and constant initializer independent of enclosing arguments. Defer `OnceLock<T>` and `static LEN: usize = N`. Referencing an annotated cell implicitly uses the enclosing arguments, so [nested-item capture rules](https://doc.rust-lang.org/error_codes/E0401.html) apply.
- Form the key from the declaration in its defining crate instance and **all ordered type and const arguments**. Include unused parameters, inherited `impl` and trait parameters, generic `Self`, and anonymous argument-position `impl Trait` parameters.
- Normalize aliases and associated-type projections. Preserve nominal identities, including the defining crate of each type. Compare consts by type and evaluated value. Erase free lifetimes, including free `'static`, and preserve bound lifetime relationships up to renaming.
- Check the [counter example](../../PRE-RFC.md#what-changes). An alias and `{ 2 + 2 }` reuse the `u32, 4` cell. Changing the type or value selects another cell. The proposed sequence is `[0, 1, 0, 0]`. Ordinary Rust gives `[0, 1, 2, 3]`.

## Guarantee and link check

The proposed guarantee covers one loaded instance of the final Rust artifact and its transitive Rust dependencies checked together by `rustc`, including linked Rust `dylib`s. Follow imports to the actual allocation. Count multiple paths to one provider once.

| State for one key | Proposed action |
| --- | --- |
| All references can be redirected | Choose one definition for every user. |
| One allocation is already fixed | Reuse it if all remaining references can reach it. A private cell used only by its owner is fine. |
| Two distinct allocations are fixed, a required binding is impossible, or essential metadata is missing | Reject the affected link. Identify the declaration, concrete arguments, and conflicting dependency paths. |

Check both code and data relocations. For nonzero-sized storage, a reference formed during constant evaluation and a runtime access with the same key must agree on the address. Distinct keys have independent storage, although [zero-sized statics](https://doc.rust-lang.org/reference/items/static-items.html) may share an address. Concurrent users of one `OnceLock` must observe at most one successful initialization under its existing panic, retry, and reentrancy rules.

The first implementation could restrict each key's direct uses to one linked image. A library may encapsulate its cell and export operations. Unrelated dynamic dependencies remain usable. Across independent plugin loads, separate loader namespaces, or foreign links combining independently built `cdylib` or `staticlib` artifacts, assume neither sharing nor isolation.

## Lifetimes and unsafe code

Read the [lifetime objection and response](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575?page=2) together. The fixed cell type prevents safe code from writing a short borrow as one type and retrieving it as a longer one through another. The proposal imposes no new `T: 'static` bound on a type argument that selects storage. A shared key gives no proof of type equality.

Compare `for<'a> fn(&'a u8, &'a u8) -> &'a u8` with `for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8`. Both satisfy `'static`, but only the first permits always returning the second argument. Justify any typed function pointer recovered from `AtomicPtr<()>` for every caller, including arguments, results, calling convention, target features, and code lifetime.
