#!/usr/bin/env python3
"""Batería de aceptación para ft_otp — comprueba el contrato del subject.

No necesita oathtool: el oráculo (oracle.py, validado contra oathtool 2.6.7)
calcula el valor esperado de cada caso.

  # implementación en Python (reloj congelado, determinista)
  python check_ft_otp.py --prog "./ft_otp.py"

  # binario compilado (reloj real: solo compara dentro de la misma franja)
  python check_ft_otp.py --prog "./ft_otp" --mode bin

  # intérprete explícito
  python check_ft_otp.py --prog "python3 ft_otp.py"

Qué comprueba
  1. -g acepta 64 hex y -k coincide con el RFC en dos franjas distintas.
  2. -g acepta MÁS de 64 hex y usa la clave completa (el subject dice "at least 64").
  3. Mayúsculas y salto de línea final no cambian el resultado.
  4. Código con cero inicial: se imprimen los 6 dígitos (026349, no 26349).
  5. Entradas inválidas: 63 hex, no-hex, fichero inexistente, ft_otp.key corrupto.
  6. ft_otp.key no contiene la semilla en claro.
  7. -k imprime el código solo: una línea de exactamente 6 dígitos.
"""
import argparse
import os
import re
import shlex
import shutil
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oracle import hotp, totp  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
RUN_FIXED = os.path.join(HERE, "run_fixed.py")

KEY64 = "3132333435363738393031323334353637383930313233343536373839303132"
KEY128 = KEY64 * 2       # 128 hex = 64 bytes: el subject pide "at least 64"
T1, T2 = 1111111109, 1111111111
T_ZERO = 1111111260          # con KEY64 produce 026349 (cero inicial)

results = []


def record(name, ok, detail=""):
    results.append((ok, name, detail))


class Impl:
    def __init__(self, prog, mode, timeout=30):
        parts = shlex.split(prog)
        # El programa se ejecuta con cwd=directorio temporal, así que las rutas
        # relativas al binario/script hay que absolutizarlas aquí.
        self.prog = []
        for part in parts:
            looks_like_path = ("/" in part or "\\" in part or part.endswith(".py")
                               or part.startswith("."))
            self.prog.append(os.path.abspath(part)
                             if looks_like_path and os.path.exists(part) else part)
        self.mode = mode
        self.timeout = timeout

    def run(self, args, workdir, at=None):
        """Devuelve (exit, stdout, stderr, t_usado)."""
        for _ in range(4):
            if self.mode == "python":
                t = at
                cmd = [sys.executable, RUN_FIXED, str(at)] + self.prog + args
            else:
                t = int(time.time())
                cmd = self.prog + args
            p = subprocess.run(cmd, cwd=workdir, capture_output=True, text=True,
                               timeout=self.timeout)
            if self.mode == "python" or int(time.time()) // 30 == t // 30:
                return p.returncode, p.stdout, p.stderr, t
            time.sleep(1)                       # se cambió la franja: repetir
        return p.returncode, p.stdout, p.stderr, int(time.time())

    def gen(self, workdir, key_text, at, name="key.hex"):
        path = os.path.join(workdir, name)
        with open(path, "w", newline="") as f:
            f.write(key_text)
        return self.run(["-g", name], workdir, at)


def codes(stdout):
    return [ln.strip() for ln in stdout.splitlines() if re.fullmatch(r"\d{6}", ln.strip())]


def gen_and_check(impl, label, key_text, at, expect=None):
    work = tempfile.mkdtemp(prefix="ftotp_")
    try:
        rc, out, err, t = impl.gen(work, key_text, at)
        expect = expect if expect is not None else totp(bytes.fromhex(key_text.strip()), t)
        if rc != 0:
            record(label, False, f"-g falló (exit {rc}): {(err or out).strip()[:120]}")
            return
        rc, out, err, t = impl.run(["-k", "ft_otp.key"], work, at)
        expect = expect if expect is not None else totp(bytes.fromhex(key_text.strip()), t)
        got = codes(out)
        if rc != 0:
            record(label, False, f"-k falló (exit {rc}): {(err or out).strip()[:120]}")
        elif got != [expect]:
            record(label, False, f"-k dio {got or out.strip()[:60]!r}, esperado {expect}")
        else:
            record(label, True, got[0])
    finally:
        shutil.rmtree(work, ignore_errors=True)


