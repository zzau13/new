# Open questions and decisions to review

**Open** means the proposal leaves a choice unresolved. **Under review** means the draft takes a position and identifies evidence that could warrant changing it. The [Phase 1 rules](phase-1.md) remain in force for the proposal while a case is under review.

[Record a case before experimenting](README.md#before-an-experiment). When a question is resolved, keep the evidence and rationale here and link to the decision in the appropriate phase.

## Open implementation questions

### Cross-crate inlining

- **Phase 1 · Open.** When can the prototype lift its initial restriction on inlining functions that access an annotated static?
- **Prior evidence.** The [Rust Reference](https://doc.rust-lang.org/reference/attributes/codegen.html#the-inline-attribute) describes inlining attributes as hints. In the [ordinary Rust experiment](../../experiments/per-monomorphization-probes/inline/), two clients each emitted a specialization with `#[inline(never)]`. All [12 runs](../../experiments/per-monomorphization-probes/inline/results.txt) observed one address. They exercised a single ordinary static.
- **Planned test.** In a Rust prototype, call `next::<u32, 4>()` through two instantiations of `relay<F>()` in different crates. Change only `F`, then change `4` to `8`. Compare the [direct and hidden-pointer paths](../technical-notes.md#sharing-a-function-body) with inlining disabled and enabled. Extend `experiments/per-monomorphization-probes/inline/` and retain the ordinary control.
- **Expected result.** Changing only `F` must preserve the address and produce `0, 1`. Changing the const argument must produce a separate counter starting at `0`. A split or merged counter disqualifies that implementation. After verifying identity, measure build time, binary size and remaining calls across CGU counts and LTO modes.
- **Observed result.** Pending a compiler prototype. The ordinary control cannot establish that an inlined access retains the callee’s key.

### How should rustc identify a provider?

**Phase 1 · Open.** The [link check](../../PRE-RFC.md#proposed-link-check) specifies the outcome. Which metadata would let `rustc` distinguish two import paths to one allocation from two fixed private allocations, including references in constant data?

The [diamond model](../technical-notes.md#the-diamond-experiment) demonstrates the failure. A prototype should accept two routes to a common provider and reject two fixed cells, naming the providers. Compare a code reference with a constant relocation and check whether an incremental rebuild invalidates a stale binding. See the [edge cases](../../experiments/generic-static-edge-cases/) for prior LLVM evidence.

### Erased function pointers in `v_escape`

**Phase 1 · Open.** The [SIMD use case](../../PRE-RFC.md#motivation) relies on recovering a typed pointer from `AtomicPtr<()>`. Can the library justify that call for every writer type sharing a key after lifetime erasure?

Trace the argument and result lifetimes, ABI, target features and code lifetime for each cached function. The [fixed storage rule](phase-1.md#lifetimes-and-unsafe-code) protects access to the cell. A successful dispatch test alone cannot establish that all recovered calls are safe.

## Open questions for the Phase 2 draft

The [questions for review](../../PRE-RFC-PHASE-2.md#questions-for-review) summarize the decisions still needed for the follow-up proposal.

### Type agreement after normalization

**Phase 2 · Open.** Can a declaration using `T::Item` always determine a single valid stored type for each key? The [lifetime counterexample](phase-2.md#why-a-lifetime-bound-alone-is-insufficient) shows why a `'static` bound alone cannot answer this.

Extend the [future tests](../../experiments/per-monomorphization-probes/run.rs) to cover a projection in the stored type. Compare normalized aliases and distinct higher-ranked signatures. Equivalent types should agree on one cell. A single cell accessible through incompatible types would rule out that capture rule. Check addresses and initialization without calling a pointer through an incompatible signature.

### Constant evaluation failures

**Phase 2 · Open.** When should an initializer such as `1024 / N` fail for `N = 0`? The [current controls](../../experiments/per-monomorphization-probes/current-results.txt) reject the capture itself. They cannot answer when evaluation should occur if capture becomes legal.

Compare one valid length, an unused specialization and an access removed by optimization. The later RFC must define which uses require evaluation so that optimization settings alone cannot silently change the diagnostic. See the [initializer cases](phase-2.md#questions-for-a-separate-rfc).

## Decisions under review

| Phase 1 position | Why revisit it? | Evidence to collect |
| --- | --- | --- |
| [All enclosing type and const arguments select storage](../../PRE-RFC.md#which-calls-share-storage) | A new callback type can split the cache in [`visit_schema<S, F>`](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870/2). | Compare that API with a helper generic only over `S`. Identify a use where the helper cannot express the intended sharing. |
| [Reject an unverifiable Rust link](../../PRE-RFC.md#proposed-link-check) | A private call added to a prebuilt dependency can break a downstream build. | Reproduce an affected build, test a common provider and evaluate whether the diagnostic identifies what to rebuild. Any alternative must preserve one cell per key. |
| [Use an explicit attribute](../../PRE-RFC.md#what-belongs-in-the-first-rfc-and-why-require-an-attribute) | The spelling is provisional. Readers may infer support for generic capture or process-wide sharing across plugins. | Review examples and diagnostics against the [plugin boundary](../technical-notes.md#what-the-compiler-loader-and-host-each-do) and the existing behavior of unannotated statics. |
