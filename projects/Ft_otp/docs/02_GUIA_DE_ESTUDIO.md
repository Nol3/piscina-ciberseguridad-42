# ft_otp — guía de estudio del código

> Recorrido del proyecto de dentro hacia fuera: primero el algoritmo, luego el
> fichero cifrado, luego la línea de comandos, y al final los bonus. Cada
> sección dice **qué mirar** y **qué pregunta te puede caer**.

---

## 1. El algoritmo en una servilleta

```
hs  = HMAC-SHA1(semilla, contador_en_8_bytes_big_endian)    20 bytes
off = hs[19] & 0x0F                                         los 4 bits bajos del ÚLTIMO byte
num = (hs[off] & 0x7F) << 24 | hs[off+1] << 16 | hs[off+2] << 8 | hs[off+3]
otp = num % 10**6                                           y se imprime con 6 dígitos
```

TOTP es lo mismo con `contador = time() // 30`.

### Ejemplo con números de verdad (los usa la suite)

Semilla del RFC 4226: `12345678901234567890` (20 bytes ASCII), contador 0.

| Paso | Valor |
|---|---|
| HMAC-SHA1 | `cc93cf18508d94934c64b65d8ba7667fb7cde4b0` |
| último byte | `0xb0` → offset `0xb0 & 0x0f = 0` |
| cuatro bytes | `cc93cf18` |
| sin el bit de signo | `0x4c93cf18` = 1284755224 |
| módulo 10⁶ | **755224** |

Semilla del proyecto (`3132…3132`, 32 bytes), `T = 1111111260`:

| Paso | Valor |
|---|---|
| contador | `1111111260 // 30 = 37037042` |
| HMAC-SHA1 | `6f4ae24a252d7d7bbd4fa36a1a1380150a562b02` |
| último byte | `0x02` → offset 2 |
| cuatro bytes | `e24a252d` |
| sin el bit de signo | 1649026349 |
| módulo 10⁶ | **26349** → se imprime **026349** |

Ese último paso es el que se suspende: `print(26349)` da cinco dígitos y el
evaluador ve un código distinto al de `oathtool`.

---

## 2. `ftotp/hotp.py`

Cuatro funciones y una excepción. Es el corazón del proyecto y no llega a 60
líneas de lógica.

### `load_secret(text)`

Convierte el contenido de un fichero en la semilla (bytes). Tres decisiones:

- **` "".join(text.split())`**: ignora espacios y saltos de línea, así que una
  clave partida en varias líneas vale y un `echo` con `\n` final no rompe nada.
- **`len(seed) < 64` → error**: el mínimo del subject.
- **`len(seed) % 2` → error**: un hexadecimal impar no son bytes; es mejor decir
  que la clave está mal que inventarse el último nibble.

Lo que **no** hace: no recorta a 64. Con 128 caracteres devuelve 64 bytes.

### `hotp(key, counter, digits=6)`

```python
mac = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
offset = mac[-1] & 0x0F
truncated = int.from_bytes(mac[offset:offset + 4], "big") & 0x7FFFFFFF
return str(truncated % 10 ** digits).zfill(digits)
```

- `>Q` son **8 bytes big endian**. Con `>I` (4 bytes) el HMAC cambia y ningún
  código coincide: es un fallo silencioso y dificilísimo de ver a ojo.
- `& 0x7FFFFFFF` en Python es casi decorativo (los enteros no tienen signo),
  pero es lo que hace el RFC y lo que hay que hacer en C; se deja porque el
  algoritmo es el del RFC, no el que Python permite.
- `zfill(digits)` es la garantía del formato.

### `totp(key, at=None, step=30, start=0, digits=6)`

```python
moment = time.time() if at is None else at
return hotp(key, (int(moment) - start) // step, digits)
```

`at` existe para las pruebas y para la GUI; en producción no se pasa. La división
es entera y con `int()` antes: `floor` explícito, sin sorpresas de coma flotante.

### `to_base32()` y `provisioning_uri()`

El QR necesita la semilla en base32 **RFC 4648 sin relleno** y una URI
`otpauth://totp/...`. La cuenta (`ft_otp:42`) y el emisor van con `quote()` para
que un nombre con espacios no rompa la URI.

---

## 3. `ftotp/vault.py` — el fichero cifrado

### El formato, byte a byte

```
0    4   "FOTP"
4    1   versión (1)
5    1   kdf (1 = PBKDF2-HMAC-SHA256)
6    2   reservado (0)
8   16   sal
24  12   nonce
36   n   ciphertext  (semilla XOR flujo)
36+n 32  etiqueta HMAC-SHA256 de todo lo anterior
```

Con una semilla de 32 bytes el fichero son **100 bytes**, y eso es lo que se ve
en `demo/` y en las pruebas.

### La derivación

```python
master  = pbkdf2_hmac("sha256", passphrase, salt, 200_000, dklen=32)
enc_key = hmac(master, b"ft_otp:encryption")
mac_key = hmac(master, b"ft_otp:authentication")
```