def expect_reject(impl, label, key_text, at):
    work = tempfile.mkdtemp(prefix="ftotp_")
    try:
        rc, out, err, _ = impl.gen(work, key_text, at)
        text = (out + err).lower()
        printed = codes(out)
        errorish = any(w in text for w in ("error", "must", "invalid", "no v", "not found",
                                           "denied", "no such", "incorrect", "rechaz"))
        if printed:
            record(label, False, f"aceptó una clave inválida y generó {printed}")
        elif rc != 0 or errorish:
            record(label, True, f"exit {rc}")
        else:
            record(label, False, f"exit 0 y ni un mensaje de error: {out.strip()[:80]!r}")
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prog", required=True, help='p. ej. "./ft_otp.py" o "python3 ft_otp.py"')
    ap.add_argument("--mode", choices=["python", "bin"], default="python")
    ap.add_argument("--timeout", type=int, default=30)
    args = ap.parse_args()
    impl = Impl(args.prog, args.mode, args.timeout)

    if not os.path.exists(os.path.join(os.getcwd(), shlex.split(args.prog)[-1])):
        print(f"aviso: no encuentro {shlex.split(args.prog)[-1]!r} en {os.getcwd()}", file=sys.stderr)

    gen_and_check(impl, "64 hex, franja A", KEY64, T1)
    gen_and_check(impl, "64 hex, franja B (cambia el código)", KEY64, T2)
    gen_and_check(impl, "128 hex: se usa la clave COMPLETA", KEY128, T1)
    gen_and_check(impl, "mayúsculas", KEY64.upper(), T1)
    gen_and_check(impl, "salto de línea final", KEY64 + "\n", T1)
    gen_and_check(impl, "cero inicial (026349)", KEY64, T_ZERO)

    expect_reject(impl, "63 hex rechazada", KEY64[:63], T1)
    expect_reject(impl, "no-hex rechazada", "z" * 64, T1)
    expect_reject(impl, "fichero vacío", "", T1)

    # ft_otp.key no debe contener la semilla en claro + fichero corrupto
    work = tempfile.mkdtemp(prefix="ftotp_")
    try:
        impl.gen(work, KEY64, T1)
        blob = open(os.path.join(work, "ft_otp.key"), "rb").read()
        leak = KEY64.encode() in blob or KEY64.upper().encode() in blob \
            or bytes.fromhex(KEY64) in blob
        record("ft_otp.key sin semilla en claro", not leak,
               "¡la semilla está en claro dentro del fichero!" if leak else f"{len(blob)} bytes")
        with open(os.path.join(work, "ft_otp.key"), "wb") as f:
            f.write(struct.pack(">Q", 42) * 3)
        rc, out, err, _ = impl.run(["-k", "ft_otp.key"], work, T1)
        record("ft_otp.key corrupto no produce código", not codes(out),
               f"exit {rc}, imprimió {codes(out)}" if codes(out) else f"exit {rc}")
        rc, out, err, _ = impl.run(["-k", "no_existe.key"], work, T1)
        record("-k con fichero inexistente no produce código", not codes(out), f"exit {rc}")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    # formato de salida: una línea de exactamente 6 dígitos y nada más
    work = tempfile.mkdtemp(prefix="ftotp_")
    try:
        impl.gen(work, KEY64, T1)
        rc, out, err, t = impl.run(["-k", "ft_otp.key"], work, T1)
        lines = [ln for ln in out.splitlines() if ln.strip()]
        record("-k imprime el código solo", len(lines) == 1 and bool(codes(out)),
               f"stdout={out.strip()[:80]!r}")
    finally:
        shutil.rmtree(work, ignore_errors=True)

    ok = sum(1 for r in results if r[0])
    print()
    for good, name, detail in results:
        print(f"  {'PASA' if good else 'FALLA'}  {name:<42} {detail}")
    print(f"\n{ok}/{len(results)} comprobaciones superadas")
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
