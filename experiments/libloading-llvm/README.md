# Loading LLVM plugins from Rust with `libloading`

Can two independently loaded plugins reproduce the [pre-RFC example](../../PRE-RFC.md#what-changes)? On Linux x86-64, two plugins using one Rust registry returned **`[0, 1, 0, 0]`**. With private storage the same calls returned **`[0, 0, 0, 0]`**.

## Run

Use stable Rust with Cargo, Clang and the native linker. On Windows x64, run in a Visual Studio developer shell with `clang` and `link.exe` on `PATH`. From this directory run

```sh
cargo run --locked
cargo test --locked
```

Either command builds and checks the plugins. From the repository root on Linux, `python3 -B run.py --suite libloading-llvm --check-recorded` also compares stdout with [results.txt](results.txt). The recording used Linux x86-64, glibc 2.44, Clang 23.1.7, GNU ld 2.47, Rust 1.100.1 and libloading 0.9.1.

## What the host checks

[build.rs](build.rs) compiles each IR module at `-O2` and links separate files in Cargo's build directory. The [Rust host](src/main.rs) opens each file by absolute path with `Library::new` and looks up its C entry points with `Library::get`. Each `Symbol` borrows its library.

Both modules export `address(index)` and `next(index)`. The indices 0, 1 and 2 select the three keys below. Each counter is a 64-bit integer. The LLVM `atomicrmw add` returns the value **before** the increment.

| Call | Plugin | Key | Private | One Rust registry |
| --- | --- | --- | ---: | ---: |
| 1 | A | `<u32, 4>` | 0 | 0 |
| 2 | B | `<u32, 4>` | 0 | 1 |
| 3 | A | `<f32, 4>` | 0 | 0 |
| 4 | B | `<u32, 8>` | 0 | 0 |

- Each copy of [private.ll](private.ll) owns three internal cells. The host checks that all six live addresses differ.
- Each copy of [plugin.ll](plugin.ll) exports `bind_slots(resolve)`. The resolver takes a declaration ID, a type tag, a const argument and an ABI version. A and B receive the same three Rust `AtomicU64` addresses. C uses a separate registry with identical keys and observes three zeroes.
- Before installing A, the host tries a resolver missing the last key and one that ignores the const argument. Both fail with all slots still empty. A valid installation succeeds, and a second binding fails. The three successful installations make nine lookups. Increments make zero.
- On Linux with glibc, the host closes all three libraries and reopens A. It looks up fresh symbols and binds again. The Rust counters still hold `[2, 1, 1]`. Successful rebinding here depends on fresh plugin state. Closing a library does not guarantee unloading on every system.

The test uses serialized setup and agreed numeric keys. It models storage identity across a C ABI. It leaves Rust type identity, concurrent installation and unloading code with outstanding references outside the experiment.
