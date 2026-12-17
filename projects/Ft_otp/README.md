# ft_otp · Piscina de Ciberseguridad 42

> **Módulo 2 de 8 · Criptografía y 2FA · Python 3 (solo stdlib) · 80 tests OK**
>
> - **Qué hace:** guarda una semilla cifrada y genera códigos OTP de 6 dígitos (TOTP/HOTP).
> - **Stack:** Python 3.8+ (stdlib: `hmac`, `hashlib`, `struct`, `zlib`); QR propio y GUI tkinter.
> - **Puntos de interés:** HMAC-SHA1 + truncado dinámico a mano, semilla entera con `bytes.fromhex`, `ft_otp.key` con PBKDF2 + HMAC-CTR + tag, QR sin Pillow.
> - **Verificado:** 80 tests; vectores RFC 4226/6238; `oathtool 2.6.7` 6/6; 13/13 de aceptación; QR con 0 diferencias frente a python-qrcode.

Generador de contraseñas de un solo uso basadas en tiempo (TOTP, RFC 6238) con la
semilla guardada cifrada, QR y ventana. Sin dependencias: solo Python 3 y su
librería estándar, así que funciona en la iMac del campus tal cual.

```
./ft_otp -g key.hex                    # guarda la semilla cifrada en ft_otp.key
./ft_otp -k ft_otp.key                 # imprime el código de 6 dígitos actual
./ft_otp -g key.hex -q seed.png        # bonus: además, QR con la semilla
./ft_otp -k ft_otp.key --counter 3     # RFC 4226: HOTP con ese contador
./ft_otp --gui                         # bonus: la misma cosa en una ventana
```

## Empieza por aquí

Si vas a **defender** el proyecto, no leas solo el código:

| Documento | Qué contiene |
|---|---|
| [`docs/00_EMPEZAR_AQUI.md`](docs/00_EMPEZAR_AQUI.md) | Estado verificado y cómo estudiar en tres pasadas |
| [`docs/01_EL_SUBJECT.md`](docs/01_EL_SUBJECT.md) | El contrato, las cinco ambigüedades y las decisiones tomadas |
| [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md) | Recorrido del código: HMAC, truncado, fichero cifrado, QR, GUI |
| [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md) | Guion de la demo, matriz requisito→prueba y 14 preguntas |
| [`docs/NOTAS.md`](docs/NOTAS.md) | Teoría de fondo: OTP, 2FA, ataques, PBKDF2, QR |

## Uso

```bash
# una semilla de 64 caracteres hexadecimales (32 bytes)
openssl rand -hex 32 > key.hex

# guardarla cifrada (pide una contraseña dos veces)
./ft_otp -g key.hex
# Key was successfully saved in ft_otp.key.

# el código de la franja actual
./ft_otp -k ft_otp.key
# 138967

# compararlo con la herramienta de referencia que se usa en la evaluación
oathtool --totp $(cat key.hex)
```

`-g` acepta también la clave suelta en vez de un fichero (`./ft_otp -g 3132…`),
porque el subject describe el argumento como «a hexadecimal key» y su ejemplo
pasa `key.txt`: aceptar las dos formas cuesta un `if` y quita un suspenso.

La contraseña se pide por teclado. Para automatizar (o si no hay terminal) hay
dos alternativas:

```bash
FT_OTP_PASSPHRASE="lo que sea" ./ft_otp -k ft_otp.key
./ft_otp -g key.hex --passphrase-file pass.txt
```

Si no hay ni terminal ni contraseña, el programa **sale con error** en vez de
quedarse esperando.

## Qué hay dentro

| Fichero | Papel |
|---|---|
| `ft_otp` | la línea de comandos (único ejecutable) |
| `ftotp/hotp.py` | HOTP (RFC 4226) y TOTP (RFC 6238), 30 líneas de algoritmo |
| `ftotp/vault.py` | el formato de `ft_otp.key`: PBKDF2 + HMAC-CTR + etiqueta HMAC |
| `ftotp/qr.py` | codificador QR en Python puro + PNG sin Pillow (bonus) |
| `ftotp/gui.py` | ventana de tkinter (bonus) |
| `tests/` | 80 pruebas: vectores de los RFC, manipulación del fichero, CLI, QR, GUI |
| `demo/` | demostración de 60 s para ensayar la defensa |

