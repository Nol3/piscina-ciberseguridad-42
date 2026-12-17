# Reverse me · Piscina de Ciberseguridad 42

> **Módulo 4 de 8 · Reversing de binarios · C · Python · 16/16 checks OK**
>
> - **Qué hace:** resuelve tres binarios ELF (x86 y x86-64) con su `password` y su `source.c`, y los parchea en el bonus.
> - **Stack:** `objdump`, `readelf`, `nm`, `gcc`; `bonus/patch.py` (Python puro) con verificación de BuildID y bytes originales.
> - **Puntos de interés:** PIE, `.rodata`, `atoi` por bloques de 3, funciones señuelo, `rel32` del `jmp`, parches sin `LD_PRELOAD`.
> - **Verificado:** 16/16 en WSL Ubuntu (gcc 13): original, `source.c` y los tres parcheados.

Tres binarios del intra (ELF x86 de 32 y 64 bits), resueltos a mano con
`objdump`/`gdb`, con su contraseña y su `source.c` equivalente. Bonus: parche
de los tres para que acepten cualquier contraseña, sin `LD_PRELOAD`.

```
level1/password   __stack_check                 (strcmp contra una constante)
level1/source.c   reproducción en C
level2/password   00101108097098101114101        (bloques de 3 -> atoi -> chars)
level2/source.c
level3/password   42042042042042042042042        (prefijo 42 + 7 bloques "042")
level3/source.c
bonus/patch.py    parchea los 3 ELF (BuildID + bytes verificados)
bonus/README.md   explicación de cada parche
tests/verify.sh   compila, valida passwords y prueba los parches
docs/             contrato, guía de estudio, defensa, notas
```

## Uso

```bash
# En Linux/WSL, con gcc y los binarios del intra en ORIG:
make test
ORIG=/ruta/a/reverseme make test

# Bonus:
make patch
printf 'x\n' | ./patched/level1/level1     # Good job.
```

Los binarios originales **no se incluyen en el repo** (el subject pide la
contraseña y el `source.c`, no los binarios). Pásalos con
`ORIG=/ruta/a/reverseme make test`; sin `ORIG`, los tests buscan un clon de
referencia del subject en la ruta que trae el Makefile por defecto.

## Verificado (WSL Ubuntu, gcc 13)

| Nivel | Password | Original | `source.c` | Mala password |
|---|---|---|---|---|
| level1 | `__stack_check` | Good job | Good job | Nope |
| level2 | `00101108097098101114101` | Good job | Good job | Nope |
| level3 | `42042042042042042042042` | Good job | Good job | Nope |

Bonus: `patch.py` aplica los 3 parches y los 3 binarios parcheados aceptan
cualquier contraseña (`tests/verify.sh` lo comprueba).

## Las ideas que te van a preguntar

1. **`strings` y `objdump -s -j .rodata`** enseñan los literales: en level1 la
   password está literalmente en `.rodata` (`__stack_check`); en level2, el
   veredicto `"delabere"` pero la clave se construye con bloques de 3 dígitos.
2. **Level2** comprueba `value[0] == '0'` y `value[1] == '0'`, pone
   `result[0] = 'd'` y luego `atoi` de cada bloque de 3 caracteres desde el
   índice 2. Para llegar a `delabere`: `101 108 097 098 101 114 101`
   (`e l a b e r e`).
3. **Level3** está ofuscado con funciones señuelo (`nice`, `try`, `but`,
   `this`, `it`, `not`, `that`, `easy`) y dos funciones gemelas
   `___syscall_malloc` (Nope+exit) y `____syscall_malloc` (Good job). La
   lógica útil: exige `4` y `2` como dos primeros caracteres y construye
   `"********"` con `atoi` de bloques de 3; `042` → 42 → `'*'`.
4. **El bonus** va por parche de bytes en el propio ELF (BuildID y bytes
   originales comprobados), no por `LD_PRELOAD` (prohibido por el subject).

## Documentación

- [`docs/00_EMPEZAR_AQUI.md`](docs/00_EMPEZAR_AQUI.md)
- [`docs/01_EL_SUBJECT.md`](docs/01_EL_SUBJECT.md)
- [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md)
- [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md)
- [`docs/NOTAS.md`](docs/NOTAS.md)

## Notas de seguridad y ética

`bonus/patch.py` solo modifica copias de los binarios del subject. No uses
estas técnicas sobre programas ajenos.

## Aprendizajes clave

- `strings` y `objdump -s -j .rodata` resuelven el nivel 1 sin ejecutar el binario.
- En PIE la dirección virtual no es el offset de fichero: se calcula con `readelf -l` (`file_off = vaddr − vaddr_seg + off_seg`).
- Las contraseñas de los niveles 2 y 3 no están en claro: se construyen con `atoi` de bloques de 3 caracteres.
- `jmp rel32` = `e9` + `dst − (src + 5)`; NOP (`90`) anula un salto condicional sin cambiar el tamaño.
- Parchear exige comprobar BuildID y bytes originales antes de escribir: así nunca tocas el binario equivocado.


## Punto final — aprendizaje

El proyecto se cierra con [`docs/04_APRENDIZAJE.md`](docs/04_APRENDIZAJE.md):
checklist de lo que tienes que saber hacer, autoexamen de 6 preguntas y
micro-reto. La guía extendida está en [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md)
y el guion de defensa en [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md).
