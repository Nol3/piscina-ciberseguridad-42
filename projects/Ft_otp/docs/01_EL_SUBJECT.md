# ft_otp — el subject, analizado

> `Subjects/otp.pdf`, versión 1.00. Este documento traduce el PDF a un contrato
> comprobable y deja por escrito cada decisión, para que no haya sorpresas en la
> defensa.

---

## 1. Qué pide, literalmente

| # | Requisito del subject | Cómo está hecho aquí |
|---|---|---|
| 1 | «The executable must be named **ft_otp**» | `./ft_otp`, con shebang y bit de ejecución |
| 2 | `-g`: recibe una clave **hexadecimal de al menos 64 caracteres** y la guarda **cifrada** en `ft_otp.key` | `-g` acepta fichero o cadena; valida ≥64 y hexadecimal; cifra con contraseña |
| 3 | `-k`: genera una contraseña temporal a partir de la clave del argumento y la imprime en stdout | descifra, calcula el TOTP de la franja actual, imprime 6 dígitos |
| 4 | «must use the **HOTP algorithm (RFC 4226)**» | `hotp()` es RFC 4226 puro; `-k` lo llama con el contador temporal |
| 5 | «must always contain the same format, i.e. **6 digits**» | `%06d`: 026349 se imprime 026349, no 26349 |
| 6 | Librería TOTP **prohibida** | no hay ninguna: HMAC-SHA1 con `hmac` + `struct` |
| 7 | El software de referencia que elijas **se usa en tu evaluación** | se elige `oathtool`, y todo el proyecto está construido para coincidir con él |
| 8 | Bonus: QR con la semilla + interfaz gráfica, **solo si el mandatory es perfecto** | `-q` y `--gui`, hechos **después** de que el mandatory estuviera en verde |

El ejemplo del PDF, reconstruido (la tabla del PDF sale descolocada al extraer el
texto, pero el orden es este):

```console
$ echo -n "NEVER GONNA GIVE YOU UP" > key.txt
$ ./ft_otp -g key.txt
./ft_otp: error: key must be 64 hexadecimal characters.     # 25 caracteres
$ openssl rand -hex 32 > key.hex ; wc -c key.hex
64 key.hex
$ ./ft_otp -g key.hex
Key was successfully saved in ft_otp.key.
$ ./ft_otp -k ft_otp.key
836492
$ sleep 60 ; ./ft_otp -k ft_otp.key
123518
```

De ahí salen los tres detalles que el texto no dice claro: **el argumento de
`-g` es un fichero**, **sin salto de línea** (`echo -n`) y **el código cambia al
cambiar la franja de 30 s**.

---

## 2. Las cinco ambigüedades (y qué se decidió)

### 2.1 `-g`: ¿fichero o cadena hexadecimal?

La prosa dice *«The program receives as argument a hexadecimal key of at least 64
characters»*, pero el ejemplo pasa `./ft_otp -g key.txt` y el mensaje de error
habla de 64 caracteres hexadecimales.

**Decisión**: aceptar las dos. Si el argumento es un fichero que existe, se lee;
si no lo es pero es hexadecimal de ≥64 caracteres, se usa tal cual; si no es
ninguna de las dos cosas, error que menciona ambas posibilidades.

Coste: un `if`. Beneficio: si el evaluador hace `./ft_otp -g key.hex` funciona, y
si hace `./ft_otp -g $(cat key.hex)` también. En la defensa se cuenta como
decisión consciente, no como duda.

### 2.2 «at least 64» frente a «key must be 64»

La prosa dice **al menos** 64; el mensaje del ejemplo dice 64. Se implementa
«al menos» y **se usa la clave entera**.

Esto no es un detalle: recortar a 64 caracteres produce códigos correctos para
cualquier clave de exactamente 64 y **distintos a los de `oathtool`** en cuanto
la clave crece. Comprobado: con 128 caracteres hexadecimales, `oathtool` da
`008706` donde una implementación que recorta da `138967`.

### 2.3 «encrypted»: ¿qué cifrado?

El subject no fija algoritmo ni formato. Se eligió:

- **contraseña del usuario** (no una clave metida en el código),
- **PBKDF2-HMAC-SHA256**, 200.000 iteraciones, sal aleatoria de 16 bytes por
  fichero,
- cifrado de flujo **HMAC-SHA256 en modo contador** con nonce aleatorio,
- **etiqueta HMAC-SHA256** sobre cabecera y ciphertext, comprobada antes de
  descifrar.

