# ft_otp — investigación a fondo (subject, criptografía y 16 repos de compañeros)

> Módulo 2 de la Piscine Pedago de Ciberseguridad de 42 · subject **v1.00**
> Investigación hecha el 26/11/2026. Todo lo que dice «verificado» se ha ejecutado:
> `oathtool 2.6.7` real en un contenedor Debian (imagen `ftotp-oracle`), Python 3.11/3.14,
> Ruby 3.4 en contenedor y 16 repositorios clonados desde GitHub.

---

## 0. Resumen en diez líneas

1. El subject es corto y **el 80 % de los fallos no son de criptografía, son de contrato**: cómo se llama el argumento de `-g`, cuántos caracteres hex se aceptan, qué se imprime exactamente por stdout.
2. La criptografía es **seis líneas**: HMAC-SHA1 sobre el contador de 8 bytes + truncado dinámico + `% 10**6`. Nada más. Sin librería TOTP.
3. Lo que de verdad pide el proyecto es **cifrar la semilla en reposo**, y ahí es donde casi todo el mundo hace teatro: XOR con clave escrita en el código, o la clave de descifrado guardada dentro del propio `ft_otp.key`.
4. El evaluador compara con **`oathtool --totp $(cat key.hex)`**, que interpreta la clave como **hexadecimal** (`bytes.fromhex`). Si tú derivas la semilla de otra forma (sha1 del texto, base32 del texto…), tu código es «correcto» y aun así **no coincide**.
5. Tres de los repos más cuidados fallan solo por eso.
6. El cero a la izquierda es el fallo más rentable de arreglar: un código `026349` impreso como `26349` es un fallo que se ve en 10 segundos.
7. El repo que ya tienes clonado en `piscine-cibersecurity/ex02/HOTP/` (Ruby, de `Droied4`) **guarda el código OTP en vez de la semilla** y devuelve el mismo número toda la vida del fichero. Verificado: `173756` ahora y `173756` 31 segundos después. No lo copies.
8. Los dos mejores de referencia son **`bahbibe/ft_otp`** (Go: AES-256-GCM + QR + web UI) y **`migueldar/42Cybersec_ft_otp`** (Go: HMAC-SHA1 escrito a mano con ipad/opad, el más didáctico de los 16).
9. Antes de escribir una línea, decide la respuesta a: *«si copio `ft_otp.key` a mi máquina, ¿qué me impide generar tus códigos?»*.
10. Tienes un kit verificado en `tools/` para no equivocarte en nada de esto: oráculo, reloj congelado y batería de 13 comprobaciones.

---

## 1. El contrato, sin ambigüedades

### 1.1 Requisitos literales

| # | Requisito | Detalle |
|---|---|---|
| 1 | Ejecutable llamado **`ft_otp`** | En la raíz del repo; el evaluador lo lanza como `./ft_otp` |
| 2 | `-g <fichero>` | Lee una clave **hexadecimal de al menos 64 caracteres**, la guarda **cifrada** en `ft_otp.key` |
| 3 | `-k <fichero>` | Descifra y **genera el código de la franja actual**, lo imprime en stdout |
| 4 | Algoritmo **HOTP (RFC 4226)** | El proyecto es TOTP: HOTP con contador = `time()/30` (RFC 6238) |
| 5 | **6 dígitos siempre** | Formato fijo: `%06d`, ceros a la izquierda incluidos |
| 6 | Librería TOTP **prohibida** | «as long as it doesn't do the dirty work»; la de tiempo del sistema sí se puede usar |
| 7 | Validación | `oathtool --totp $(cat key.hex)`; **el software de referencia que elijas se usa en tu evaluación** |
| 8 | Bonus | QR con la semilla + interfaz gráfica. **Solo se evalúa si el mandatory está perfecto** |

El ejemplo del PDF, reconstruido (la tabla del PDF sale descolocada al extraer el texto):

```console
$ echo -n "NEVER GONNA GIVE YOU UP" > key.txt
$ ./ft_otp -g key.txt
./ft_otp: error: key must be 64 hexadecimal characters.   # 25 chars
$ openssl rand -hex 32 > key.hex ; wc -c key.hex
64 key.hex
$ ./ft_otp -g key.hex
Key was successfully saved in ft_otp.key.
$ ./ft_otp -k ft_otp.key
836492
$ sleep 60 ; ./ft_otp -k ft_otp.key
123518
```

