# ft_otp — notas de fondo

> La teoría que hay detrás del módulo, en el orden en que se entiende: qué
> problema resuelve un OTP, cómo se construye, qué se puede atacar y por qué el
> fichero se guarda así. Sin fórmulas decorativas.

---

## 1. El problema: contraseñas

Una contraseña es un secreto compartido que no caduca. Sus tres fallos clásicos:
se reutiliza, se filtra en una brecha y se puede adivinar. El segundo factor
arregla el tercero (algo que tienes, además de algo que sabes) y el OTP arregla
el segundo: aunque el servidor sufra una brecha, el secreto que guarda sirve para
verificar, no para generar.

Un OTP no es «una contraseña más corta»: es un valor **derivado** de un secreto y
de un contador (eventos o tiempo), que solo es válido una vez y durante una
ventana corta.

---

## 2. HOTP (RFC 4226)

- **Secreto**: `K`, una cadena de bytes (aquí, la semilla; 20 bytes como mínimo
  en el RFC, 32 en este proyecto).
- **Contador**: `C`, entero que se incrementa con cada uso. El servidor y el
  cliente llevan la misma cuenta.
- **Cálculo**: `HOTP(K, C) = truncar(HMAC-SHA1(K, C))`, donde el contador va en
  8 bytes big endian.

El truncado existe porque el HMAC son 20 bytes (160 bits) y un código de 6
dígitos necesita ~20 bits. En vez de cortar siempre por el mismo sitio, el RFC
elige el offset con los cuatro bits bajos del último byte: así el código depende
de todo el hash y no solo de su comienzo.

**Ventana de resincronización**: en HOTP el contador se puede desincronizar (el
usuario pulsa dos veces). El servidor suele aceptar los `N` siguientes valores.
En TOTP el problema equivalente es el desfase de reloj.

---

## 3. TOTP (RFC 6238)

`TOTP(K, T) = HOTP(K, floor((T - T0) / X))`, con `T0 = 0` y `X = 30` segundos por
convenio.

- **Ventaja**: no hay estado. Cliente y servidor solo necesitan el secreto y un
  reloj más o menos sincronizado.
- **Riesgo**: si el reloj se desfasa más de una franja, el código no vale. Los
  validadores aceptan típicamente ±1 franja (90 segundos en total) y algunos
  registran el desfase para corregirlo.
- **Por qué 30 segundos**: es el equilibrio entre seguridad y usabilidad que
  recomienda el RFC. Más corto, el usuario no llega a teclearlo; más largo, la
  ventana de reutilización crece.

---

## 4. El secreto es simétrico (y eso lo cambia todo)

TOTP no es criptografía de clave pública: **el mismo secreto genera y verifica**.
Consecuencias que hay que saber decir:

1. El servidor guarda la semilla; si la filtra, el atacante genera códigos.
2. El código no prueba identidad, prueba posesión del secreto en ese instante.
3. Por eso el segundo factor se combina con la contraseña, no la sustituye.
4. Por eso el fichero de la semilla se cifra: es el factor completo.

---

## 5. Ataques y límites

| Ataque | Qué pasa con TOTP |
|---|---|
| Fuerza bruta del código | 10⁶ posibilidades por franja; los servidores limitan intentos. Aquí no hay servidor: el límite es la ventana de 30 s |
| Replay | El validador debe rechazar un código ya usado dentro de su franja (`MUST NOT accept the second attempt`, RFC 6238) |
| Phishing en tiempo real | El atacante pide el código y lo usa al momento; TOTP no lo evita (FIDO2 sí) |
| MITM | Si el atacante ve el código y lo usa antes de que caduque, entra; el cifrado del canal no basta |
| Robo del fichero | Si está cifrado, necesita la contraseña; si no, tiene el factor |
| Malware en la máquina | La semilla está en memoria al generar: no hay defensa posible en software |
| Desfase de reloj | Código inválido; se corrige con NTP o tolerancia del validador |

Ninguno de estos ataques se «arregla» en este proyecto: el módulo implementa el
protocolo, no el servidor. Saber decirlo es parte de la nota.

---

## 6. Guardar la semilla: KDF y cifrado

### Por qué no `sha256(contraseña)`

Un hash simple es rapidísimo: con GPU se prueban miles de millones de
contraseñas por segundo. Un KDF está pensado para ser **lento** y **salado**.

- **Sal**: aleatoria por fichero, se guarda junto al ciphertext. Evita que dos
  ficheros con la misma contraseña tengan la misma clave y mata las tablas
  precalculadas.
- **Iteraciones**: 200.000 en PBKDF2-HMAC-SHA256. Cada intento cuesta; el
  legítimo paga una vez, el atacante paga por cada candidata.
- **Alternativas**: scrypt y Argon2 son mejores contra GPU/ASIC; no están en la
  librería estándar, así que aquí no se usan y se dice por qué.

### Cifrado de flujo

`ciphertext = mensaje XOR flujo`, con `flujo = PRF(clave, nonce || contador)`.
Ventajas: no necesita relleno (el mensaje puede tener cualquier longitud) y es
trivial de implementar. Requisito absoluto: **el nonce no se repite nunca con la
misma clave**. Aquí es aleatorio de 12 bytes por fichero.

### Encrypt-then-MAC

1. Se cifra.
2. Se calcula `tag = HMAC(mac_key, cabecera || ciphertext)`.
3. Al leer, se comprueba el tag **antes** de descifrar.

Si se hiciera al revés (MAC-then-encrypt o sin MAC), un cambio de un bit
produciría basura silenciosa. Con AEAD (AES-GCM, ChaCha20-Poly1305) esto viene
incluido; sin él, se construye con HMAC.

---

## 7. QR (ISO/IEC 18004), lo justo

- **Versiones 1–40**, lado `17 + 4·versión` módulos.
- **Niveles de corrección**: L 7 %, M 15 %, Q 25 %, H 30 % de módulos recuperables.
- **Reed-Solomon**: los codewords de datos se agrupan en bloques y cada bloque
  lleva su propia corrección. Por eso un QR arañado sigue leyéndose.
- **Máscaras**: se aplica una XOR periódica para evitar zonas grandes del mismo
  color; se elige la que menos penaliza según cuatro reglas del estándar.
- **Capacidad en modo byte, nivel M**: versión 1 = 14 bytes, versión 10 = 213
  bytes. Una URI `otpauth://` completa (132 bytes) entra en versión 8.

Detalle que se pregunta: **`otpauth://` lleva la semilla en base32, no el
código**. Si llevara el código, el QR caducaría en 30 segundos.

---

## 8. Glosario

| Término | Significado |
|---|---|
| **semilla / secret** | los bytes que generan los códigos; el factor completo |
| **HOTP** | OTP basado en contador de eventos (RFC 4226) |
| **TOTP** | OTP basado en tiempo (RFC 6238) |
| **truncado dinámico** | reducción del HMAC a ~31 bits con offset variable |
| **nonce** | número que se usa una sola vez por clave en un cifrador de flujo |
| **salt** | valor aleatorio que se añade a la contraseña antes del KDF |
| **KDF** | función de derivación de claves, lenta a propósito (PBKDF2, scrypt, Argon2) |
| **AEAD** | cifrado autenticado con datos asociados (GCM, ChaCha20-Poly1305) |
| **encrypt-then-MAC** | cifrar y después autenticar el ciphertext |
| **base32** | codificación de 5 bits por carácter que usan las apps de autenticación |
| **otpauth** | esquema de URI que registra una cuenta en una app de autenticación |
| **ventana** | número de franjas que el validador acepta alrededor de la actual |
