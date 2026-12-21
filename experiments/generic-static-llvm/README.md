# LLVM IR para un static por especialización

Este paquete modela el código que podría emitir un compilador **después** de determinar la identidad y el propietario de cada celda. El IR de entrada se ha escrito a mano. LLVM 19.1.7 verificó y optimizó los módulos y generó el ensamblador. La característica de Rust sigue siendo una propuesta.

## Lectura rápida

Empieza con `linux-x86_64/local_user.ll` y `linux-x86_64/plugin.ll`. Compara las funciones `increment_u32` en los correspondientes archivos `.s`. Las entradas usan una ABI de prueba compatible con el host en C++. Los nombres son ilustrativos.

```rust
// Sintaxis propuesta para ilustrar la operación en targets de 64 bits.
use std::sync::atomic::{AtomicUsize, Ordering};

fn counter<T>() -> usize {
    #[per_monomorphization]
    static COUNT: AtomicUsize = AtomicUsize::new(0);
    COUNT.fetch_add(1, Ordering::Relaxed).wrapping_add(1)
}
```

Las claves `u32` y `f32` corresponden a dos valores de `T`. El dato almacenado es un entero de 64 bits en ambos casos. `atomicrmw add ... monotonic` devuelve el valor anterior. El `add` que le sigue devuelve el nuevo valor con aritmética modular. No se han usado `nsw` ni `nuw`.

## Variantes

| Entrada | Qué representa |
|---|---|
| `local_owner.ll` | Una unidad de generación de código define las dos celdas mediante símbolos fuertes. |
| `local_user.ll` | Otra unidad de la misma imagen hace referencia a esas definiciones. Se usa `hidden` en ELF y Mach-O y `dso_local` en COFF. |
| `shared_owner.ll` | Una biblioteca compartida proporciona los símbolos de datos. En Windows se usa `dllexport`. |
| `shared_user.ll` | El consumidor importa los datos del proveedor. En Windows se usa `dllimport`. La prueba ELF elige un único proveedor con el mismo SONAME para los dos clientes. |
| `plugin.ll` | Cada plugin conserva dos punteros internos y los enlaza en `bind_slots` antes de publicarse. Puede usar un host de claves cerradas o un host con registro abierto. |

Para cada entrada hay un archivo `.opt.ll` posterior a `default<O2>` y un archivo `.s` con ensamblador PIC. El ensamblador corresponde a la generación de objetos previa al enlace. El enlazador aún podría relajar algunos accesos.

| Target | Acceso local | Datos importados | Puntero instalado |
|---|---|---|---|
| Linux x86-64 | Operando relativo a RIP | `movq` desde GOT | `movq` desde la caché |
| Windows x86-64 | Operando relativo a RIP | `movq` desde `__imp_…` | `movq` desde la caché |
| macOS arm64, Apple M1 | `adrp` y `add` | `adrp` y `ldr` desde GOT | `adrp` y `ldr` desde la caché |

El recuento se refiere a obtener la dirección. La operación atómica sobre el contador existe en los tres casos. La tabla describe estas compilaciones, sin asumir un número fijo de ciclos.

## Cómo interpretar las funciones del plugin

- `bind_slots` acepta un resolvedor del host. Verifica las dos direcciones y rechaza un segundo enlace. El ejemplo presupone instalación serializada, sin reentrada y con publicación sincronizada antes del uso. Los punteros permanecen estables durante todo el acceso de los trabajadores.
- `increment(tag)` conserva la interfaz con selección de tipo y comprobación de puntero del prototipo C++ anterior. `address_of(tag)` sirve para comprobar identidad.
- `increment_u32()` e `increment_f32()` representan las funciones especializadas. **Solo se pueden llamar después de enlazar el plugin correctamente.** La selección se hizo al compilar. El host conserva la memoria y ningún hilo cambia los punteros tras la instalación. Una instalación concurrente requeriría su propio protocolo de publicación.
- Las etiquetas pequeñas son parte de la prueba. En un compilador real habría que verificar la clave completa, la compatibilidad de tipos e inicializadores, el propietario y las relocalizaciones de referencias constantes. La identidad entre bibliotecas independientes que no participan en el protocolo queda fuera de esta prueba.

## Reproducción

Entorno de prueba con Python 3, Linux x86-64, glibc 2.41, GCC y G++ 14.2, GNU binutils 2.44, LLVM 19.1.7 con backends X86 y AArch64. Se puede definir `LIBLLVM` con la ruta de la biblioteca de LLVM 19 si su nombre difiere de `libLLVM.so.19.1`.

```sh
python3 -B build.py
python3 -B test_linux.py
```

El primer comando regenera los archivos optimizados y el ensamblador de los tres targets. El segundo repite la compilación, enlaza y ejecuta las pruebas nativas en Linux. Requiere `gcc`, `g++` y `objcopy`. Los objetos y ejecutables se crean en una carpeta temporal. Los resultados comprobados están en `results.txt`.

Las pruebas comparan direcciones, independencia de claves, aritmética modular y rechazo del doble propietario en el mismo enlace. Se ejecuta también la interfaz con etiqueta desde el host C++ con dos módulos y dos hilos, primero con carga ordinaria y después con dos espacios de nombres de glibc. Los resultados archivados para Windows y macOS corresponden a generación de código. La CI ejecuta además `python -B test_native.py` en Windows x64 y macOS arm64. Esta prueba usa Clang y el enlazador nativo para cargar y comprobar las bibliotecas de cada plataforma. No se ha implementado una modificación de rustc.

## Referencias

- [LLVM 19 LangRef, atomicrmw](https://releases.llvm.org/19.1.0/docs/LangRef.html#atomicrmw-instruction)
- [LLVM 19 LangRef, clases de almacenamiento DLL](https://releases.llvm.org/19.1.0/docs/LangRef.html#dll-storage-classes)
- [LLVM, instrucciones atómicas](https://llvm.org/docs/Atomics.html)
- [Rust Reference, statics en ámbitos genéricos](https://doc.rust-lang.org/reference/items/static-items.html#statics--generics)