De ahí salen tres cosas que el texto no dice con claridad: **el argumento de `-g` es un fichero**, **`echo -n`** (sin salto de línea) y **el código cambia al cambiar la franja de 30 s**.

### 1.2 Las cinco ambigüedades (y la jugada defensiva)

| Ambigüedad | Por qué pasa | Cómo lo resuelves |
|---|---|---|
| **`-g` ¿fichero o string hex?** | La prosa dice «receives as argument a hexadecimal key»; el ejemplo y el mensaje de error muestran `./ft_otp -g key.txt` | **Acepta las dos**: si el argumento es un fichero existente, léelo; si no, y es hex de ≥64, úsalo tal cual. Dos `if`, cero riesgo, y en la defensa queda como decisión consciente |
| **«at least 64» vs «key must be 64»** | El texto dice «al menos», el mensaje de error dice «64» | Valida `len >= 64` y **usa la clave completa** (no recortes a 64). Es lo que hace `oathtool` con el fichero entero |
| **¿Qué es «safely/encrypted»?** | No fija algoritmo ni formato | Cifra de verdad (AES-GCM o Fernet) **con una contraseña que no esté en el repo**, y documenta qué protege y qué no |
| **¿`-k` recibe el fichero o la clave?** | «based on the key given as argument» | Recibe **`ft_otp.key`**. Si alguien pasa un `.hex`, puedes detectarlo y avisar |
| **HOTP vs TOTP** | El subject pide HOTP pero describe TOTP | Implementa `hotp(key, counter)` y que `-k` lo llame con `time()//30`. Regalar un `--hotp --counter N` es 5 líneas y te cubre si el evaluador pregunta por RFC 4226 |

### 1.3 Qué NO pide (no lo confundas con requisitos)

- No pide QR ni GUI (bonus, y **solo si el mandatory está perfecto**).
- No pide TOTP SHA-256/512 (RFC 6238 los permite; el subject fija SHA-1 por la referencia a RFC 4226).
- No pide ventana de tolerancia ±1 (±30 s): eso es del *validador*, no del generador.
- No pide fichero de configuración, ni `.env`, ni puerto web. Añadirlos **puede romper la evaluación** si el programa se niega a arrancar sin ellos (ver F7).

---

## 2. La criptografía, en una servilleta

### 2.1 HOTP (RFC 4226) — el núcleo

```text
hs  = HMAC-SHA1(key, counter_como_uint64_big_endian)      # 20 bytes
off = hs[19] & 0x0F                                       # último nibble: 0..15
num = ((hs[off] & 0x7F) << 24) | (hs[off+1] << 16) | (hs[off+2] << 8) | hs[off+3]
otp = num % 10**6                                         # y SIEMPRE 6 dígitos: %06d
```

Tres detalles que se suspenden solos:

- `counter` son **8 bytes big-endian** (`struct.pack(">Q", c)`). En C: `htobe64`. Si tu contador son 4 bytes, sale otro código.
- El offset son **los 4 bits bajos del ÚLTIMO byte** del HMAC (`hs[-1] & 0x0F`), no del primero.
- La máscara `0x7F` va **solo en el primer byte** de los cuatro que extraes (quita el bit de signo).

### 2.2 TOTP (RFC 6238)

```text
counter = floor((now - T0) / X)   con T0 = 0, X = 30 s   →   counter = time() // 30
otp     = HOTP(key, counter)
```

### 2.3 El cifrado de la semilla: la pregunta que te van a hacer

El subject pide guardar la clave «safely … encrypted». Lo que el evaluador comprueba de verdad es que **la semilla no esté en claro** dentro de `ft_otp.key`:

```console
$ hexdump -C ft_otp.key | head -3        # no debe aparecer tu hex ni sus bytes
$ grep -c "$(cat key.hex)" ft_otp.key    # debe dar 0
```

Y lo que te preguntará en la defensa es: *¿de dónde sale la clave de descifrado?* Las tres respuestas que se ven en los repos, de peor a mejor:

