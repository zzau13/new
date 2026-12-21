# Pruebas de identidad de un static entre bibliotecas

Ejecuta `python3 -B check.py` en Linux x86-64 con Python 3, GCC, glibc y LLVM 19. Puede definirse `LIBLLVM` con la ruta de la biblioteca de LLVM 19. Las pruebas usan directorios temporales. En `results.txt` se incluye la salida obtenida con LLVM 19.1.7 y glibc 2.41.

## Qué se comprueba

1. Dos bibliotecas usan una misma función de enlace del modelo LLVM y etiquetas iguales. Cuando los dos resolvedores apuntan a un único propietario, las dos direcciones coinciden y los incrementos devuelven 1 y 2.
2. Si los resolvedores tienen almacenamiento independiente, ambos enlaces locales aceptan sus punteros. Cada módulo devuelve 1. Es un contraejemplo a la unicidad incondicional y una violación deliberada del supuesto de propietario común. Un host que conoce ambos registros podría rechazar el conflicto antes de publicar los módulos.
3. En ELF, `shared_user.ll` contiene una referencia inicializada con la dirección de un contador exportado. El cargador puede resolver la dirección. La referencia y el acceso ordinario observan la misma mutación.
4. `rejected.ll` contiene deliberadamente un inicializador inválido. LLVM rechaza un intento de ejecutar un `load` dentro de una constante. El caso dinámico requeriría otra representación o una fase de instalación explícita. Esta prueba descarta esa traducción concreta, sin excluir otros diseños.

Se reutilizan los módulos del modelo LLVM para el pre-RFC. La identidad de la declaración, los tipos y la ABI se representan mediante etiquetas de prueba. El código demuestra la diferencia entre almacenamiento coordinado y separado. No ejecuta la característica hipotética de Rust, ni prueba la descarga de módulos con referencias activas.

- [Rust Reference sobre la identidad de las referencias a un static](https://doc.rust-lang.org/reference/items/static-items.html)
- [LLVM 19 LangRef sobre expresiones constantes](https://releases.llvm.org/19.1.0/docs/LangRef.html#constant-expressions)
