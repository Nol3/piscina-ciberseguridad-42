#!/usr/bin/env bash
# Demostración de la defensa, en orden y sin tocar tu ft_otp.key:
# genera una semilla de prueba en un directorio temporal y lo borra al salir.
#
#   make demo
#
# Si quieres enseñar el prompt de la contraseña, quita la variable
# FT_OTP_PASSPHRASE de este script: lo que hace es precisamente eso.

set -euo pipefail

ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && { pwd -W 2>/dev/null || pwd; })
PROGRAM="$ROOT/ft_otp"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

step() { printf "\n\033[1m== %s\033[0m\n" "$1"; }

cd "$WORK"

step "1. Una semilla: 64 caracteres hexadecimales (32 bytes)"
SEED=$(python3 -c "import secrets; print(secrets.token_hex(32))")
printf '%s' "$SEED" > key.hex
echo "key.hex = $SEED"
echo "son $(wc -c < key.hex) caracteres, el mínimo que pide el subject"

step "2. Guardarla cifrada: ./ft_otp -g key.hex"
FT_OTP_PASSPHRASE="demo-para-la-defensa" "$PROGRAM" -g key.hex
echo "ft_otp.key: $(wc -c < ft_otp.key) bytes"
echo "--- primeros bytes (cabecera FOTP + version + kdf) ---"
od -An -tx1 -N 8 ft_otp.key
echo "--- la semilla no aparece en claro ---"
if grep -q "$SEED" ft_otp.key 2>/dev/null; then echo "¡MAL!"; else echo "no aparece (bien)"; fi

step "3. El código de esta franja: ./ft_otp -k ft_otp.key"
CODE=$(FT_OTP_PASSPHRASE="demo-para-la-defensa" "$PROGRAM" -k ft_otp.key)
echo "código = $CODE   (quedan $((30 - $(date +%s) % 30)) s de esta franja)"

step "4. La misma cuenta con la herramienta de referencia"
if command -v oathtool >/dev/null 2>&1; then
    REF=$(oathtool --totp "$(cat key.hex)")
    echo "oathtool = $REF"
    [ "$CODE" = "$REF" ] && echo "coinciden (esto es lo que hará el evaluador)" \
                         || echo "NO coinciden: algo va mal"
else
    echo "oathtool no está instalado. En el workbox: apt install oathtool"
    echo "o con Docker:  docker run --rm ftotp-oracle oathtool --totp $SEED"
fi

step "5. Bonus: el QR con la semilla (no con el código)"
FT_OTP_PASSPHRASE="demo-para-la-defensa" "$PROGRAM" -k ft_otp.key -q seed.png >/dev/null 2>&1
echo "seed.png: $(wc -c < seed.png) bytes"
echo "es la URI otpauth:// con la semilla en base32; escanéala con el móvil"
echo
echo "--- el mismo QR en la terminal ---"
PYTHONPATH="$ROOT" python3 - "$SEED" <<'PY'
import sys
from ftotp import hotp, qr
print(qr.to_ascii(hotp.provisioning_uri(bytes.fromhex(sys.argv[1])), border=1))
PY

step "6. Bonus: HOTP del RFC 4226 con un contador fijo"
echo -n "contador 5 -> "
FT_OTP_PASSPHRASE="demo-para-la-defensa" "$PROGRAM" -k ft_otp.key --counter 5

step "7. Y la ventana"
echo "en la defensa:  ./ft_otp --gui   (abre ft_otp.key del directorio actual)"

printf "\n\033[1mListo. El directorio temporal se borra al salir.\033[0m\n"
