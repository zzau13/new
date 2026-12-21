# One cell per specialization across dynamic libraries

This test separates the addresses each plugin stores from the storage they share. The executable creates and retains the counters. Two independent plugins request the same keys in reverse order. Each plugin stores only local pointers and obtains the address of each counter before starting the threads.

The experiment uses C++20 and C-linkage functions to check coordination between modules. The proposed Rust syntax and the type identity that `rustc` would have to compute are outside the scope of the test.

## How to run it

Run from this folder with Python 3 and a C++20 compiler that implements lock-free `std::atomic_ref<uint64_t>`.

```sh
python3 run.py
```

On Windows, `py run.py` is provided for from an MSVC x64 developer console. The script uses `c++` on Linux and macOS and `cl` on Windows. You can choose another compatible executable via `CXX`. It compiles into a temporary directory and deletes it when finished. CI runs both variants on Linux, macOS, and Windows. The original logs are from Linux.

## What it checks

| Variant | Owner and resolution |
|---|---|
| `closed` | The executable contains two preallocated static counters. It rejects an unknown key. |
| `open` | The executable starts with an empty map. For this declaration and ABI, it reserves a cell the first time it receives each specialization tag. The nodes maintain stable addresses. |

Both modes run the same plugins. The executable installs one plugin at a time. It calls `bind_slots` after loading the library and before publishing its functions to the threads. Each plugin validates both pointers before storing them and rejects reassignment. The test includes a failed attempt with an incorrect ABI. The open variant may retain cells that were reserved before a failure was detected.

1. Both plugins return exactly the owner's address for each key. The `u32` and `f32` keys identify distinct specializations. In both cases the stored data is a 64-bit integer counter.
2. Plugin A increments the first counter and gets 1. Plugin B gets 2. The second counter advances separately to 1.
3. Two threads perform 100,000 increments each on the first counter. When they finish, the values must be 200,002 and 1. The number of additional resolver queries must be zero.
4. After closing the plugin handles, the executable checks both values again.

On Linux with glibc, the trial is repeated by loading each plugin into a separate namespace with [dlmopen](https://man7.org/linux/man-pages/man3/dlmopen.3.html). The second run checks with `dlinfo` that the two identifiers are different. On other platforms the namespace column is zero by convention.

## Test limits

- The modules cooperate and trust a single executable. The example contract uses agreed-upon tags for a single declaration and a known storage type. A compiler would have to verify the complete identity of the declaration, the normalized arguments, the ABI, and the initializer.
- The type selection in the test function allows examining both counters through the same interface. The value `hot_resolutions=0` measures calls to the resolver. Access still uses a pointer.
- The open map covers zero-initialized counters. It does not cover arbitrary Rust values, references in constant initializers, relocations between data, constructors prior to installation, or unloading of modules whose code is still needed.
- The host serializes installations before starting the workers. Additional synchronization and error handling would need to be defined to allow simultaneous registrations and deregistrations.
- Closing a handle does not prove that the loader has removed the module from memory. The owner retains the storage until the program terminates.

## References

- [Rust linkage constraints](https://doc.rust-lang.org/reference/linkage.html)
- [Monomorphizations exported by dependencies](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_middle/ty/instance/struct.Instance.html#method.upstream_monomorphization)
- [Identity of a static in Rust](https://doc.rust-lang.org/reference/items/static-items.html)
- [Discussion on deduplicating and storing addresses in Rust Internals](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575/17)
