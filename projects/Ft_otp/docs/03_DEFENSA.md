# ft_otp — defensa

> Todo lo que hay que enseñar, en el orden en que se enseña, con los comandos
> exactos y las respuestas a las preguntas que caen. La defensa es oral: si no
> puedes explicar una línea, esa línea sobra.

---

## 1. Guion de diez minutos

Prepara la carpeta con `key.hex` (una semilla cualquiera de 64 hex) y **sin**
`ft_otp.key`.

### Minuto 0–1 · Qué es

> «Es un generador de contraseñas de un solo uso basadas en tiempo: el mismo
> sistema que Google Authenticator. Guarda una semilla cifrada y, cada vez que se
> le pide, calcula el código de 6 dígitos de la franja de 30 segundos. Está hecho
> con la librería estándar de Python: el algoritmo es mío, no de una librería de
> TOTP, que además está prohibida por el subject.»

### Minuto 1–3 · El mandatory, en dos comandos

```console
$ ./ft_otp -g key.hex
New passphrase for ft_otp.key: ********
Repeat it: ********
Key was successfully saved in ft_otp.key.

$ ./ft_otp -k ft_otp.key
138967
```

Enseñar la comparación con la referencia **en la misma franja**:

```console
$ oathtool --totp $(cat key.hex)
138967
```

Y el fichero: `ls -l ft_otp.key` (100 bytes, `-rw-------`) y `od -An -tx1 ft_otp.key`
(no se ve la semilla). Si hay tiempo, `grep "$(cat key.hex)" ft_otp.key` no
encuentra nada.

### Minuto 3–5 · El algoritmo

Dibujar en la pizarra las cuatro líneas de `hotp()` y contar el ejemplo del RFC:

> «HMAC-SHA1 de la semilla con el contador en 8 bytes big endian. Del último byte
> salen los 4 bits bajos: ese es el offset. Cojo cuatro bytes desde ahí, quito el
> bit de signo y hago módulo un millón. TOTP es esto con contador = tiempo/30.»

Enseñar el cero a la izquierda (`026349` no es `26349`) y explicar por qué se
formatea: porque el subject exige siempre 6 dígitos.

### Minuto 5–7 · El fichero cifrado

> «La contraseña pasa por PBKDF2 con 200.000 iteraciones y una sal nueva por
> fichero; de ahí salen dos claves, una para cifrar y otra para autenticar. El
> cifrado es HMAC-SHA256 en modo contador, y la etiqueta se comprueba antes de
> descifrar: si alguien cambia un byte, el programa dice que el fichero está mal
> en vez de inventarse una semilla.»

Demostración de corrupción:

```console
$ printf '\x41' | dd of=ft_otp.key bs=1 seek=40 conv=notrunc status=none
$ ./ft_otp -k ft_otp.key
./ft_otp: error: wrong passphrase or corrupted key file
```

### Minuto 7–9 · Los bonus

```console
$ ./ft_otp -k ft_otp.key -q seed.png         # QR con la semilla
$ ./ft_otp -k ft_otp.key --counter 5         # HOTP del RFC 4226
$ ./ft_otp --gui                             # la ventana
```

> «El QR lleva la semilla en base32, no el código actual: un QR con el código
> caducaría a los 30 segundos. Lo escaneo con el móvil y comparo con lo que
> imprime `-k`; y aparte comparé la matriz módulo a módulo con `python-qrcode` y
> la leí con `zbarimg`, porque un QR que parece un QR no tiene por qué ser
> legible.»

### Minuto 9–10 · Cierre

> «El mandatory no tiene ninguna dependencia: se clona, se ejecuta y funciona.
> Los bonus tampoco. La suite son 80 pruebas y las dos verificaciones externas
> (vectores del RFC y `oathtool`) están en el repo.»

---

## 2. Matriz requisito → prueba

