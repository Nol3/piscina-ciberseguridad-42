#!/usr/bin/env python3
"""Oráculo HOTP/TOTP (RFC 4226 / RFC 6238) — SOLO stdlib.

No es una solución del proyecto: son las seis líneas del algoritmo que tú tienes
que escribir. Sirve para comprobar que tu truncado dinámico, tu contador y tu
relleno de ceros son correctos, y para generar valores de referencia.

  python oracle.py --key 3132...32                 # TOTP de la franja actual
  python oracle.py --key <hex> --at 1111111109     # TOTP de un instante dado
  python oracle.py --key <hex> --counter 5         # HOTP contador 5

Validado contra oathtool 2.6.7 y contra los vectores de los RFC:
  RFC 4226 Apéndice D (contadores 0..9)  -> 755224 287082 359152 ...
  RFC 6238 Apéndice B (SHA-1, 8 dígitos) -> 94287082 07081804 ...
"""
import argparse
import hashlib
import hmac
import struct
import time


def hotp(key: bytes, counter: int, digits: int = 6) -> str:
    mac = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F                                   # último nibble
    code = struct.unpack(">I", mac[offset:offset + 4])[0] & 0x7FFFFFFF
    return str(code % (10 ** digits)).zfill(digits)           # ceros a la izquierda


def totp(key: bytes, ts: int | None = None, step: int = 30, digits: int = 6) -> str:
    return hotp(key, (ts if ts is not None else int(time.time())) // step, digits)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--key", required=True, help="semilla en hexadecimal (>= 64 chars)")
    p.add_argument("--at", type=int, help="instante Unix para TOTP (por defecto: ahora)")
    p.add_argument("--counter", type=int, help="contador HOTP (si se indica, modo HOTP)")
    p.add_argument("--digits", type=int, default=6)
    a = p.parse_args()
    raw = bytes.fromhex(a.key.strip())
    if a.counter is not None:
        print(hotp(raw, a.counter, a.digits))
    else:
        print(totp(raw, a.at, digits=a.digits))