| Enfoque | ¿Cifra? | Qué te contestan |
|---|---|---|
| XOR con una constante escrita en el código (`aabderrafie`, `STC71`, `diegogerwig` con `.env`) | Sí, formalmente | «Si está en el repo, es ofuscación». Con `diegogerwig` y un `.env` real fuera del repo ya es defendible |
| Clave de descifrado guardada **dentro del mismo** `ft_otp.key` (dos líneas: clave + ciphertext) o en un `myKey.key` al lado (`whymami`, `ColdRainbow`, `hboissel`) | No | «Entonces cualquiera que copie la carpeta descifra». Este es el fallo más elegante y más frecuente |
| Contraseña del usuario → KDF (PBKDF2/scrypt) → AES-GCM/Fernet (`DaniMSalinas`, `jternero` mal) | Sí | La respuesta correcta, **si el programa no se vuelve interactivo** (ver F7) |

Recomendación: **contraseña por `getpass` + PBKDF2 + AES-GCM (o Fernet)**, con `--passphrase` opcional por argumento y `--password-file`, para que la evaluación no se atasque. Si te da miedo la interactividad, la segunda mejor opción es una clave derivada de un secreto **fuera del repo** (variable de entorno) con mensaje de error claro si falta, y **una tecla** para que `-k` no dependa de ella.

### 2.4 Vectores de referencia (verificados contra `oathtool 2.6.7` y los RFC)

Semilla `64 hex` = `3132333435363738393031323334353637383930313233343536373839303132`
(son los 32 bytes ASCII de `12345678901234567890123456789012`); semilla `128 hex` = esa misma cadena duplicada (64 bytes).

| Instante Unix | 64 hex | 128 hex |
|---|---|---|
| `1111111109` | `138967` | `008706` ← cero inicial |
| `1111111111` | `201283` | `889142` |
| `1111111260` | `026349` ← cero inicial | `861241` |
| `1700000000` | `524170` | `570535` |

Los ocho valores coinciden entre `tools/oracle.py` y `oathtool`. Vectores oficiales que también se han comprobado:

- **RFC 4226 Apéndice D** (semilla ASCII `12345678901234567890`, contadores 0–9):
  `755224 287082 359152 969429 338314 254676 287922 162583 399871 520489`
- **RFC 6238 Apéndice B** (SHA-1, 8 dígitos): `94287082`, `07081804`, `14050471`, `89005924`, `69279037`, `65353130`.

> Si tu implementación reproduce estas dos listas y la tabla de arriba, el mandatory está hecho.

---

## 3. Censo de repos de compañeros

Búsqueda en la API de GitHub: **93 repositorios** con `ft_otp` en nombre/descripción; decenas más dentro de repos llamados `cybersecurity-piscine`, `cybersec-pool`, etc. **16 clonados y leídos**, 10 ejecutados.

