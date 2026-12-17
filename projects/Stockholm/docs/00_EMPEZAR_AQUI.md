# Stockholm — empieza aquí

> Módulo 5 de la Piscine de Ciberseguridad de 42. Subject v1.00.
> Ransomware didáctico: cifra `~/infection` (solo extensiones WannaCry),
> añade `.ft`, y se revierte con la clave.

## 1. Estado verificado

| Comprobación | Resultado |
|---|---|
| Tests en Windows (Python 3.14) | **24 tests OK** (1 skip: symlinks) |
| Tests en Linux (WSL Ubuntu, Python 3.12) | **24 tests OK** |
| Tests en Docker (Debian 12 + Python 3.11) | **24 tests OK** |
| Demo en Docker (`make demo`) | cifra 4, deja `readme.md`; restaura 4; clave mala no toca nada |
| ChaCha20 contra vectores RFC 8439 (§2.3.2 y §2.4.2) | OK |
| `README.md` | **48 líneas** (máximo 50) |
| Dependencias | ninguna: Python 3 y librería estándar |

## 2. Plan de estudio en tres pasadas

### Pasada 1 — el contrato (15 min)

Lee `01_EL_SUBJECT.md` (o el PDF `stockholm.pdf`, 6 páginas) y contesta:

- ¿En qué carpeta actúa y cuál es la ruta exacta?
- ¿Qué lista de extensiones y de dónde sale?
- ¿Qué significan `-h`, `-v`, `-r`, `-s`? ¿Cuál es el comportamiento por
  defecto respecto a la salida?
- ¿Cuántas líneas como máximo tiene `README.md`?
- ¿Cuándo se evalúa el bonus?

### Pasada 2 — la cripto y el formato (50 min)

Con `02_GUIA_DE_ESTUDIO.md` y el código abierto:

1. Entiende **por qué ChaCha20** y no AES: cifrador de flujo, nonce de 12 B,
   sin relleno; 40 líneas de Python.
2. Dibuja el fichero cifrado:

   ```
   FT1\0 | salt 16 | nonce 12 | mtime 8 | mode 4 | HMAC 32 | ciphertext ...
   ```
3. Entiende **encrypt-then-MAC**: el HMAC cubre cabecera + ciphertext y se
   verifica **antes** de descifrar. Por eso una clave mala deja el `.ft` igual.
4. Entiende **PBKDF2** (por qué 200.000 vueltas y sal aleatoria por fichero).
5. Recorre `engine.py`: `os.walk(followlinks=False)`, sería de symlinks, `.ft`
   ya no se toca, extensión en la lista, escritura atómica con `os.replace`.

### Pasada 3 — demo en Docker (10 min)

```bash
make docker-test     # 24 tests en Debian
make demo            # cifra / restaura / prueba clave mala
make up              # shell dentro del contenedor
```

**Nunca** ejecutes Stockholm sobre tu `$HOME` real: la demo usa `/home/student`
dentro del contenedor (su `~/infection` es suya).

## 3. Las tres decisiones que te van a preguntar

1. **ChaCha20 + HMAC-SHA256 (encrypt-then-MAC) con PBKDF2**: cifra de verdad
   y detecta clave mala antes de tocar nada.
2. **Solo `~/infection` y solo extensiones de WannaCry** (178) con
   `os.walk(followlinks=False)`: ni un fichero de fuera, ni un symlink.
3. **Atómico**: escritura a un temporal en el mismo directorio + `os.replace`,
   para que un fallo a mitad no deje ficheros corruptos.

Sigue con `03_DEFENSA.md`.
