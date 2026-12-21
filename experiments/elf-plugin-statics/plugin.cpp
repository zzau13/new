#include "cells.hpp"
#if defined(NEED_STDCXX)
#include <exception>
#endif

#if defined(NEED_LIBC)
#include <unistd.h>
#endif

API unsigned plugin_id() {
#if defined(NEED_LIBC)
    if (::getpid() <= 0) return 999;
#endif
#if defined(NEED_STDCXX)
    if (std::uncaught_exceptions() != 0) return 999;
#endif
    return ID;
}

#if defined(USE_HOST)
static Word *bound[3];
API int bind_slots(Resolve resolve) {
    if (!resolve) return 0;
    Word *p[3] = {resolve(0), resolve(1), resolve(2)};
    for (unsigned i = 0; i < 3; ++i) {
        if (!p[i] || (bound[i] && bound[i] != p[i])) return 0;
        for (unsigned j = 0; j < i; ++j) if (p[j] == p[i]) return 0;
    }
    for (unsigned i = 0; i < 3; ++i) bound[i] = p[i];
    return 1;
}
#endif

static inline Word *address(unsigned key) {
#if defined(USE_HOST)
    return key < 3 ? bound[key] : nullptr;
#elif defined(USE_PROVIDER)
    return provider_cell(key);
#else
    return local_cell(key);
#endif
}
API Word *cell_address(unsigned key) { return address(key); }
API Word increment(unsigned key) {
    auto *p = address(key);
    return p ? __atomic_fetch_add(p, Word{1}, __ATOMIC_RELAXED) : Word(-1);
}
