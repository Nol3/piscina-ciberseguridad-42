"""ChaCha20 (RFC 8439) en Python puro, sin dependencias externas.

Solo se implementa el cifrador de flujo (bloque + XOR); el Poly1305 del RFC
no se usa porque Stockholm autentica con HMAC-SHA256 por separado
(construcción encrypt-then-MAC, ver vault.py).

Se eligió ChaCha20 porque:
  * es un cifrador de flujo considerado seguro (RFC 8439, usado por TLS,
    SSH, WireGuard);
  * no necesita relleno ni IV aleatorio por bloque: nonce de 12 bytes y
    contador;
  * su núcleo son sumas, XOR y rotaciones de 32 bits: 40 líneas de Python
    legible, sin tablas como AES.
"""

import struct

MASK32 = 0xFFFFFFFF
_BLOCK_SIZE = 64


def _rotl(value, count):
    """Rotación circular a la izquierda de 32 bits."""
    return ((value << count) & MASK32) | (value >> (32 - count))


def _quarter_round(state, a, b, c, d):
    """Quarter round de ChaCha (RFC 8439 §2.1)."""
    state[a] = (state[a] + state[b]) & MASK32
    state[d] = _rotl(state[d] ^ state[a], 16)
    state[c] = (state[c] + state[d]) & MASK32
    state[b] = _rotl(state[b] ^ state[c], 12)
    state[a] = (state[a] + state[b]) & MASK32
    state[d] = _rotl(state[d] ^ state[a], 8)
    state[c] = (state[c] + state[d]) & MASK32
    state[b] = _rotl(state[b] ^ state[c], 7)


def block(key, counter, nonce):
    """Devuelve el bloque de keystream de 64 bytes para (key, counter, nonce)."""
    if len(key) != 32:
        raise ValueError("ChaCha20 key must be 32 bytes")
    if len(nonce) != 12:
        raise ValueError("ChaCha20 nonce must be 12 bytes")
    if not 0 <= counter <= MASK32:
        raise ValueError("counter out of range")

    constants = (0x61707865, 0x3320646E, 0x79622D32, 0x6B206574)  # "expand 32-byte k"
    words = struct.unpack("<8I", key) + struct.unpack("<3I", nonce)
    state = list(constants) + list(words[:8]) + [counter] + list(words[8:])
    working = state[:]
    for _ in range(10):                       # 10 dobles rondas = 20 rondas
        # rondas por columnas
        _quarter_round(working, 0, 4, 8, 12)
        _quarter_round(working, 1, 5, 9, 13)
        _quarter_round(working, 2, 6, 10, 14)
        _quarter_round(working, 3, 7, 11, 15)
        # rondas por diagonales
        _quarter_round(working, 0, 5, 10, 15)
        _quarter_round(working, 1, 6, 11, 12)
        _quarter_round(working, 2, 7, 8, 13)
        _quarter_round(working, 3, 4, 9, 14)
    return struct.pack("<16I", *((working[i] + state[i]) & MASK32 for i in range(16)))


def chacha20_xor(key, nonce, data, counter=1):
    """Cifra o descifra `data` con ChaCha20 (la misma operación XOR)."""
    out = bytearray(len(data))
    for offset in range(0, len(data), _BLOCK_SIZE):
        keystream = block(key, counter + offset // _BLOCK_SIZE, nonce)
        chunk = data[offset:offset + _BLOCK_SIZE]
        out[offset:offset + len(chunk)] = bytes(a ^ b for a, b in zip(chunk, keystream))
    return bytes(out)
