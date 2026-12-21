#pragma once
#include <atomic>
#include <cstdint>

using Counter = std::atomic<unsigned>;
using Word = std::uint32_t;
#define API __attribute__((visibility("default")))

// The class and the value are deliberately unused in the body.
// The inline function has external linkage, hidden outside its own ELF image.
template<class T, unsigned N>
__attribute__((visibility("hidden"))) inline Counter& cell() {
    static Counter count{0};
    return count;
}

API Counter& ordinary();
API Counter& owned_4();
API Counter& owned_float();
API Counter& owned_8();
