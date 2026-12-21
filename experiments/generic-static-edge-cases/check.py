"""Exercise counter and address identity. Run with Python 3 on Linux x86-64."""
import ctypes as C
from pathlib import Path
import shutil
import subprocess as sp
import tempfile
import build

platform = 'linux-x86_64'
build.TARGETS = [t for t in build.TARGETS if t[0] == platform]
build.MODULES = ('shared_owner', 'shared_user', 'plugin')
Word, Ptr = C.c_uint64, C.c_void_p
Resolve = C.CFUNCTYPE(Ptr, Word, Word, Word)


def check(test, why):
    if not test:
        raise RuntimeError(why)


def link(path, *args):
    sp.run(['gcc', '-shared', '-Wl,-z,defs', '-o', path, *args], check=True)
    return path


def plugin(path, obj, cells):
    library = C.CDLL(str(link(path, obj)), mode=C.RTLD_LOCAL)

    @Resolve
    def resolve(decl, tag, abi):
        if (decl, abi) == (17, 1) and tag in cells:
            return C.addressof(cells[tag])
        return None

    library.bind_slots.argtypes = [Resolve]
    library.bind_slots.restype = C.c_int
    check(library.bind_slots(resolve) == 1, "initialization failed")
    library.address_u32.restype = Ptr
    library.increment_u32.restype = Word
    return library


def registration_test(root, obj, one_owner):
    left = {1: Word(), 2: Word()}
    right = left if one_owner else {1: Word(), 2: Word()}
    a = plugin(root/f'A_{one_owner}.so', obj, left)
    b = plugin(root/f'B_{one_owner}.so', obj, right)
    check(a._handle != b._handle, 'need two different libraries')
    same = a.address_u32() == b.address_u32()
    # Observe the two results even in the deliberately split case.
    # A host enforcing uniqueness would instead reject that binding first.
    counts = a.increment_u32(), b.increment_u32()
    check((same, counts) == (one_owner, (1, 2) if one_owner else (1, 1)), 'unexpected state')
    print(f'one_owner={one_owner} same_address={same} results={counts}')


def run(root):
    build.ROOT = root
    folder = root/platform
    shutil.copytree(Path(__file__).resolve().parent/platform, folder)
    objects = root/'objects'
    objects.mkdir()
    build.build(objects)
    obj = objects/platform
    registration_test(root, obj/'plugin.o', True)
    registration_test(root, obj/'plugin.o', False)

    # REF is a data relocation to the counter symbol. Read the stored pointer.
    link(root/'libcounter.so', obj/'shared_owner.o', '-Wl,-soname,libcounter.so')
    path = link(root/'ref.so', obj/'shared_user.o', '-L'+str(root),
                '-lcounter', '-Wl,-rpath,$ORIGIN')
    client = C.CDLL(str(path), mode=C.RTLD_LOCAL)
    client.address_u32.restype = Ptr
    client.increment_u32.restype = Word
    ref = Ptr.in_dll(client,'REF').value
    check(ref is not None and ref == client.address_u32(), 'wrong data relocation')
    check(client.increment_u32() == 1 and Word.from_address(ref).value == 1, 'wrong alias')
    print('ELF data relocation: REF == &COUNT_u32, observed value 1')

    # Negative test. A runtime load cannot serve as an LLVM constant initializer.
    build.MODULES = ('rejected',)
    bad = root/'negative'
    bad.mkdir()
    try:
        build.build(bad)
    except RuntimeError as err:
        check('rejected.ll' in str(err) and 'error:' in str(err), 'unexpected error')
        print('Expected LLVM rejection:', str(err).strip())
    else:
        raise RuntimeError('unexpectedly accepted a load in a constant initializer')


if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp))