| Requisito del subject | Cómo se demuestra | Prueba automática |
|---|---|---|
| ejecutable `ft_otp` | `./ft_otp --version` | `test_cli.test_direct_execution_uses_the_shebang` |
| `-g` con fichero hex ≥64 | `./ft_otp -g key.hex` | `test_generate_from_file` |
| `-g` con clave de 64 | `./ft_otp -g $(cat key.hex)` | `test_generate_from_bare_hex` |
| guarda cifrado en `ft_otp.key` | `od` no muestra la semilla; sin contraseña no hay código | `test_key_file_does_not_contain_the_seed`, `test_wrong_passphrase_prints_no_code` |
| `-k` imprime 6 dígitos | `./ft_otp -k ft_otp.key` | `test_code_is_six_digits_and_matches_the_rfc` |
| HOTP RFC 4226 | `--counter 0..9` | `test_rfc4226_appendix_d`, `test_hotp_counter_matches_the_algorithm` |
| TOTP RFC 6238 | comparación con `oathtool` en dos franjas | `test_known_values_for_our_seed`, `test_different_code_next_step` |
| formato fijo de 6 dígitos | `026349` | `test_leading_zeros_are_kept`, `test_number_of_digits` |
| «at least 64» | clave de 128 hex | `test_longer_than_64_uses_everything`, `test_longer_key_uses_the_whole_seed` |
| sin librería de TOTP | `grep -Rn "import pyotp\|import otplib\|import onetimepass" .` | no devuelve nada (revisión manual) |
| bonus QR | escanear `seed.png` | `test_qr.py` + comparación con `python-qrcode` |
| bonus GUI | `./ft_otp --gui` | `test_gui.py` (Xvfb) |
| errors no rompen | 63 hex, no-hex, corrupto, sin fichero | `TestErrors` (7 pruebas) |

---

## 3. Las catorce preguntas

**1. ¿Qué es el truncado dinámico?**
Coger cuatro bytes del HMAC a partir de un offset que dan los cuatro bits bajos
del último byte, quitar el bit de signo y hacer módulo 10⁶. Se llama dinámico
porque el offset cambia con cada HMAC.

**2. ¿Por qué el offset sale del último byte y no del primero?**
Porque lo dice el RFC 4226: `offset = hs[19] & 0xf`. Es una forma barata de que
el código dependa de todo el HMAC, incluida su cola.

**3. ¿Por qué 8 bytes de contador?**
El RFC 4226 define el contador como un entero de 8 bytes big endian. Con 4 bytes
funcionaría hasta 2³², pero el mensaje del HMAC cambiaría y ningún código
coincidiría con la referencia.

**4. ¿Qué diferencia hay entre HOTP y TOTP?**
Solo el contador: HOTP lo incrementa en cada uso (evento), TOTP lo deriva del
reloj (`time()/30`). El algoritmo de cálculo es el mismo, y por eso aquí hay una
sola función `hotp()`.

**5. ¿Cómo garantizas los 6 dígitos?**
`str(num % 10**6).zfill(6)`. El módulo da el número y `zfill` repone los ceros.
Uno de cada diez códigos empieza por cero, así que el fallo aparece «a veces» y es
el más difícil de creer cuando te lo señalan.

**6. ¿Por qué no usas una librería de TOTP?**
Porque el subject lo prohíbe expresamente: la librería haría «el trabajo sucio» y
el proyecto puntúa cero. Aquí lo único que se usa es `hmac`, que es la primitiva
criptográfica, no el OTP.

**7. ¿Cómo se guarda la semilla y qué pasa si alguien copia `ft_otp.key`?**
Cifrada con una contraseña: PBKDF2 (200k iteraciones, sal de 16 bytes) → dos
claves → HMAC-CTR para el cifrado y HMAC-SHA256 para la integridad. Si alguien
copia el fichero sin la contraseña, no tiene la semilla; si tiene la contraseña,
tiene tu segundo factor, porque la semilla **es** el factor.

**8. ¿Por qué HMAC-CTR y no AES?**
Porque no hay AES en la librería estándar y el proyecto no instala dependencias.
Escribir AES a mano sería más código y más riesgo que construir el cifrador con
la primitiva que sí existe. La etiqueta HMAC cubre lo que un cifrador de flujo no
da: integridad.