| Repo | Lenguaje | Cifrado de la semilla | Algoritmo | Extra | Veredicto |
|---|---|---|---|---|---|
| `jdecorte-be/cybersec-pool` | Python | RC4 con clave fija en el código | Correcto | **Los 8 módulos de la piscine** | 12/13 en la batería; falla corrupción (genera código basura) |
| `diegogerwig/42_ft_otp` | Python | XOR con SHA-256 de `MASTER_PASSWORD` (`.env`) | Correcto | `tester.py`: compara con `oathtool` en bucle cada 30 s | Correcto; obliga a tener `.env` |
| `whymami/ft_otp` | Python | Fernet, **pero la clave va dentro de `ft_otp.key`** | Correcto | GUI tkinter | 13/13 en algoritmo; cifrado decorativo |
| `STC71/02_ft_otp_OTP` 🇪🇸 | Python | XOR con constante | **Trunca la clave a 64 chars** | `Makefile` gigante, `evaluation.sh`, `validate_totp.py` | 12/13; falla clave >64 hex |
| `mfunyu/ft_otp` | Python | `base32(sha1(texto_hex))` | **No coincide con `oathtool`** | QR | 6/13; imprime «Here is your OTP: [x]» |
| `DaniMSalinas/ft_otp` 🇪🇸 | Python | AES-CBC + contraseña interactiva | HMAC sobre el **texto** hex; `str(n)[-6:]` | — | Falla contrato de `-g` (quiere el hex en la CLI) y el truncado |
| `Falitomal/ft_otp` 🇪🇸 | Python | «Cifra» hasheando (irreversible) | — | `pyotp` + `qrcode_terminal` | Roto: `-g` ignora tu fichero; shebang con ruta personal |
| `aabderrafie/ft_otp` | C++ (OpenSSL) | XOR con clave fija **y script para descifrar en el repo** | Correcto (por lectura) | `chmod 0600` correcto | Cifrado = teatro; `-g` acepta ≥64 |
| `bahbibe/ft_otp` | Go | **AES-256-GCM**, secreto en `.env` | Correcto | **QR + web UI + Makefile** | El mejor bonus de todos |
| `ColdRainbow/ft_cybersecurity_ft_otp_OTP` | Go | AES-CFB **IV fijo** + `myKey.key` al lado | Correcto | — | Exige sufijos `.hex`/`.key` en los nombres; no limpia `\n` |
| `migueldar/42Cybersec_ft_otp` | Go | AES-ECB con clave fija | **HMAC-SHA1 a mano (ipad/opad)** | — | El más didáctico; `-g` recibe el hex por CLI |
| `hboissel/ft_otp` | Rust | `magic_crypt` + clave en `.encrypt.key` al lado | HMAC a mano; correcto | QR | Exige ≥**128** hex (rechaza el ejemplo del subject) y imprime «TOTP: 123 456» |
| `jternero/ft_otp` 🇪🇸 | Python | PBKDF2 + Fernet | **Importa `pyotp`** | GUI tkinter | Sin `-g`/`-k`: el mandatory no existe |
| `42-kjikuhar/Cybersecurity-ft_otp-OTP` | — | — | — | — | Solo un `README.md` de una línea |
| `Droied4/piscine-cibersecurity` (el que ya tienes) | Ruby | **Guarda el OTP en vez de la semilla** | Código constante | — | Roto: `173756` a los 0 s y a los 31 s |
| `mfunyu`, `Shivalux`, `Skalyaev`, `ngoc2012`, `alvinramirez`… | — | — | — | piscines completas | Útiles para los módulos siguientes (onion, stockholm, inquisitor) |

Contexto de los lenguajes: **Python domina** (unos 20 de 30 en la primera página), Go y C++ son los siguientes, Rust y Ruby son raros. En 42 Málaga lo normal es Python o C; **el subject te deja elegir y no da puntos extra por sufrir**.

---

## 4. Los ocho fallos que se repiten (con la prueba)

### F1 · `-g` recibe la clave hex en la línea de comandos, no un fichero
`migueldar` y `DaniMSalinas` hacen `-g 3132…`. El evaluador hace `./ft_otp -g key.txt` y el programa contesta `You must set an hexadecimal key`. **Suspenso instantáneo** por el requisito 2.
→ *Arreglo*: acepta fichero **y** string; nunca interpretes la ruta como hex.

### F2 · Se recorta la clave a 64 caracteres
`STC71` hace `hex_str_to_bytes(hex_str[:64])`. Con una clave de 128 hex:
`oathtool` da `008706` y su programa da `138967` (el código de los primeros 64). El subject dice **«at least 64»**.
→ *Arreglo*: `bytes.fromhex(key.strip())` y ya; no recortes nada.

### F3 · La semilla se deriva de algo que no es la clave
- `mfunyu`: guarda `base32(sha1(texto_hex))` → `618335` donde `oathtool` da `138967`.
- `DaniMSalinas`: HMAC sobre los **bytes del texto** hex, no sobre los bytes decodificados.
- `Falitomal`: «descifra» volviendo a hashear (irreversible) → su propio `pyotp` da `711837` en vez de `201283`.

Lo traicionero: **el programa se compara consigo mismo y «pasa»**. `Falitomal` imprime `pyotp` y su propio valor, coinciden… y ambos están mal respecto a la semilla. La única comparación válida es contra `oathtool` con `key.hex`.
→ *Arreglo*: `key = bytes.fromhex(fichero.read().strip())`; esa es la única fuente de la semilla. Si guardas base32 para el QR, **conviértelo desde esos bytes**.

