# Design phases and research cases

The [Phase 1 Pre-RFC](../../PRE-RFC.md) and [Phase 2 Pre-RFC](../../PRE-RFC-PHASE-2.md) are standalone drafts for Rust Internals. Keep the research record here.

| Document | What belongs here |
| --- | --- |
| [Phase 1](phase-1.md) | Proposed rules for selecting storage, current Rust controls and cases a prototype must pass |
| [Phase 2](phase-2.md) | Deferred type and initializer captures, their safety requirements and possible reuse of Phase 1 work |
| [Open questions and decisions to review](open-questions.md) | Unresolved choices, objections to existing decisions and evidence that could change them |

Give one short reason for deferral in the first draft. Discuss the proposed extensions in the second. Put detailed implementation options and measurements in the [technical notes](../technical-notes.md).

## Before an experiment

1. **Search first.** Find the relevant rule, prior discussion and existing experiments. Check the [source catalog](../agents/sources.md), read the relevant sources and follow qualifications or replies. Record any missing evidence.
2. **Document the case before writing or running the experiment.** Add or update one entry in the appropriate document above. Reuse an existing entry for a repeat run. Identify what the new run will add or verify.
3. **Choose the comparison.** State the expected observation and what would contradict it. Distinguish current Rust, a model and a compiler prototype. Link an existing suite or give the planned path under `experiments/`.

Use `python3 route.py inline` for an existing case and `python3 route.py sources inline` for primary sources. Substitute the relevant topic or term. See the [experiment index](../../experiments/README.md) for all suites.

### Case template

Use a short section or a table row with the same information. See the [inlining case](open-questions.md#cross-crate-inlining) for a worked example.

```markdown
### Descriptive question
- **Phase and status** — Identify the rule or decision and mark the case planned.
- **Prior evidence** — Link the relevant documents, sources and earlier results. State the gap.
- **Test** — Describe the control, the change, the observable outcome and the experiment path.
- **Expected result** — State the prediction and what would disprove it.
- **Observed result** — Leave pending until the run. Then link the log and explain the limits.
```

## After an experiment

Save the source, reproduction steps, toolchain, results and failures under `experiments/` following the [reporting guide](../agents/experiments.md). Link the experiment README back to its case and update the relevant [experiment index](../../experiments/README.md) row. Update the same entry with the outcome, limitations and any remaining question. Keep the original prediction and earlier results identifiable.

If the evidence changes a decision, update the relevant phase and record the reason in the review entry. Update each affected draft when its scope, rationale or evidence changes.
