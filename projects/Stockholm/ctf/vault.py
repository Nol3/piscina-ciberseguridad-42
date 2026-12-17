"""Formato de fichero cifrado de Stockholm y derivación de claves.

Cada fichero cifrado queda así (cabecera de 44 bytes + etiqueta de 32 + datos):

    offset  tamaño  campo
    0       4       MAGIC = b"FT1\\x00"
    4       16      salt  (aleatoria por fichero, para PBKDF2)
    20      12      nonce (aleatorio por fichero, para ChaCha20)
    32      8       mtime original (big endian, para restaurar la fecha)
    40      4       mode original  (big endian, permisos)
    44      32      HMAC-SHA256(mac_key, cabecera + ciphertext)
    76      ...     ciphertext = ChaCha20(enc_key, nonce, plaintext)

Las claves salen de la contraseña con PBKDF2-HMAC-SHA256 (200.000 vueltas,
sal de 16 bytes) partido en dos mitades de 32: enc_key y mac_key.
El HMAC se verifica ANTES de descifrar y de tocar el fichero: con una clave
incorrecta el HMAC no coincide y el fichero original queda intacto.
"""

import hashlib
import hmac
import os
import struct

from . import chacha20

MAGIC = b"FT1\x00"
SALT_LEN = 16
NONCE_LEN = 12
PBKDF2_ITERATIONS = 200_000
HEADER_LEN = 4 + SALT_LEN + NONCE_LEN + 8 + 4      # 44
TAG_LEN = 32
MIN_KEY_LEN = 16


class VaultError(Exception):
    """Fichero que no es de Stockholm, clave incorrecta o dato corrupto."""


def derive_keys(password, salt):
    """PBKDF2-SHA256 -> (enc_key de 32 bytes, mac_key de 32 bytes)."""
    if len(password) < MIN_KEY_LEN:
        raise VaultError("key must be at least %d characters" % MIN_KEY_LEN)
    material = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS, dklen=64
    )
    return material[:32], material[32:]


def _header(password, salt, nonce, mtime, mode):
    enc_key, mac_key = derive_keys(password, salt)
    header = (
        MAGIC
        + salt
        + nonce
        + struct.pack(">QI", int(mtime) & 0xFFFFFFFFFFFFFFFF, int(mode) & 0xFFFF)
    )
    return header, enc_key, mac_key


def encrypt_bytes(data, password, mtime, mode, salt=None, nonce=None):
    """Devuelve el blob completo (cabecera + HMAC + ciphertext)."""
    salt = os.urandom(SALT_LEN) if salt is None else salt
    nonce = os.urandom(NONCE_LEN) if nonce is None else nonce
    header, enc_key, mac_key = _header(password, salt, nonce, mtime, mode)
    ciphertext = chacha20.chacha20_xor(enc_key, nonce, data, counter=1)
    tag = hmac.new(mac_key, header + ciphertext, hashlib.sha256).digest()
    return header + tag + ciphertext


def decrypt_bytes(blob, password):
    """Verifica el HMAC y devuelve (plaintext, mtime, mode)."""
    if len(blob) < HEADER_LEN + TAG_LEN:
        raise VaultError("file too short to be encrypted by stockholm")
    if blob[:4] != MAGIC:
        raise VaultError("bad magic (not a stockholm .ft file)")
    header = blob[:HEADER_LEN]
    salt = blob[4:4 + SALT_LEN]
    nonce = blob[4 + SALT_LEN:4 + SALT_LEN + NONCE_LEN]
    mtime, mode = struct.unpack(">QI", blob[32:HEADER_LEN])
    tag = blob[HEADER_LEN:HEADER_LEN + TAG_LEN]
    ciphertext = blob[HEADER_LEN + TAG_LEN:]
    _, enc_key, mac_key = _header(password, salt, nonce, mtime, mode)
    expected = hmac.new(mac_key, header + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise VaultError("integrity check failed (wrong key or corrupted file)")
    return chacha20.chacha20_xor(enc_key, nonce, ciphertext, counter=1), mtime, mode
