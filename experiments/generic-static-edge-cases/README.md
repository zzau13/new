# Static identity tests across libraries

Follow the [Linux setup](../../README.md#reproduce-the-linux-runs) and run `python3 -B run.py --suite generic-static-edge-cases` from the repository root. The tests use temporary directories. [results.txt](results.txt) records the run with LLVM 23.1.7 from Rust `nightly-2026-12-15` and glibc 2.44.

## What is checked

1. Two libraries use the same linkage function from the LLVM model and identical labels. When both resolvers point to a single owner, the two addresses match and the increments return 1 and 2.
2. If the resolvers have independent storage, both local linkages accept their pointers. Each module returns 1. This is a counterexample to unconditional uniqueness and a deliberate violation of the common-owner assumption. A host that knows about both registrations could reject the conflict before publishing the modules.
3. In ELF, `shared_user.ll` contains a reference initialized with the address of an exported counter. The loader can resolve the address. The reference and the ordinary access observe the same mutation.
4. `rejected.ll` deliberately contains an invalid initializer. LLVM rejects an attempt to execute a `load` inside a constant. The dynamic case would require another representation or an explicit installation phase. This test rules out that particular translation, without excluding other designs.

The modules from the LLVM model are reused for the pre-RFC. Declaration identity, types, and the ABI are represented by test labels. The code demonstrates the difference between coordinated and separate storage. It does not execute the hypothetical Rust feature, nor does it test unloading modules with active references.

- [Rust Reference on the identity of references to a static](https://doc.rust-lang.org/reference/items/static-items.html)
- [LLVM LangRef on constant expressions](https://llvm.org/docs/LangRef.html#constant-expressions)