Motivo de fondo: no hay AES en la librería estándar, y escribir un AES a mano en
una piscine es más código y más formas de equivocarse que montar el cifrador con
la primitiva que sí existe. Está razonado en `02_GUIA_DE_ESTUDIO.md`.

### 2.4 ¿`-k` recibe el fichero o la clave?

*«generates a new temporary password based on the key given as argument»*: el
argumento es el fichero `ft_otp.key` que produjo `-g`. Es lo que hace el ejemplo
y lo que se implementa.

### 2.5 HOTP frente a TOTP

El subject pide «HOTP (RFC 4226)» pero describe un TOTP («expire after a few
minutes»). No es contradicción: TOTP es HOTP con el reloj como contador.

**Decisión**: el algoritmo es uno solo, `hotp(key, counter)`. `-k` lo llama con
`time() // 30`. Además hay `--counter N`, que ejecuta el HOTP puro del RFC 4226:
sirve para enseñar en la defensa que el contador es lo único que cambia.

---

## 3. Qué NO pide (no lo confundas con requisitos)

- **No** pide QR ni GUI: son bonus, y su evaluación depende del mandatory.
- **No** pide SHA-256 ni SHA-512 (el RFC 6238 los permite; el subject fija SHA-1
  al referenciar RFC 4226 y `oathtool --totp` usa SHA-1 por defecto).
- **No** pide ventana de tolerancia ±30 s: eso es del validador, no del
  generador.
- **No** pide fichero de configuración, ni variable de entorno, ni puerto web.
  Aquí existen `FT_OTP_PASSPHRASE` y `--passphrase-file` **solo** para poder
  automatizar; sin ellos el programa pide la contraseña por teclado como
  cualquier herramienta que cifra algo.

---

## 4. Por qué Python

- La nota no depende del lenguaje; el subject lo deja abierto.
- La lógica propia se ve mejor: `hmac` y `struct` son la primitiva y el empaquetado,
  no el OTP. Nadie puede decir que la librería hizo el trabajo.
- Cero instalación en la iMac del campus: no hay `pip`, no hay `make` que
  compile, no hay riesgo de que falte `libssl-dev` en la evaluación.
- El QR en Python puro es posible (y verificable); en C habría sido el doble de
  código para el mismo bonus.

Si algún evaluador pregunta «¿por qué no C?», la respuesta es la de arriba:
el subject no puntúa el lenguaje, y en Cybersec el objetivo es entender el
protocolo, no pelearse con `unsigned char`.

---

## 5. Cómo se pierde este módulo (riesgos reales)

1. **Usar `pyotp` o similar**: prohibido explícitamente, puntúa cero.
2. **Recortar la clave a 64**: falla en cuanto la clave es más larga.
3. **Perder ceros a la izquierda**: un código de 5 dígitos es un fallo visible.
4. **Imprimir adornos**: el evaluador compara la salida con `oathtool`; `OTP:
   123456` no es `123456`.
5. **Guardar el OTP en vez de la semilla**: el código deja de cambiar (le pasa al
   repo Ruby que hay en esta misma carpeta, módulo 2, `ex02/HOTP`).
6. **Cifrar con la llave al lado**: `ft_otp.key` con la clave de descifrado dentro
   no protege de nada, y es la primera pregunta de la defensa.
7. **Depender del entorno**: `.env` obligatorio, `input()` sin salida, shebang con
   una ruta personal, exigir que el fichero se llame `*.hex`. Todo eso tumba la
   evaluación aunque el algoritmo sea perfecto.
8. **No entregar el mandatory antes de tocar el bonus**: el bonus se evalúa
   después, y si el mandatory no está íntegro, vale cero.

---

## 6. Lo que hay que poder decir en una frase

- **Qué hace**: guarda una semilla cifrada y calcula el código de 6 dígitos de la
  franja de 30 segundos, igual que Google Authenticator.
- **Cómo**: HMAC-SHA1 del contador temporal, truncado dinámico, módulo 10⁶.
- **Por qué así**: porque es el RFC, porque `oathtool` es la referencia que se usa
  en la evaluación, y porque no hay ninguna librería haciendo el trabajo.
- **Qué protege el cifrado**: el fichero en reposo; sin la contraseña no hay
  semilla, y con un byte cambiado no hay código, hay un error.
