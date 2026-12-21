#pragma once
#include <cstdint>

using Word = std::uint64_t;
using Resolve = Word *(*)(unsigned key);
#define API extern "C" __attribute__((visibility("default")))

// Force the code to be inlined so that the measurement concerns the
// binding of the counter itself, even with RTLD_GLOBAL.
template<class T, unsigned N>
__attribute__((always_inline)) inline Word& counter() {
    static Word value = 0;
    return value;
}

static inline Word *local_cell(unsigned key) {
    switch (key) {
        case 0: return &counter<std::uint32_t, 4>();
        case 1: return &counter<float, 4>();
        case 2: return &counter<std::uint32_t, 8>();
        default: return nullptr;
    }
}
API Word *provider_cell(unsigned key);
