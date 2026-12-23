# Research and attribution

For a focused question, check the relevant source and any replies that qualify its claim. Search [the source catalog](sources.md) by topic, symbol or post number with `python3 route.py sources 1520` or `rg`. Extend it as you find links. Keep one link per line and track verification status separately.

If research leads to an experiment, [record the case](../phases/README.md#before-an-experiment) with the sources and remaining gap before writing or running it. Track disputed interpretations in [open questions](../phases/open-questions.md).

In research notes and answers, label **[THREAD FACT]**, **[EXPERIMENTAL FACT]**, **[EXTERNAL SOURCE]**, **[ANALYSIS]**, **[DISAGREEMENT]**, and **[OPEN QUESTION]** as applicable. Cite the exact post, section, or log. Keep quotations short and attributed.

## Full thread or RFC study

- Read the [poll thread](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886) and [earlier draft](https://internals.rust-lang.org/t/pre-rfc-opt-in-per-monomorphization-static-storage-in-generic-functions/24870) separately. Track the shift from allowing duplicates to requiring one cell per key within the checked graph. Check every page, reply, edit, quotation, relevant reaction, and outbound link. Compare the posts retrieved with the topic counts. Check all four polls and date each vote count. Distinguish the results from the [draft’s design decisions](../../PRE-RFC.md#what-changes). Zero votes or unavailable results establish no consensus.
- Follow linked RFCs, issues, and PRs through their comments, reviews, commits, and closing decisions. Distinguish proposals from accepted language rules. Verify who wrote each post and flag any attribution conflicts between the index and the thread.
- Keep a source table with URL, author, date, post or section, claim, qualification or rebuttal, and access status (`read`, `partial`, or `inaccessible`). Pair objections with the replies that address them. Mark gaps explicitly and request missing text. Never reconstruct comments from search snippets or the working draft.

## Source limitations

The [Phase 1](../../PRE-RFC.md) and [Phase 2](../../PRE-RFC-PHASE-2.md) drafts may differ from the published thread. Use the original posts or verifiable copies for third-party claims. If any part of the thread is unavailable, identify the missing posts or poll data, mark the report as partial, and request the missing material.
