# Writing and reviewing the Pre-RFCs

In either draft, the opening paragraph should identify the blocker, the proposed change and its main cost. Check the [Phase 1 draft](../../PRE-RFC.md) against these questions.

1. **What held this back?** Two separately linked clients can each bind a private counter even when they share the crate that declares it.
2. **What would change?** Name the opt-in, the arguments that select a cell, and the graph in which `rustc` must establish one allocation.
3. **Who pays?** A new private use can break a downstream link without changing a public signature.

## Scope of each draft

Keep both English drafts self-contained. In [Phase 1](../../PRE-RFC.md#what-changes), explain all four decisions about plugins, duplicates, unverifiable links and the explicit attribute. Keep the static’s type and initializer fixed and briefly justify deferring capture. See the [Phase 1 notes](../phases/phase-1.md) for prototype cases.

The [Phase 2 draft](../../PRE-RFC-PHASE-2.md) should stand on its own. Show one example for each kind of capture, explain type agreement after lifetime erasure and identify the costs of per-key evaluation. Keep the [Phase 2 notes](../phases/phase-2.md) and [open questions](../phases/open-questions.md) current. Treat Phase 1 as a proposal.

## Structure the argument

Adapt the [Rust RFC template](https://github.com/rust-lang/rfcs/blob/main/0000-template.md) to the decision under discussion. Use the same example from motivation through drawbacks.

- **Motivation.** Start with an observable difference, as in [RFC 246](https://rust-lang.github.io/rfcs/0246-const-vs-static.html). In the [diamond](../../PRE-RFC.md#the-diamond-case), two calls return `0, 0` or `0, 1`. Explain why a duplicate lock is dangerous. Trace [linkage](https://github.com/rust-lang/rfcs/pull/1520#issuecomment-190783781), [parameter selection](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870/2) and [dynamic linking](https://internals.rust-lang.org/t/how-about-generic-global-variables/8351/8) to the objections that shaped the design. Distinguish the [2016 objections from current rustc behavior](../technical-notes.md#linkage-and-storage-identity).
- **Guide.** Follow [RFC 2920](https://rust-lang.github.io/rfcs/2920-inline-const.html) from a small example to the rules. Mark proposed syntax in code. Show what happens today, then change one argument at a time. Include one safe use of the feature.
- **Reference.** Make each [rule](../phases/phase-1.md#prototype-cases) testable. Specify key equality, address identity, lifetimes and scope. Trace one accepted link and one rejection, including references in constant data.
- **Drawbacks.** Follow [RFC 3027](https://rust-lang.github.io/rfcs/3027-infallible-promotion.html) in identifying affected code and possible remedies. Show the private change that breaks a build. Explain who must rebuild, where a hidden argument could propagate and which costs remain unmeasured.
- **Alternatives and prior art.** Compare [alternatives](alternatives.md) on the same case. For each precedent, say which choice it informs. The [associated statics Pre-RFC](https://internals.rust-lang.org/t/pre-rfc-associated-statics/9092) illustrates the cost of deferring generic cases.
- **Closing.** As in the [Pre-RFC on `?` in constants](https://internals.rust-lang.org/t/pre-rfc-operator-in-constants/21996), distinguish remaining validation work from settled design choices. Ask for a counterexample or a real build. Use the [four polls](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886) for Phase 1 context. Keep the authorship disclosure in both drafts.

## Write for a skeptical Rust reader

Use plain English and name the actor. Say “`rustc` must reject two fixed allocations for one key” for a proposed rule, “a caller could pass a hidden pointer” for a mechanism and “the private counters returned `0, 0` in the Linux C++ model” for an observation. Cite the exact discussion or log beside each claim. State what the test leaves open.

Keep the decisive result in the draft. Put platform details, full tables and extended examples in the [technical notes](../technical-notes.md). Keep reproduction commands with the experiments. Cut repeated explanations before cutting a failure case or a qualification.
