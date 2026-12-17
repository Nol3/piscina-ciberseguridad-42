# Reverse me — aprendizaje (el punto final del proyecto)

> Cierras cuando puedes explicar cómo sale cada contraseña sin ejecutar nada.
> Nota de estudio: `docs/02_GUIA_DE_ESTUDIO.md`.

## 1. Checklist: lo que tienes que saber hacer

- [ ] Distinguir ELF 32/64 bits, PIE, `not stripped`; leer `nm` y `readelf -l`.
- [ ] Encontrar cadenas en `.rodata` (`objdump -s -j .rodata` o `strings`).
- [ ] Explicar `call strcmp` + `cmp eax,0` + `jne` y localizar la rama buena.
- [ ] Resolver y justificar las tres contraseñas:
      `__stack_check`, `00101108097098101114101`, `42042042042042042042042`.
- [ ] Explicar el truncado decimal del nivel 2 (`atoi` de bloques de 3) y la
      construcción de `"********"` en el nivel 3 (prefijo `42`, bloques `042`).
- [ ] Compilar y ejecutar los `source.c`; comprobar password buena y mala.
- [ ] Bonus: NOP al `jne`, `jmp no() → ok()`, `jmp Nope → Good`, `rel32` y
      verificación de BuildID/bytes antes de parchear.

## 2. Autoexamen de cierre (sin mirar)

1. ¿Cómo pasas de una dirección de `objdump` a un offset de fichero?
2. ¿Qué hace el bloque de 3 del nivel 2 y por qué `00` al principio?
3. ¿Cuántos bytes tiene la clave del nivel 3 y por qué exactamente esos?
4. ¿Qué son `nice`, `try`, `but` y las dos `syscall_malloc`?
5. ¿Por qué se parchea `no()` y no `strcmp` en el nivel 2?
6. Escribe la fórmula de `rel32` y calcula el `jmp` del nivel 3.

Respuestas: `docs/03_DEFENSA.md` y la guía de estudio.

## 3. Micro-reto (opcional, para tocar código)

Modifica una copia de `bonus/patch.py`: en lugar de `jmp ok` para `no()` en el
nivel 2, sustituye `no()` por un `ret` (`c3`). Ejecuta el binario parcheado con
una contraseña mala y explica por qué **no** dice «Good job.» (pista: tras
volver de `no()`, `main` sigue sin llamar a `ok()`).

## 4. Mapa de estudio

| Documento | Para qué |
|---|---|
| [`00_EMPEZAR_AQUI.md`](00_EMPEZAR_AQUI.md) | estado verificado y plan |
| [`01_EL_SUBJECT.md`](01_EL_SUBJECT.md) | contrato, soluciones, decisiones |
| [`02_GUIA_DE_ESTUDIO.md`](02_GUIA_DE_ESTUDIO.md) | x86, objdump, los 3 niveles, parches |
| [`03_DEFENSA.md`](03_DEFENSA.md) | demo y preguntas |
| [`NOTAS.md`](NOTAS.md) | ELF, PIE, reversing, glosario |
| `../bonus/README.md` | explicación de los parches |
| Guía de estudio | `docs/02_GUIA_DE_ESTUDIO.md` |

## 5. Siguiente paso

[[05 - Stockholm]] — del binario ajeno al ransomware propio.
