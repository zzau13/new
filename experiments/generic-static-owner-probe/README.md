# Una celda por especialización entre bibliotecas dinámicas

Esta prueba separa las direcciones que guarda cada plugin del almacenamiento que comparten. El ejecutable crea y conserva los contadores. Dos plugins independientes solicitan las mismas claves en orden inverso. Cada plugin guarda solo punteros locales y obtiene la dirección de cada contador antes de iniciar los hilos.

El experimento utiliza C++20 y funciones con enlace C para comprobar la coordinación entre módulos. La sintaxis de Rust propuesta y la identidad de tipos que tendría que calcular `rustc` quedan fuera de la prueba.

## Cómo ejecutarla

Ejecuta desde esta carpeta con Python 3 y un compilador C++20 que implemente `std::atomic_ref<uint64_t>` sin bloqueos.

```sh
python3 run.py
```

En Windows se ha previsto `py run.py` desde una consola de desarrollo x64 de MSVC. El script usa `c++` en Linux y macOS y `cl` en Windows. Puedes elegir otro ejecutable compatible mediante `CXX`. Compila en un directorio temporal y lo elimina al terminar. La CI ejecuta ambas variantes en Linux, macOS y Windows. Los registros originales corresponden a Linux.

## Qué comprueba

| Variante | Propietario y resolución |
|---|---|
| `closed` | El ejecutable contiene dos contadores estáticos preasignados. Rechaza una clave desconocida. |
| `open` | El ejecutable arranca con un mapa vacío. Para esta declaración y ABI, reserva una celda al recibir por primera vez cada etiqueta de especialización. Los nodos mantienen direcciones estables. |

Ambos modos ejecutan los mismos plugins. El ejecutable instala un plugin cada vez. Llama a `bind_slots` después de cargar la biblioteca y antes de publicar sus funciones a los hilos. Cada plugin valida ambos punteros antes de guardarlos y rechaza la reasignación. La prueba incluye un intento fallido con una ABI incorrecta. La variante abierta puede conservar celdas que se hayan reservado antes de detectar un fallo.

1. Los dos plugins devuelven exactamente la dirección del propietario para cada clave. Las claves `u32` y `f32` identifican especializaciones distintas. En ambos casos el dato almacenado es un contador entero de 64 bits.
2. El plugin A incrementa el primer contador y obtiene 1. El plugin B obtiene 2. El segundo contador avanza por separado hasta 1.
3. Dos hilos ejecutan 100 000 incrementos cada uno sobre el primer contador. Al terminar, los valores deben ser 200 002 y 1. El número de consultas adicionales al resolvedor debe ser cero.
4. Después de cerrar los manejadores de los plugins, el ejecutable vuelve a comprobar ambos valores.

En Linux con glibc se repite el ensayo cargando cada plugin en un espacio de nombres distinto con [dlmopen](https://man7.org/linux/man-pages/man3/dlmopen.3.html). La segunda ejecución comprueba con `dlinfo` que los dos identificadores son diferentes. En las demás plataformas la columna de espacios de nombres queda a cero por convención.

## Límites de la prueba

- Los módulos cooperan y confían en un único ejecutable. El contrato de ejemplo usa etiquetas acordadas para una sola declaración y un tipo de almacenamiento conocido. Un compilador tendría que verificar la identidad completa de la declaración, los argumentos normalizados, la ABI y el inicializador.
- La selección del tipo en la función de prueba permite examinar ambos contadores por la misma interfaz. El valor `hot_resolutions=0` mide llamadas al resolvedor. El acceso sigue utilizando un puntero.
- El mapa abierto cubre contadores con inicialización a cero. No cubre valores arbitrarios de Rust, referencias en inicializadores constantes, relocalizaciones entre datos, constructores anteriores a la instalación, ni descarga de módulos cuyo código siga siendo necesario.
- El host serializa las instalaciones antes de iniciar los trabajadores. Habría que definir sincronización y tratamiento de errores adicionales para permitir altas y bajas simultáneas.
- Cerrar un manejador no demuestra que el cargador haya retirado el módulo de memoria. El propietario mantiene el almacenamiento hasta que termina el programa.

## Referencias

- [Restricciones de enlace en Rust](https://doc.rust-lang.org/reference/linkage.html)
- [Monomorfizaciones exportadas por dependencias](https://doc.rust-lang.org/nightly/nightly-rustc/rustc_middle/ty/instance/struct.Instance.html#method.upstream_monomorphization)
- [Identidad de un static en Rust](https://doc.rust-lang.org/reference/items/static-items.html)
- [Debate sobre deduplicar y guardar direcciones en Rust Internals](https://internals.rust-lang.org/t/generic-statics-within-generic-functions/24575/17)
