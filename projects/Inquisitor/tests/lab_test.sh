#!/bin/sh
# inquisitor — prueba de integración con el laboratorio Docker.
# Levanta cliente FTP, servidor FTP y atacante; envenena, transfiere por FTP,
# comprueba el sniffer, para con SIGINT y verifica que el ARP queda restaurado.
#
# Uso:  sh tests/lab_test.sh      (o: make lab-test)
# Deja el laboratorio apagado al terminar (trap).

set -u
cd "$(dirname "$0")/.." || exit 1

FAIL=0
ok()   { printf '  [OK]   %s\n' "$1"; }
fail() { printf '  [FAIL] %s\n' "$1"; FAIL=1; }
has()  { printf '%s' "$1" | grep -q "$2"; }

cleanup() { docker compose down --remove-orphans >/dev/null 2>&1; }
trap cleanup EXIT

echo "== inquisitor lab =="
docker compose up -d --build >/dev/null 2>&1 || { echo "docker compose up failed"; docker compose up -d --build; exit 1; }

# 1. Esperar al servidor FTP
i=0
while ! docker exec inquisitor-client python3 -c "import socket;s=socket.create_connection(('10.77.0.30',21),2);s.close()" >/dev/null 2>&1; do
    i=$((i + 1))
    if [ $i -gt 90 ]; then echo "FTP no arranca"; docker compose logs ftp | tail -20; exit 1; fi
    sleep 1
done
ok "servidor FTP escuchando en 10.77.0.30:21"

# 2. MACs reales de las víctimas
MAC_C=$(docker exec inquisitor-client cat /sys/class/net/eth0/address | tr -d '\r\n')
MAC_S=$(docker exec inquisitor-ftp cat /sys/class/net/eth0/address | tr -d '\r\n')
MAC_A=$(docker exec inquisitor-attacker cat /sys/class/net/eth0/address | tr -d '\r\n')
printf '  cliente 10.77.0.20 -> %s\n  servidor 10.77.0.30 -> %s\n  atacante 10.77.0.10 -> %s\n' \
       "$MAC_C" "$MAC_S" "$MAC_A"

# 3. Tráfico previo para que exista entrada ARP en el cliente
docker exec inquisitor-client python3 -c "import socket;s=socket.create_connection(('10.77.0.30',21),3);s.close()" >/dev/null 2>&1
ARP_BEFORE=$(docker exec inquisitor-client cat /proc/net/arp)
has "$ARP_BEFORE" "$MAC_S" && ok "ARP inicial del cliente apunta al servidor" \
    || fail "ARP inicial inesperado: $ARP_BEFORE"

# 4. Comprobaciones de argumentos (rápidas, dentro del atacante)
if docker exec inquisitor-attacker sh -c './inquisitor 999.1.1.1 02:42:ac:1d:00:14 10.77.0.30 02:42:ac:1d:00:1e >/dev/null 2>&1'; then
    fail "IP inválida debería fallar"
else
    rc=$?
    [ "$rc" -eq 2 ] && ok "argumentos inválidos -> exit 2" || fail "argumentos inválidos -> exit $rc"
fi

# 5. Arrancar inquisitor -v en segundo plano dentro del atacante
docker exec -d inquisitor-attacker sh -c \
    "exec ./inquisitor -v -i eth0 10.77.0.20 $MAC_C 10.77.0.30 $MAC_S > /tmp/inq.log 2>&1"
sleep 3
if docker exec inquisitor-attacker pgrep -x inquisitor >/dev/null 2>&1; then
    ok "inquisitor en marcha (pid $(docker exec inquisitor-attacker pgrep -x inquisitor | tr -d '\r\n'))"
else
    fail "inquisitor no está corriendo"
    docker exec inquisitor-attacker cat /tmp/inq.log
    exit 1
fi

# 6. El cliente debería ver ahora la IP del servidor en la MAC del atacante
ARP_POISON=$(docker exec inquisitor-client cat /proc/net/arp)
line=$(printf '%s\n' "$ARP_POISON" | grep '10\.77\.0\.30' | head -1)
if printf '%s' "$line" | grep -qi "$MAC_A"; then
    ok "ARP envenenado en el cliente (10.77.0.30 -> MAC del atacante)"
else
    fail "ARP no envenenado: $line"
fi

# 7. Transferencias FTP reales a través del MITM
OUT=$(docker exec inquisitor-client python3 /tests/client.py 2>&1)
rc=$?
printf '%s\n' "$OUT" | sed 's/^/    /'
if [ "$rc" -eq 0 ] && printf '%s' "$OUT" | grep -q 'uploaded secreto_42.txt'; then
    ok "el cliente subió y descargó por FTP a través del atacante"
else
    fail "la transferencia FTP falló (rc=$rc)"
fi
sleep 1

# 8. El sniffer debe haber visto los nombres de fichero y el login (-v)
LOG=$(docker exec inquisitor-attacker cat /tmp/inq.log 2>/dev/null)
has "$LOG" 'STOR secreto_42.txt' && ok "sniffer: STOR secreto_42.txt" || fail "no aparece STOR secreto_42.txt"
has "$LOG" 'RETR informe.pdf' && ok "sniffer: RETR informe.pdf" || fail "no aparece RETR informe.pdf"
has "$LOG" '\[FTP\] C: USER anonymous' && ok "-v: USER anonymous" || fail "no aparece USER anonymous"
has "$LOG" '\[FTP\] C: PASS ' && ok "-v: PASS (login mostrado)" || fail "no aparece el PASS"
has "$LOG" '\[FTP\] S: ' && ok "-v: respuestas del servidor" || fail "no aparecen respuestas S:"

# 9. Parar con SIGINT (como Ctrl+C)
docker exec inquisitor-attacker pkill -INT -x inquisitor
i=0
while docker exec inquisitor-attacker pgrep -x inquisitor >/dev/null 2>&1 && [ $i -lt 40 ]; do
    i=$((i + 1)); sleep 0.25
done
if docker exec inquisitor-attacker pgrep -x inquisitor >/dev/null 2>&1; then
    fail "inquisitor no paró con SIGINT"
else
    ok "inquisitor paró con SIGINT"
fi
sleep 0.5
LOG=$(docker exec inquisitor-attacker cat /tmp/inq.log 2>/dev/null)
has "$LOG" 'ARP tables restored' && ok "log: ARP tables restored" || fail "no consta la restauración en el log"

# 10. Tras restaurar, el ARP del cliente vuelve a la MAC real del servidor
ARP_AFTER=$(docker exec inquisitor-client cat /proc/net/arp)
line=$(printf '%s\n' "$ARP_AFTER" | grep '10\.77\.0\.30' | head -1)
if printf '%s' "$line" | grep -qi "$MAC_S"; then
    ok "ARP restaurado en el cliente (10.77.0.30 -> MAC real del servidor)"
else
    fail "ARP no restaurado: $line"
fi

# 11. La conectividad sigue funcionando tras parar
OUT=$(docker exec inquisitor-client python3 /tests/client.py 2>&1)
rc=$?
[ "$rc" -eq 0 ] && ok "FTP sigue funcionando tras parar (conectividad intacta)" \
    || fail "FTP roto tras parar (rc=$rc): $OUT"

if [ "$FAIL" -eq 0 ]; then
    echo "== RESULTADO: OK =="
    exit 0
fi
echo "== RESULTADO: FALLOS =="
exit 1