**9. ¿Por qué compruebas la etiqueta antes de descifrar?**
Para que un fichero manipulado sea un error y no una semilla basura que produzca
un código plausible. Se llama encrypt-then-MAC y es el orden que recomienda la
literatura.

**10. ¿Qué pasa si te equivocas de contraseña?**
Se deriva otra clave, la etiqueta no coincide y el programa sale con error. No se
puede distinguir «contraseña mala» de «fichero roto», y es a propósito: con
encrypt-then-MAC son el mismo suceso.

**11. ¿El código cambia cada cuánto?**
Cada 30 segundos. `time() // 30` da el número de franja; dentro de la misma
franja el código es idéntico, y al pasar a la siguiente cambia. En la GUI se ve
el contador.

**12. ¿Qué pasa si el reloj está desfasado?**
El código sale mal: TOTP asume relojes sincronizados (NTP). El validador suele
aceptar la franja anterior y la siguiente; el generador no debe adivinar. Es una
de las razones por las que TOTP no sustituye a una contraseña, sino que se suma.

**13. ¿Qué has hecho en el bonus?**
QR con la semilla en base32 (no con el código), comprobado escaneándolo y
comparándolo con `-k`; y una ventana que reutiliza el mismo módulo, con contador
y QR, sin romper la línea de comandos. El QR está verificado además contra
`python-qrcode` módulo a módulo y leído con `zbarimg`.

**14. ¿Qué no cubre tu solución?**
El cifrado no protege de malware en la máquina (la semilla está en memoria al
generar), no añade resistencia a phishing (el código se puede pedir en tiempo
real) y no sustituye a un segundo factor hardware. Y el QR soporta versiones 1–10
y nivel M, que es lo que necesita una URI `otpauth://`, no cualquier QR del mundo.

---

## 4. Las trampas del módulo (y cómo están evitadas)

Salen de leer 16 repos de compañeros; están documentadas en
`../ft_otp_research/INVESTIGACION_FT_OTP.md`.

| Trampa | Qué hace | Aquí |
|---|---|---|
| `-g` recibe el hex por la línea de comandos y no un fichero | el evaluador hace `-g key.txt` y falla | acepta fichero **y** cadena |
| recortar la clave a 64 | códigos correctos hasta que la clave es más larga | se usa entera |
| derivar la semilla de `sha1(texto_hex)` o base32 del texto | nunca coincide con `oathtool` | `bytes.fromhex` |
| `str(num)[-6:]` | pierde los ceros a la izquierda | `zfill(6)` |
| imprimir «OTP: 123456» | el evaluador compara cadenas | solo el código |
| guardar el OTP en vez de la semilla | el código no cambia nunca | se guarda la semilla |
| clave de descifrado dentro del fichero o al lado | cifrado decorativo | contraseña → PBKDF2 |
| `.env` obligatorio / `input()` / shebang con ruta personal | el programa no arranca en la evaluación | sin dependencias del entorno |

---

## 5. Frases que no conviene decir

- «Lo he hecho con pyotp pero solo un poco». Prohibido es prohibido.
- «El cifrado es un XOR con una constante, pero eso el subject no lo mira».
  Te lo van a mirar, y es la primera pregunta.
- «Los ceros a la izquierda casi nunca pasan». Pasan uno de cada diez códigos.
- «La GUI es la parte principal». La parte principal es el mandatory; la GUI es
  un cliente.
- «No sé por qué funciona, pero coincide con oathtool». Si coincide y no sabes
  por qué, no puedes defenderlo.

---

## 6. Antes de entrar

```bash
make test                      # 80 pruebas
bash demo/demo.sh              # el guion completo, sin tocar tu ft_otp.key
./ft_otp -g key.hex && oathtool --totp $(cat key.hex) && ./ft_otp -k ft_otp.key
```

Y ten a mano `key.hex` de prueba: si el evaluador quiere una clave nueva,
`openssl rand -hex 32 > key.hex` y repites la demo en diez segundos.
