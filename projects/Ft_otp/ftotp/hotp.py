"""HOTP (RFC 4226) y TOTP (RFC 6238) sin más librería que la estándar.

TOTP no es un algoritmo distinto: es HOTP cuyo contador es el reloj. Por eso
todo lo que hay aquí abajo es ``hotp()``; el TOTP son tres líneas encima.

La semilla son los bytes del hexadecimal (``bytes.fromhex``), que es justo lo
que espera ``oathtool`` cuando le pasas el contenido de ``key.hex``. Derivarla
de otra forma —sha1 del texto, base32 del texto, los caracteres en vez de los
bytes— produce códigos que parecen correctos y no coinciden con la referencia.
"""

import base64
import hashlib
import hmac
import struct
import time
from urllib.parse import quote

DIGITS = 6
STEP = 30

_MAX_COUNTER = (1 << 64) - 1


class SecretError(ValueError):
    """La semilla no sirve: no es hexadecimal o no llega a 64 caracteres."""


def load_secret(text):
    """Convierte el contenido de un fichero de clave en los bytes de la semilla.

    El subject pide "at least 64 hexadecimal characters", así que una clave más
    larga se usa entera: recortarla a 64 daría códigos válidos para nuestras
    pruebas y distintos a los de oathtool en cuanto la clave crece.

    Se ignoran los espacios y los saltos de línea, de modo que un fichero con
    la clave partida en varias líneas también vale.
    """
    seed = "".join(text.split())
    if len(seed) < 64:
        raise SecretError("key must be at least 64 hexadecimal characters")
    if len(seed) % 2:
        raise SecretError("key must have an even number of hexadecimal characters")
    try:
        return bytes.fromhex(seed)
    except ValueError:
        raise SecretError("key must be hexadecimal characters") from None


def hotp(key, counter, digits=DIGITS):
    """RFC 4226: HMAC-SHA1 del contador y truncado dinámico.

    El contador va en 8 bytes big endian y el offset son los cuatro bits bajos
    del último byte del HMAC, no del primero. La máscara 0x7F quita el bit de
    signo del entero de 32 bits que se extrae.
    """
    if not 0 <= counter <= _MAX_COUNTER:
        raise ValueError("counter must fit in 64 bits")
    mac = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F
    truncated = int.from_bytes(mac[offset:offset + 4], "big") & 0x7FFFFFFF
    return str(truncated % 10 ** digits).zfill(digits)


def totp(key, at=None, step=STEP, start=0, digits=DIGITS):
    """RFC 6238: HOTP con contador = floor((ahora - T0) / X)."""
    moment = time.time() if at is None else at
    return hotp(key, (int(moment) - start) // step, digits)


def seconds_left(at=None, step=STEP):
    """Segundos que le quedan al código actual (para el contador de la GUI)."""
    moment = time.time() if at is None else at
    remaining = step - int(moment) % step
    return remaining if remaining <= step else step


def to_base32(key):
    """La semilla como la quieren las apps de autenticación: RFC 4648, sin relleno."""
    return base64.b32encode(key).decode("ascii").rstrip("=")


def provisioning_uri(key, account="42", issuer="ft_otp"):
    """URI que se escribe en el QR. Lleva la semilla, nunca el código actual."""
    return (
        "otpauth://totp/{label}?secret={secret}&issuer={issuer}"
        "&algorithm=SHA1&digits={digits}&period={step}"
    ).format(
        label=quote("%s:%s" % (issuer, account), safe=":"),
        secret=to_base32(key),
        issuer=quote(issuer, safe=""),
        digits=DIGITS,
        step=STEP,
    )
