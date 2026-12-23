# Do two libraries share a template static when they already share a dependency?

A small Linux ELF experiment accompanying the Pre-RFC for Rust. It uses C++17 to model three ways of placing one counter for each type and constant argument. All templates deliberately have hidden ELF visibility. Each client tests the same unsigned 32-bit type using two names and the same value using two constant expressions. The counter starts at zero and the calls return the previous value.

This model informs the [Phase 1 provider question](../../docs/phases/open-questions.md#how-should-rustc-identify-a-provider).

## Reproduce

On Linux with Python 3, GNU g++ with LTO support and GNU binutils, run the following command from this directory.

```sh
python3 -B run.py
```

The script compiles into fresh temporary directories. It checks address equality, separation from all other keys, repeated reads and the exact counter values. In each two-library case it checks the direct dependency on the same libcommon.so in both ELF dynamic tables. Each run uses a fresh process. LTO is enabled or disabled for each individual link. The two orders reverse the client objects or the client libraries.

| Layout | Ordinary counter | Same type and const arguments |
|---|---|---|
| single — two client objects in one .so | 0, 1 | 0, 1 |
| private — two .so clients link one libcommon.so and instantiate independently | 0, 1 | 0, 0 |
| provider — libcommon.so exposes the three specializations to both clients | 0, 1 | 0, 1 |

A passing private run reproduces the failure of the proposed uniqueness contract. In that case the ELF linker accepts both local definitions, while a Rust compiler enforcing this proposal would have to reject the graph or arrange a common provider before the definitions become fixed. The provider case preselects the keys. It does not show how to predict future generic arguments when compiling a library.

The output of all twelve runs is in results.txt. This is a test of a particular toolchain, visibility policy and loader. It does not establish a general C++ rule for dynamic libraries. It does not test rustc, Rust type canonicalization, Windows, macOS or plugin unloading.
