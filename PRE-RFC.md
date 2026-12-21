# [Pre-RFC] Opt-in per-monomorphization storage for local statics

## Summary

Two crates in one executable call `common::next::<u32, 4>()` in sequence on a fresh counter. Can both get `0`? **Under this proposal, the calls must return `0` and `1`.** If `rustc` cannot guarantee that, it should reject the link.

I propose `#[per_monomorphization]` for local statics. The enclosing function’s type and const arguments select the storage. The static’s declared type and initializer stay fixed. Ordinary statics keep their current meaning.

The guarantee covers one loaded instance of the Rust dependency graph checked together by `rustc`. Independently loaded plugins can arrange sharing through their host. **Phase 1 requires no runtime registry and no new loader namespaces.**

[Join the discussion and vote on Rust Internals](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886). The four polls cover plugins, executables, prebuilt libraries and the scope of the first RFC.

[Experiments and reproduction instructions](README.md) · [Contribute an experiment](README.md#contribute-an-experiment) · [CI results for commit `4527838`](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722)

> I used an LLM to help research and draft this proposal and to write and run the experiments. I missed the distinction between `dlopen` and `dlmopen` when reviewing the earlier draft. Thanks to [mathstuf](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886/2) for raising the namespace limit.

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

Remove the attribute and [Rust today](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics) gives `[0, 1, 2, 3]`. With the attribute, the first two calls share a counter because `Word` is an alias for `u32` and both const arguments evaluate to `4`. The next two calls each change one argument.

My [first draft](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870) allowed duplicate cells for the same key. A cache can often tolerate a second computation. With two independent locks, both callers could enter the same critical section. I would give the attribute one predictable meaning and leave duplicate-tolerant caches to a separate proposal.

## Which calls share storage?

Each key combines **the static declaration in its defining crate instance** with **the enclosing function’s ordered type and const arguments**.

- Include inherited `impl` and trait parameters, generic `Self`, argument-position `impl Trait` and unused parameters. Two declarations in the same function have different keys.
- Normalize aliases and associated type projections. Preserve nominal type identity. Compare const arguments by type and evaluated value.
- Erase free lifetimes, including free `'static`. Preserve [bound lifetime relationships](https://doc.rust-lang.org/nightly/nightly-rustc/src/rustc_middle/ty/erase_regions.rs.html) up to renaming.
- Each key has independent storage. For a nonzero-sized static, the same key gives the same address within the guarantee. The [usual address rules](https://doc.rust-lang.org/reference/items/static-items.html) still allow distinct zero-sized statics to share an address.

The attribute name is provisional. Two calls can share machine code while referring to different cells. Two copies of a function body can refer to the same cell. Inlining and code generation must preserve these observations.

[Matthieum asked](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870/2) about selecting only some parameters. In `visit_schema<S, F>`, a cache in the function would be split by both the schema and the callback type. To share it across callbacks, put the static in a helper generic only over `S`. Explicit parameter lists could be considered alongside generic statics in [RFC PR #1520](https://github.com/rust-lang/rfcs/pull/1520).

## Why two phases?

I split the proposal because of the type system. Phase 1 keeps the [existing capture rules for nested items](https://doc.rust-lang.org/error_codes/E0401.html). The compiler still needs to agree on keys across crates, but every access to a given declaration uses the same fixed type.

| Inside a generic function | Phase 1 |
| --- | --- |
| `static COUNT: AtomicUsize = AtomicUsize::new(0);` with the attribute | Allowed |
| `static CACHE: OnceLock<Vec<u8>> = OnceLock::new();` with the attribute | Allowed. A later `get_or_init` call may use the generic arguments. |
| `static SLOT: OnceLock<T> = OnceLock::new();` | Deferred. The stored type depends on `T`. |
| `static LEN: usize = N;` | Deferred. The initializer depends on `N`. |

Allow the attribute on local, non-`mut` statics in functions and methods with at least one type or const parameter. The stored type must satisfy `Sync + 'static`. The arguments selecting storage need no new marker trait or `'static` bound. Interior mutability remains available. Associated statics and `static mut` are outside this proposal.

### The lifetime objection

Suppose `counter::<&'a u8>()` and `counter::<&'static u8>()` select the same cell. If that cell always contains an `AtomicUsize`, safe code reads an integer in both cases. A shared key gives no evidence that the two argument types are interchangeable.

Allowing `OnceLock<T>` would require a separate argument that every access uses a compatible type. The [earlier lifetime objection](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575?page=2) also applies to types that satisfy `'static`.

```rust
type A = for<'a> fn(&'a u8, &'a u8) -> &'a u8;
type B = for<'a, 'b> fn(&'a u8, &'b u8) -> &'a u8;
```

Both types satisfy `'static`. A function that always returns its second argument fits `A`. In `B`, the second argument may expire while the caller still uses the result. The proposed keys distinguish these [higher-ranked signatures](https://doc.rust-lang.org/reference/subtyping.html#higher-ranked). Renaming a bound lifetime preserves the key.

This matters for my original `v_escape` use case. I can detect AVX2 or SSE2 once for all writers. But the selected function, say `escape_avx2::<W>`, depends on `W: std::io::Write`. Phase 1 could give each writer type its own slot for an erased pointer, subject to lifetime erasure. The key alone cannot justify casting it back. I must still establish [ABI compatibility](https://doc.rust-lang.org/std/primitive.fn.html#abi-compatibility), valid arguments and results for every caller, enabled [target features](https://doc.rust-lang.org/reference/attributes/codegen.html#the-target_feature-attribute) and the lifetime of the target code.

I would consider generic initializers and generic storage types separately in Phase 2. Computing `size_of::<T>()` for a `usize` initializer is a much narrower problem than storing and retrieving `T`.

## Where does the guarantee end?

For each key, `rustc` must establish one allocation in the final Rust artifact and its transitive Rust dependencies, including Rust `dylib`s checked in that link. The guarantee applies to one loaded instance of that graph. A dependency reached along two paths counts once.

Independently loaded plugins, separate loader namespaces and artifacts assembled by a foreign linker from separate `cdylib` or `staticlib` builds are outside this guarantee. Across that boundary, code must assume neither sharing nor isolation.

### The diamond case

Suppose `left` and `right` both depend on a single `common` dynamic library. Each client instantiates `common::next::<u32, 4>` locally. Even with exactly one copy of `common`, each client can end up with a private counter. [Selecting each crate once](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_metadata/dependency_format/index.html) is insufficient.

The [diamond experiment](https://github.com/zzau13/rust-generic-statics-experiments/tree/45278386a60c318d9b7afb3d8fe71d5dfd13a7eb/experiments/phase-1-elf-diamond) reproduced this in C++ on Linux. Each column shows the values returned before two successive increments.

| Layout | Ordinary counter in the common provider | Same template arguments |
| --- | --- | --- |
| Both clients in one shared object | `0, 1` | `0, 1` |
| Two clients with private template statics | `0, 1` | `0, 0` |
| Both clients importing the same specializations | `0, 1` | `0, 1` |

Both link orders gave the same results with GCC LTO enabled and disabled, for 12 builds in total. The provider knew all three specializations in advance.

### Proposed link check

For each key, follow imports to the actual storage provider and identify references already bound to private definitions. Two paths to the same allocation count once. Two private allocations still count twice, even if their names, layouts and initializers match.

| State of the key | Required outcome |
| --- | --- |
| All references can be redirected | Choose one definition and bind every reference to it. |
| One allocation is already fixed | Reuse it if every remaining reference can reach it. A private cell used only by its owner is fine. |
| Two allocations are fixed, a required import is impossible, or essential metadata is missing | Reject the affected link and identify the key and dependency paths. |

```text
error: two private allocations for common::next::<u32, 4>::COUNT
  first owner: app -> left
  second owner: app -> right
  help: rebuild both clients as rlibs or use one shared provider
```

For the first implementation I would accept each key whose accesses can be resolved inside one linked image. A dynamic library can encapsulate a cell and export operations on it. Direct references across images can follow as targets support them. Unrelated dynamic dependencies remain usable.

This has a [compatibility cost](https://internals.rust-lang.org/t/generic-type-dependent-static-data/8602/7). A library could add a private use of an existing key and cause a downstream dynamic link to fail without changing its public API.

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

## What about plugins?

**For routine plugin loading on Linux, [`dlopen`](https://man7.org/linux/man-pages/man3/dlopen.3.html) uses the caller’s existing namespace.** The Unix implementation of [`libloading::Library::new`](https://docs.rs/libloading/latest/src/libloading/os/unix/mod.rs.html) calls `dlopen` with `RTLD_LAZY | RTLD_LOCAL`. `RTLD_LOCAL` limits symbol visibility without creating a new namespace.

I would reserve [`dlmopen(LM_ID_NEWLM, …)`](https://man7.org/linux/man-pages/man3/dlmopen.3.html) for exceptional cases such as incompatible versions of a dependency that need separate symbol lookup scopes. A host can [obtain an existing namespace ID](https://man7.org/linux/man-pages/man3/dlinfo.3.html) and reuse it for compatible plugins. It must handle exhaustion. A successful `dlclose` does not guarantee that the library was unloaded.

The [glibc loader](https://codebrowser.dev/glibc/glibc/elf/dl-open.c.html#853) has [16 namespace slots](https://codebrowser.dev/glibc/glibc/sysdeps/generic/ldsodefs.h.html#311) **per process**, including the initial namespace. Components in the same process may need to coordinate. Separate processes have independent budgets. The default [`glibc.rtld.nns`](https://sourceware.org/glibc/manual/latest/html_node/Dynamic-Linking-Tunables.html) value of 4 helps [size the static TLS reserve](https://codebrowser.dev/glibc/glibc/elf/dl-tls.c.html#121). Increasing it reserves more space per thread and leaves the 16-slot limit unchanged. Static TLS can run out before all 16 slots are used.

### What the compiler, loader and host each do

- **`rustc`** checks the Rust graph it can see. It cannot predict future plugin loads.
- **A loading library** opens modules and resolves entry points. A host using glibc directly can transfer a valid handle into [`libloading::os::unix::Library::from_raw`](https://docs.rs/libloading/latest/libloading/os/unix/struct.Library.html#method.from_raw) under its safety contract. The host still chooses the isolation policy.
- **The host** can share storage explicitly. It passes the same resolver to each cooperating plugin through an entry point such as `bind_slots(resolve)`, before publishing the plugin to callers.

The host can preallocate known cells or create them on first registration. It must synchronize registration, agree on the key, layout, initialization and access rules, and reject incompatible requests before activating the plugin. Each plugin caches the stable address returned by the host. The cost is setup work, retained storage and a possible extra indirection on access.

**Both plugins need the same registry instance.** A shared registry gives them `0, 1` for a fresh counter. Two private copies can give them `0, 0`. A registry cannot redirect existing private references in a prebuilt library. The experiments use agreed tags and a C interface for integer counters. [Rust’s native ABI](https://doc.rust-lang.org/reference/items/external-blocks.html#abi) gives independently built plugins no general compatibility guarantee.

On macOS, the usual [two-level namespace](https://developer.apple.com/library/archive/documentation/Porting/Conceptual/PortingUnix/compiling/compiling.html) ties an import to a specific library. A host can also find each plugin’s setup function with [`dlsym` on its handle](https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/DynamicLibraries/100-Articles/DynamicLibraryUsageGuidelines.html).

On Windows, clients can import data from a provider DLL, subject to [restrictions on static initializers](https://learn.microsoft.com/en-us/cpp/c-language/rules-and-limitations-for-dllimport-dllexport). For explicit registration, look up the setup function with [`GetProcAddress` after `LoadLibrary` returns](https://learn.microsoft.com/en-us/windows/win32/dlls/using-run-time-dynamic-linking). Register outside [`DllMain`](https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-best-practices).

If an `&'static` reference can escape, the storage must remain valid for the life of the program. A cell that survives unloading can still contain a dangling callback. Keep the code provider loaded until no caller can use that callback.

## What the experiments establish

The [test suite](https://github.com/zzau13/rust-generic-statics-experiments/tree/45278386a60c318d9b7afb3d8fe71d5dfd13a7eb/experiments) uses C++ templates, handwritten LLVM IR and stable Rust controls. The attribute remains a proposal. These experiments test which storage and linking strategies work under stated assumptions.

### Can a linker alone guarantee sharing?

The [Linux job](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722/job/157042916992) compiled the same two plugins with GCC 13.3 and Clang 18.1.3. For each compiler, it reused the object files with GNU ld.bfd, gold, LLD and mold on glibc 2.39. All four linkers gave the following **numbers of distinct counter addresses per key**.

| Two plugins | GCC | Clang |
| --- | ---: | ---: |
| `dlopen` with `RTLD_LOCAL` | 1 | 2 |
| `dlopen` with `RTLD_GLOBAL` | 1 | 1 |
| Separate `dlmopen` namespaces | 2 | 2 |
| Separate namespaces, one host registry | 1 | 1 |
| Ordinary `dlopen` with one host registry after namespace exhaustion | 1 | 1 |

GCC emitted [`STB_GNU_UNIQUE`](https://gcc.gnu.org/onlinedocs/gcc/Code-Gen-Options.html#index-fno-gnu-unique) in the input object. Clang emitted weak symbols. On glibc, GNU unique lookup can [cross `RTLD_LOCAL` boundaries and ignore symbol versions](https://sourceware.org/glibc/manual/2.43/html_node/Dynamic-Linker-Hardening.html), but its [lookup table belongs to a namespace](https://codebrowser.dev/glibc/glibc/elf/dl-lookup.c.html#232). Changing only the linker never changed the counts in this test. I would avoid depending on either compiler’s default binding for a Rust guarantee.

Three [loader tests](https://github.com/zzau13/rust-generic-statics-experiments/tree/45278386a60c318d9b7afb3d8fe71d5dfd13a7eb/experiments/elf-plugin-statics) explain why I would keep namespace management out of the language feature.

- **Ordinary loading.** All 32 plugins used the initial namespace. With host storage they observed `0` through `31` for each key. Three keys per plugin required 96 setup lookups and zero lookups during increments.
- **Exhaustion.** Two simultaneous processes each held 15 extra namespaces with a dependency-free library. With libc, the default static TLS reserve ran out after 12 additional namespaces on the test machine.
- **Repeated unloading.** With GCC’s default binding the 16th request for a fresh namespace failed even though each earlier `dlclose` succeeded. The Clang build, GCC with `-fno-gnu-unique` and the hidden builds completed 64 cycles reusing one namespace ID.

### Native and embedded coverage

| Target | What ran |
| --- | --- |
| Linux x86-64, Windows x64 and macOS arm64 | Native C++ plugins and LLVM models on ELF, PE/COFF and Mach-O. All three tested two users of one local definition, two clients importing one provider and two plugins using host-owned cells. Stable Rust checked ordinary statics and five expected diagnostics. |
| Linux x86-64 | Additional namespace, archive, relocation and duplicate-owner tests. The LLVM model also reproduced split storage with two independent resolvers. |
| Cortex-M3 under QEMU | A `no_std` Rust control shared one ordinary static. Two freestanding C++ objects shared each template static and kept different keys separate in both link orders. |

On all three desktop systems, both the fixed and extensible [host registries](https://github.com/zzau13/rust-generic-statics-experiments/tree/45278386a60c318d9b7afb3d8fe71d5dfd13a7eb/experiments/generic-static-owner-probe) passed the concurrent test. After two initial increments, two threads added 100,000 each. The final counters were `200002` and `1`. The loop made zero calls to the resolver. The test did not measure latency.

## A possible implementation in `rustc`

Today [`MonoItem::Static`](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_middle/mono/enum.MonoItem.html) and [`GlobalAlloc::Static`](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_middle/mir/interpret/enum.GlobalAlloc.html) carry a `DefId`. An annotated static would also need the arguments selecting the allocation.

1. Preserve the key through MIR, constant evaluation, monomorphization collection, incremental caching and code generation. Treat every access as a use of the enclosing parameters before any optimization discards unused arguments.
2. Encode the defining crate instance, declaration and canonical arguments in metadata. The crate emitting an inlined copy adds no identity. A downstream type used as an argument retains its own defining crate. Compare full keys on hash matches and disambiguate or reject collisions. Neither a [function address](https://doc.rust-lang.org/std/ptr/fn.fn_addr_eq.html) nor a [type name](https://doc.rust-lang.org/std/any/fn.type_name.html) identifies the key.
3. Record definitions, requirements and fixed providers. Within one image, emit one definition and references from other objects. [COMDAT](https://gabi.xinuos.com/elf/03-sheader.html) can eliminate duplicates during one link. Separately linked private definitions remain separate. Preserve observable addresses under optimization.

This path needs no per-access type lookup. A first prototype could target one final link of Rust crates, including `no_std` builds. In the [LLVM archive probe](https://github.com/zzau13/rust-generic-statics-experiments/tree/45278386a60c318d9b7afb3d8fe71d5dfd13a7eb/experiments/per-monomorphization-probes), an unreferenced `linkonce_odr` definition disappeared before an external caller could link to it. `weak_odr` survived that test. The choice of linkage matters even before dynamic loading enters the picture.

## What I would test in a Rust prototype

| Test | Expected result |
| --- | --- |
| Alias, normalized projection or equivalent const expression | Same cell for the same key |
| Newtype, distinct declaration, different const value, distinct defining crate instance or different concrete `Self` | Independent cells |
| Distinct closure types or function items with the same signature | Separate keys. Passing both as the same function pointer type selects one key. |
| A cross-crate call, an inlined copy and a reference formed during constant evaluation | Same address for a nonzero-sized cell |
| Multiple threads calling `OnceLock::get_or_init` | One shared cell with the [existing panic and retry rules](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#method.get_or_init) |
| Conflicting private definitions in prebuilt Rust libraries | A diagnostic naming both providers, even if the native linker would accept them |

Repeat the tests with 1 and 16 codegen units, reversed link order, incremental rebuilds and LTO disabled, thin or fat. Include a shared provider, an unrelated dynamic dependency and a constant reference on each supported platform.

Related work includes [RFC issue #2130](https://github.com/rust-lang/rfcs/issues/2130), [C++ explicit instantiation](https://gcc.gnu.org/onlinedocs/gcc/Template-Instantiation.html) and [Nim’s `global` pragma](https://nim-lang.org/docs/manual.html#pragmas-global-pragma).

## How to help

Can you find a build you rely on that this rule would reject? Could two callers in the same Rust dependency graph still observe separate cells for one key after a successful link?

I’d love to see what you try. Please [add an experiment](README.md#contribute-an-experiment) or [share a counterexample on Rust Internals](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886). Any language, toolchain or target is welcome.

Thanks to everyone who has contributed so far. I’ll keep revising the draft as new cases come in.
