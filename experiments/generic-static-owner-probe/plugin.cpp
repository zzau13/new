#include "contract.hpp"
#if defined(_WIN32)
#  define API extern "C" __declspec(dllexport)
#else
#  define API extern "C" __attribute__((visibility("default")))
#endif

// Local pointers only. The host calls bind_slots once, before publishing
// the plugin to any worker. No writes after publication.
namespace {
    Word* integers = nullptr;
    Word* floats = nullptr;
    Word* slot(Word type) {
        return type == type_u32 ? integers : type == type_f32 ? floats : nullptr;
    }
}

API int bind_slots(Resolve* resolve) {
    if (!resolve || integers || floats) return 0;
#if REVERSE_ORDER
    auto* f = resolve(counter_def, type_f32, storage_abi);
    auto* i = resolve(counter_def, type_u32, storage_abi);
#else
    auto* i = resolve(counter_def, type_u32, storage_abi);
    auto* f = resolve(counter_def, type_f32, storage_abi);
#endif
    if (!i || !f || i == f) return 0;
    integers = i;
    floats = f;
    return 1;
}

API Word* address_of(Word type) {
    return slot(type);
}

API Word increment(Word type) {
    Word* ptr = slot(type);
    if (!ptr) return 0;
    return Ref(*ptr).fetch_add(1, std::memory_order_relaxed) + 1;
}
