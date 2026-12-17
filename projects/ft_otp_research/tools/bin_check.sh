#!/usr/bin/env bash
# Comprueba un ft_otp COMPILADO exactamente como lo verá el evaluador: Linux,
# reloj congelado con libfaketime y oathtool como referencia.
#
#   ./bin_check.sh ./ft_otp              # usa una clave de 64 hex y otra de 128
#   ./bin_check.sh ./ft_otp key.hex      # con tu propia clave
#
# Todo ocurre dentro de un contenedor Debian (faketime + oathtool + toolchain),
# así que funciona igual desde Windows con Docker Desktop.
set -euo pipefail
IMG=ftotp-lab
PROG=${1:?uso: bin_check.sh <programa> [key.hex]}
KEYFILE=${2:-}
PROG_ABS=$(cd "$(dirname "$PROG")" && pwd -W 2>/dev/null || pwd)/$(basename "$PROG")
DIR=$(dirname "$PROG_ABS")

if ! docker image inspect "$IMG" >/dev/null 2>&1; then
  echo "[*] construyendo $IMG (una vez) ..." >&2
  ctx=".ftotp-ctx-$$"; mkdir -p "$ctx"
  cat > "$ctx/Dockerfile" <<'EOF'
FROM debian:bookworm-slim
RUN apt-get update -qq && \
    apt-get install -y -qq oathtool faketime gcc libc6-dev make python3 >/dev/null && \
    rm -rf /var/lib/apt/lists/*
WORKDIR /w
EOF
  docker build -q -t "$IMG" "$(cd "$ctx" && { pwd -W 2>/dev/null || pwd; })" >/dev/null
  rm -rf "$ctx"
fi

if [ -z "$KEYFILE" ]; then
  KEY64=3132333435363738393031323334353637383930313233343536373839303132
  printf '%s' "$KEY64" > "$DIR/_k64.hex"
  printf '%s' "$KEY64$KEY64" > "$DIR/_k128.hex"
  KEYS="_k64.hex _k128.hex"
else
  KEYS=$(basename "$KEYFILE")
fi

MSYS_NO_PATHCONV=1 docker run --rm ${FT_OTP_PASSPHRASE:+-e FT_OTP_PASSPHRASE} -v "$DIR:/w" -w /w "$IMG" bash -c '
set -u
prog=./'"$(basename "$PROG_ABS")"'
fail=0
# Los instantes van en MITAD de su franja de 30 s, no cerca del borde: libfaketime
# congela el reloj pero sigue avanzando con el tiempo real, y este programa lee
# el reloj después de descifrar (PBKDF2 tarda lo suyo).  Empezando en el segundo
# 15 de la franja, un arranque de un par de segundos no cambia de ventana.
for k in '"$KEYS"'; do
  printf "%-12s " "[$k]"
  rm -f ft_otp.key
  out=$($prog -g "$k" 2>&1) || { echo "FALLA en -g: $out"; fail=1; continue; }
  ok=1
  for T in 1111111125 1111111155 1111111275; do
    got=$(faketime "@$T" $prog -k ft_otp.key 2>&1 | tr -d "\r" | grep -Eo "^[0-9]{6}$" | head -1)
    ref=$(oathtool --totp --now="@$T" "$(cat "$k")")
    if [ "$got" != "$ref" ]; then
      echo "FALLA T=$T: tuyo=${got:-<nada>} oathtool=$ref"; ok=0; fail=1; break
    fi
  done
  [ $ok -eq 1 ] && echo "OK (3 franjas, coincide con oathtool)"
done
rm -f ft_otp.key
exit $fail
'