Decisiones que conviene poder explicar (y que están razonadas en `docs/`):

1. **Sin librerías de TOTP.** `pyotp` y compañía están prohibidas por el
   subject; HMAC-SHA1 y el truncado dinámico son veinte líneas.
2. **La semilla se usa entera.** El subject pide «al menos 64» caracteres
   hexadecimales, así que una clave más larga no se recorta: es lo que hace
   `oathtool` con el fichero completo.
3. **El cifrado no lleva la llave al lado.** Contraseña del usuario → PBKDF2
   (200.000 iteraciones, sal de 16 bytes) → HMAC-CTR para el cifrado y
   HMAC-SHA256 para la integridad. Un byte cambiado es un error, nunca una
   semilla distinta.
4. **Cero dependencias.** Nada que instalar en la iMac: ni Pillow para el QR ni
   `cryptography` para el cifrado.
5. **Los errores van a stderr y `-k` imprime solo el código.** El evaluador
   compara cadenas con `oathtool`.

## Requisitos

Python 3.8 o superior, en Linux, macOS o Windows. Nada más. La ventana necesita
`tkinter`, que viene con Python (en Debian/Ubuntu: `apt install python3-tk`); si
no está, `-g` y `-k` siguen funcionando.

## Verificado

| Comprobación | Resultado |
|---|---|
| Suite completa en Windows (Python 3.14) | **80 tests, OK** (6,1 s) |
| Suite completa en Linux (Debian 12, Python 3.11.2, con Xvfb) | **80 tests, OK**, 0 saltados (4,8 s) |
| Vectores RFC 4226 (10) y RFC 6238 (6) | coinciden |
| Comparación con `oathtool 2.6.7` (claves de 64 y 128 hex, tres franjas) | coincide en las 6 medidas |
| Batería externa de aceptación (13 casos límite) | **13/13** |
| QR contra `python-qrcode` (6 textos × 8 máscaras) | **0 módulos distintos** |
| QR leído por `zbarimg` (6 textos, incluida la URI `otpauth://`) | 6/6 |
| `ft_otp.key` en Linux | 100 bytes, modo `0600`, sin la semilla en claro |
| Dependencias de terceros | ninguna |

Los detalles de cómo se comprobó cada cosa están en `docs/00_EMPEZAR_AQUI.md`.

## Makefile

```bash
make test     # la suite
make lint     # py_compile de todo
make demo     # demostración guiada (60 s)
make qr       # genera qr-demo.png con una semilla de ejemplo
make clean    # borra lo generado
```

## Notas de seguridad y ética

La semilla es el factor real: quien la tiene genera tus códigos. Usa una contraseña fuerte para `ft_otp.key`, no reutilices semillas entre servicios y no manejes claves de producción en una máquina compartida. Código didáctico.

## Aprendizajes clave

- Un OTP no es «una contraseña corta»: es un HMAC del contador con truncado dinámico (`offset = último nibble` del HMAC) y módulo `10^6`.
- `oathtool` interpreta la clave como hexadecimal: `bytes.fromhex` y la semilla **entera** (las claves de 128 hex no se recortan).
- `%06d` conserva los ceros a la izquierda: `026349`, no `26349`.
- Verificar el HMAC **antes** de descifrar: una contraseña mala es un error, nunca una semilla distinta.
- Sin librerías de TOTP (prohibidas): HMAC-SHA1 y el truncado ocupan unas veinte líneas de stdlib.


## Punto final — aprendizaje

El proyecto se cierra con [`docs/04_APRENDIZAJE.md`](docs/04_APRENDIZAJE.md):
checklist de lo que tienes que saber hacer, autoexamen de 6 preguntas y
micro-reto. La guía extendida está en [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md)
y el guion de defensa en [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md).