### F4 · Se pierden los ceros a la izquierda, o se adorna la salida
- `DaniMSalinas`: `str(binary)[-6:]` → `26349` en vez de `026349`.
- `hboissel`: `TOTP: 123 456`; `mfunyu`: `Here is your OTP: [618335]`.

El subject enseña el código **solo**. Un comparador de cadenas con `oathtool` falla en ambos casos.
→ *Arreglo*: `print(f"{otp:06d}")` y nada más en stdout (los mensajes a stderr).

### F5 · El «cifrado» lleva la llave al lado
- `whymami`: `ft_otp.key` = `clave_fernet + b"\n" + ciphertext`.
- `ColdRainbow`: escribe `myKey.key` en la misma carpeta.
- `hboissel`: `.encrypt.key` en la misma carpeta.
- `aabderrafie`: XOR con `"ft_otp_simple_key_for_encryption_2025"` **y además** un `decrypt_otp_key.py` en el repo que lo descifra.

Ninguno es «incorrecto» según el texto del subject, pero es la primera pregunta de la defensa y la respuesta honesta es «no protege de nada».
→ *Arreglo*: contraseña del usuario + KDF, o secreto fuera del repo; y dilo en el README con esas palabras.

### F6 · Se guarda el código OTP en vez de la semilla
`Droied4` (Ruby, el repo que tienes clonado) hace `-g` = `HMAC-SHA1(key, time()/30)` y guarda **el HMAC**; `-k` solo trunca ese fichero. Como el fichero no cambia, **el código no cambia nunca**. Verificado en contenedor:

```console
$ ruby ft_otp -g key.hex && ruby ft_otp -k ft_otp.key ; sleep 31 ; ruby ft_otp -k ft_otp.key
173756
173756        # misma franja no, 31 s después: el código debería haber cambiado
```

Falla el ejemplo del `sleep 60` del propio subject.
→ *Arreglo*: guarda siempre la **semilla**; el código se calcula en cada ejecución.

### F7 · El programa se vuelve dependiente de algo que el evaluador no tiene
Casos reales en los 16 repos:

| Repo | Dependencia | Qué pasa en la evaluación |
|---|---|---|
| `jternero`, `DaniMSalinas` | `input()` / GUI | El evaluador no puede automatizar; sin `-g`/`-k` no hay mandatory |
| `diegogerwig`, `bahbibe` | `.env` obligatorio | Sin el fichero, el programa **sale con error** antes de nada |
| `Falitomal` | shebang `/Users/jledesma/goinfre/miniconda3/...` | No se ejecuta en otra máquina |
| `ColdRainbow` | exige nombres `*.hex` / `*.key` | `./ft_otp -g prueba.txt` → «Wrong args» |
| `hboissel` | exige ≥128 hex | Rechaza el ejemplo del subject (64) |
| `aabderrafie` | OpenSSL dev | Si no está, no compila |
| `Droied4` | CRLF en el shebang | `warning: shebang line ending with \r`; en algunos shells, ni arranca |

→ *Regla*: `git clone` en una máquina limpia + `make` + `./ft_otp -g` / `-k`, **sin variables de entorno, sin contraseña interactiva obligatoria, sin sufijos en los nombres**. Si quieres `.env`, que haya un modo por defecto que funcione.

### F8 · No se valida el fichero descifrado
`jdecorte-be`: con un `ft_otp.key` corrupto de 24 bytes aleatorios imprime `468730` (un código plausible y falso). `whymami` y `STC71` sí lo detectan. La diferencia es una comprobación de longitud + autenticación (GCM/Fernet la dan gratis).
→ *Arreglo*: longitud mínima conocida + AEAD; si falla, error por stderr y exit ≠ 0.

---

## 5. Los cuatro repos que valen como referencia (y qué copiar de cada uno)

