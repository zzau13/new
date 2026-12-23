# Pre-RFC example controls

Before running the suite, [review and update its case](../../../docs/phases/phase-1.md#draft-example-controls).

Run these six controls against ordinary Rust after changing the [Phase 1 draft](../../../PRE-RFC.md), the [Phase 2 draft](../../../PRE-RFC-PHASE-2.md) or the [code sharing example](../../../docs/technical-notes.md#sharing-a-function-body). The [test source](tests/controls.rs) uses current Rust syntax. The [saved log](results.txt) records six passing tests on Linux x86-64. The lockfile pins the regex dependency.

| Test | Expected observation |
| --- | --- |
| `ordinary_counter` | All four calls share one counter and return `[0, 1, 2, 3]`. |
| `first_pattern_wins` | Initializing the lock with the digits pattern makes the letters call fail on `"abc"`. |
| `same_address` | A constant reference agrees with a runtime call. |
| `both_are_static` | Both higher-ranked function pointer types satisfy `'static`. This alone says nothing about interchangeability. |
| `independent_slots` | A generic `const fn` initializes a concrete array of two locks. Setting the first leaves the second empty. |
| `shared_body` | One function supplied with two explicit addresses returns `0, 0, 1`. |

From the repository root, run the following commands. Add `--offline` to `cargo test` if the locked dependencies are cached, as they were for the recorded run.

```sh
rustc -Vv
cargo -V
cargo test --quiet --locked --manifest-path experiments/per-monomorphization-probes/examples/Cargo.toml --test controls -- --test-threads=1 --format=pretty
```

The array control supplies concrete arguments to a generic function. Its static declaration captures no enclosing parameters. The first RFC leaves these rules unchanged. The last test models passing an address explicitly. It cannot establish how a compiler would lower the proposed attribute or how much that would cost.

## Repeat run

On 2026-12-23 the [draft verification](../../../docs/phases/phase-1.md#draft-example-controls) and the check after separating the two forum drafts used the commands above with `--offline`. The toolchain and all six outcomes matched [results.txt](results.txt) in both runs.
