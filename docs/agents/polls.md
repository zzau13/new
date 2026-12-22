# Four polls

Answer each [poll](https://internals.rust-lang.org/t/poll-pre-rfc-opt-in-per-monomorphization-storage-for-local-statics/24886) independently. Record the observed results and date separately from your recommendation. Explain which choice you favor, why, and one bug it could prevent or build it could break.

| Scenario | Choices in poll order |
| --- | --- |
| 1. Independently loaded plugins | Leave sharing and isolation unspecified · Guarantee private storage per image · Offer an opt-in host registry protocol · Require a process-wide registry and reject incompatible loads |
| 2. Two crates in one executable | Require one counter (`0, 1`) · Allow duplicates (`0, 0`) · Offer separate opt-ins for unique storage and duplicate-tolerant caches |
| 3. Two prebuilt Rust `dylib`s with fixed private cells | Reject the link and name both libraries · Guarantee uniqueness per image only · Require imports from a common provider up front |
| 4. First RFC scope | Select storage only · Also allow generic constant initializers with fixed types · Allow generic types and initializers · Keep current Rust rules |
