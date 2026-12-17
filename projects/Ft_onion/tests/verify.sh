#!/bin/sh
# ft_onion — verificación de laboratorio.
# Uso: sh tests/verify.sh   (con el contenedor ya levantado: make up)
#
# Comprueba lo que el subject pide y lo que suele preguntar el evaluador:
#   1. el contenedor está vivo y no publica puertos al host
#   2. tor ha generado un .onion v3 válido (56 chars base32 + .onion)
#   3. solo escuchan nginx (127.0.0.1:80) y sshd (127.0.0.1:4242)
#   4. nginx sirve index.html
#   5. sshd responde en el 4242
#   6. tor anuncia el servicio (log de arranque)

set -u

NAME=${NAME:-ft-onion}
FAIL=0

ok()   { printf '  [OK]   %s\n' "$1"; }
fail() { printf '  [FAIL] %s\n' "$1"; FAIL=1; }

echo "== ft_onion verification =="

# 1. Contenedor vivo
if docker inspect -f '{{.State.Running}}' "$NAME" 2>/dev/null | grep -q true; then
    ok "contenedor $NAME en marcha"
else
    fail "contenedor $NAME no está en marcha (haz: make up)"
    exit 1
fi

# Sin puertos publicados al host.
PUBLISHED=$(docker port "$NAME" 2>/dev/null)
if [ -z "$PUBLISHED" ]; then
    ok "ningún puerto publicado al host (docker port vacío)"
else
    fail "hay puertos publicados al host: $PUBLISHED"
fi

# 2. .onion v3
HOST=""
i=0
while [ $i -lt 90 ]; do
    HOST=$(docker exec "$NAME" cat /var/lib/tor/hidden_service/hostname 2>/dev/null | tr -d '\r\n')
    [ -n "$HOST" ] && break
    i=$((i + 1))
    sleep 1
done
if printf '%s' "$HOST" | grep -Eq '^[a-z2-7]{56}\.onion$'; then
    ok "hostname v3: $HOST"
else
    fail "hostname ausente o inválido: '$HOST'"
fi

# 3. Listeners: solo 127.0.0.1:80 (0100007F:0050) y 127.0.0.1:4242 (0100007F:1092).
# /proc/net/tcp: estado 0A = LISTEN; la dirección local va como HEXIP:HEXPORT.
LISTEN=$(docker exec "$NAME" sh -c "grep ' 0A ' /proc/net/tcp | sed -E 's/^ +[0-9]+: +([0-9A-F]+):([0-9A-F]+) .*/\1:\2/' | sort -u | tr '\n' ' '")
for want in "0100007F:0050" "0100007F:1092"; do
    if printf '%s' "$LISTEN" | grep -q "$want"; then
        ok "escucha 127.0.0.1:${want#*:} (hex $want)"
    else
        fail "no escucha en $want (listeners: $LISTEN)"
    fi
done
BAD=$(printf '%s' "$LISTEN" | tr ' ' '\n' | grep -v '^$' | grep -v -e '^0100007F:0050$' -e '^0100007F:1092$' -e '^0B00007F:')
if [ -z "$BAD" ]; then
    ok "solo esos dos listeners en 127.0.0.1 (+ el DNS interno de Docker 127.0.0.11)"
else
    fail "listeners inesperados: $BAD"
fi

# 4. nginx sirve la página
if docker exec "$NAME" curl -fsS --max-time 5 http://127.0.0.1/ 2>/dev/null | grep -q 'ft_onion'; then
    ok "nginx responde en 127.0.0.1:80 con el index.html"
else
    fail "nginx no devuelve index.html en 127.0.0.1:80"
fi

# 5. sshd responde (una clave de host demuestra que el servicio está vivo)
if docker exec "$NAME" ssh-keyscan -T 5 -p 4242 127.0.0.1 2>/dev/null | grep -q 'ssh-'; then
    ok "sshd responde en 127.0.0.1:4242 (ssh-keyscan)"
else
    fail "sshd no responde en 127.0.0.1:4242"
fi

# 6. tor anuncia el hidden service
if docker logs "$NAME" 2>&1 | grep -q 'Bootstrapped 100%\|Bootstrapped 100'; then
    ok "tor alcanzó Bootstrapped 100%"
elif docker logs "$NAME" 2>&1 | grep -q 'HiddenService\|hidden service'; then
    ok "tor arrancó el hidden service (sin confirmar bootstrap al 100% todavía)"
else
    fail "no hay rastro del hidden service en los logs de tor"
fi

if [ "$FAIL" -eq 0 ]; then
    echo "== RESULTADO: OK =="
    exit 0
else
    echo "== RESULTADO: FALLOS =="
    exit 1
fi
