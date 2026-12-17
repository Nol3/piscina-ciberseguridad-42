#!/bin/sh
# inquisitor — comprobaciones de argumentos (sin red, no necesita root).
# Uso: sh tests/test_args.sh     (desde la raíz del proyecto, con ./inquisitor compilado)

set -u
BIN=${BIN:-./inquisitor}
FAIL=0
ok()   { printf '  [OK]   %s\n' "$1"; }
fail() { printf '  [FAIL] %s\n' "$1"; FAIL=1; }

if [ ! -x "$BIN" ]; then
    echo "no existe $BIN (haz: make)"; exit 2
fi

echo "== inquisitor argumentos =="

"$BIN" -h >/dev/null 2>&1
[ $? -eq 0 ] && ok "-h sale con 0" || fail "-h no sale con 0"

"$BIN" >/dev/null 2>&1
[ $? -eq 2 ] && ok "sin argumentos -> exit 2" || fail "sin argumentos no devuelve 2"

"$BIN" 172.29.0.20 02:42:ac:1d:00:14 172.29.0.30 >/dev/null 2>&1
[ $? -eq 2 ] && ok "3 argumentos -> exit 2" || fail "3 argumentos no devuelve 2"

"$BIN" 999.29.0.20 02:42:ac:1d:00:14 172.29.0.30 02:42:ac:1d:00:1e >/dev/null 2>&1
[ $? -eq 2 ] && ok "IP inválida -> exit 2" || fail "IP inválida no devuelve 2"

"$BIN" 172.29.0.20 zz:42:ac:1d:00:14 172.29.0.30 02:42:ac:1d:00:1e >/dev/null 2>&1
[ $? -eq 2 ] && ok "MAC inválida -> exit 2" || fail "MAC inválida no devuelve 2"

"$BIN" 172.29.0.20 02:42:ac:1d:00:14 172.29.0.20 02:42:ac:1d:00:14 >/dev/null 2>&1
[ $? -eq 2 ] && ok "IP-src == IP-target -> exit 2" || fail "IP repetida no devuelve 2"

"$BIN" -Z 172.29.0.20 02:42:ac:1d:00:14 172.29.0.30 02:42:ac:1d:00:1e >/dev/null 2>&1
[ $? -eq 2 ] && ok "opción desconocida -> exit 2" || fail "opción desconocida no devuelve 2"

"$BIN" -i >/dev/null 2>&1
[ $? -eq 2 ] && ok "-i sin interfaz -> exit 2" || fail "-i sin interfaz no devuelve 2"

if [ "$FAIL" -eq 0 ]; then
    echo "== RESULTADO: OK =="; exit 0
fi
echo "== RESULTADO: FALLOS =="; exit 1
