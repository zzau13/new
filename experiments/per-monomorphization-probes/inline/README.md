# Inlining and the address of an ordinary static

Can two clients each emit a specialization when the compiler leaves the call out of line? Which allocation does each increment use? This control supplies the baseline for the [cross-crate inlining case](../../../docs/phases/open-questions.md#cross-crate-inlining).

## Reproduce

Run from the repository root with Python 3 and an LLVM-based Rust toolchain on Linux. Set `RUSTC` to choose another compiler.

```sh
python3 -B experiments/per-monomorphization-probes/inline/run.py
```

The [driver](run.py) builds [storage](storage.rs) as an `rlib`, then compiles [the same client](client.rs) twice as `left` and `right`. Each requests `next::<u32, 4>()`. Only the hint on `next` varies. Each client wrapper keeps `#[inline(never)]`.

For each build, the driver reads one optimized LLVM IR module per library before the final link. It finds the definition of `COUNT` in `storage` and checks that both clients declare it as external and increment that symbol. It reports the function containing the atomic increment and counts direct calls to `next`. The [executable](main.rs) calls the clients in order and checks both the returned values and address equality. Ordinary Rust requires one counter for the declaration.

## Results

[Recorded on Linux x86-64](results.txt) with rustc `995a63205` and LLVM 23.1.7. All builds used `-O`, one CGU and embedded bitcode. Each set of three `rlib`s was reused for final links with LTO off, thin and fat.

| Hint on `next` | Increment in each client’s pre-link IR | Direct calls to `next` per client | Runs with `0, 1` and one address |
| --- | --- | ---: | ---: |
| None | `call` | 0 | 3/3 |
| `#[inline(never)]` | A separate `next::<u32, 4>` in each client | 1 | 3/3 |
| `#[inline]` | `call` | 0 | 3/3 |
| `#[inline(always)]` | `call` | 0 | 3/3 |

The two out-of-line bodies reference one definition of `COUNT`. Preventing inlining would still leave the [proposed feature](../../../PRE-RFC.md#proposed-link-check) responsible for directing every use of a key to one allocation.

The [Rust Reference](https://doc.rust-lang.org/reference/attributes/codegen.html#the-inline-attribute) describes all three attributes as hints. Other compilers may choose different code or use IR that the driver cannot parse. The IR counts precede final LTO. These runs cover one ordinary declaration in a single executable. They cannot establish separation of different keys, behavior across dynamic libraries or the cost of a hidden argument.
