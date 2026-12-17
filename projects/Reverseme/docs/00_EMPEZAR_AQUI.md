# Reverse me — empieza aquí

> Módulo 4 de la Piscine de Ciberseguridad de 42. Subject v1.00.
> Reversing de 3 binarios ELF; entregas `password` + `source.c` por nivel.

## 1. Estado verificado

| Comprobación | Resultado |
|---|---|
| Nivel 1 | `__stack_check` → `Good job.` (original y `source.c`) |
| Nivel 2 | `00101108097098101114101` → `Good job.` (original y `source.c`) |
| Nivel 3 | `42042042042042042042042` → `Good job.` (original y `source.c`) |
| Contraseña mala | los 3 originales y los 3 `source.c` dicen `Nope.` |
| Bonus (parche) | `bonus/patch.py` → 3 binarios que aceptan cualquier clave |
| `make test` (WSL, gcc 13) | **16/16 OK** |

## 2. Plan de estudio en tres pasadas

### Pasada 1 — el contrato (10 min)

Lee `01_EL_SUBJECT.md`. Responde en papel:

- ¿Qué dos ficheros van por cada nivel y con qué nombres?
- ¿Cuántos niveles hay que reversear como mínimo para el mandatory?
- ¿Qué se prohíbe para el bonus?
- ¿Por qué puede haber varias contraseñas válidas?

### Pasada 2 — el método (60 min)

1. `file` a los tres binarios: 32-bit PIE (nivel 1 y 2), 64-bit PIE (nivel 3),
   **not stripped** (los nombres de función siguen ahí).
2. `objdump -s -j .rodata level1/level1` → ahí está `__stack_check` a la vista.
3. Nivel 1: `objdump -d -M intel level1/level1` y localiza `call strcmp` +
   `jne` → la rama `Good job.` está justo detrás.
4. Nivel 2: `nm` te da `ok`/`no`; el `main` exige `'0'`,`'0'`, pone `result[0]='d'`
   y convierte bloques de 3 caracteres con `atoi`. La cadena a conseguir está
   en `.rodata`: `delabere`.
5. Nivel 3: `nm` muestra funciones señuelo (`nice`, `try`, `but`…) y dos
   `___syscall_malloc`; `main` exige `"42"` y compara el resultado con
   `"********"`.

Sigue `02_GUIA_DE_ESTUDIO.md` con el binario abierto en otra ventana.

### Pasada 3 — demo en vivo (10 min)

```bash
cd projects/Reverseme
cat level1/password | ../../piscine-cibersecurity/ex04/reverseme/level1/level1
cat level2/password | ../../piscine-cibersecurity/ex04/reverseme/level2/level2
cat level3/password | ../../piscine-cibersecurity/ex04/reverseme/level3/level3
make test        # compila los source.c y prueba también los parches
make patch && printf 'x\n' | ./patched/level1/level1
```

## 3. Lo que tienes que saber explicar

1. Qué es un **ELF** y qué es un **PIE** (por qué las direcciones cambian).
2. Cómo pasar de la **dirección virtual** a la **offset de fichero** con
   `readelf -l` (aquí coinciden, pero hay que saberlo).
3. Qué hace `call strcmp` y qué significa `jne` después de `cmp eax, 0`.
4. Por qué el bonus se hace **parcheando bytes** y no con `LD_PRELOAD`.

Ahora `03_DEFENSA.md`.