| Repo | Qué mirar | Qué copiar conceptualmente |
|---|---|---|
| **`bahbibe/ft_otp`** (Go) | `hotp/hotp.go`, `crypto/crypto.go`, `qr/qr.go`, `web/server.go` | AES-256-GCM con `nonce aleatorio + seal`, `os.WriteFile(..., 0600)`, QR con `otpauth://...&algorithm=SHA1&digits=6&period=30`, y la idea de una web UI con `/api/totp` |
| **`migueldar/42Cybersec_ft_otp`** (Go) | `otp.go`, `otp_utils.go` | HMAC-SHA1 escrito a mano con `ipad`/`opad` (0x36/0x5c) — si en la defensa te preguntan «¿qué es HMAC?», esto es la respuesta en 20 líneas |
| **`jdecorte-be/cybersec-pool`** (Python) | `ft_otp/ft_otp.py` | La implementación más limpia del algoritmo en stdlib; y el repo entero sirve para los módulos 1, 3, 4, 5 |
| **`diegogerwig/42_ft_otp`** (Python) | `tester.py` | Un verificador continuo que llama a `oathtool` y a tu binario en paralelo y compara cada 30 s con cuenta atrás |

Lo que **no** copies de ninguno: el manejo de la clave (F5) salvo en `bahbibe`, y el formato de salida salvo en `jdecorte-be`, `diegogerwig` y `whymami`.

---

## 6. Ruta de aprendizaje (3–5 h, en este orden)

| Paso | Tiempo | Qué haces | Cómo sabes que está bien |
|---|---|---|---|
| 0 | 15 min | Lee el `otp.pdf` completo y `tools/oracle.py`. Entiende las 6 líneas | Sabes decir en voz alta qué es el offset y por qué `0x7F` |
| 1 | 30 min | HOTP en un script de 20 líneas con contador fijo | Reproduce los 10 vectores del RFC 4226 |
| 2 | 15 min | TOTP encima: `counter = time()//30` | Reproduce la tabla de la §2.4 |
| 3 | 45 min | CLI: `-g` (fichero **y** string, ≥64, strip, validación hex) y `-k` | `tools/oracle.py --key $(cat key.hex) --at <T>` coincide con tu programa |
| 4 | 60 min | Cifrado: `getpass` → PBKDF2 → Fernet/AES-GCM; salt junto al ciphertext; detectar corrupción | `hexdump` no muestra la semilla; con fichero corrupto → error, no código |
| 5 | 30 min | Batería: `tools/check_ft_otp.py --prog ./ft_otp.py` | 13/13 |
| 6 | 30 min | Linux real: `tools/bin_check.sh ./ft_otp` (o el workbox) | OK en las 3 franjas con las 2 claves |
| 7 | 45 min | Bonus QR (la **semilla**, no el código) | Escanea con el móvil y compara con `-k` en la misma franja |
| 8 | 30 min | Bonus GUI opcional sobre el mismo módulo (`import`) | No rompe la CLI: `-g`/`-k` siguen funcionando sin pantalla |
| 9 | 30 min | README + `docs/NOTAS.md` + ensayo de la defensa | Contestas las 14 preguntas de la §9 sin mirar |

Orden importante: **el mandatory perfecto antes del bonus**, y **la CLI antes que la GUI** (si la GUI es el único camino, F7 te tumba).

---

## 7. El kit de verificación que tienes en `tools/`

```console
# 1) oráculo (stdlib, validado contra oathtool y los RFC)
python tools/oracle.py --key $(cat key.hex) --at 1111111109      # -> 138967
python tools/oracle.py --key $(cat key.hex) --counter 0          # -> 755224 (RFC 4226)

# 2) batería de aceptación contra tu implementación Python (reloj congelado)
python tools/check_ft_otp.py --prog "./ft_otp.py"

# 3) la misma batería contra un binario compilado (reloj real)
python tools/check_ft_otp.py --prog "./ft_otp" --mode bin

# 4) como lo verá el evaluador: Linux + libfaketime + oathtool, en Docker
bash tools/bin_check.sh ./ft_otp

# 5) oathtool sin instalarlo en Windows
bash tools/oathtool.sh --totp --at 1111111260 <64-hex>           # -> 026349
```

Resultados reales de hoy con la batería (para que veas que distingue):

| Implementación | Resultado | Primer fallo |
|---|---|---|
| `whymami/ft_otp` | **13/13** | — (algoritmo correcto; solo el cifrado es decorativo) |
| `jdecorte-be/cybersec-pool` | 12/13 | `ft_otp.key` corrupto → imprime un código |
| `STC71/02_ft_otp_OTP` | 12/13 | clave de 128 hex → `138967` en vez de `008706` |
| `mfunyu/ft_otp` | 6/13 | semilla derivada con sha1 → códigos que no coinciden |

