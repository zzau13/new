# Find one topic

From the repository root, `python3 route.py` lists topics. Use an index directly if Python is unavailable.

| Task | Index |
| --- | --- |
| Drafts, research, compiler or experiment workflow | [Project tasks](work.md) |
| Fixed storage and link guarantees | [Phase 1](phase-1.md) |
| Generic types and initializers | [Phase 2](phase-2.md) |
| Reproduction, commands and saved evidence | [Experiments](../../experiments/README.md) |

| Command | Output |
| --- | --- |
| `python3 route.py inline` | Case and guide locations, log path and command |
| `python3 route.py inline case` | The case through the next heading |
| `python3 route.py keys draft` | The storage key rule in the first draft |
| `python3 route.py sources 1520` | Up to six matching entries from the [source catalog](../agents/sources.md) |
| `python3 route.py lto` | Topics matching the name or scope |

The tool resolves line numbers from the current checkout. It displays commands without running them and leaves raw logs on disk. Use `rg -n -i 'term' docs/agents/sources.md` for a broader source search.

## Maintain the indexes

Each Markdown file in this directory or [the experiment index](../../experiments/index/) except `README.md` defines a module. Use a single table. Start each row with a unique one-word topic and a short searchable scope. Other columns accept one relative Markdown link, a command in backticks or `Pending`. Use stable heading links for sections. Keep details in the linked document.

Run `python3 route.py --check` after changing an index, heading or path. The Linux CI step runs `python3 -B -m unittest discover -s tests` to check section boundaries, source searches and experiment coverage without invoking a compiler.
