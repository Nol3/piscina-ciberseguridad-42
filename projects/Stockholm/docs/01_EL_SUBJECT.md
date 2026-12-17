# Stockholm — el subject, analizado

> Fuente: `piscine-cibersecurity/subjects/stockholm.pdf` (v1.00), leído completo.

## 1. Resumen [PDF]

- Programa llamado **`stockholm`**, para **Linux**, en **VM o Docker**.
- «This project is for educational purposes only.»
- Opciones:
  - `-help` o `-h`: ayuda.
  - `-version` o `-v`: versión.
  - `-reverse` o `-r` **seguida de la clave**: revierte la infección.
  - `-silent` o `-s`: no producen **ninguna** salida.
  - Por defecto: **muestra cada fichero cifrado** durante el proceso.
- «The program have to handle errors and will not stop unexpectedly in any case.»
- Comportamiento:
  - Solo funciona en una carpeta llamada **`infection` en `$HOME`**.
  - Solo actúa sobre ficheros con extensiones **afectadas por WannaCry**
    («You'll have to do a little research on this!»).
  - Cifra el contenido con una clave usando **un algoritmo considerado
    seguro** (se puede usar OpenSSL/libsodium, justificándolo).
  - Renombra añadiendo **`.ft`**; si ya tienen `.ft`, **no se renombran**.
  - La clave **mínimo 16 caracteres**.
  - `-r <clave>` restaura al estado original.
- Entregables: **todo el código fuente**, `Makefile`, y **`README.md` de
  máximo 50 líneas** en la raíz.
- Bonus: no hay bonus listado en este subject (las viñetas de bonus son de
  otros módulos; este PDF pasa directo a submission).

## 2. Contrato → cómo se cumple

| Requisito [PDF] | Dónde |
|---|---|
| `stockholm` Linux | `stockholm` (Python 3, shebang `#!/usr/bin/env python3`) |
| `-h` / `-help` | `parse()` → `HELP` |
| `-v` / `-version` | `parse()` → `stockholm 1.0` |
| `-r` / `-reverse <clave>` | `engine.reverse` |
| `-s` / `-silent` | `log=None` y sin resumen ni errores por pantalla |
| muestra cada cifrado por defecto | `print("  encrypted <rel>")` por fichero |
| no aborta nunca | `try/except` por fichero; errores a `failed`; exit 1 al final |
| solo `$HOME/infection` | `engine.infection_dir()` |
| solo extensiones WannaCry | `ctf/wannacry.py`, 178 extensiones |
| algoritmo seguro | ChaCha20 (RFC 8439) + HMAC-SHA256; PBKDF2 |
| añade `.ft`, no re-renombra | sufijo en `engine`; los `.ft` se saltan |
| clave ≥ 16 | `vault.MIN_KEY_LEN = 16` en las dos direcciones |
| reversión restaura | `decrypt` + `os.chmod` + `os.utime` + nombre original |
| README ≤ 50 líneas | `README.md` (48 líneas, comprobado con `wc -l`) |
| Makefile | `Makefile` |
| código completo | `stockholm`, `ctf/*.py` |

## 3. Decisiones y porqués

### 3.1 Lenguaje: Python 3 sin dependencias

El subject permite cualquier lenguaje y librerías de cifrado (OpenSSL,
libsodium). En vez de depender de `cryptography` (no está en la iMac del
campus y habría que instalarla), se implementa **ChaCha20** en Python puro
(~70 líneas) y se usa `hashlib`/`hmac` de la biblioteca estándar. Ventajas:

- funciona en cualquier Linux con Python 3 sin instalar nada;
- se puede explicar cada línea en la defensa (el evaluador pregunta);
- el algoritmo está estandarizado y hay vectores oficiales para probarlo.

### 3.2 Cifrado: ChaCha20 + HMAC-SHA256 (encrypt-then-MAC)

- **ChaCha20** (RFC 8439): cifrador de flujo, clave 32 B, nonce 12 B,
  contador 32 bits. No necesita padding.
- **PBKDF2-HMAC-SHA256** con sal de 16 B y 200.000 iteraciones deriva 64 B:
  32 para cifrar (`enc_key`) y 32 para autenticar (`mac_key`). La contraseña
  del usuario no se usa directamente como clave.
- **HMAC-SHA256** sobre `cabecera + ciphertext` (`encrypt-then-MAC`): se
  verifica **antes** de descifrar. Con la clave mala, o con un fichero
  manipulado, `decrypt_bytes` lanza `VaultError` y el `.ft` queda intacto.
- **Sal y nonce aleatorios por fichero**: dos ficheros iguales cifrados con la
  misma clave dan ciphertext distinto (no se filtra si son iguales).
- **Metadatos**: `mtime` y `mode` van en la cabecera y se restauran al revés,
  para que «restaurar al estado original» no sea solo el contenido.
- El **nombre original** no va en la cabecera: se recupera quitando `.ft`,
  que es lo que pide el subject.

### 3.3 ¿Por qué no AES?

También valdría (AES-256-CTR + HMAC). ChaCha20 es más sencillo de implementar
sin errores (sin tablas S-box, sin key schedule) y su RFC trae vectores de
prueba; en Python puro es más rápido que AES en software.

### 3.4 Alcance: `$HOME/infection` y extensiones

- La ruta se calcula con `os.path.expanduser("~")` + `infection`. No se usa el
  `cwd`: el subject dice «in a folder called infection in the user's HOME
  directory», no «en el directorio actual».
- `engine._regular_files` recorre con `os.walk(followlinks=False)`, poda los
  directorios que son symlinks y salta ficheros que no son regulares. Si
  siguieras un symlink a `~/.ssh`, cifrarías fuera de `~/infection`.
- La extensión se mira con `name.rsplit(".", 1)[-1].lower()`; la lista es
  `frozenset` con las 178 de `wannacry_extensions.txt` (gist de @xpn,
  contrastada con el blog de Microsoft). `readme.md` no está: no se toca.
- Los `.ft` se saltan en la infección → no se re-cifran ni se renombran a
  `.ft.ft`.

### 3.5 Robustez

- **Escritura atómica**: `tempfile.mkstemp(dir=mismo_dir)` + `os.replace`.
  Si falla a mitad, no queda un `.ft` a medias; el original no se borra hasta
  que el `.ft` está escrito.
- **Un fichero malo no para el proceso**: cada cifrado/descifrado va en
  `try/except`; se anota en `failed` y se sigue.
- **Reversión con destino existente**: si el nombre original ya existe, no se
  sobrescribe; se reporta como fallo y se deja el `.ft`.
- **Sin salida en `-s`**: ni ficheros, ni resumen, ni errores a stderr.
- **Códigos de salida**: 0 normal, 1 si algo falló (clave corta, dir
  inexistente, fichero corrupto), 2 si la opción es inválida.

### 3.6 El Makefile y el contenedor

- `make test` en el host; `make docker-test` dentro de `debian:bookworm-slim`
  con python3 (prueba también permisos y symlinks reales);
  `make demo` ejecuta la demo segura en un `$HOME` de contenedor.
- El `Dockerfile` usa el usuario `student` (no root) y `HOME=/home/student`:
  la demo no puede tocar tus ficheros.

## 4. Trampas

- **Clave corta aceptada** o no validada en `-r` → fallo de contrato.
- **Cifrar `.ft`** otra vez o renombrar `x.ft` a `x.ft.ft`.
- **Cifrar fuera de `~/infection`**: symlinks, `..`, rutas absolutas.
- **Cifrar extensiones que no son de WannaCry** (o una lista inventada).
- **XOR** como «cifrado» → no es considerado seguro.
- **IV/nonce fijo** o reutilizado.
- **`-r` con clave mala que machaca el fichero**: si no autenticas antes de
  descifrar, escribes basura. Aquí el HMAC lo evita.
- **README de 55 líneas** → requisito duro; contar con `wc -l`.
- **Probar con `~/infection` de verdad fuera de Docker** → puedes cifrar tu
  home real. Usa el contenedor o un `HOME` temporal.
- **Que `-s` aún imprima** algo (resumen o errores).
