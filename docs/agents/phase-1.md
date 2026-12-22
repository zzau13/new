# Technical review of the first RFC

Use the [four decisions](../../PRE-RFC.md#four-design-decisions). The first RFC covers storage selection only. Distinguish the arguments that select a cell from the type and initializer of the static.

## Problem and motivation

[Current Rust](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics) gives a local `static` one allocation shared by all instantiations. Nesting limits the name's scope. In [`v_escape`](https://github.com/zzau13/v_escape), CPU detection can be shared, but the selected SIMD function for `Vec<u8>` cannot be called with a `File`. Compare caching a specialized pointer per writer with branching on a cached CPU feature level on every call. See the [`memchr` implementation](https://github.com/BurntSushi/memchr/blob/9a179612d1a534ccd33546b9b21b44cc4ab3dfa6/src/arch/x86_64/memchr.rs).

Use the fixed `OnceLock<u32>` in [question 4](../../PRE-RFC.md#four-design-decisions) as a safe example. The static initializer always constructs an empty lock. A closure passed to [`get_or_init`](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#method.get_or_init) can use the enclosing arguments at runtime.

## Attribute and storage rules

Describe `#[per_monomorphization]` as proposed syntax. Ordinary statics keep their current behavior.

- Allow a local, non-`mut` static in a function or method with at least one type or const parameter. The stored type must satisfy `Sync + 'static`. Interior mutability is allowed. Associated statics and `static mut` are excluded.
- Keep the type and constant initializer independent of enclosing generics. Even with the attribute, [nested items cannot capture](https://doc.rust-lang.org/error_codes/E0401.html) `T` in `OnceLock<T>` or `N` in `static LEN: usize = N;`. Evaluate those extensions separately.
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

Never permit duplicate cells for a key inside the checked graph, even in a cache. A prebuilt dependency with insufficient metadata must cause a diagnostic if it prevents verification. Unrelated dynamic dependencies remain usable.

For plugins, explain why the same binary may load different modules on different runs. Enforcing the application’s policy belongs to the plugin-loading library or to the host if it handles loading itself. A shared resolver works only for cooperating modules. Across independent loads, separate loader namespaces and foreign links combining independently built `cdylib` or `staticlib` artifacts, Rust guarantees neither sharing nor isolation.

## Lifetimes and unsafe code

Read the [lifetime objection and response](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575?page=2) together. The fixed stored type ensures every access to a given declaration uses the same type. A shared key after free lifetime erasure supplies no proof that the selecting types are interchangeable. Selecting storage imposes no `T: 'static` bound.

Compare `for<'a> fn(&'a u8, &'a u8) -> &'a u8` with `for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8`. Both satisfy `'static`, but only the first permits always returning the second argument. Justify any typed function pointer recovered from `AtomicPtr<()>` for every caller, including arguments, results, calling convention, target features, and code lifetime.
