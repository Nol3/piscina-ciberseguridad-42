# Reverse me — notas de fondo

## 1. Reversing: qué es y para qué sirve

**Ingeniería inversa** de software = entender un programa sin su código
fuente: leer sus binarios. Usos legítimos: auditar malware, buscar
vulnerabilidades, recuperar formatos perdidos, comprobar software de terceros;
también resolver crackmes/CTFs como este.

Flujo típico:

1. **Identificar** el binario (`file`, `readelf -h`).
2. **Buscar cadenas** (`strings`, `objdump -s -j .rodata`).
3. **Imágenes preliminares** (`objdump -d`, `nm`; en 64 bits, `objdump -d -M intel`).
4. **Ejecución con depuración** (`gdb`, `ltrace`, `strace`) para confirmar
   qué se compara con qué.
5. **Reconstruir la lógica** en C (`source.c`) y **probar**.
6. **Parchear** (opcional) para cambiar el comportamiento.

## 2. Base de x86 que sale en estos ejercicios

| Concepto | Qué significa |
|---|---|
| `eax`/`rax` | registro acumulador y de retorno de funciones |
| `ebp`/`rbp` + desplazamiento | acceso a variables locales en la pila |
| `[ebp-0x40]` | primera variable local del `main` (aquí, `value`) |
| `lea` | carga **dirección efectiva**, no el contenido |
| `movsx` | mueve con extensión de signo (byte → 32/64 bits) |
| `cmp a,b` | resta interna; pone flags (ZF si a==b) |
| `je/jne` | salto si igual → `je`; si distinto → `jne` |
| `call <strcmp@plt>` | llama a `strcmp`; devuelve 0 si son iguales |
| `call <__isoc99_scanf@plt>` | `scanf` moderno de glibc |
| `atoi` | ASCII → int; ignora los ceros a la izquierda |
| `call exit@plt` | termina el proceso con el código dado |
| `ret` | vuelve al llamador |

### Convención de llamadas (cdecl 32-bit / SysV 64-bit)

- **32-bit**: los argumentos pasan en la **pila**; se ve en el patrón
  `mov [esp], arg1` / `mov [esp+4], arg2` antes del `call`.
- **64-bit (SysV)**: `rdi`, `rsi`, `rdx`, `rcx`, `r8`, `r9`; los primeros
  argumentos de `scanf` van en `rdi` (formato) y `rsi` (buffer).

### PIE y ASLR

- **ASLR**: el sistema carga los ejecutables y librerías en direcciones
  aleatorias en cada ejecución.
- **PIE** hace que el binario pueda cargarse en cualquier dirección; las
  llamadas internas usan desplazamientos relativos (`call 11c0 <main>`).
- En `gdb`, `b main` funciona siempre; las direcciones `0x12xx` del `objdump`
  son `offset` dentro del binario. Para hallar el **offset de fichero**:
  `readelf -l`.

## 3. `.rodata` y `.data`

- **`.rodata`** = read-only data: cadenas y constantes. Es lo primero que se
  lee en un crackme (`strings -a` o `objdump -s -j .rodata`).
- **`.data`** = variables inicializadas y modificables.
- **`.bss`** = espacio reservado, inicializado a 0.
- A veces las cadenas están **cifradas o las construye el código** (xor byte
  a byte). Si `strings` no da nada útil, se busca en el desensamblado
  (`xor` sobre el buffer, `lea` + bucles).

## 4. Funciones «no» y «sí»

En este tipo de retos el compilador duplica el final del `if`:
`if (ok) { printf("Good job."); return 0; } else { printf("Nope."); exit(1); }`.
A veces se factoriza en funciones `ok()`/`no()` (nivel 2), a veces en
funciones con nombres engañosos (nivel 3: `___syscall_malloc`).

**Consejo:** identifica primero **qué función imprime "Nope."**; a partir de
ahí, todo `call` a esa función es una comprobación que falla.

## 5. Parches: cómo se modifica un ejecutable

- Un parche básico es un **cambio de bytes** en el fichero. Requisitos:
  1. localizar la instrucción (desensamblado),
  2. calcular su **offset de fichero** (`readelf -l`),
  3. sustituir por otros bytes que ocupen lo mismo (o se rellene con NOP `0x90`),
  4. escribir una copia, no el original.
- **NOP** = `0x90`. Cambiar un salto condicional `0f 85` (jne rel32, 6 bytes)
  por seis NOP = «nunca saltes» → sigue el flujo bueno.
- **`jmp rel32`** = `e9` + `rel32` little-endian de 4 bytes; se puede
  redirigir una función entera al prólogo de otra.
- **`jmp rel8`** = `eb` + 1 byte; solo si el destino está a ±127 bytes.
- **`LD_PRELOAD`** intercepta símbolos de librerías al vuelo; en este subject
  está **prohibido** porque no modificas el programa, sino su entorno.

## 6. Ética y alcance

- Solo se reversa lo que el subject te da (los 3 binarios del intra) o
  malware de muestra en un entorno de análisis.
- Nunca sobre software propietario ajeno sin permiso.
- El `source.c` que se entrega es una reproducción **de la lógica**; no se
  copia código de ningún writeup.

## 7. Glosario

- **Crackme**: programa pensado para ser reversado; ganas cuando metes la
  contraseña correcta.
- **BuildID**: hash que identifica una compilación concreta de un binario.
- **NOP**: instrucción que no hace nada.
- **rel32**: desplazamiento relativo con signo de 32 bits.
- **PIE**: ejecutable independiente de posición.
- **ASLR**: aleatorización del espacio de direcciones.
- **plt**: *procedure linkage table*; la llamada a una función de libc pasa
  por ahí (`<strcmp@plt>`).
- **gdb**: depurador de GNU (`b` break, `r` run, `x/s` examinar string,
  `disas` desensamblar, `info registers`).
- **ltrace/strace**: rastrean llamadas a librerías / al sistema.
