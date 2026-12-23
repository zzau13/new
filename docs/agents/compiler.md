# Compiler research

The `rust/` submodule has its own branches, index and history. This repository pins a single compiler commit. Run the commands below from the experiments repository root.

Before writing or running a compiler experiment, [search the documentation and record the case](../phases/README.md#before-an-experiment). Link the relevant compiler source and revision to the case.

## Start from the recorded revision

In a fresh clone, run `git submodule update --init -- rust`. For an existing checkout, inspect its state before switching revisions.

```sh
git submodule status rust
git -C rust status --short --branch
git -C rust remote -v
```

Git normally checks out the pinned commit with a detached HEAD. Create a branch with `git -C rust switch -c research/generic-statics` before editing, or use `git -C rust switch research/generic-statics` to resume an existing branch. Check `rust/AGENTS.md` before working in the compiler tree.

`origin` points to the fork `zzau13/rust`. To compare with the official repository in a new checkout, add `upstream` once if it is missing, then fetch its main branch.

```sh
git -C rust remote add -t main upstream https://github.com/rust-lang/rust.git
git -C rust fetch upstream main
```

## Trace a static through rustc

Paths are relative to `rust/compiler/`. Start with the [storage identity notes](../technical-notes.md#linkage-and-storage-identity).

| Question | Source |
| --- | --- |
| What identifies a static during code generation? | `rustc_middle/src/mono.rs` · `MonoItem::Static`, `instantiation_mode` |
| What identifies a constant reference to it? | `rustc_middle/src/mir/interpret/mod.rs` · `GlobalAlloc::Static` |
| Where are instances collected? | `rustc_monomorphize/src/collector.rs` · `collect_crate_mono_items` |
| When can linkage become internal? | `rustc_monomorphize/src/partitioning.rs` · `static_visibility`, `internalize_symbols` |
| Where does rustc select dependency formats? | `rustc_metadata/src/dependency_format.rs` · `calculate` |

## Record a result

1. Commit compiler edits inside `rust/`. Check `git -C rust status --short` and record `git -C rust rev-parse HEAD`. A parent commit cannot capture uncommitted compiler edits.
2. Record the actual compiler binary’s `-Vv` output with the [experiment](experiments.md). Initializing the submodule leaves the installed toolchain unchanged. Set `RUSTC` to the built compiler’s absolute path when running the [ordinary Rust control](../../experiments/per-monomorphization-probes/ordinary/).
3. Use `git add rust` in the parent to stage the compiler revision alongside the experiment and documentation. Review `git diff --cached --submodule=log -- rust` before committing.
4. Before sharing the parent revision, make sure the compiler commit is available from the fork. A branch that exists only on one machine cannot supply new commits to other clones.
