# Stockholm — guía de estudio: cómo funciona por dentro

Lee esto con `stockholm`, `ctf/chacha20.py`, `ctf/vault.py`, `ctf/engine.py`,
`ctf/wannacry.py` y `tests/*.py` abiertos.

---

## 1. Panorama

```
./stockholm <clave>
      │  parse argv: acción (infect/reverse), clave, silent
      ▼
ctf/engine.py
      │  os.walk($HOME/infection, followlinks=False)
      │  salta symlinks, no regulares, *.ft, extensiones fuera de la lista
      ▼
ctf/vault.py  ──►  ctf/chacha20.py
      │  PBKDF2(clave, salt) -> enc_key || mac_key
      │  header = FT1\0 | salt | nonce | mtime | mode
      │  ct     = ChaCha20(enc_key, nonce, data)
      │  tag    = HMAC-SHA256(mac_key, header || ct)
      ▼
fichero:  header (44 B) | tag (32 B) | ct      + renombrar a .ft
```

Y al revés, `-r <clave>` hace lo mismo con `decrypt_bytes` (verifica HMAC
antes de descifrar) y quita `.ft`, restaura `mode` y `mtime`.

---

## 2. ChaCha20 en 30 segundos

ChaCha20 es un **cifrador de flujo**:

1. Con `(key, nonce, counter)` construye un **bloque de 64 bytes** de
   keystream: es una función pseudoaleatoria (la salida no se puede predecir
   sin la clave).
2. Ese bloque se **XOR-ea** con 64 bytes de plaintext → 64 bytes de ciphertext.
3. Para el siguiente bloque se incrementa `counter` (1, 2, 3…).

Por eso descifrar es la **misma operación**: `XOR(XOR(x, ks), ks) = x`.

### El bloque (`ctf/chacha20.py:block`)

- **Estado**: 16 palabras de 32 bits =
  `constantes (4)` + `clave (8)` + `contador (1)` + `nonce (3)`.
- **Constantes** `"expand 32-byte k"` en little-endian:
  `0x61707865, 0x3320646e, 0x79622d32, 0x6b206574`.
- **Quarter round** `(a,b,c,d)`:
  ```
  a += b; d ^= a; d <<<= 16
  c += d; b ^= c; b <<<= 12
  a += b; d ^= a; d <<<= 8
  c += d; b ^= c; b <<<= 7
  ```
  Todo módulo 2³²; `<<<` es rotación a la izquierda.
- **20 rondas** = 10 veces: 4 quarter rounds por columnas + 4 por diagonales.
- **Suma final**: `salida[i] = working[i] + estado[i]` (sin carry fuera de
  32 bits).
- Se serializa con `struct.pack("<16I", …)` (little-endian) → 64 bytes.

### Verificación contra el RFC 8439

- §2.3.2: bloque con `key=00..1f`, `counter=1`, `nonce=000000090000004a00000000`
  → `10f1e7e4…3c4e`. Está en `tests/test_chacha20.py`.
- §2.4.2: cifrado del texto «Ladies and Gentlemen…» → `6e2e359a…874d`.
- Si esos dos vectores pasan, la implementación es la de ChaCha20 estándar
  (no una «parecida»).

### Por qué ChaCha20 y no AES

- Implementar AES-256-CTR en Python puro exige tablas S-box, expansión de
  clave, InvMixColumns… y es fácil equivocarse en un detalle.
- ChaCha20 son sumas, XOR y rotaciones: 4 constantes + 4 operaciones.
- En software (sin AES-NI) ChaCha20 es más rápido que AES.

---

## 3. El formato del fichero (`ctf/vault.py`)

```
 0            4      4+16=20       20+12=32    40   44        76
 ┌────────────┬──────────┬───────────┬─────┬─────┬──────────┬─────────────┐
 │ FT1\0      │ salt 16  │ nonce 12  │mtime│mode │ HMAC 32  │ ciphertext  │
 └────────────┴──────────┴───────────┴─────┴─────┴──────────┴─────────────┘
```

- **`MAGIC = b"FT1\x00"`**: identifica el formato. `decrypt_bytes` lo mira
  antes de nada.
- **`salt`** (16 B, aleatoria): evita que dos ficheros con la misma clave y el
  mismo contenido compartan clave derivada; también hace inútil una rainbow
  table de contraseñas.
- **`nonce`** (12 B, aleatorio): ChaCha20 con la misma (clave, nonce, contador)
  repetida filtraría el XOR de dos plaintexts. Nunca se reutiliza.
- **`mtime` (8 B) y `mode` (4 B)**: para devolver al fichero su fecha y sus
  permisos al revertir.
- **`HMAC-SHA256` (32 B)**: cubre `cabecera || ciphertext`.
  `hmac.compare_digest` evita timing attacks al comparar.
- **`ciphertext`**: el ChaCha20 de los datos con contador inicial 1.

### Derivación de claves

```
material = PBKDF2-HMAC-SHA256(clave_usuario_utf8, salt, 200_000, 64)
enc_key  = material[0:32]
mac_key  = material[32:64]
```

- **Por qué PBKDF2**: la contraseña del usuario puede ser débil; 200.000
  iteraciones encarecen la fuerza bruta. La sal evita tablas precalculadas.
- **Por qué dos claves**: separación de dominios criptográficos; no se usa la
  misma clave para cifrar y autenticar.
- **Por qué 64 bytes en una sola llamada**: es el mismo coste que dos
  derivaciones y evita duplicar iteraciones.

### Encrypt-then-MAC y la clave mala

`decrypt_bytes`:

1. Comprueba tamaño y magic.
2. Recalcula el HMAC con la clave derivada.
3. `if not compare_digest(tag, expected): raise VaultError(...)`.
4. **Solo si coincide** descifra con ChaCha20.

