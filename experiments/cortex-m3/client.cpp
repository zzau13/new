// Build twice. Each translation unit instantiates the same three keys.
using Word = unsigned;
static_assert(sizeof(Word) == 4 && __atomic_always_lock_free(4, nullptr));

template<class T, Word N>
inline Word* cell() {
    static Word value = 0;
    return &value;
}

#ifdef FIRST
#define ENTRY left
using Key = unsigned;
constexpr Word width = 4;
extern "C" Word increment(Word* p) {
    return __atomic_fetch_add(p, 1u, __ATOMIC_RELAXED);
}
#else
#define ENTRY right
using Key = Word;
constexpr Word width = 2 + 2;
#endif

extern "C" Word* ENTRY(Word id) {
    if (id == 0) return cell<Key, width>();
    if (id == 1) return cell<float, width>();
    return cell<Key, 8>();
}
