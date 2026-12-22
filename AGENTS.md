# Per-monomorphization statics

Treat `#[per_monomorphization]` as proposed Rust syntax. Distinguish current behavior, proposed guarantees, experimental results, and analysis. Flag missing evidence.

When revising [PRE-RFC.md](PRE-RFC.md), lead with the historical blockers, the concrete Phase 1 solution, and its drawbacks. Keep background brief.

Update and save documentation and experiments together in the repository. Include each experiment’s source, reproduction steps, toolchain, and results. Link affected claims to the evidence and record failures and limitations.

## Read on demand

Start with the files relevant to the task. Skip these guides unless you need them.

- [Writing and review](docs/agents/review.md) for Pre-RFC structure, style, and examples.
- [Phase 1](docs/agents/phase-1.md) for storage keys, safety, and link checks.
- [Alternatives](docs/agents/alternatives.md) for design comparisons.
- [Experiments](docs/agents/experiments.md) for test selection and reporting.
- [Compiler research](docs/agents/compiler.md) for editing the Rust submodule and recording compiler revisions.
- [Research](docs/agents/research.md) for checking threads, RFCs, and attribution.
- [Polls](docs/agents/polls.md) for the four questions and choices.

Search the [source catalog](docs/agents/sources.md) with `rg -i 'keyword' docs/agents/sources.md`.
