#!/bin/sh
# Reverse me — verificación de laboratorio (Linux; usa gcc y los binarios del intra).
#
# Uso:
#   sh tests/verify.sh
#   ORIG=/ruta/a/ex04/reverseme sh tests/verify.sh
#
# Comprueba, para level1..level3:
#   1. la contraseña entregada valida el binario ORIGINAL ("Good job.")
#   2. source.c compila y reproduce el mismo comportamiento con esa contraseña
#   3. con una contraseña mala, el original y el compilado dicen "Nope."
#   4. el bonus: el binario parcheado acepta cualquier contraseña

set -u

HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$HERE/.." && pwd)
ORIG=${ORIG:-"$ROOT/../../piscine-cibersecurity/ex04/reverseme"}
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

FAIL=0
ok()   { printf '  [OK]   %s\n' "$1"; }
fail() { printf '  [FAIL] %s\n' "$1"; FAIL=1; }

run_with() {   # run_with <bin> <input> -> stdout+stderr
    printf '%s\n' "$2" | "$1" 2>&1
}

echo "== Reverse me verification =="
if [ ! -x "$ORIG/level1/level1" ]; then
    echo "No encuentro los binarios originales en $ORIG"
    echo "Pásalos con: ORIG=/ruta/a/reverseme sh tests/verify.sh"
    exit 2
fi

for level in level1 level2 level3; do
    echo "-- $level"
    pass=$(tr -d '\r\n' < "$ROOT/$level/password")
    if [ -z "$pass" ]; then
        fail "password vacío"
        continue
    fi
    out=$(run_with "$ORIG/$level/$level" "$pass")
    printf '%s' "$out" | grep -q 'Good job' && ok "original acepta la password ($pass)" \
        || fail "el original NO acepta la password: $out"

    if ! gcc -O0 -w -o "$TMP/$level" "$ROOT/$level/source.c" 2>"$TMP/$level.err"; then
        fail "source.c no compila: $(cat "$TMP/$level.err" | head -2)"
        continue
    fi
    out=$(run_with "$TMP/$level" "$pass")
    printf '%s' "$out" | grep -q 'Good job' && ok "source.c compilado acepta la password" \
        || fail "source.c compilado NO acepta la password: $out"

    bad='esto-no-es-la-password-123'
    out_orig=$(run_with "$ORIG/$level/$level" "$bad")
    out_src=$(run_with "$TMP/$level" "$bad")
    printf '%s' "$out_orig" | grep -q 'Nope' && ok "original rechaza una password mala" \
        || fail "el original no dijo Nope con password mala: $out_orig"
    printf '%s' "$out_src" | grep -q 'Nope' && ok "source.c rechaza una password mala" \
        || fail "source.c no dijo Nope con password mala: $out_src"
done

echo "-- bonus: parches"
if python3 "$ROOT/bonus/patch.py" "$ORIG" "$TMP/patched" >"$TMP/patch.log" 2>&1; then
    ok "patch.py aplicó los 3 parches (BuildID y bytes verificados)"
    for level in level1 level2 level3; do
        out=$(printf 'lo_que_sea\n' | "$TMP/patched/$level/$level" 2>&1)
        printf '%s' "$out" | grep -q 'Good job' && ok "$level parcheado acepta cualquier contraseña" \
            || fail "$level parcheado no aceptó una contraseña cualquiera: $out"
    done
else
    fail "patch.py falló: $(cat "$TMP/patch.log")"
fi

if [ "$FAIL" -eq 0 ]; then
    echo "== RESULTADO: OK =="
    exit 0
fi
echo "== RESULTADO: FALLOS =="
exit 1
