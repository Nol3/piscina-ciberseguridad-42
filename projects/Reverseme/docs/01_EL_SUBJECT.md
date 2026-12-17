# Reverse me — el subject, analizado

> Fuente: `piscine-cibersecurity/subjects/reverseme.pdf` (v1.00), leído completo.

## 1. Qué pide [PDF]

- **Tres programas** disponibles en el intra, tres dificultades. Hay que
  entender cada binario y encontrar una contraseña que lo valide.
- «You must from this moment understand how these programs work using what you
  would need (I suggest you to understand how gdb works here).»
- Escribir **un programa en C** que sea «a copy of the basic program»
  (la representación en C de la lógica del binario).
- **Estructura obligatoria** por nivel:

  ```
  levelN/
      password    <- la contraseña que valida el binario
      source.c    <- representación en C de la lógica
  ```

- Mandatory mínimo: **los dos primeros niveles** («to validate the mandatory
  part at the minimal, you only need to reverse the first two programs»).
- «It is possible to find several passwords for each binary that is
  intentional.»
- **Bonus**: «for each program a patch allowing to validate each program with
  any password», explicando el método. **Prohibido** sustituir funciones con
  `LD_PRELOAD` o equivalente:
  > «it is not possible to override the library with tricks like LD_PRELOAD.»
- El bonus solo se evalúa si el mandatory es perfecto.

## 2. Cómo se cumple aquí

| Requisito [PDF] | Dónde |
|---|---|
| `levelN/password` | `level1/password`, `level2/password`, `level3/password` |
| `levelN/source.c` | `level1/source.c`, `level2/source.c`, `level3/source.c` |
| mínimo 2 niveles | los 3, verificados contra los binarios |
| `source.c` compila y reproduce | `tests/verify.sh` compila con gcc y compara |
| bonus: patch por nivel | `bonus/patch.py` + `bonus/README.md` |
| sin `LD_PRELOAD` | parche en bytes del ELF; no se toca ninguna librería |

## 3. Los binarios (metadatos reales)

| Nivel | `file` | Protecciones | `BuildID` |
|---|---|---|---|
| level1 | ELF 32-bit LSB pie, i386, not stripped | PIE (sin canary visible en el main) | `eb5da614…938c` |
| level2 | ELF 32-bit LSB pie, i386, not stripped | PIE | `4f93a29c…edd0` |
| level3 | ELF 64-bit LSB pie, x86-64, not stripped | PIE | `26a7c615…cdb2` |

`not stripped` significa que `nm` da los nombres de función (`main`, `ok`,
`no`, `___syscall_malloc`, `____syscall_malloc`, `nice`, `try`…). Facilito el
trabajo, pero para la defensa hay que saber leer el desensamblado igual.

## 4. Las tres contraseñas y por qué lo son

### Level 1 — `__stack_check`

`objdump -s -j .rodata` lo enseña tal cual: la cadena que se compara con la
entrada. No hay más misterio; el ejercicio es ver el `cmp`/`jne`.

### Level 2 — `00101108097098101114101`

El binario:

1. exige `value[1] == '0'` y `value[0] == '0'` (en ese orden);
2. pone `result[0] = 'd'`;
3. desde `value[2]`, en bloques de **3 caracteres**, hace `atoi` y guarda el
   byte en `result[a++]`, hasta tener 8 caracteres;
4. compara con `"delabere"`.

Con lo que el primer carácter de la clave es `0`, el segundo `0`, y los 7
grupos de 3 deben dar `e l a b e r e` en ASCII:
`101 108 097 098 101 114 101`. Concatenado: `00` + `101108097098101114101`.

### Level 3 — `42042042042042042042042`

`main` lee con `scanf("%23s", value)` (máximo 23 chars) y comprueba
`value[1] == '2'` y `value[0] == '4'`. Luego construye `result` con
`result[0] = '*'` y convierte bloques de 3 caracteres con `atoi` hasta tener
8 caracteres, y compara con `"********"`. Solución: `"42"` + 7 × `"042"`
(`atoi("042") = 42 = '*'`): 23 caracteres exactos.

## 5. Decisiones

- **Solución completa de los 3 niveles**, no solo los 2 del mandatory: el
  nivel 3 es el interesante (ofuscación con funciones señuelo y dos funciones
  gemelas) y deja el bonus listo.
- **`source.c` fiel, no solo «la contraseña»**: la comparación se hace contra
  el binario de verdad (`tests/verify.sh` compila el C y lo ejecuta con la
  contraseña y con una mala).
- **Bonus por parche de bytes**: se comprueba el `BuildID` y los bytes
  originales antes de parchear; si el binario no es el del subject, el script
  se niega.
- **Los binarios no se suben**: el subject pide `password` y `source.c`; los
  binarios son del intra. El test los busca en la copia local de referencia
  (`ORIG=...`).

## 6. Trampas

- Poner en `source.c` un programa que **imprime la contraseña** en vez de
  reproducir la lógica → no es lo que pide el subject.
- Entregar el binario en vez de `source.c` / cambiar los nombres.
- Confundir `exit(1)` con `return` en level2/level3: `no()` sale con 1; el
  `ok()` de level2 devuelve y `main` sale con 0.
- Parchear el `strcmp` de level2 y pensar que ya basta: antes hay tres
  comprobaciones que llaman a `no()` y hacen `exit(1)`.
- Suponer que la offset de fichero siempre es igual a la dirección virtual:
  hay que mirar `readelf -l`.
- Aplicar el parche a ciegas: si un byte no coincide, el binario se rompe o
  hace otra cosa. Aquí el script lo valida antes.
