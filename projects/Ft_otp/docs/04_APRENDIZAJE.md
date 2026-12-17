# ft_otp — aprendizaje (el punto final del proyecto)

> Cierras cuando puedes explicar el algoritmo de memoria y compararlo con
> `oathtool`. Nota de estudio: `docs/02_GUIA_DE_ESTUDIO.md`.

## 1. Checklist: lo que tienes que saber hacer

- [ ] Escribir HOTP de memoria: contador 8 bytes big-endian → HMAC-SHA1 →
      `offset = mac[19] & 0x0f` → 4 bytes con 7 bits altos a cero → `% 10**6`.
- [ ] Explicar TOTP: HOTP con contador `time() // 30`; mismos 6 dígitos.
- [ ] Justificar `bytes.fromhex` y **usar la semilla entera** (64 y 128 hex).
- [ ] Explicar el contrato de `-g`/`-k`: fichero o clave hex; qué imprime cada
      uno; `%06d` y nada de adornos en stdout.
- [ ] Describir `ft_otp.key`: PBKDF2-SHA256 (200k, sal) → enc/mac; HMAC-CTR;
      tag HMAC comprobado **antes** de descifrar.
- [ ] Comprobar 6 vectores contra `oathtool` y los vectores RFC 4226/6238.
- [ ] Explicar el bonus: QR propio (`otpauth://totp/...`) y GUI cliente.

## 2. Autoexamen de cierre (sin mirar)

1. ¿Por qué `oathtool` sin `-b` coincide con `fromhex` y no con el texto?
2. ¿Qué pasa si recortas una clave de 128 hex a 64? Da un ejemplo numérico.
3. ¿Por qué el `%06d` importa y qué vector con cero inicial lo demuestra?
4. ¿Qué ataque evita verificar el HMAC antes de descifrar?
5. ¿Por qué guardar la semilla cifrada no sirve si la contraseña está al lado
   del fichero o es constante en el código?
6. ¿Cuántas iteraciones usa PBKDF2 y contra qué protege?

Respuestas: `docs/03_DEFENSA.md` y la guía de estudio.

## 3. Micro-reto (opcional, para tocar código)

Coge una copia de `ft_otp.key`, cambia **un byte** de la cabecera y otra de la
 zona cifrada; ejecuta `-k` con la contraseña correcta y comprueba que ambos
salen con error (tag). Después localiza en `vault.py` la línea que lo detecta
y explica por qué comparar con `hmac.compare_digest`.

## 4. Mapa de estudio

| Documento | Para qué |
|---|---|
| [`00_EMPEZAR_AQUI.md`](00_EMPEZAR_AQUI.md) | estado verificado y plan en 3 pasadas |
| [`01_EL_SUBJECT.md`](01_EL_SUBJECT.md) | contrato, ambigüedades y decisiones |
| [`02_GUIA_DE_ESTUDIO.md`](02_GUIA_DE_ESTUDIO.md) | HMAC, truncado, vault, QR, GUI |
| [`03_DEFENSA.md`](03_DEFENSA.md) | demo, matriz y 14 preguntas |
| [`NOTAS.md`](NOTAS.md) | OTP, 2FA, ataques, PBKDF2, QR |
| `../ft_otp_research/` | investigación y kit de verificación (oráculo) |
| Guía de estudio | `docs/02_GUIA_DE_ESTUDIO.md` |

## 5. Siguiente paso

[[03 - ft_onion]] — del algoritmo al servicio y su configuración.
