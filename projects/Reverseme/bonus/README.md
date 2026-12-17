# Reverse me — bonus: parches «acepta cualquier contraseña»

El bonus del subject pide, **para cada uno de los tres programas**, un parche
que permita validarlos con cualquier contraseña, explicando el método. Y
prohíbe explícitamente `LD_PRELOAD` o cualquier truco que sustituya funciones
en tiempo de ejecución: el parche tiene que estar **en el propio binario**.

## Cómo se usa

```bash
python3 bonus/patch.py ../../piscine-cibersecurity/ex04/reverseme /tmp/reverseme_patched
/tmp/reverseme_patched/level1/level1      # pide clave; cualquier cosa -> "Good job."
printf 'x\n' | /tmp/reverseme_patched/level1/level1
printf 'x\n' | /tmp/reverseme_patched/level2/level2
printf 'x\n' | /tmp/reverseme_patched/level3/level3
```

Los binarios originales no se tocan. El script comprueba el **BuildID** de cada
ELF (los tres del subject: `eb5da614…`, `4f93a29c…`, `26a7c615…`) y que los
bytes originales estén donde dice la tabla; si algo no cuadra, no parchea.

## Los tres parches, en una línea cada uno

| Nivel | Bytes originales (offset) | Parche | Efecto |
|---|---|---|---|
| 1 | `0f 85 16 00 00 00` en `0x1244` (jne a "Nope") | 6 × `90` (NOP) | tras el `strcmp` siempre sigue la rama buena |
| 2 | `55 89 e5 53 83 ec 14` en `0x1220` (inicio de `no()`) | `e9 7b 00 00 00` (jmp a `ok()` en 0x12a0) | todo fallo imprime "Good job." |
| 3 | `55 48 89 e5` en `0x12e0` (`___syscall_malloc`, "Nope") | `e9 1b 00 00 00` (jmp a `____syscall_malloc` en 0x1300) | todo fallo salta al "Good job." |

### Por qué el offset de fichero coincide con la dirección

En los tres ELF la segunda cabecera `LOAD` es `offset 0x1000 → vaddr 0x1000`
(se comprueba con `readelf -l`). Para esas direcciones, **offset de fichero =
dirección virtual**; por eso `0x1244` en el `objdump` es el byte `0x1244` del
fichero. Si un ELF tuviera segmentos con distinto offset, habría que restarlo.

### Cómo se calcula un `jmp rel32`

`e9 <rel32 little-endian>`, con `rel32 = destino − (dirección_del_salto + 5)`:

- nivel 2: `0x12a0 − (0x1220 + 5) = 0x7b`
- nivel 3: `0x1300 − (0x12e0 + 5) = 0x1b`

### Nivel 1: por qué un NOP basta

```
1244: 0f 85 16 00 00 00   jne 1260   ; si strcmp != 0 -> "Nope."
124a: ...                              ; rama que imprime "Good job."
```

Al quitar el salto condicional, la ejecución pasa siempre por la rama buena.

### Nivel 2: por qué `no()` y no el `strcmp`

Un parche en el `strcmp` final no bastaría: antes hay tres `if` (scanf,
`value[0]`, `value[1]`) que llaman a `no()` y hacen `exit(1)`. Redirigiendo
`no()` a `ok()` todos los caminos de fallo imprimen "Good job.". Es un parche
de 7 bytes al principio de `no()`; los bytes que quedan detrás no se ejecutan.

### Nivel 3: por qué el `jmp` al otro `malloc`

El binario ofuscado tiene dos funciones gemelas:

- `___syscall_malloc` (`0x12e0`): `puts("Nope.")` + `exit(1)` — se llama en
  todos los fallos (scanf distinto de 1, `value[1] != '2'`, `value[0] != '4'`,
  y las ramas del switch sobre el resultado de `strcmp`).
- `____syscall_malloc` (`0x1300`, un guion bajo más): `puts("Good job.")` + `ret`.

Parcheado el primero con `jmp 0x1300`, cualquier fallo imprime "Good job.".
Como `____syscall_malloc` termina en `ret`, la ejecución vuelve al llamador y
sigue; puede imprimir "Good job." varias veces, pero el binario sale con 0.

## Lo que diría en la defensa

> «No he usado `LD_PRELOAD` ni he tocado librerías. He cambiado bytes del
> propio binario en el punto exacto donde decide: un salto condicional por
> NOP en el nivel 1, el prólogo de `no()` por un salto a `ok()` en el 2, y la
> función que imprime "Nope." por un salto a la que imprime "Good job." en el 3.
> Lo compruebo con el BuildID y los bytes originales antes de aplicar el parche,
> así el script falla si el binario no es el del subject.»
