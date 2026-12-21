#include "cell.hpp"

Counter& ordinary() {
    static Counter one{0};
    return one;
}

#ifdef SHARED_PROVIDER
Counter& owned_4() { return cell<Word, 4>(); }
Counter& owned_float() { return cell<float, 4>(); }
Counter& owned_8() { return cell<Word, 8>(); }
#endif
