# Per-monomorphization statics

Treat `#[per_monomorphization]` as proposed Rust syntax. Distinguish current behavior, proposed guarantees, experimental results, and analysis. Flag missing evidence.

When revising [PRE-RFC.md](PRE-RFC.md), lead with the historical blockers, the proposed solution, and its drawbacks. The first RFC lets type and const arguments select storage only. Keep the static’s type and initializer fixed. Make the [four decisions](PRE-RFC.md#four-design-decisions) and their rationale self-contained.

Update and save documentation and experiments together in the repository. Include each experiment’s source, reproduction steps, toolchain, and results. Link affected claims to the evidence and record failures and limitations.

## Read on demand

Start with the files relevant to the task. Skip these guides unless you need them.

- [Writing and review](docs/agents/review.md) for Pre-RFC structure, style, and examples.
- [First RFC](docs/agents/phase-1.md) for storage keys, safety, and link checks.
- [Alternatives](docs/agents/alternatives.md) for design comparisons.
- [Experiments](docs/agents/experiments.md) for test selection and reporting.
- [Compiler research](docs/agents/compiler.md) for editing the Rust submodule and recording compiler revisions.
- [Research](docs/agents/research.md) for checking threads, RFCs, and attribution.

Search the [source catalog](docs/agents/sources.md) with `rg -i 'keyword' docs/agents/sources.md`.
