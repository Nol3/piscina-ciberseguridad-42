#!/usr/bin/env python3
"""Ejecuta un programa Python con el reloj congelado en un instante Unix.

Sirve para probar cualquier implementación de ft_otp de forma determinista:
los vectores de referencia dejan de depender de la suerte de la franja de 30 s.

  python run_fixed.py 1111111109 ./ft_otp.py -k ft_otp.key
  python run_fixed.py 1111111260 ./ft_otp.py -k ft_otp.key   # código con cero inicial

Solo funciona con programas Python: parchea time.time() y time.time_ns() antes
de ejecutar el script como __main__. Para binarios compilados usa faketime
(ver faketime_check.sh).
"""
import io
import os
import runpy
import sys
import time

if len(sys.argv) < 3:
    sys.exit("uso: run_fixed.py <timestamp_unix> <script.py> [args...]")

fixed = int(sys.argv[1])
target = sys.argv[2]
sys.argv = [target] + sys.argv[3:]

# El script debe poder importar sus propios módulos vecinos.
sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.abspath(target)))

time.time = lambda: float(fixed)
time.time_ns = lambda: fixed * 10 ** 9

buf, real = io.StringIO(), sys.stdout
sys.stdout = buf
status = 0
try:
    runpy.run_path(target, run_name="__main__")
except SystemExit as exc:
    status = exc.code if isinstance(exc.code, int) else (0 if exc.code is None else 1)
except Exception as exc:                                    # noqa: BLE001
    sys.stdout = real
    print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
    status = 1
finally:
    sys.stdout = real
sys.stdout.write(buf.getvalue())
sys.exit(status)
