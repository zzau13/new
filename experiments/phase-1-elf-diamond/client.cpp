#include "cell.hpp"

#ifdef FIRST
#define ENTRY left
using T = std::uint32_t;
constexpr unsigned n = 4;
#else
#define ENTRY right
using T = Word;
constexpr unsigned n = 2 + 2;
#endif

// The two client translation units provide different entry points.
extern "C" API Counter* ENTRY(unsigned which) {
    if (which == 0) return &ordinary();
#ifdef SHARED_PROVIDER
    if (which == 1) return &owned_4();
    if (which == 2) return &owned_float();
    return &owned_8();
#else
    if (which == 1) return &cell<T, n>();
    if (which == 2) return &cell<float, n>();
    return &cell<T, 8>();
#endif
}