Dos claves de 32 bytes a partir de una: una cifra y otra autentica. Se derivan
con la propia HMAC porque no hay HKDF en la librería estándar y no hace falta
más: es exactamente la construcción «expand» de HKDF.

### Por qué el cifrado es HMAC-CTR y no AES

No hay AES en la librería estándar de Python. Las opciones eran:

1. Escribir AES a mano (~150 líneas con sus tablas S-box) y luego un modo de
   operación. Mucho código, muchas formas de fallar en silencio.
2. Usar `cryptography` o `pycryptodome`: obliga a `pip install` en la iMac del
   campus, y el proyecto presume de no tener dependencias.
3. Construir el cifrador de flujo con lo único que sí hay: HMAC-SHA256.

La tercera es la que se implementó. El flujo es
`HMAC(enc_key, nonce || contador_be32)` bloque a bloque, XOR con la semilla. Es
la misma idea que CTR: un PRF convertido en flujo. Sin la contraseña, el
ciphertext no dice nada.

### Por qué la etiqueta se comprueba antes de descifrar

Encrypt-then-MAC. Si se descifrara primero y se comprobara después, un fichero
manipulado produciría una semilla basura, y el programa imprimiría un código de
6 dígitos perfectamente plausible y **falso**. Comprobando la etiqueta antes,
cualquier cambio es un error explícito.

Se usa `hmac.compare_digest`, que tarda lo mismo acierte o falle: comparar con
`==` filtra información por el tiempo de respuesta.

### Lo que este cifrado **no** protege (dilo tú antes de que lo pregunten)

- **No** protege del malware en tu máquina: cuando ejecutas `-k`, la semilla está
  en memoria en claro. Cualquier atacante con acceso al proceso la tiene.
- **No** distingue «contraseña incorrecta» de «fichero manipulado»: con
  encrypt-then-MAC son el mismo fallo, y se informa igual.
- **No** protege de una contraseña débil más allá de 200.000 iteraciones.
- **No** sustituye al segundo factor: la semilla **es** el factor. Quien la tenga,
  genera tus códigos.

Lo que **sí** protege: un portátil robado, un backup en la nube, un
`git add -A` accidental (el `.gitignore` también ayuda) y un `ft_otp.key` olvidado
en un `/tmp`.

---

## 4. `ft_otp` — la línea de comandos

### Flujo de `-g`

1. `read_seed()`: ¿es un fichero? lo lee. ¿No existe pero es hexadecimal? lo usa.
   ¿Ni una cosa ni la otra? error que menciona las dos posibilidades.
2. `ask_passphrase(confirm=True)`: `--passphrase-file` → `FT_OTP_PASSPHRASE` →
   teclado (pidiendo la contraseña dos veces).
3. `vault.encrypt()` y `vault.write("ft_otp.key")` con permisos `0600`.
4. Mensaje de éxito, el mismo que enseña el subject.
5. Si hay `-q`, escribe el PNG **después**: primero el mandatory, luego el bonus.

### Flujo de `-k`

1. Lee el fichero (si no existe, el `OSError` se convierte en error de una línea).
2. Pide la contraseña **una** vez.
3. Descifra (la etiqueta se comprueba dentro de `decrypt`).
4. `--counter N` → HOTP con ese contador; sin flag → TOTP de la franja actual.
5. `print(code)` y nada más en stdout.

### Las tres fuentes de contraseña y por qué

| Fuente | Para qué |
|---|---|
| teclado (`getpass`) | uso normal: no queda en el historial ni en `ps` |
| `--passphrase-file` | evaluación y scripts |
| `FT_OTP_PASSPHRASE` | automatizar sin ficheros |

Si no hay terminal y no hay fuente, **error**. La alternativa (quedarse esperando
una contraseña que nadie va a escribir) es peor: en una evaluación parece que el
programa se ha colgado.

### Códigos de salida

| Código | Cuándo |
|---|---|
| 0 | todo bien |
| 1 | error de datos o de fichero (clave inválida, contraseña, corrupción) |
| 2 | error de uso (argparse: flag desconocido, contador negativo) |
| 130 | Ctrl+C en el prompt |

Los mensajes van a `stderr` y `-k` deja stdout limpio: el evaluador puede hacer
`diff <(./ft_otp -k ft_otp.key) <(oathtool --totp $(cat key.hex))`.

---

## 5. `ftotp/qr.py` — el QR (bonus)

### Qué es un QR, en cuatro frases

Un QR es una matriz de módulos (cuadraditos) que codifica bytes **y** añade
códigos de Reed-Solomon para que se pueda leer aunque esté sucio o torcido. La
versión (1 a 40) fija el tamaño: versión N mide `17 + 4N` módulos por lado. El
nivel de corrección (L, M, Q, H) decide cuántos de esos módulos se gastan en
redundancia; aquí se usa **M**, que tolera ~15 % de daño.

### El recorrido del codificador

1. **Bits**: modo byte (`0100`), longitud, datos, terminador, relleno `0xEC 0x11`.
2. **Bloques**: se parte en bloques, se calculan los codewords de Reed-Solomon de
   cada uno y se entrelazan (primero el byte 0 de cada bloque, luego el 1…).
