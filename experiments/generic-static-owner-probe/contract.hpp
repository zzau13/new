#pragma once
#include <atomic>
#include <cstdint>

// A controlled ABI for this demonstration, shared by host and both plugins.
// The tags stand in for complete compiler-verified identities.
using Word = std::uint64_t;
using Ref = std::atomic_ref<Word>;
static_assert(Ref::is_always_lock_free);
static_assert(alignof(Word) >= Ref::required_alignment);

constexpr Word counter_def = 17;
constexpr Word type_u32 = 1;
constexpr Word type_f32 = 2;
constexpr Word storage_abi = 1;

extern "C" {
    using Resolve = Word* (Word declaration, Word type, Word abi);
    using Bind = int (Resolve*);
    using Address = Word* (Word type);
    using Next = Word (Word type);
}
