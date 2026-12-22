# Do C++ template statics need a loader namespace per plugin?

**No.** In this test, 32 independently built ELF plugins loaded through `dlopen` in the initial namespace. They shared a counter with GCC's default GNU unique binding. The same setup with hidden definitions produced 32 counters. When two plugins used different namespaces, only the variant given storage by the executable shared its counter.

These are measurements of one Linux x86-64 system with glibc 2.44, GCC 16.2.1 and GNU ld 2.47. The probe tests C++17 and ELF loading. It implements neither Rust type identity nor the proposed Rust attribute. An LLM helped design, write, run and document these experiments.

## Reproduce

Use Python 3, GNU g++ with C++17 support, GNU binutils, getconf and Linux with glibc. Run the following command from this directory.

```sh
python3 -B run.py > my-results.txt
```

The runner builds actual shared libraries in a temporary directory, tests them and removes the build directory. It writes fresh `matrix.csv`, `symbols.txt` and `loader-trace.txt` files next to the script. Use the repository root runner to keep the recorded files unchanged. It changes no system configuration. Alternative values of `GLIBC_TUNABLES` apply only to individual child processes.

## How to read the measurements

For each variant the runner compiles 32 different plugins with distinct numeric IDs. It checks each ID, verifies that their handles differ, queries the loader namespace with `dlinfo(RTLD_DI_LMID)`, compares cell addresses while the libraries are live, and checks the value returned before each increment. Each test case starts in a fresh process. Three keys vary the template type or an otherwise unused constant argument. No cell for one key may alias another key. The CSV records all values for the first key and the number of distinct addresses per key. The other keys must satisfy the same checks.

| Variant | What supplies the counter | 32 local | 32 global | 32 in one new namespace | 2 in separate new namespaces |
|---|---|---:|---:|---:|---:|
| gcc | Default GCC template static with GNU unique binding | 1 | 1 | 1 | 2 |
| stdcpp | Same binding with real calls into libstdc++ and libc | 1 | 1 | 1 | 2 |
| weak | GCC with `-fno-gnu-unique` | 32 | 1 | 1 | 2 |
| hidden | GCC with hidden visibility for the template | 32 | 32 | 32 | 2 |
| provider | All plugins link to the same `libowner.so` dependency | 1 | 1 | 1 | 2 |
| host | Each plugin receives three stable pointers from the executable | 1 | 1 | 1 | 1 |

The entries are **numbers of cells**. Sharing produces the sequence 0 through 31 for 32 callers. Private cells give 32 zeroes. Reversing the local load order preserved each count. The one-new-namespace case uses the first plugin as the root of that namespace. Later plugins use its namespace ID. The weak-symbol result in that setup differs from loading local plugins into the base namespace. Symbol lookup scope matters.

The host variant is a closed table of three keys. It invokes the resolver 96 times during setup for 32 plugins. No increments invoke it. This is a count of resolver calls, not a latency measurement. The test is sequential. It makes no claim about concurrent registration.

## Closing and reopening

A separate run opens one plugin, increments once, calls `dlclose`, checks for continued residency with `RTLD_NOLOAD`, closes any temporary handle, reopens the plugin and increments again. The test always looks up new function pointers after reopening. No stale pointer is invoked.

| Variant | Plugin still resident | Values before and after reopening |
|---|---|---|
| gcc, stdcpp | Yes | 0, 1 |
| weak, hidden, provider | No | 0, 0 |
| host | No | 0, 1 |

In a separate diagnostic run, glibc's loader reported `NODELETE` for the GNU unique symbol provider. The host variant retained only the data in the executable. It allowed the plugin to unload. Storing a callback into an unloaded module in that data would be unsafe.

## Namespace budget

**The proposal requires zero new loader namespaces.** Use ordinary `dlopen` for routine plugin loading. Reserve `dlmopen(LM_ID_NEWLM, ...)` for hosts that need separate symbol lookup scopes, for example to load incompatible versions of a dependency. A host can put compatible plugins into an existing namespace. It should handle exhaustion even after previous `dlclose` calls succeeded. A namespace scopes symbol lookup and does not provide a security boundary.

This limit belongs to the dynamic loader in each process. glibc's [namespace table](https://codebrowser.dev/glibc/glibc/sysdeps/generic/ldsodefs.h.html#311) has 16 entries including the initial namespace. The default `glibc.rtld.nns` value of 4 is used in the [static TLS calculation](https://codebrowser.dev/glibc/glibc/elf/dl-tls.c.html#121). It is possible to reach the TLS limit before the table fills up.

Two independent child processes opened the same minimal shared object repeatedly with `dlmopen(LM_ID_NEWLM, ...)`. The driver kept all handles in both processes live at a barrier. Each process created 15 extra namespaces before its next request failed. The initial namespace brings each total to 16. Both processes could still use ordinary `dlopen` in their initial namespace.

| Dependencies of probe | Extra namespaces with default settings | Extra with glibc.rtld.nns=16 |
|---|---:|---:|
| No DT_NEEDED entries | 15 in each of two concurrent processes | Not measured |
| libc | 13 | 15 |
| libstdc++ and libc | 13 | 15 |

The two 13-namespace runs failed when the loader exhausted static thread-local storage. The default `glibc.rtld.nns` value of 4 helps size the static TLS reserve. It does not impose a hard stop at 4 in this build. The 15-namespace runs exhausted the namespace table. Available capacity varies with the loader and dependencies. See `results.txt` for the exact errors.

## GCC, Clang and four ELF linkers

Run `python3 -B toolchains.py` in this directory with GCC, Clang, GNU binutils (BFD and gold), LLD and mold installed. For a single combination, use `python3 -B toolchains.py --compiler g++ --linker bfd`. The Linux CI log records each tool's version and the measurements.

The script compiles each input once per compiler. It uses the same G++ driver and host executable for every linker. It checks the real linker banner, inspects the binding of the three counters in the input object and the output dynamic symbol table, then runs each loader scenario in a fresh process. The single-image control reuses the [diamond test](../phase-1-elf-diamond/) to check both clients and all keys.

The `local`, `global` and `isolated` fields count distinct counter addresses for two plugins. The first two cases use the initial namespace. The third gives each plugin a separate namespace. The reload probe reports whether the original module remained resident.

The host control checks sharing even when the plugins are isolated. A second control keeps opening namespaces until the loader refuses, retains every successful handle, then registers two plugins in the **base namespace** with ordinary `dlopen`. Both must observe the same host storage, return 0 and 1 and make zero resolver calls during increments. Namespace capacity is measured independently of the test assertion.

The `reuse` control opens one fresh namespace at a time, increments the counter twice and closes the handle. It reports successful cycles (up to 64), distinct namespace IDs and whether the namespace table filled up. This is different from holding many handles concurrently. The test compares the compiler default, hidden visibility and, for GCC, `-fno-gnu-unique`. The reuse and capacity probes verify that their input libraries have no `DT_NEEDED` entries. The actual host and registration plugins keep their normal runtime dependencies.

## References

- [C++ function template specializations](https://eel.is/c++draft/temp.fct.spec.general)
- [GCC GNU unique symbols and dlclose](https://gcc.gnu.org/onlinedocs/gcc/Code-Gen-Options.html#index-fno-gnu-unique)
- [glibc lookup table indexed by namespace](https://codebrowser.dev/glibc/glibc/elf/dl-lookup.c.html#232)
- [glibc static TLS reserve](https://codebrowser.dev/glibc/glibc/elf/dl-tls.c.html#47)
- [dlopen, dlmopen and namespaces](https://man7.org/linux/man-pages/man3/dlmopen.3.html)