Qué comprueban las 13: dos franjas distintas, clave de 128 hex, mayúsculas, salto de línea final, cero inicial, rechazo de 63 hex / no-hex / fichero vacío, `ft_otp.key` sin semilla en claro, fichero corrupto sin código, `-k` con fichero inexistente, y que `-k` imprima **una sola línea de 6 dígitos**.

---

## 8. Bonus: QR y GUI bien hechos

### QR (media hora)

El QR no lleva el código: lleva **la semilla** en una URI que las apps de autenticación entienden.

```text
otpauth://totp/<issuer>:<cuenta>?secret=<BASE32(semilla)>&issuer=<issuer>&algorithm=SHA1&digits=6&period=30
```

Tres detalles:
- Base32 **RFC 4648, alfabeto estándar, sin `=` de relleno** (`base64.b32encode(key).decode().rstrip("=")`).
- La semilla es la clave **hex decodificada**, no el texto hex (si no, Google Authenticator generará códigos distintos a los tuyos).
- Ojo con `issuer` repetido en label y en parámetro: es lo que esperan las apps.

Errores vistos: `jternero` mete **el código OTP actual** en el QR (inútil a los 30 s); `mfunyu` mete base32 de sha1(texto) (QR escaneable pero que no coincide con `oathtool`); `STC71` recorta a 64 chars antes de codificar.

Prueba de aceptación: escanea el QR con el móvil y compara el código del móvil con `./ft_otp -k ft_otp.key` en la misma franja. Si coinciden, el QR y el algoritmo son coherentes entre sí; luego compara con `oathtool` para cerrar el círculo.

### GUI

Si la haces, que sea **un cliente del módulo**, no el programa:
- `ft_otp -g` / `-k` deben funcionar sin entorno gráfico (campus por SSH, evaluación por terminal).
- La GUI puede ser `tkinter` (stdlib: cero `pip` en el iMac) y llamar a `totp()` con un `after(1000, …)` para el contador.
- Nada de contraseñas guardadas en claro ni `input()` obligatorio en la ruta CLI.

---

## 9. Defensa: 14 preguntas con respuesta corta

1. **¿Qué es el truncado dinámico?** Tomar 4 bytes del HMAC a partir del offset del último nibble, quitar el bit de signo y `% 10^6`, para quedarse con 31 bits en vez de 160.
2. **¿Por qué `0x7F`?** Para que el entero de 32 bits sea positivo en lenguajes con signo (evita códigos distintos entre C y Python).
3. **¿Por qué 6 dígitos y no 8?** Lo fija el subject; el RFC permite 6–8, con `% 10^digits`.
4. **¿Cómo garantizas el cero inicial?** Formateo `%06d`/`zfill(6)` sobre el entero, nunca concatenando.
5. **¿HOTP y TOTP son el mismo algoritmo?** Sí: TOTP es HOTP con contador temporal `floor((now-T0)/30)`. Por eso implemento `hotp()` y `-k` lo llama con el contador de tiempo.
6. **¿Qué diferencia hay entre esto y una contraseña?** El OTP caduca (30 s), es de un solo uso y no se reutiliza; el validador debe rechazar la repetición.
7. **¿Dónde está la seguridad si el atacante tiene `ft_otp.key`?** En que la semilla está cifrada con una contraseña que no está en el repo; si la consigue, tiene tu segundo factor. Por eso el fichero va `0600`.
8. **¿Qué algoritmo de cifrado y por qué?** AES-256-GCM (o Fernet) por ser AEAD: confidencialidad **e** integridad, y detecta fichero manipulado.
9. **¿De dónde sale la clave de cifrado?** De la contraseña del usuario con PBKDF2 (salt aleatorio por fichero, ≥100k iteraciones). No del código.
10. **¿Por qué no usas `pyotp`?** Porque el subject lo prohíbe explícitamente («a TOTP library is strictly prohibited»): haría «el trabajo sucio».
11. **¿Cómo sé que no me he equivocado?** `oathtool --totp $(cat key.hex)` en la misma franja, y los vectores del RFC 4226/6238 en tests.
12. **¿Qué pasa si la clave tiene 200 caracteres hex?** Se usa entera; «at least 64» no es «exactly 64». Validado y probado con 128.
13. **¿Y si el reloj está desfasado?** El código saldrá mal: TOTP asume relojes sincronizados (NTP). El validador suele tolerar ±1 franja; el generador no debe adivinar.
14. **¿Qué has hecho en el bonus?** QR con la semilla en base32 (comprobado contra el móvil y contra `oathtool`) y, si la hay, GUI que reutiliza el mismo módulo sin romper la CLI.