3. **Matriz**: se dibujan los patrones fijos (tres localizadores, sincronización,
   alineación, módulo oscuro) y los datos entran en **zigzag** desde abajo a la
   derecha, saltando la columna 6.
4. **Máscara**: se prueban las ocho y se elige la que menos «penaliza» (reglas de
   rachas, bloques 2×2, patrones parecidos a los localizadores y equilibrio de
   negros). Sin máscara, un QR con zonas grandes del mismo color confunde al
   lector.

Lo que **no** hace esta implementación, y conviene decirlo: solo modo byte, solo
nivel M, solo versiones 1–10. Es suficiente para una URI `otpauth://` de 132
bytes (versión 8) y evita arrastrar tablas de 40 versiones.

### Cómo se verificó (esto es lo que impresiona en la defensa)

1. **Comparación módulo a módulo con `python-qrcode`**: se forzaron las ocho
   máscaras y la versión en las dos implementaciones, para seis textos distintos
   (versiones 1, 2, 6, 8 y 10). Resultado: **0 módulos distintos en 48
   matrices**. Si hubiera un error en Reed-Solomon, en el entrelazado o en la
   colocación, se vería en esa comparación.
2. **Lectura real**: los PNG se pasaron por `zbarimg` y devolvieron el texto
   exacto, incluida la URI `otpauth://` completa.
3. **Prueba de regresión**: `tests/test_qr.py` fija la huella SHA-256 de una de
   esas matrices verificadas.

El PNG se escribe a mano (cabecera IHDR + IDAT comprimido con `zlib` + IEND) para
no depender de Pillow. `to_ascii()` sirve para enseñarlo en la terminal, que es
lo que hace `make demo`.

---

## 6. `ftotp/gui.py` — la ventana (bonus)

No calcula nada: llama a `hotp.totp()` cada 200 ms y pinta. El contador se
actualiza con `seconds_left()`, la barra con `ttk.Progressbar` y el QR con un
`tk.PhotoImage` construido desde el PNG en base64.

Tres detalles que se preguntan:

- **No es el único camino**: `-g` y `-k` funcionan sin `DISPLAY`. Si `tkinter`
  no está o no hay pantalla, `--gui` sale con un error claro y el resto sigue
  igual. Esto es lo que evita el suspenso del módulo en un servidor.
- **La contraseña se pide en un diálogo**, no por teclado: en una GUI, `getpass`
  escribe en una terminal que puede no existir.
- **El QR del bonus lleva la semilla**, no el código actual. Un QR con el código
  caduca a los 30 segundos y no sirve para registrar la cuenta.

---

## 7. Las pruebas, una por una

| Fichero | Qué fija | Por qué esos casos |
|---|---|---|
| `test_hotp.py` | 10 vectores RFC 4226, 6 del RFC 6238, ceros a la izquierda, contador de 64 bits, 8 dígitos | si el algoritmo falla, todo lo demás es decorado |
| `test_hotp.py` | `load_secret`: 64, 128, mayúsculas, espacios, impar, no-hex | son las entradas que llegan de un fichero real |
| `test_vault.py` | ida y vuelta, sal y nonce distintos, contraseña mala, truncado, magic/versión/kdf, byte cambiado, permisos 0600, semilla no visible | el fichero es la parte que se puede romper en silencio |
| `test_cli.py` | `-g` con fichero y con hex, 128, mayúsculas, `\n`, `-k` de 6 dígitos contra el módulo, HOTP, errores, `-q`, `--version`, `-h`, shebang | es el contrato del subject, probado como lo prueba el evaluador |
| `test_qr.py` | tamaños por versión, huella de la matriz verificada, las 8 máscaras, patrón de sincronización, PNG (firma y píxeles), SVG, ASCII | el QR es el bonus más fácil de romper sin darse cuenta |
| `test_gui.py` | el código que se ve, el contador, el QR, cierre limpio | se salta sin pantalla; con Xvfb corre |

Total: **80 pruebas**. En Windows se saltan las dos de POSIX (permisos `0600` y
shebang); en Linux corren las 80.

---

## 8. Tres ejercicios para saber que lo tienes

1. **Rompe el padding**: cambia `zfill(digits)` por `str(...)` y mira qué prueba
   falla y con qué valor. Luego explica por qué el fallo solo aparece a veces
   (uno de cada diez códigos empieza por cero).
2. **Rompe el contador**: cambia `">Q"` por `">I"` y comprueba que fallan los
   vectores del RFC. Intenta que vuelvan a pasar cambiando algo más (no se
   puede: el contador forma parte del mensaje del HMAC).
3. **Rompe el fichero**: cambia un byte de la etiqueta y otro del ciphertext.
   Los dos tienen que dar error. Después cambia la comparación de `compare_digest`
   por `==` y explica qué se filtra (tiempo de comparación, byte a byte).

Si puedes hacer los tres y explicarlos, el módulo está entendido.
