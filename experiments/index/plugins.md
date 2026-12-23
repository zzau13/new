# Plugins and host storage

These cases explore independent loads outside the checked Rust graph. Use the [Linux setup](../../README.md#reproduce-the-linux-runs). For ELF details see the [address matrix](../elf-plugin-statics/matrix.csv), [loader trace](../elf-plugin-statics/loader-trace.txt), [symbols](../elf-plugin-statics/symbols.txt) and [linker comparison](../elf-plugin-statics/README.md#gcc-clang-and-four-elf-linkers).

| Topic | Scope | Case | Guide | Log | Run |
| --- | --- | --- | --- | --- | --- |
| dlopen | ELF plugins, dlmopen, STB_GNU_UNIQUE and unloading | [Namespaces](../../docs/technical-notes.md#plugin-loading) | [Loader matrix](../elf-plugin-statics/README.md#how-to-read-the-measurements) | [Results](../elf-plugin-statics/results.txt) | `python3 -B run.py --suite elf-plugin-statics` |
| libloading | Rust host with two LLVM plugins | [Plugin boundary](../../PRE-RFC.md#why-cant-rustc-guarantee-one-cell-across-independent-plugins-at-link-time) | [Host checks](../libloading-llvm/README.md#what-the-host-checks) | [Bindings](../libloading-llvm/results.txt) | `python3 -B run.py --suite libloading-llvm` |
| registry | C++ host, shared registration and concurrent access | [Responsibilities](../../docs/technical-notes.md#what-the-compiler-loader-and-host-each-do) | [Fixed and extensible registries](../generic-static-owner-probe/README.md#what-it-checks) | [Resolver calls](../generic-static-owner-probe/results.txt) | `python3 -B run.py --suite generic-static-owner-probe` |
