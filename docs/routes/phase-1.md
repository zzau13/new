# Phase 1 — Storage selection

| Topic | Scope | Draft | Notes | Case |
| --- | --- | --- | --- | --- |
| scope | Attribute, compatibility and fixed storage | [Decision](../../PRE-RFC.md#what-belongs-in-the-first-rfc-and-why-require-an-attribute) | [Rules](../phases/phase-1.md#attribute-and-storage-rules) | [Review](../phases/open-questions.md#decisions-under-review) |
| keys | Key equality, aliases, const arguments and Self | [Key](../../PRE-RFC.md#which-calls-share-storage) | [Examples](../phases/phase-1.md#what-changes) | [Checks](../phases/phase-1.md#prototype-cases) |
| provider | Rust dylib, metadata and link rejection | [Link check](../../PRE-RFC.md#proposed-link-check) | [Implementation](../technical-notes.md#a-possible-implementation-in-rustc) | [Providers](../phases/open-questions.md#how-should-rustc-identify-a-provider) |
| sharing | Inlining, hidden pointer and code sharing | [Costs](../../PRE-RFC.md#drawbacks) | [Options](../technical-notes.md#sharing-a-function-body) | [Experiment](../phases/open-questions.md#cross-crate-inlining) |
| simd | v_escape, erased pointers and safety | [Motivation](../../PRE-RFC.md#motivation) | [Unsafe code](../../PRE-RFC.md#lifetimes-and-unsafe-code) | [Review](../phases/open-questions.md#erased-function-pointers-in-v_escape) |
| addresses | Constant references, CTFE and relocations | [Reference](../../PRE-RFC.md#addresses-in-constant-initializers) | [Identity](../phases/phase-1.md#guarantee-and-link-check) | [Checks](../phases/phase-1.md#prototype-cases) |
