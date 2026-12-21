"""Reproduce the ELF diamond on Linux with Python 3 and GCC."""
from pathlib import Path
import os
import platform
import subprocess as sp
import tempfile

os.environ['LC_ALL'] = 'C'
src = Path(__file__).resolve().parent


def capture(*cmd):
    return sp.check_output(cmd, text=True).strip()


def trial(path, mode, lto, reverse):
    flags = ['g++', '-std=c++17', '-O2', '-fPIC', '-fvisibility=hidden',
             '-Wall', '-Wextra', '-Werror']
    if lto:
        flags.append('-flto')
    if mode == 'provider':
        flags.append('-DSHARED_PROVIDER')
    if mode == 'private':
        flags.append('-DEXPECT_PRIVATE')
    rpath = ['-L.', '-Wl,-rpath,$ORIGIN', '-Wl,-z,defs']

    def build(*args):
        sp.run([*flags, *args], cwd=path, check=True)

    def lib(name, *args):
        so = 'lib' + name + '.so'
        build('-shared', '-Wl,-soname,' + so, '-o', so, *args, *rpath)

    # Build two separate translation units in every configuration.
    for side in ['left', 'right']:
        extra = ['-DFIRST'] if side == 'left' else []
        build('-c', src/'client.cpp', *extra, '-o', side + '.o')
    sides = ['right', 'left'] if reverse else ['left', 'right']
    if mode == 'single':
        lib('both', src/'common.cpp', *(side + '.o' for side in sides))
        deps = ['-lboth']
    else:
        lib('common', src/'common.cpp')
        for side in sides:
            lib(side, side + '.o', '-lcommon')
            entries = capture('readelf', '-d', path/('lib' + side + '.so'))
            if 'Shared library: [libcommon.so]' not in entries:
                raise RuntimeError('missing shared dependency')
        deps = ['-l' + side for side in sides]
    build(src/'main.cpp', '-o', 'check', *rpath, *deps)
    return capture(path/'check')


if __name__ == '__main__':
    print(platform.system(), platform.machine(), platform.libc_ver())
    print(capture('g++', '--version').splitlines()[0])
    print(capture('ld', '--version').splitlines()[0])
    for mode in ('single', 'private', 'provider'):
        for lto in (False, True):
            for reverse in (False, True):
                with tempfile.TemporaryDirectory() as work:
                    out = trial(Path(work), mode, lto, reverse)
                    print(f'PASS {mode:8} LTO={int(lto)} reverse={int(reverse)} {out}', flush=True)
