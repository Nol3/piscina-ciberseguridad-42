# Stockholm — aprendizaje (el punto final del proyecto)

> Cierras cuando puedes defender el formato cifrado byte a byte y por qué una
> clave mala no toca nada. Nota de estudio:
> `docs/02_GUIA_DE_ESTUDIO.md`.

## 1. Checklist: lo que tienes que saber hacer

- [ ] Enumerar las opciones del subject (`-h`, `-v`, `-r <clave>`, `-s`) y qué
      hace cada una; qué se imprime por defecto y qué con `-s`.
- [ ] Dibujar el fichero cifrado: `FT1\0 | salt 16 | nonce 12 | mtime 8 |
      mode 4 | HMAC 32 | ciphertext`, y decir qué es cada campo.
- [ ] Explicar ChaCha20 y sus vectores RFC 8439; por qué no AES aquí.
- [ ] Explicar PBKDF2 (200k, sal) → `enc_key`/`mac_key` y el
      **encrypt-then-MAC**; por qué el HMAC se verifica antes de descifrar.
- [ ] Explicar el alcance: `$HOME/infection`, 178 extensiones, `.ft` no se
      re-cifra, symlinks no se siguen, escritura atómica y restauración de
      `mode`/`mtime`.
- [ ] Ejecutar `make test` (24), `make docker-test`, `make demo`.
- [ ] Contar las líneas de `README.md` (48, tope 50).

## 2. Autoexamen de cierre (sin mirar)

1. ¿Qué pasa si dos ficheros iguales se cifran con la misma clave? ¿Por qué?
2. ¿Qué tres cosas evita `PBKDF2` + sal + nonce aleatorio?
3. ¿Por qué `-r` con clave mala no escribe basura? ¿Qué función lo comprueba?
4. ¿Cómo se recorre `~/infection` sin salir de ella?
5. ¿Cómo se restauran el `mtime` y los permisos, y de dónde salen sus valores?
6. ¿Qué hace `-s` con los errores y por qué?

Respuestas: `docs/03_DEFENSA.md` y la guía de estudio.

## 3. Micro-reto (opcional, para tocar código)

Añade una opción `--list` que recorra `~/infection` sin cifrar y muestre lo que
**se cifraría** (mismo filtro de extensiones y `.ft`). Añade un test que
verifique que no modifica ningún fichero.

## 4. Mapa de estudio

| Documento | Para qué |
|---|---|
| [`00_EMPEZAR_AQUI.md`](00_EMPEZAR_AQUI.md) | estado verificado y plan |
| [`01_EL_SUBJECT.md`](01_EL_SUBJECT.md) | contrato, decisiones, trampas |
| [`02_GUIA_DE_ESTUDIO.md`](02_GUIA_DE_ESTUDIO.md) | ChaCha20, vault, engine, CLI |
| [`03_DEFENSA.md`](03_DEFENSA.md) | demo y preguntas |
| [`NOTAS.md`](NOTAS.md) | ransomware y criptografía |
| Guía de estudio | `docs/02_GUIA_DE_ESTUDIO.md` |

## 5. Siguiente paso

[[06 - Iron Dome]] — pasar de cifrar a detectar quién cifra.
