#include "cell.hpp"
#include <cstdio>
#include <cstdlib>

extern "C" Counter* left(unsigned);
extern "C" Counter* right(unsigned);

static void require(bool valid) {
    if (!valid) std::abort();
}

int main() {
#ifdef EXPECT_PRIVATE
    constexpr bool shared = false;
#else
    constexpr bool shared = true;
#endif
    const char* labels[] = {"ordinary", "u32_4", "float_4", "u32_8"};
    for (unsigned i = 0; i != 4; ++i) {
        auto* a = left(i);
        auto* b = right(i);
        const bool same = i == 0 || shared;
        require(a == left(i) && b == right(i));
        require((a == b) == same);
        for (unsigned j = 0; j < i; ++j) {
            require(a != left(j) && a != right(j));
            require(b != left(j) && b != right(j));
        }
        const auto first = a->fetch_add(1, std::memory_order_relaxed);
        const auto second = b->fetch_add(1, std::memory_order_relaxed);
        require(first == 0 && second == (same ? 1u : 0u));
        std::printf(" %s=%u,%u", labels[i], first, second);
    }
    std::puts("");
}
