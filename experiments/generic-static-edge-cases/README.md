# Static identity tests across libraries

Run `python3 -B check.py` on Linux x86-64 with Python 3, GCC, glibc, and LLVM 19. `LIBLLVM` may be defined with the path to the LLVM 19 library. The tests use temporary directories. `results.txt` includes the output obtained with LLVM 19.1.7 and glibc 2.41.

## What is checked

1. Two libraries use the same linkage function from the LLVM model and identical labels. When both resolvers point to a single owner, the two addresses match and the increments return 1 and 2.
2. If the resolvers have independent storage, both local linkages accept their pointers. Each module returns 1. This is a counterexample to unconditional uniqueness and a deliberate violation of the common-owner assumption. A host that knows about both registrations could reject the conflict before publishing the modules.
3. In ELF, `shared_user.ll` contains a reference initialized with the address of an exported counter. The loader can resolve the address. The reference and the ordinary access observe the same mutation.
4. `rejected.ll` deliberately contains an invalid initializer. LLVM rejects an attempt to execute a `load` inside a constant. The dynamic case would require another representation or an explicit installation phase. This test rules out that particular translation, without excluding other designs.

The modules from the LLVM model are reused for the pre-RFC. Declaration identity, types, and the ABI are represented by test labels. The code demonstrates the difference between coordinated and separate storage. It does not execute the hypothetical Rust feature, nor does it test unloading modules with active references.

- [Rust Reference on the identity of references to a static](https://doc.rust-lang.org/reference/items/static-items.html)
- [LLVM 19 LangRef on constant expressions](https://releases.llvm.org/19.1.0/docs/LangRef.html#constant-expressions)
