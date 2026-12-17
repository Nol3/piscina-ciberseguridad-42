#!/bin/sh
# Iron Dome — pruebas de integración (se ejecutan dentro de Debian, como root).
# Uso: sh tests/integration.sh     (en el contenedor: make docker-test)

set -u

APP=${APP:-/app}
FAIL=0
ok()   { printf '  [OK]   %s\n' "$1"; }
fail() { printf '  [FAIL] %s\n' "$1"; FAIL=1; }
has()  { grep -q "$1" "$2" 2>/dev/null; }

WORK=$(mktemp -d /tmp/irondome-it.XXXXXX)
WATCH="$WORK/watch"
LOG="$WORK/irondome.log"
PIDFILE="$WORK/irondome.pid"
DPID=""
cleanup() {
    [ -n "$DPID" ] && kill "$DPID" 2>/dev/null
    rm -rf "$WORK"
}
trap cleanup EXIT

echo "== Iron Dome integration (root=$(id -u)) =="
mkdir -p "$WATCH"
printf 'documento de texto repetido %.0s' $(seq 1 200) > "$WATCH/doc.txt"

# 1. Sin root no arranca
if [ "$(id -u)" = 0 ]; then
    out=$(su -s /bin/sh nobody -c "python3 $APP/irondome --foreground --log-file $WORK/nolog.log $WATCH" 2>&1)
    rc=$?
    if [ "$rc" -ne 0 ] && printf '%s' "$out" | grep -q 'root'; then
        ok "sin root se niega a arrancar (rc=$rc)"
    else
        fail "debería negarse sin root (rc=$rc): $out"
    fi
else
    fail "este test debe ejecutarse como root"
fi

# 2. Arranque como daemon
python3 "$APP/irondome" --interval 0.3 --log-file "$LOG" --pid-file "$PIDFILE" \
    --read-rate-mb 1 --proc-read-mb 1 --crypto-cpu 20 "$WATCH"
rc=$?
[ "$rc" -eq 0 ] && ok "daemon arrancado (el proceso padre sale con 0)" \
    || fail "el arranque devolvió $rc"
i=0
while [ ! -s "$PIDFILE" ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i + 1)); done
if [ -s "$PIDFILE" ]; then
    DPID=$(cat "$PIDFILE")
    ok "pid file escrito: $DPID"
else
    fail "no se escribió el pid file"
    exit 1
fi
sleep 0.5
if kill -0 "$DPID" 2>/dev/null; then ok "el demonio sigue vivo"; else fail "el demonio no está vivo"; fi
has '\[INFO\] startup' "$LOG" && ok "log de arranque presente" || fail "no hay línea de startup en el log"

# 3. Memoria < 100 MB
rss=$(awk '/VmRSS/ {print $2}' "/proc/$DPID/status" 2>/dev/null)
if [ -n "$rss" ] && [ "$rss" -lt 102400 ]; then
    ok "memoria del daemon: $((rss / 1024)) MB (< 100 MB)"
else
    fail "no se pudo comprobar la memoria (VmRSS=${rss:-?} kB)"
fi

# 4. Cambio de entropía de un fichero existente
head -c 65536 /dev/urandom > "$WATCH/doc.txt"
sleep 1.2
has 'entropy change' "$LOG" && ok "detecta cambio de entropía en doc.txt" \
    || fail "no detectó el cambio de entropía"

# 5. Fichero nuevo de alta entropía
head -c 8192 /dev/urandom > "$WATCH/nuevo.bin"
sleep 1.0
has 'new high-entropy file' "$LOG" && ok "detecta fichero nuevo de alta entropía" \
    || fail "no detectó el fichero nuevo de alta entropía"

# 6. Actividad criptográfica intensa (openssl speed durante 2 s)
if command -v openssl >/dev/null 2>&1; then
    openssl speed -seconds 2 -evp aes-256-cbc >/dev/null 2>&1 &
    sleep 2.0
    wait $! 2>/dev/null
    has 'intensive cryptographic activity' "$LOG" && ok "detecta actividad criptográfica (openssl)" \
        || fail "no detectó openssl speed"
else
    echo "  [SKIP] no hay openssl en el contenedor"
fi

# 7. Abuso de lectura por proceso (dd lee 32 MB)
head -c 33554432 /dev/zero > "$WORK/big.bin"
dd if="$WORK/big.bin" of=/dev/null bs=1M count=32 2>/dev/null &
DD=$!
sleep 1.2
wait $DD 2>/dev/null
has 'process read abuse' "$LOG" && ok "detecta lectura masiva por proceso (dd)" \
    || fail "no detectó la lectura de dd"

# 8. Parada limpia
kill -TERM "$DPID" 2>/dev/null
i=0
while kill -0 "$DPID" 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i + 1)); done
if kill -0 "$DPID" 2>/dev/null; then
    fail "SIGTERM no paró el demonio"
else
    ok "SIGTERM para el demonio"
fi
[ ! -e "$PIDFILE" ] && ok "pid file eliminado al salir" || fail "el pid file sigue ahí"
has 'shutdown' "$LOG" && ok "log de parada presente" || fail "no hay línea de shutdown"
DPID=""

# 9. Ruta inexistente
python3 "$APP/irondome" --foreground --log-file "$WORK/x.log" /no/existe >/dev/null 2>&1
[ $? -eq 2 ] && ok "ruta inexistente -> exit 2" || fail "ruta inexistente no devolvió 2"

# 10. Modo --foreground
python3 "$APP/irondome" --foreground --interval 0.2 --log-file "$WORK/fg.log" \
    --pid-file "$WORK/fg.pid" "$WATCH" &
FG=$!
sleep 0.8
kill -TERM $FG 2>/dev/null; wait $FG 2>/dev/null
has '\[INFO\] shutdown' "$WORK/fg.log" && ok "modo --foreground arranca y para con SIGTERM" \
    || fail "modo --foreground no dejó log de parada"

if [ "$FAIL" -eq 0 ]; then
    echo "== RESULTADO: OK =="
    exit 0
fi
echo "== RESULTADO: FALLOS =="
exit 1
