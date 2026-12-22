# Technical notes on per-monomorphization storage

The [Pre-RFC](../PRE-RFC.md) defines the proposed behavior. These notes separate implementation options, existing measurements and tests that still need a Rust prototype. The [experiment index](../README.md) lists commands and platform requirements.

- [Linkage and storage identity](#linkage-and-storage-identity)
- [Compiler implementation](#a-possible-implementation-in-rustc) and [code sharing](#sharing-a-function-body)
- [Diamond dependency](#the-diamond-experiment) and [plugin loading](#plugin-loading)
- [Experimental results](#what-the-experiments-establish) and [prototype tests](#what-i-would-test-in-a-rust-prototype)
- [Prior art in Nim, C++, C# and D](#prior-art)

## Linkage and storage identity

**What the historical record supports.** In 2016 [arielb1](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-190783781) warned that applying the then-current treatment of monomorphized items to generic statics could create a copy per crate. [comex](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-190944565) proposed weak symbols and [eddyb](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-191535109) recalled concerns about uniqueness. The [language team discussion](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-201478942) also mentioned MIR, `const fn` and const parameters. The [postponement](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-201481091) went to [issue #1557](https://github.com/rust-lang/rfcs/issues/1557). These comments do not establish that Rust rejected `weak_odr` over symbol collisions or that any single objection ended the work.

**What rustc does in the tested revision.** For an ordinary static, [rustc 995a63205](https://github.com/rust-lang/rust/blob/995a63205eff9820d50bcdd66137a222c8f67cc2/compiler/rustc_middle/src/mono.rs#L131-L145) selects `GloballyShared { may_conflict: false }`. The compiler starts with [external linkage unless overridden](https://github.com/rust-lang/rust/blob/995a63205eff9820d50bcdd66137a222c8f67cc2/compiler/rustc_monomorphize/src/partitioning.rs#L746-L789) and can [internalize eligible definitions](https://github.com/rust-lang/rust/blob/995a63205eff9820d50bcdd66137a222c8f67cc2/compiler/rustc_monomorphize/src/partitioning.rs#L573-L599) when other codegen units do not need them. A local name alone tells us nothing about the emitted linkage.

**What the controls establish.** In the [ordinary Rust experiment](../experiments/per-monomorphization-probes/ordinary/), the public generic accessor’s `OnceLock<u32>` had external linkage and a private accessor’s separate cell had `internal` linkage. All [18 runs](../experiments/per-monomorphization-probes/ordinary/results.txt) preserved one address across two crates and a constant reference, and one successful initialization under contention. One layout actually produced 16 provider IR modules. These results concern ordinary statics. The proposed attribute would also have to **separate** different keys at the same declaration.

**What the first RFC would require.** The address belongs to the allocation. [`OnceLock::get_or_init`](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#method.get_or_init) specifies initialization behavior for that cell. These are separately testable properties. [LLVM linkage](https://llvm.org/docs/LangRef.html#linkage-types) affects merging and retention. A successful implementation could emit one definition and references to it, or coalesce equivalent definitions. Neither approach may change observable identity. The name or linkage of an intermediate symbol need not survive LTO.

## A possible implementation in `rustc`

Today [`MonoItem::Static`](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_middle/mono/enum.MonoItem.html) and [`GlobalAlloc::Static`](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_middle/mir/interpret/enum.GlobalAlloc.html) carry a `DefId`. An annotated static would also need the arguments selecting the allocation.

1. Preserve the key through MIR, constant evaluation, monomorphization collection, incremental caching and code generation. Treat every access as a use of the enclosing parameters before any optimization discards unused arguments. Keep the existing type and initializer checks. The extra arguments identify an allocation even when the declaration mentions none of them.
2. Encode the defining crate instance, declaration and canonical arguments in metadata. The crate emitting an inlined copy adds no identity. A downstream type used as an argument retains its own defining crate. Compare full keys on hash matches and disambiguate or reject collisions. Neither a [function address](https://doc.rust-lang.org/std/ptr/fn.fn_addr_eq.html) nor a [type name](https://doc.rust-lang.org/std/any/fn.type_name.html) identifies the key.
3. Record definitions, requirements and fixed providers. Within one image, emit one definition and references from other objects. [COMDAT](https://gabi.xinuos.com/elf/03-sheader.html) can eliminate duplicates during one link. Separately linked private definitions remain separate. Preserve observable addresses under optimization.

This path needs no per-access type lookup. A first prototype could target a single link, including `no_std` builds. In the [LLVM archive probe](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments/per-monomorphization-probes), LLVM 23.1.7 discarded an unreferenced `linkonce_odr` definition before an external caller could link to it. `weak_odr` survived [that test](../experiments/per-monomorphization-probes/elf-results.txt). Retention in an archive alone gives no guarantee across separately linked libraries.

### Sharing a function body

Rust’s [polymorphic code generation experiment](https://github.com/rust-lang/goals/blob/main/src/2026/polymorphization.md) explores sharing a function body across types and passing type-specific information through hidden arguments. The proposed attribute makes the choice of storage observable even when the body never mentions `T` or `N`.

For example, `next::<&u32, 4>()` and `next::<&f32, 4>()` could share the increment instructions. Each needs its own counter. Here is one possible translation with the hidden argument made explicit.

```rust
use std::sync::atomic::{AtomicUsize, Ordering};

static U32_REF_4: AtomicUsize = AtomicUsize::new(0);
static F32_REF_4: AtomicUsize = AtomicUsize::new(0);

fn next_body(count: &AtomicUsize) -> usize {
    count.fetch_add(1, Ordering::Relaxed)
}

fn main() {
    assert_eq!(next_body(&U32_REF_4), 0);
    assert_eq!(next_body(&F32_REF_4), 0);
    assert_eq!(next_body(&U32_REF_4), 1);
}
```

In this design, a caller that knows the full key supplies the address. Generic callers can forward it. If `rustc` specializes one call and shares the body for another, both paths must still reach the same cell for the same key. An initial implementation could keep affected functions monomorphized until it can pass the address through shared code.

To measure the cost, compare those two implementations on a chain of generic callers. Vary `#[inline]`, CGU partitioning and LTO. Check the addresses first, then compare binary size, build time and the generated calls. The experiments below do not measure those costs.

## The diamond experiment

The [diamond case](../PRE-RFC.md#the-diamond-case) asks whether sharing the library that declares a generic function is enough to share its local counter. The [C++ model](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments/phase-1-elf-diamond) always keeps an ordinary counter in the common provider. Only the location of the template statics changes.

| Layout | Ordinary counter in the common provider | Same template arguments |
| --- | --- | --- |
| Both clients in one shared object | `0, 1` | `0, 1` |
| Two clients with private template statics | `0, 1` | `0, 0` |
| Both clients importing the same specializations | `0, 1` | `0, 1` |

Both link orders gave the same results with GCC LTO enabled and disabled, for [12 builds](../experiments/phase-1-elf-diamond/results.txt) on Linux x86-64 with GCC 16.2.1, GNU ld 2.47 and glibc 2.44. LTO ran within each link. It could not rewrite private references in two prebuilt libraries. The shared provider knew all three specializations in advance.

## Plugin loading

For routine plugin loading on Linux, [`dlopen`](https://man7.org/linux/man-pages/man3/dlopen.3.html) uses the caller’s existing namespace. The Unix implementation of [`libloading::Library::new`](https://docs.rs/libloading/latest/src/libloading/os/unix/mod.rs.html) calls `dlopen` with `RTLD_LAZY | RTLD_LOCAL`. `RTLD_LOCAL` limits symbol visibility without creating a new namespace.

I would reserve [`dlmopen(LM_ID_NEWLM, …)`](https://man7.org/linux/man-pages/man3/dlmopen.3.html) for exceptional cases such as incompatible versions of a dependency that need separate symbol lookup scopes. A host can [obtain an existing namespace ID](https://man7.org/linux/man-pages/man3/dlinfo.3.html) and reuse it for compatible plugins. It must handle exhaustion. A successful `dlclose` does not guarantee that the library was unloaded.

The [glibc loader](https://codebrowser.dev/glibc/glibc/elf/dl-open.c.html#853) has [16 namespace slots](https://codebrowser.dev/glibc/glibc/sysdeps/generic/ldsodefs.h.html#311) **per process**, including the initial namespace. Components in the same process may need to coordinate. Separate processes have independent budgets. The default [`glibc.rtld.nns`](https://sourceware.org/glibc/manual/latest/html_node/Dynamic-Linking-Tunables.html) value of 4 helps [size the static TLS reserve](https://codebrowser.dev/glibc/glibc/elf/dl-tls.c.html#121). Increasing it reserves more space per thread and leaves the 16-slot limit unchanged. Static TLS can run out before all 16 slots are used.

### What the compiler, loader and host each do

- **`rustc`** must prove uniqueness in each checked graph or reject the link. An independent plugin load can occur after compilation and depends on runtime inputs. See [the two executions of one host](../PRE-RFC.md#four-design-decisions).
- **The host** defines the required behavior across plugins, including whether they must share a cell or remain isolated.
- **The plugin-loading library** enforces that policy. It may use `libloading` to open modules and resolve entry points. A host that handles loading itself assumes the same obligations. A host using glibc directly can transfer a valid handle into [`Library::from_raw`](https://docs.rs/libloading/latest/libloading/os/unix/struct.Library.html#method.from_raw) under its safety contract.

For sharing, the loading library can pass a common resolver to cooperating plugins through `bind_slots(resolve)`. It must synchronize registration, validate the key, ABI, layout, initialization and access rules, and reject incompatible requests. Each plugin caches a stable address. This costs setup work, retained storage and a possible extra indirection.

Timing matters. [`Library::new`](https://docs.rs/libloading/latest/libloading/struct.Library.html#method.new) may run library initializers before returning. A protocol that binds cells after opening a module must ensure that no initializer accesses those cells before registration. Otherwise the loader needs a binding established before first use or must decline the load.

**Both plugins need access to the same storage.** A shared registry gives them `0, 1` for a fresh counter. Two private copies can give them `0, 0`. A registry cannot redirect existing private references in a prebuilt library. The experiments use agreed tags and a C interface for integer counters. [Rust’s native ABI](https://doc.rust-lang.org/reference/items/external-blocks.html#abi) gives independently built plugins no general compatibility guarantee.

On Linux x86-64, a [Rust host using `libloading`](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments/libloading-llvm) ran the four calls from the [counter example](../PRE-RFC.md#what-changes) across two LLVM plugins. Private counters gave `[0, 0, 0, 0]`. [Binding both plugins to the same Rust counters](../experiments/libloading-llvm/results.txt) gave `[0, 1, 0, 0]`.

On macOS, the usual [two-level namespace](https://developer.apple.com/library/archive/documentation/Porting/Conceptual/PortingUnix/compiling/compiling.html) ties an import to a specific library. A host can also find each plugin’s setup function with [`dlsym` on its handle](https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/DynamicLibraries/100-Articles/DynamicLibraryUsageGuidelines.html).

On Windows, clients can import data from a provider DLL, subject to [restrictions on static initializers](https://learn.microsoft.com/en-us/cpp/c-language/rules-and-limitations-for-dllimport-dllexport). For explicit registration, look up the setup function with [`GetProcAddress` after `LoadLibrary` returns](https://learn.microsoft.com/en-us/windows/win32/dlls/using-run-time-dynamic-linking). Register outside [`DllMain`](https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-best-practices).

If an `&'static` reference can escape, the storage must remain valid for the life of the program. A cell that survives unloading can still contain a dangling callback. Keep the code provider loaded until no caller can use that callback.

## What the experiments establish

The [test suite](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments) uses C++ templates, handwritten LLVM IR and stable Rust controls. The attribute remains a proposal. These experiments test which storage and linking strategies work under stated assumptions.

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

Three [loader tests](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments/elf-plugin-statics) explain why I would keep namespace management out of the language feature.

- **Ordinary loading.** All 32 plugins used the initial namespace. With host storage they observed `0` through `31` for each key. Three keys per plugin required 96 setup lookups and zero lookups during increments.
- **Exhaustion.** In the [archived glibc 2.44 run](../experiments/elf-plugin-statics/results.txt), two simultaneous processes each held 15 extra namespaces with a dependency-free library. With libc, the default static TLS reserve ran out after 13 additional namespaces. The [Linux CI job](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722/job/157042916992) reported 12 with libc on glibc 2.39. Available capacity depends on the environment.
- **Repeated unloading.** With GCC’s default binding the 16th request for a fresh namespace failed even though each earlier `dlclose` succeeded. The Clang build, GCC with `-fno-gnu-unique` and the hidden builds completed 64 cycles reusing one namespace ID.

### Native and embedded coverage

These [test drivers](../README.md) ran in GitHub Actions run 50878294722. The links below point to the individual jobs.

| Target | Cases |
| --- | --- |
| [Linux x86-64](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722/job/157042916992), [Windows x64](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722/job/157042916352) and [macOS arm64](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722/job/157042916939) | Native C++ plugins and LLVM models on ELF, PE/COFF and Mach-O. All three tested two users of one local definition, two clients importing one provider and two plugins using host-owned cells. Stable Rust 1.100.1 checked ordinary statics and five expected diagnostics. |
| Linux x86-64 | Additional namespace, archive, relocation and duplicate-owner tests. The LLVM model also reproduced split storage with two independent resolvers. |
| [Cortex-M3 (QEMU)](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722/job/157042916755) | A `no_std` Rust control shared one ordinary static. Two freestanding C++ objects shared each template static and kept different keys separate in both link orders. |

On all three desktop systems and in the [archived Linux run](../experiments/generic-static-owner-probe/results.txt), both the fixed and extensible [host registries](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments/generic-static-owner-probe) passed the concurrent test. After two initial increments, two threads added 100,000 each. The final counters were `200002` and `1`. The loop made zero calls to the resolver. The test did not measure latency.

## What I would test in a Rust prototype

The [ordinary control](../experiments/per-monomorphization-probes/ordinary/main.rs) expects all type arguments to share its unannotated declaration. With the attribute, varying either a type or a const argument must select an independent cell. The [broader experimental matrix](../experiments/per-monomorphization-probes/proposed.rs) assumes generic types and initializers beyond the first RFC.

| Test | Expected result |
| --- | --- |
| Alias, normalized projection or equivalent const expression | Same cell for the same key |
| Initialize `slot::<u8, 4>()` from the draft with `7` | `slot::<u8, { 2 + 2 }>()` observes `7`. The cells for `u16, 4` and `u8, 8` stay empty. |
| Annotate `static CELL: OnceLock<T> = OnceLock::new();` or `static LEN: usize = N;` | Reject the enclosing parameter capture just as for an ordinary static. |
| Runtime argument, non-const call, non-`Sync` type or borrowed storage that may expire | Reject the annotated static. |
| Newtype, distinct declaration, different const value, distinct defining crate instance or different concrete `Self` | Independent cells |
| Distinct closure types or function items with the same signature | Separate keys. If both coerce to the same function pointer type before the generic call, that type selects one key. |
| A cross-crate call, an inlined copy and a reference formed during constant evaluation | Same address for a nonzero-sized cell |
| Multiple threads calling `OnceLock::get_or_init` | One shared cell with the [existing panic and retry rules](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#method.get_or_init) |
| Conflicting private definitions in prebuilt Rust libraries | A diagnostic naming both providers, even if the native linker would accept them |

Repeat the tests with 1 and 16 codegen units, reversed link order, incremental rebuilds and LTO disabled, thin or fat. Include a shared provider, an unrelated dynamic dependency and a constant reference on each supported platform.

Measure the cost of [sharing a function body](#sharing-a-function-body) on the same configurations. A successful C++ or LLVM model cannot establish how a Rust implementation handles keys.

## Prior art

### Nim opts in at the variable declaration

[Nim’s `global` pragma](https://nim-lang.org/docs/manual.html#pragmas-global-pragma) is a close precedent for the proposed attribute. The name stays local to the procedure. Each instantiation of a generic procedure gets its own persistent variable. A [`static int` parameter](https://nim-lang.org/docs/manual.html#special-types-static-t) makes a compile-time value part of that instantiation.

```nim
proc next[T; N: static int](): int =
  var count {.global.}: int = 0
  result = count
  inc count

type Word = uint32
doAssert next[uint32, 4]() == 0
doAssert next[Word, 2 + 2]() == 1
doAssert next[float32, 4]() == 0
doAssert next[uint32, 8]() == 0
```

The first two calls select the same counter. Changing either argument selects a fresh one, even though the declaration of `count` mentions neither argument. Rust already gives a local `static` persistent storage and a constant initializer. The proposed Rust attribute changes only which calls share the allocation.

### C++ gives each specialization its own static

```cpp
#include <atomic>
#include <cstddef>

template<class T, std::size_t N>
inline unsigned next() {
    static std::atomic<unsigned> count{0};
    return count.fetch_add(1, std::memory_order_relaxed);
}
```

With `using Word = unsigned;`, `next<unsigned, 4>()` and `next<Word, 2 + 2>()` name the [same specialization](https://eel.is/c++draft/temp.type#1). They return `0` and `1`. Each [instantiated function specialization owns its local statics](https://eel.is/c++draft/temp.fct.spec.general#2), so `next<float, 4>()` and `next<unsigned, 8>()` each return `0`. Neither `T` nor `N` appears in the body.

For this [inline function with external linkage](https://eel.is/c++draft/dcl.inline), two translation units using the same specialization in one program refer to a single counter. The [diamond experiment](#the-diamond-experiment) shows why separately linked libraries with hidden definitions need explicit attention.

#### P3334R0 proposed the reverse choice

[WG21 paper P3334R0, *Cross Static Variables*](https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2024/p3334r0.pdf#page=5) proposed keeping a variable local to a template while sharing one object across all instantiations. One of six syntax options was `[[cross]] static`. Applied to `count` above, it would give `[0, 1, 2, 3]`. [SG7 decided against pursuing the problem in November 2024](https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2024/n5000.pdf#page=7). `[[cross]]` is not a standard C++ attribute.

Rust already provides the shared counter, so I propose opting into separate counters at the declaration. P3334R0 also points out a risk with attribute syntax. A compiler that ignores the attribute silently changes which calls share state. For Rust, `#[per_monomorphization]` must be binding. If the compiler cannot provide the requested storage, it must report an error.

### C# selects static fields by the declaring type

Suppose `Counter<T>` declares `public static int Count`. With `using Word = System.UInt32;`, `Counter<Word>.Count` and `Counter<uint>.Count` name the same field. `Counter<float>.Count` is separate. The field is an `int` in every case.

The [C# specification, §8.4.3](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/language-specification/types#843-open-and-closed-types) gives identity-convertible closed types the same static variables. Even when [.NET reuses generic code for reference types](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/generics/generics-in-the-run-time), `Counter<string>` and `Counter<object>` retain independent counters.

In C#, the declaring type selects the field. If `Counter<T>.Next<U>()` increments `Count`, changing only `U` still increments the same field. In Rust, an annotated static inside `next<T, U>` would include both arguments. Moving it into a helper generic only over `T` gives the C# sharing pattern.

There is a similar distinction in [.NET's assembly loading rules](https://learn.microsoft.com/en-us/dotnet/core/dependency-loading/understanding-assemblyloadcontext#type-conversion-issues). Two plugins can share the assembly defining `Counter<T>` yet load separate copies of the assembly defining `Widget`. The two `Widget` types then have different identities, so their `Counter<Widget>` fields are separate. This is why the proposed Rust key accounts for the defining crate instances of the argument types as well as the static itself.

### D uses type and value arguments across modules

A D [function template](https://dlang.org/spec/template.html#function-templates) can take both a type and a compile-time value.

```d
uint next(T, size_t N)() {
    static uint count;
    return count++;
}

void main() {
    alias Word = uint;
    assert(next!(uint, 4)() == 0);
    assert(next!(Word, 2 + 2)() == 1);
    assert(next!(float, 4)() == 0);
    assert(next!(uint, 8)() == 0);
}
```

Under D's [common instantiation rule](https://dlang.org/spec/template.html#common_instantiation), the first two calls refer to one instantiation even if they appear in different modules. The last two select fresh counters. On one thread the result is `[0, 1, 0, 0]`, just as in the [Rust counter example](../PRE-RFC.md#what-changes). Both arguments matter even though neither appears in the body.

D's [ordinary mutable static](https://dlang.org/spec/attribute.html#static) gives each thread its own counter. A [`shared` static](https://dlang.org/spec/const3.html#shared_global) gives threads common storage, with concurrent increments requiring synchronization. I would keep Rust's existing `Sync` requirement. Two threads calling the proposed `next::<u32, 4>()` increment the same `AtomicUsize`.
