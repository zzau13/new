# Per-monomorphization statics

Treat `#[per_monomorphization]` as proposed Rust syntax. Distinguish current behavior, proposed guarantees, experimental results, and analysis. Flag missing evidence.

Maintain two independent English drafts. Lead with the blocker, the proposed solution and its drawbacks.

- [Phase 1](PRE-RFC.md) covers storage selection only. Keep the [four decisions](PRE-RFC.md#what-changes) self-contained. Keep the type and initializer fixed and briefly justify deferring capture.
- [Phase 2](PRE-RFC-PHASE-2.md) proposes generic stored types and constant initializers. Discuss them independently. Both drafts describe proposed syntax.

**Before writing or running an experiment**, search the documentation, sources and previous results. [Record or update the case](docs/phases/README.md#before-an-experiment) with the question, evidence gap, method and expected outcome.

**After the run**, save source, reproduction steps, toolchain, results and failures together. Link the case and experiment in both directions. Update the documentation with observations and limits.

## Read on demand

Start with the files relevant to the task. Skip these guides unless you need them.

- [Writing and review](docs/agents/review.md) for Pre-RFC structure, style, and examples.
- [Phase index](docs/phases/README.md) for phase-specific notes, [open questions](docs/phases/open-questions.md) and the experiment case template.
- [Alternatives](docs/agents/alternatives.md) for design comparisons.
- [Experiments](docs/agents/experiments.md) for test selection and reporting.
- [Compiler research](docs/agents/compiler.md) for editing the Rust submodule and recording compiler revisions.
- [Research](docs/agents/research.md) for checking threads, RFCs, and attribution.

Search the [source catalog](docs/agents/sources.md) with `rg -i 'keyword' docs/agents/sources.md`.
