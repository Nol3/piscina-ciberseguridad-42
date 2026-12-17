#!/usr/bin/env bash
# oathtool sin instalar nada en Windows: todo dentro de un contenedor.
#
#   ./oathtool.sh --totp 3132...32            # franja actual
#   ./oathtool.sh --totp --at 1111111109 ...  # un instante concreto
#   ./oathtool.sh --hotp --counter 5 ...
#
# La imagen se construye sola la primera vez (debian + oathtool).
set -euo pipefail
IMG=ftotp-oracle

if ! docker image inspect "$IMG" >/dev/null 2>&1; then
  echo "[*] construyendo $IMG (una vez) ..." >&2
  ctx=".ftotp-ctx-$$"; mkdir -p "$ctx"
  printf 'FROM debian:bookworm-slim\nRUN apt-get update -qq && apt-get install -y -qq oathtool >/dev/null && rm -rf /var/lib/apt/lists/*\n' > "$ctx/Dockerfile"
  docker build -q -t "$IMG" "$(cd "$ctx" && { pwd -W 2>/dev/null || pwd; })" >/dev/null
  rm -rf "$ctx"
fi

args=()
at=""
while [ $# -gt 0 ]; do
  case "$1" in
    --at) at="$2"; shift 2;;
    *) args+=("$1"); shift;;
  esac
done

if [ -n "$at" ]; then
  docker run --rm --network none "$IMG" oathtool "${args[@]}" --now="@$at"
else
  docker run --rm --network none "$IMG" oathtool "${args[@]}"
fi