---

## 10. Checklist de entrega

- [ ] `ft_otp` ejecutable en la raíz, con shebang y **bit de ejecución** (`git update-index --chmod=+x ft_otp`).
- [ ] `.gitattributes` con `ft_otp text eol=lf` (Windows → CRLF rompe shebangs).
- [ ] `-g` acepta fichero y string, `strip()`, `len >= 64`, hex válido, usa la clave **completa**.
- [ ] `-k` imprime **solo** `%06d` en stdout; errores a stderr.
- [ ] `ft_otp.key` cifrado de verdad, `0600`, sin la semilla en claro, con detección de corrupción.
- [ ] `tools/check_ft_otp.py` → 13/13.
- [ ] `tools/bin_check.sh` (o workbox Linux) → OK con 64 y 128 hex.
- [ ] Comparado con `oathtool` en dos franjas seguidas, incluido un cero inicial.
- [ ] `README.md` con uso, decisiones y la respuesta a «¿qué protege el cifrado?».
- [ ] `docs/NOTAS.md` con la teoría y las 14 preguntas.
- [ ] Clonado limpio en otra carpeta y probado desde cero.
- [ ] Bonus (si lo hay) **después** del mandatory en verde.
- [ ] Turn in aunque falte algo; peer-evals en las 48 h.

---

## 11. Fuentes

**Primarias**
- `Subjects/otp.pdf` (ft_otp, v1.00) — el contrato; está en tu carpeta y es lo que manda.
- RFC 4226 (HOTP): <https://datatracker.ietf.org/doc/html/rfc4226> — apéndice D, vectores.
- RFC 6238 (TOTP): <https://datatracker.ietf.org/doc/html/rfc6238> — apéndice B, vectores.
- RFC 2104 (HMAC): <https://datatracker.ietf.org/doc/html/rfc2104> — ipad/opad.
- `oathtool(1)`: <https://manpages.debian.org/bookworm/oathtool/oathtool.1.en.html> — «KEY … or a hex encoded value», `-b` para base32, `-N/--now` para congelar el tiempo.
- RFC 4648 (base32 para el `otpauth://`).

**Repos de compañeros** (16 leídos; los citados arriba)
`jdecorte-be/cybersec-pool`, `diegogerwig/42_ft_otp`, `whymami/ft_otp`, `STC71/02_ft_otp_OTP`, `mfunyu/ft_otp`, `DaniMSalinas/ft_otp`, `Falitomal/ft_otp`, `aabderrafie/ft_otp`, `bahbibe/ft_otp`, `ColdRainbow/ft_cybersecurity_ft_otp_OTP`, `migueldar/42Cybersec_ft_otp`, `hboissel/ft_otp`, `jternero/ft_otp`, `42-kjikuhar/Cybersecurity-ft_otp-OTP`, `Droied4/piscine-cibersecurity`, `jdecorte-be/cybersec-pool`.

**Código propio de esta investigación** (en `tools/`): `oracle.py`, `run_fixed.py`, `check_ft_otp.py`, `bin_check.sh`, `oathtool.sh`.

---

### Nota de fiabilidad

- «Verificado ejecutando» = salida real de un programa en esta máquina o en Docker (se indica cuál).
- Los repos en Go, C++ y Rust se han leído y su lógica está razonada contra los vectores, pero **no se han compilado** aquí (no hay `go`/`g++`/`cargo` en el host). Si quieres, se compilan en el workbox Linux y se pasan por `bin_check.sh`.
- Los tiempos del apéndice B del RFC 6238 usan una semilla **de 20 bytes**; por eso sus valores no coinciden con la tabla de la §2.4 (semilla de 32 bytes). Son dos conjuntos de vectores distintos, y ambos deben cuadrar.