Consecuencia: `./stockholm -r` con la clave mala **no escribe nada**; cada
`.ft` se reporta como fallo y se queda igual. El test
`test_wrong_key_leaves_everything_intact` lo verifica byte a byte.

---

## 4. El motor (`ctf/engine.py`)

### Recorrido seguro

```python
for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
    dirnames[:] = sorted(d for d in dirnames if not os.path.islink(...))
    for name in sorted(filenames):
        full = os.path.join(dirpath, name)
        if os.path.islink(full) or not os.path.isfile(full):
            continue
        yield full
```

- **`followlinks=False`** y poda explícita de directorios symlink: no se
  sale de `~/infection`.
- **`os.path.islink(full)`**: un symlink a `~/.bashrc` tiene extensión `.bashrc`
  (no afectada), pero un symlink `foto.jpg -> /etc/shadow` sí pasaría el
  filtro de extensión. Se salta igual.
- **`os.path.isfile`** (después de descartar symlinks) evita FIFOs, sockets
  o dispositivos, que bloquearían una lectura.
- Orden estable (`sorted`) para que la salida sea reproducible.

### Cifrar un fichero (`_encrypt_one`)

```python
st = os.stat(path)
data = open(path, "rb").read()
blob = vault.encrypt_bytes(data, password, st.st_mtime, stat.S_IMODE(st.st_mode))
_write_atomic(os.path.dirname(path), path + ".ft", blob)
os.unlink(path)
```

- Se lee todo el fichero en memoria (los ficheros de `~/infection` son
  pequeños; se documenta la limitación).
- **`_write_atomic`**: `tempfile.mkstemp(dir=mismo directorio)` → escribe →
  `os.replace(tmp, target)` (rename atómico en POSIX) → si algo falla,
  `os.unlink(tmp)`.
- **El original se borra al final**: si el proceso muere entre `os.replace` y
  `os.unlink`, quedan el original y el `.ft`; no se pierde nada.
- La extensión no se cambia en la cabecera; el nombre original era
  `path` y el nuevo es `path + ".ft"`.

### Descifrar (`_decrypt_one`)

```python
data, mtime, mode = vault.decrypt_bytes(blob, password)   # lanza si HMAC mal
target = path[:-3]                                         # quita ".ft"
if os.path.exists(target): raise VaultError("destination already exists")
_write_atomic(dir, target, data)
os.chmod(target, mode & 0o7777)
os.utime(target, (mtime, mtime))
os.unlink(path)
```

- Si el nombre original ya existe, **no se sobrescribe**.
- Se restauran permisos y fecha (en Linux; en Windows `chmod` solo cambia
  readonly, por eso el test se salta esa comprobación en `nt`).

### Informe y fallos

`infect`/`reverse` devuelven un `Report` con `done`, `skipped` (con motivo) y
`failed` (con motivo). La CLI imprime el resumen y devuelve 1 si `failed` no
está vacío. Un fichero sin permisos de lectura no detiene el resto.

---

## 5. La CLI (`stockholm`) sin argparse

`argparse` no acepta bien `-help` (una sola raya, palabra larga) como opción:
las trata como `-h -e -l -p`. Por eso se parsea a mano en `parse()`:

| Argumento | Efecto |
|---|---|
| `-h`, `-help`, `--help` | ayuda (exit 0) |
| `-v`, `-version`, `--version` | `stockholm 1.0` (exit 0) |
| `-s`, `-silent`, `--silent` | `silent = True` |
| `-r`, `-reverse`, `--reverse` + siguiente arg | modo reverse, clave |
| `-rCLAVE`, `-r=CLAVE`, `-reverse=CLAVE` | también aceptado |
| `CLAVE` suelta | modo infect con esa clave |
| cualquier otra `-x` | error de uso (exit 2) |

- **Clave < 16** → `stderr` y exit 1 (también en `engine`/`vault`).
- **`-s`** → no se imprime nada, ni siquiera errores (solo códigos de salida).
- **`~/infection` inexistente** → error claro y exit 1.

---

## 6. Los tests: qué cubren

| Fichero | Qué prueba |
|---|---|
| `test_chacha20.py` | vectores RFC 8439 (bloque y cifrado), roundtrip, tamaños |
| `test_vault.py` | roundtrip (también vacío), sal/nonce distintos, clave mala, bit flip, magic, clave corta |
| `test_engine.py` | solo afectados; no sale de `~/infection`; `.ft` no se re-cifra; restaura bytes/mtime/mode; clave mala deja todo; symlinks; log |
| `test_cli.py` | `-h`, `-version`, opción mala, clave corta, roundtrip, `-s` sin salida, `-r` con clave mala, dir inexistente |

`make test` en host, `make docker-test` en Debian (con permisos reales).

---

## 7. Qué se rompe y cómo se diagnostica

| Síntoma | Causa | Arreglo |
|---|---|---|
| `KeyError: 'ctf'` al ejecutar | no estás en el directorio del repo o falta `ctf/` | ejecuta `./stockholm` desde `projects/Stockholm` |
| todos los ficheros se saltan | extensión no está en la lista | mira `ctf/wannacry.py`; añade la extensión si es de WannaCry |
| `-r` dice «integrity check failed» en todo | clave incorrecta | la clave es la misma que se usó al cifrar |
| no restaura permisos en Windows | `chmod` limitado en NTFS | es normal; en Linux/Docker sí |
| un `.ft` no se revierte | no es un `.ft` válido o el destino existe | mira el mensaje de `failed` |
| el test de symlink se salta | el sistema no permite crear symlinks | en Linux/Docker no se salta |
