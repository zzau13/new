# Source catalog

Search this file for a topic, symbol, or post number. A listed link may still need verification. See [research guidance](research.md) for a full review.

## Pre-RFC and reviewer feedback

- [Opt-in per-monomorphization storage for local statics and four polls](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886)
- [Poll thread #2, loader namespaces](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886/2)
- [Poll thread #3, botika clarifies `dlopen` and `dlmopen`](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886/3)
- [Poll thread #4, SkiFire13 on structure and precision](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886/4)
- [Poll thread #5, botika responds to the review](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886/5)
- [Earlier Pre-RFC allowing duplicate cells](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870)
- [Earlier draft #2, matthieum on selecting a subset of parameters](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870/2)
- [`v_escape` SIMD dispatch](https://github.com/zzau13/v_escape)
- [`memchr` x86-64 implementation](https://github.com/BurntSushi/memchr/blob/9a179612d1a534ccd33546b9b21b44cc4ab3dfa6/src/arch/x86_64/memchr.rs)

## Rust Internals discussions

- [Generic statics within generic functions](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575)
- [Generic statics #17, address identity](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575/17)
- [Generic statics, page 2, lifetime objection and response](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575?page=2)
- [Generic statics #22, SIMD dispatch](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575/22)
- [Generic statics #23, lifetime objection](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575/23)
- [Generic statics #24, fixed-type response](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575/24)
- [Generic global variables](https://internals.rust-lang.org/t/how-about-generic-global-variables/8351)
- [Generic globals #8, dynamic linking and `dylib`](https://internals.rust-lang.org/t/how-about-generic-global-variables/8351/8)
- [Type-dependent static data](https://internals.rust-lang.org/t/generic-type-dependent-static-data/8602)
- [Type-dependent statics #7, compatibility with `dylib` and `cdylib`](https://internals.rust-lang.org/t/generic-type-dependent-static-data/8602/7)
- [Per-type variables](https://internals.rust-lang.org/t/per-type-static-variables-take-2/11551)
- [Non-generic statics in generic contexts](https://internals.rust-lang.org/t/non-generic-statics-in-generic-contexts/15566)
- [Associated statics](https://internals.rust-lang.org/t/pre-rfc-associated-statics/9092)
- [Event buses](https://internals.rust-lang.org/t/associated-statics-a-way-to-have-high-performance-mostly-statically-dispatched-event-busses/6901)
- [Event buses #12, Windows and `dylib`](https://internals.rust-lang.org/t/associated-statics-a-way-to-have-high-performance-mostly-statically-dispatched-event-busses/6901/12)
- [Event buses #15, shared registry](https://internals.rust-lang.org/t/associated-statics-a-way-to-have-high-performance-mostly-statically-dispatched-event-busses/6901/15)
- [Static generics](https://internals.rust-lang.org/t/static-generics/8734)
- [Statics in parameter lists](https://internals.rust-lang.org/t/wip-pre-rfc-statics-inside-and-fixing-unsoundness-bugs/8797)
- [Const generics in function constants](https://internals.rust-lang.org/t/allow-const-generics-in-function-constants/23608)
- [Genericity over static values](https://internals.rust-lang.org/t/pre-rfc-genericity-over-static-values/1538)
- [Const generic terminology](https://internals.rust-lang.org/t/my-misunderstand-of-const-generic/14203)
- [Symbol mangling](https://internals.rust-lang.org/t/pre-rfc-a-new-symbol-mangling-scheme/8501)
- [TypeFns and reflection](https://internals.rust-lang.org/t/typefns-variadic-generics-compile-time-reflection-macro-like-fns/8725)
- [Generic-to-dynamic conversion](https://internals.rust-lang.org/t/pre-rfc-automatic-generic-to-dynamic-conversion/6075)

## Writing examples

- [Rust RFC template](https://github.com/rust-lang/rfcs/blob/main/0000-template.md)
- [RFC 246, const vs static](https://rust-lang.github.io/rfcs/0246-const-vs-static.html)
- [RFC 2920, inline const](https://rust-lang.github.io/rfcs/2920-inline-const.html)
- [RFC 3027, infallible promotion](https://rust-lang.github.io/rfcs/3027-infallible-promotion.html)
- [Pre-RFC on `?` in constants](https://internals.rust-lang.org/t/pre-rfc-operator-in-constants/21996)

## RFCs, issues, and compiler projects

- [RFC PR #1520, generic const and static, internal linkage and weak symbols](https://github.com/rust-lang/rfcs/pull/1520)
- [RFC PR #1520, arielb1 on internal copies across crates](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-190783781)
- [RFC PR #1520, comex suggests weak symbols](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-190944565)
- [RFC PR #1520, eddyb on uniqueness](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-191535109)
- [RFC PR #1520, nikomatsakis on language team priorities](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-201478942)
- [RFC PR #1520, postponement](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-201481091)
- [RFC issue #1557, postponement tracker for generic constants](https://github.com/rust-lang/rfcs/issues/1557)
- [RFC issue #2130, different statics for generic function instances](https://github.com/rust-lang/rfcs/issues/2130)
- [RFC PR #1945](https://github.com/rust-lang/rfcs/pull/1945)
- [`static mut` issue #53639](https://github.com/rust-lang/rust/issues/53639)
- [Rust project goal for polymorphic code generation](https://github.com/rust-lang/goals/blob/main/src/2026/polymorphization.md)

## Rust Reference, library, and compiler internals

- [rustc 995a63205, ordinary static instantiation mode](https://github.com/rust-lang/rust/blob/995a63205eff9820d50bcdd66137a222c8f67cc2/compiler/rustc_middle/src/mono.rs#L131-L145)
- [rustc 995a63205, initial linkage and static visibility](https://github.com/rust-lang/rust/blob/995a63205eff9820d50bcdd66137a222c8f67cc2/compiler/rustc_monomorphize/src/partitioning.rs#L746-L789)
- [rustc 995a63205, conditional internalization across CGUs](https://github.com/rust-lang/rust/blob/995a63205eff9820d50bcdd66137a222c8f67cc2/compiler/rustc_monomorphize/src/partitioning.rs#L573-L599)

- [Rust Reference on statics in generic scopes](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics)
- [Rust Reference on static items and zero-sized allocations](https://doc.rust-lang.org/reference/items/static-items.html)
- [E0401 and nested-item capture rules](https://doc.rust-lang.org/error_codes/E0401.html)
- [`OnceLock::get_or_init`](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#method.get_or_init)
- [`OnceLock<T>` bounds for `Sync`](https://doc.rust-lang.org/std/sync/struct.OnceLock.html#impl-Sync-for-OnceLock%3CT%3E)
- [`OnceLock<T>` invariance in rustc 995a63205](https://github.com/rust-lang/rust/blob/995a63205eff9820d50bcdd66137a222c8f67cc2/library/std/src/sync/once_lock.rs#L109-L113)
- [Constant contexts and generic parameters](https://doc.rust-lang.org/reference/const_eval.html#const-context)
- [Higher-ranked subtyping](https://doc.rust-lang.org/reference/subtyping.html#higher-ranked)
- [Variance of shared and mutable types](https://doc.rust-lang.org/reference/subtyping.html#variance)
- [Rust Reference on inlining hints](https://doc.rust-lang.org/reference/attributes/codegen.html#the-inline-attribute)
- [Function pointer compatibility](https://doc.rust-lang.org/std/primitive.fn.html#abi-compatibility)
- [Rust ABI](https://doc.rust-lang.org/reference/items/external-blocks.html#abi)
- [`target_feature`](https://doc.rust-lang.org/reference/attributes/codegen.html#the-target_feature-attribute)
- [`type_name`](https://doc.rust-lang.org/std/any/fn.type_name.html)
- [`fn_addr_eq`](https://doc.rust-lang.org/std/ptr/fn.fn_addr_eq.html)
- [Rust linkage](https://doc.rust-lang.org/reference/linkage.html)
- [`rustc` dependency formats](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_metadata/dependency_format/index.html)
- [Upstream monomorphizations in `rustc`](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_middle/ty/instance/struct.Instance.html#method.upstream_monomorphization)
- [`MonoItem`](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_middle/mono/enum.MonoItem.html)
- [`GlobalAlloc`](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_middle/mir/interpret/enum.GlobalAlloc.html)
- [`rustc` region erasure](https://doc.rust-lang.org/nightly/nightly-rustc/src/rustc_middle/ty/erase_regions.rs.html)

## LLVM, GCC, and ELF

- [LLVM linkage types and ODR semantics](https://llvm.org/docs/LangRef.html#linkage-types)

- [LLVM atomic operations](https://llvm.org/docs/Atomics.html)
- [LLVM `atomicrmw`](https://llvm.org/docs/LangRef.html#atomicrmw-instruction)
- [LLVM constant expressions](https://llvm.org/docs/LangRef.html#constant-expressions)
- [LLVM DLL storage classes](https://llvm.org/docs/LangRef.html#dll-storage-classes)
- [GCC instantiation](https://gcc.gnu.org/onlinedocs/gcc/Template-Instantiation.html)
- [GCC GNU unique symbols and `-fno-gnu-unique`](https://gcc.gnu.org/onlinedocs/gcc/Code-Gen-Options.html#index-fno-gnu-unique)
- [ELF section groups](https://gabi.xinuos.com/elf/03-sheader.html)
- [C++ vague linkage](https://ridiculousfish.com/blog/posts/i-didnt-order-that-so-why-is-it-on-my-bill-episode-1.html)

## Dynamic loading and targets

- [`dlopen`](https://man7.org/linux/man-pages/man3/dlopen.3.html)
- [`dlmopen`](https://man7.org/linux/man-pages/man3/dlmopen.3.html)
- [`dlinfo`](https://man7.org/linux/man-pages/man3/dlinfo.3.html)
- [Unix `libloading`](https://docs.rs/libloading/latest/src/libloading/os/unix/mod.rs.html)
- [`libloading::Library` and symbol lookup](https://docs.rs/libloading/latest/libloading/struct.Library.html)
- [`Library::new` and initialization during loading](https://docs.rs/libloading/latest/libloading/struct.Library.html#method.new)
- [`Library::from_raw`](https://docs.rs/libloading/latest/libloading/os/unix/struct.Library.html#method.from_raw)
- [glibc dynamic linker hardening](https://sourceware.org/glibc/manual/2.43/html_node/Dynamic-Linker-Hardening.html)
- [glibc dynamic linking tunables](https://sourceware.org/glibc/manual/latest/html_node/Dynamic-Linking-Tunables.html)
- [glibc namespace allocation](https://codebrowser.dev/glibc/glibc/elf/dl-open.c.html#853)
- [glibc namespace count](https://codebrowser.dev/glibc/glibc/sysdeps/generic/ldsodefs.h.html#311)
- [glibc symbol lookup by namespace](https://codebrowser.dev/glibc/glibc/elf/dl-lookup.c.html#232)
- [glibc static TLS reserves](https://codebrowser.dev/glibc/glibc/elf/dl-tls.c.html#47)
- [glibc static TLS sizing](https://codebrowser.dev/glibc/glibc/elf/dl-tls.c.html#121)
- [macOS two-level namespaces](https://developer.apple.com/library/archive/documentation/Porting/Conceptual/PortingUnix/compiling/compiling.html)
- [macOS dynamic library usage](https://developer.apple.com/library/archive/documentation/DeveloperTools/Conceptual/DynamicLibraries/100-Articles/DynamicLibraryUsageGuidelines.html)
- [Windows data import restrictions](https://learn.microsoft.com/en-us/cpp/c-language/rules-and-limitations-for-dllimport-dllexport)
- [`LoadLibrary` and `GetProcAddress`](https://learn.microsoft.com/en-us/windows/win32/dlls/using-run-time-dynamic-linking)
- [`DllMain` guidance](https://learn.microsoft.com/en-us/windows/win32/dlls/dynamic-link-library-best-practices)
- [Windows DLL imports and exports, historical note](https://blogs.msdn.microsoft.com/oldnewthing/20140109-00/?p=2123)
- [QEMU Stellaris](https://www.qemu.org/docs/master/system/arm/stellaris.html)
- [Arm semihosting](https://docs.rust-embedded.org/book/start/qemu.html)

## Other languages

- [C++ function template specializations](https://eel.is/c++draft/temp.fct.spec.general)
- [C++ local static ownership](https://eel.is/c++draft/temp.fct.spec.general#2)
- [C++ template identity](https://eel.is/c++draft/temp.type#1)
- [C++ inline definitions](https://eel.is/c++draft/dcl.inline)
- [WG21 P3334R0, Cross Static Variables](https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2024/p3334r0.pdf#page=5)
- [WG21 N5000, meeting record](https://www.open-std.org/jtc1/sc22/wg21/docs/papers/2024/n5000.pdf#page=7)
- [Nim `global` pragma](https://nim-lang.org/docs/manual.html#pragmas-global-pragma)
- [Nim static parameters](https://nim-lang.org/docs/manual.html#special-types-static-t)
- [D function templates](https://dlang.org/spec/template.html#function-templates)
- [D common instantiation](https://dlang.org/spec/template.html#common_instantiation)
- [D ordinary statics](https://dlang.org/spec/attribute.html#static)
- [D shared globals](https://dlang.org/spec/const3.html#shared_global)
- [C# closed types](https://learn.microsoft.com/en-us/dotnet/csharp/language-reference/language-specification/types#843-open-and-closed-types)
- [.NET code sharing](https://learn.microsoft.com/en-us/dotnet/csharp/programming-guide/generics/generics-in-the-run-time)
- [.NET assembly load contexts](https://learn.microsoft.com/en-us/dotnet/core/dependency-loading/understanding-assemblyloadcontext#type-conversion-issues)

## Historical examples and chat logs

- [Stack Overflow question on statics in generic functions](https://stackoverflow.com/questions/45892973/is-it-possible-for-different-instances-of-a-generic-function-to-have-different-s)
- [`anymap`](https://github.com/chris-morgan/anymap)
- [`typemap`](https://crates.io/crates/typemap)
- [Event bus implementation](https://cybre.tech/SoniEx2/rust.eventbus/src/branch/master/src/lib.rs)
- [Ideone example](https://ideone.com/3kfXMJ)
- [Compiler Explorer example](https://godbolt.org/z/KOGDYN)
- [Rust chat log #14394317](https://mozilla.logbot.info/rust/20180303#c14394317)
- [Rust chat log #14395430](https://mozilla.logbot.info/rust/20180303#c14395430)
- [Rust chat log #14395745](https://mozilla.logbot.info/rust/20180303#c14395745)
- [Rust chat log #14395821](https://mozilla.logbot.info/rust/20180303#c14395821)
- [Rust chat log #14395901](https://mozilla.logbot.info/rust/20180303#c14395901)

## Repository and experiment links

- [Repository](https://github.com/zzau13/rust-generic-statics-experiments/tree/main)
- [Experiment directory](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments)
- [ELF diamond](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments/phase-1-elf-diamond)
- [Monomorphization and linkage probes](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments/per-monomorphization-probes)
- [ELF plugins](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments/elf-plugin-statics)
- [Rust host with LLVM plugins](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments/libloading-llvm)
- [Host registry](https://github.com/zzau13/rust-generic-statics-experiments/tree/main/experiments/generic-static-owner-probe)
- [Linux CI job](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722/job/157042916992)
- [Windows x64 CI job](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722/job/157042916352)
- [Cortex-M3 (QEMU) CI job](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722/job/157042916755)
- [macOS arm64 CI job](https://github.com/zzau13/rust-generic-statics-experiments/actions/runs/50878294722/job/157042916939)
- [Nightly manifest](https://static.rust-lang.org/dist/channel-rust-nightly.toml)
- [Issue form](https://github.com/zzau13/rust-generic-statics-experiments/issues/new)
