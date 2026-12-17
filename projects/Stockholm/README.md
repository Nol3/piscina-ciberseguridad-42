# Stockholm · Piscina de Ciberseguridad 42

> **Módulo 5 de 8 · Malware / criptografía · Python 3 (solo stdlib) · 24 tests OK**
>
> - **Qué hace:** ransomware didáctico: cifra `~/infection` con extensiones de WannaCry, añade `.ft` y `-r <clave>` restaura.
> - **Stack:** Python 3.8+ stdlib (`hashlib`, `hmac`, `struct`, `secrets`, `os`); Docker opcional para los tests.
> - **Puntos de interés:** ChaCha20 RFC 8439 en Python puro, PBKDF2-HMAC-SHA256 (200 000 vueltas), encrypt-then-MAC con HMAC-SHA256, escritura atómica, 178 extensiones de WannaCry.
> - **Verificado:** 24 tests (Windows, WSL y Docker Debian 12); `make demo` cifra, restaura y rechaza una clave mala sin tocar nada.

## Uso

```bash
make up                     # construye la imagen y abre shell en el contenedor
./stockholm <clave>         # cifra ~/infection (>= 16 caracteres)
./stockholm -r <clave>      # revierte   ·   -s: silencioso   ·   -h / -v
make test                   # 24 tests en el host
make docker-test            # los mismos tests en Debian
```

## Cómo funciona

Cada fichero cifrado: `FT1\0 | salt 16 | nonce 12 | mtime 8 | mode 4 | HMAC-SHA256 32 | ciphertext`.
Clave: usuario (>= 16) → PBKDF2-HMAC-SHA256 (200.000 vueltas, sal) → `enc_key` + `mac_key`;
ChaCha20 con nonce aleatorio por fichero. El HMAC se verifica antes de descifrar (una clave mala
no toca nada). Solo actúa en `~/infection` sobre las 178 extensiones de WannaCry
(`ctf/wannacry.py`), no sigue symlinks, no re-cifra `.ft` y restaura `mtime` y permisos.

## Estructura

`stockholm` (CLI) · `ctf/chacha20.py` · `ctf/vault.py` · `ctf/wannacry.py` · `ctf/engine.py` ·
`tests/` (24 tests) · `demo/demo.sh` · `docs/` (00–04 y NOTAS) · `Dockerfile` · `docker-compose.yml`

## Aprendizajes clave

- ChaCha20 son unas 40 líneas de núcleo; testéalo con los vectores del RFC 8439.
- Encrypt-then-MAC: verificar el HMAC **antes** de descifrar; clave mala = error, no basura.
- Sal y nonce aleatorios por fichero: dos ficheros iguales no producen el mismo cifrado.
- `$HOME/infection` (no el cwd) y `os.walk(followlinks=False)` acotan el radio de acción.

## Notas de seguridad y ética

Uso educativo exclusivo en VM/Docker aislado. Nunca lo ejecutes en un equipo real: cifra
ficheros sin preguntar. El subject lo plantea como laboratorio de malware.

## Punto final — aprendizaje

[`docs/04_APRENDIZAJE.md`](docs/04_APRENDIZAJE.md): checklist, autoexamen y micro-reto.
Guía extendida [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md) · defensa [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md).
