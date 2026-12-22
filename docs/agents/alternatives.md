# Design alternatives

Compare each option against the same examples, including its safety requirements, runtime cost, and effect on existing builds.

1. **Explicit generic statics** could select only `S` in `SCHEMA<S>`. The proposal can isolate that key in a helper generic only over `S`.
2. **A host registry** works when cooperating plugins receive the same resolver and share one registry instance. The plugin-loading library must enforce the host’s policy before first use. Compare preallocation with synchronized first registration via `bind_slots(resolve)`. Validate keys, ABI, layout, initialization, and access rules before activation. Caching addresses saves lookups but may add indirection and retain storage. Registration comes too late for embedded constant references. Keep storage alive for escaped `&'static` references and keep the code provider loaded while callbacks remain usable.
3. **C++ templates** illustrate per-specialization storage. Compare explicit instantiation, weak symbols, COMDAT, and `STB_GNU_UNIQUE` under different visibility and loader rules.
4. **Generic initializers and stored types** are separate possible extensions. An initializer such as `size_of::<T>()` would change the capture rules. Storing `T` would also require proving compatible access across all uses of a key. The first RFC leaves both questions open.
5. **Library solutions** include synchronized `TypeId` maps, trampolines, trait objects, and dispatch on a cached CPU feature level.
