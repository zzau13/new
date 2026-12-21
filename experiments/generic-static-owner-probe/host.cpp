#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include "contract.hpp"
#include <cstdio>
#include <cstdlib>
#include <thread>
#if OPEN_MANIFEST
#  include <map>
#endif
#if defined(_WIN32)
#  include <windows.h>
using Handle = HMODULE;
#else
#  include <dlfcn.h>
#  if defined(__GLIBC__)
#    include <link.h>
#  endif
using Handle = void*;
#endif

namespace {
    // The host serializes installation. Only the executable provides cells.
#if OPEN_MANIFEST
    // Nodes stay put. Nothing is erased for the lifetime of the program.
    std::map<Word, Word> cells;
#else
    constinit Word storage_i = 0;
    constinit Word storage_f = 0;
#endif
    unsigned resolutions = 0;

    void require(bool test, const char* message) {
        if (!test) {
            std::fprintf(stderr, "FAILED %s\n", message);
            std::exit(1);
        }
    }
}

extern "C" Word* resolve(Word declaration, Word type, Word abi) {
    ++resolutions; // called serially during installation
    if (declaration != counter_def || abi != storage_abi) return nullptr;
#if OPEN_MANIFEST
    // Only one declaration and one storage ABI are accepted. Any nonzero
    // specialization tag can be introduced by a plugin at install time.
    if (!type) return nullptr;
    try {
        return &cells.try_emplace(type, 0).first->second;
    } catch (...) {
        return nullptr;
    }
#else
    return type == type_u32 ? &storage_i : type == type_f32 ? &storage_f : nullptr;
#endif
}

extern "C" Word* incompatible(Word declaration, Word type, Word abi) {
    return resolve(declaration, type, type == type_f32 ? abi + 1 : abi);
}

struct Plugin {
    Handle h{};
    Bind* bind{};
    Address* address{};
    Next* next{};
    long ns = 0;

    template<class T> T* symbol(const char* name) {
#if defined(_WIN32)
        auto p = GetProcAddress(h, name);
#else
        auto p = dlsym(h, name);
#endif
        require(p != nullptr, name);
        return reinterpret_cast<T*>(p);
    }

    Plugin(const char* file, bool separate) {
#if defined(_WIN32)
        require(!separate, "isolated namespaces require glibc");
        h = LoadLibraryA(file);
#else
#  if defined(__GLIBC__)
        h = separate ? dlmopen(LM_ID_NEWLM, file, RTLD_NOW | RTLD_LOCAL)
                     : dlopen(file, RTLD_NOW | RTLD_LOCAL);
        if (h) {
            Lmid_t id{};
            require(dlinfo(h, RTLD_DI_LMID, &id) == 0, "dlinfo");
            ns = static_cast<long>(id);
        }
#  else
        require(!separate, "isolated namespaces require glibc");
        h = dlopen(file, RTLD_NOW | RTLD_LOCAL);
#  endif
        if (!h) std::fprintf(stderr, "%s\n", dlerror());
#endif
        require(h != nullptr, file);
        bind = symbol<Bind>("bind_slots");
        address = symbol<Address>("address_of");
        next = symbol<Next>("increment");
    }
    Plugin(const Plugin&) = delete;
    Plugin& operator=(const Plugin&) = delete;
    ~Plugin() {
#if defined(_WIN32)
        require(FreeLibrary(h) != 0, "FreeLibrary");
#else
        require(dlclose(h) == 0, "dlclose");
#endif
    }
};

int main(int argc, char** argv) {
    require(argc == 3 || argc == 4, "usage: host <plugin-A> <plugin-B> [isolated]");
    const bool separate = argc == 4;
#if OPEN_MANIFEST
    require(cells.empty(), "empty registry before installation");
#else
    require(resolve(counter_def, 999, storage_abi) == nullptr, "reject unlisted key");
#endif
    require(resolve(counter_def + 1, type_u32, storage_abi) == nullptr, "unknown declaration");
    constexpr unsigned n = 100000;
    Word* count_i = nullptr;
    Word* count_f = nullptr;
    {
        Plugin a(argv[1], separate), b(argv[2], separate);
        require(a.h != b.h, "two different modules");
        if (separate) require(a.ns != b.ns && a.ns && b.ns, "two new namespaces");
        require(!a.bind(incompatible) && !a.address(type_u32), "reject incompatible ABI atomically");
        require(a.bind(resolve) && b.bind(resolve), "installation");
        require(!b.bind(resolve), "prevent rebinding");
#if OPEN_MANIFEST
        require(cells.size() == 2, "one allocation per distinct key");
        count_i = &cells.at(type_u32);
        count_f = &cells.at(type_f32);
#else
        count_i = &storage_i;
        count_f = &storage_f;
#endif
        const auto initial = resolutions;
        require(a.address(type_u32) == count_i && b.address(type_u32) == count_i, "same u32 cell");
        require(a.address(type_f32) == count_f && b.address(type_f32) == count_f, "same f32 cell");
        require(count_i != count_f, "different keys");
        require(a.next(type_u32) == 1 && b.next(type_u32) == 2, "shared state");
        require(b.next(type_f32) == 1, "independent second key");
        auto work = [](Next* next) {
            for (unsigned j = 0; j < n; ++j) next(type_u32);
        };
        std::thread first(work, a.next);
        std::thread second(work, b.next);
        first.join();
        second.join();
        require(*count_i == 2 + 2*n && *count_f == 1, "exact totals");
        require(resolutions == initial, "no resolution during increments");
        std::printf("PASS namespaces=%ld,%ld u32=%llu f32=%llu hot_resolutions=%u\n",
            a.ns, b.ns, static_cast<unsigned long long>(*count_i),
            static_cast<unsigned long long>(*count_f), resolutions - initial);
    }
    require(*count_i == 2 + 2*n && *count_f == 1, "host state after releasing module handles");
}
