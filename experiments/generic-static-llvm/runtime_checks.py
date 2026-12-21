"""Runtime checks shared by the ELF, Mach-O and PE/COFF drivers."""
import ctypes as C
from types import SimpleNamespace

ENTRY_POINTS = ("address_u32", "increment_u32", "address_f32", "increment_f32")
Word = C.c_uint64
Resolver = C.CFUNCTYPE(C.c_void_p, Word, Word, Word)


def check(test, why):
    if not test:
        raise RuntimeError(why)


def load(path):
    dll = C.CDLL(str(path), mode=C.RTLD_LOCAL)
    for typ in ("u32", "f32"):
        for name, result in (("address_", C.c_void_p), ("increment_", Word)):
            fn = getattr(dll, name + typ)
            fn.argtypes, fn.restype = [], result
    return dll


def compare(name, a, b):
    check(a.address_u32() == b.address_u32(), "different u32 cells")
    check(a.address_f32() == b.address_f32(), "different f32 cells")
    check(a.address_u32() != a.address_f32(), "colliding cells")
    results = a.increment_u32(), b.increment_u32(), a.increment_f32()
    check(results == (1, 2, 1), f"counter mismatch {results}")
    # Quiescent, single-threaded overflow check on the cell's actual address.
    Word.from_address(a.address_u32()).value = (1 << 64) - 1
    check(b.increment_u32() == 0, "wraparound failed")
    print(f"PASS {name} same addresses per key, distinct keys, counts 1/2/1, wraparound")


def check_local(path):
    lib = load(path)
    lib2 = SimpleNamespace()
    for name in ENTRY_POINTS:
        fn = getattr(lib, "b_" + name)
        fn.argtypes, fn.restype = [], getattr(lib, name).restype
        setattr(lib2, name, fn)
    compare("local owner + two users", lib, lib2)


def check_shared(paths):
    a, b = map(load, paths)
    check(a._handle != b._handle, "shared clients were not separate")
    compare("two clients + shared owner", a, b)


def check_plugins(paths):
    cells = {1: Word(), 2: Word()}
    resolutions = []
    @Resolver
    def resolve(decl, typ, abi):
        resolutions.append((decl, typ, abi))
        if (decl, abi) == (17, 1) and typ in cells:
            return C.addressof(cells[typ])
        return None

    a, b = map(load, paths)
    check(a._handle != b._handle, "plugins were not separate")
    for dll in (a, b):
        dll.bind_slots.argtypes = [Resolver]
        dll.bind_slots.restype = C.c_int
        check(dll.bind_slots(resolve) == 1, "initialization failed")
        check(dll.bind_slots(resolve) == 0, "rebinding should fail")
        check(dll.address_u32() == C.addressof(cells[1]), "plugin owner mismatch")
    compare("two plugins + host", a, b)
    check(resolutions == [(17,1,1),(17,2,1)]*2, "wrong resolver count or key")
    print("PASS plugin specialization: four setup lookups, no further lookups")
