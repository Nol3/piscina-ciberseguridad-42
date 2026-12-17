"""Guardar la semilla cifrada en ft_otp.key.

El subject pide almacenarla "safely ... encrypted" y no dice nada más, así que
conviene poder defender cada decisión del formato:

* No hay AES en la librería estándar. Escribir un AES a mano sería más código y
  más formas de equivocarse que montar un cifrador de flujo con HMAC-SHA256,
  que es la primitiva que sí tenemos.
* El flujo es HMAC-SHA256(clave_cifrado, nonce || contador): la construcción
  CTR de siempre. Sin la contraseña, el fichero no dice nada.
* Encrypt-then-MAC: la etiqueta cubre cabecera y ciphertext y se comprueba
  antes de descifrar, de modo que un byte cambiado es un error y nunca una
  semilla distinta que produzca códigos plausibles y falsos.
* PBKDF2-HMAC-SHA256 con sal nueva de 16 bytes por fichero: lo único que hay
  que adivinar es la contraseña, y cada intento cuesta 200.000 iteraciones.

Formato (enteros big endian):

    magic    4   b"FOTP"
    version  1   1
    kdf      1   1 = PBKDF2-HMAC-SHA256
    reserva  2   0
    salt    16   sal del PBKDF2
    nonce   12   nonce del cifrador de flujo
    ct       n   semilla XOR flujo
    tag     32   HMAC-SHA256 de todo lo anterior

No se distingue "contraseña incorrecta" de "fichero manipulado": con esta
construcción son el mismo fallo, y decirlo así es más honesto que inventar una
heurística.
"""

import hashlib
import hmac
import os
import struct

MAGIC = b"FOTP"
VERSION = 1
KDF_PBKDF2_SHA256 = 1
ITERATIONS = 200_000

SALT_LEN = 16
NONCE_LEN = 12
TAG_LEN = 32

_HEADER = struct.Struct(">4sBBH%ds%ds" % (SALT_LEN, NONCE_LEN))


class VaultError(Exception):
    """El fichero de clave no se puede leer o la contraseña no es la correcta."""


def _derive_keys(passphrase, salt):
    master = hashlib.pbkdf2_hmac(
        "sha256", passphrase.encode("utf-8"), salt, ITERATIONS, dklen=32
    )
    enc_key = hmac.new(master, b"ft_otp:encryption", hashlib.sha256).digest()
    mac_key = hmac.new(master, b"ft_otp:authentication", hashlib.sha256).digest()
    return enc_key, mac_key


def _keystream(enc_key, nonce, length):
    blocks = []
    for counter in range((length + 31) // 32):
        blocks.append(
            hmac.new(enc_key, nonce + struct.pack(">I", counter), hashlib.sha256).digest()
        )
    return b"".join(blocks)[:length]


def _xor(data, stream):
    return bytes(left ^ right for left, right in zip(data, stream))


def encrypt(seed, passphrase):
    """Devuelve el contenido completo de ft_otp.key para una semilla."""
    if not passphrase:
        raise VaultError("empty passphrase")
    salt = os.urandom(SALT_LEN)
    nonce = os.urandom(NONCE_LEN)
    enc_key, mac_key = _derive_keys(passphrase, salt)
    header = _HEADER.pack(MAGIC, VERSION, KDF_PBKDF2_SHA256, 0, salt, nonce)
    ciphertext = _xor(seed, _keystream(enc_key, nonce, len(seed)))
    tag = hmac.new(mac_key, header + ciphertext, hashlib.sha256).digest()
    return header + ciphertext + tag


def decrypt(blob, passphrase):
    """Descifra el contenido de ft_otp.key y devuelve la semilla."""
    if not passphrase:
        raise VaultError("empty passphrase")
    if len(blob) < _HEADER.size + TAG_LEN:
        raise VaultError("key file is truncated")
    header = blob[:_HEADER.size]
    magic, version, kdf, _, salt, nonce = _HEADER.unpack(header)
    if magic != MAGIC:
        raise VaultError("not a ft_otp key file")
    if version != VERSION:
        raise VaultError("unsupported key file version (%d)" % version)
    if kdf != KDF_PBKDF2_SHA256:
        raise VaultError("unsupported key derivation")

    ciphertext = blob[_HEADER.size:-TAG_LEN]
    tag = blob[-TAG_LEN:]
    enc_key, mac_key = _derive_keys(passphrase, salt)
    expected = hmac.new(mac_key, header + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise VaultError("wrong passphrase or corrupted key file")
    return _xor(ciphertext, _keystream(enc_key, nonce, len(ciphertext)))


def write(path, blob):
    """Escribe el fichero con permisos de propietario (0600) y sin dejar restos."""
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as handle:
        handle.write(blob)


def read(path):
    with open(path, "rb") as handle:
        return handle.read()
