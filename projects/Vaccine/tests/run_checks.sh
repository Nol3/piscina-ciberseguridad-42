#!/bin/sh
# Vaccine — comprobaciones dentro del contenedor `scanner` contra las dos apps
# vulnerables del laboratorio (SQLite y MySQL/MariaDB).
# Uso (desde el host):  sh tests/lab_test.sh   ->   docker compose run ... run_checks.sh

set -u
cd /app || exit 1

FAIL=0
ok()   { printf '  [OK]   %s\n' "$1"; }
fail() { printf '  [FAIL] %s\n' "$1"; FAIL=1; }

WORK=$(mktemp -d /tmp/vaccine-checks.XXXXXX)

wait_http() {
    url=$1
    i=0
    while ! python3 -c "import urllib.request;urllib.request.urlopen('$url',timeout=3).read()" >/dev/null 2>&1; do
        i=$((i + 1))
        if [ $i -gt 180 ]; then
            echo "timeout esperando $url"; return 1
        fi
        sleep 1
    done
    return 0
}

echo "== Vaccine lab (SQLite + MySQL) =="
wait_http http://sqlite-lab:8000/ || exit 1
wait_http http://mysql-lab:8000/ || exit 1
ok "apps vulnerables arriba (sqlite-lab y mysql-lab)"

# 0. ayuda y errores de uso
./vaccine -h >/dev/null 2>&1 && ok "vaccine -h -> exit 0" || fail "vaccine -h"
./vaccine -X PUT http://x/ >/dev/null 2>&1
[ $? -eq 2 ] && ok "método inválido -> exit 2" || fail "método inválido no da 2"
./vaccine >/dev/null 2>&1
[ $? -eq 2 ] && ok "sin URL -> exit 2" || fail "sin URL no da 2"

# 1. SQLite por GET
OUT=$(./vaccine -o "$WORK/sqlite.json" "http://sqlite-lab:8000/item?id=1" 2>&1)
rc=$?
printf '%s\n' "$OUT" | tail -18 | sed 's/^/    /'
[ "$rc" -eq 0 ] && ok "sqlite GET: exit 0" || fail "sqlite GET: exit $rc"
if python3 tests/check_report.py "$WORK/sqlite.json" sqlite 'flag{sqlite_lab_ok}' >"$WORK/sqlite.check" 2>&1; then
    ok "sqlite GET: informe completo ($(cat "$WORK/sqlite.check"))"
else
    fail "sqlite GET: $(cat "$WORK/sqlite.check")"
fi

# 2. MySQL por POST (la URL es la página con el formulario)
OUT=$(./vaccine -o "$WORK/mysql.json" -X POST "http://mysql-lab:8000/" 2>&1)
rc=$?
printf '%s\n' "$OUT" | tail -12 | sed 's/^/    /'
[ "$rc" -eq 0 ] && ok "mysql POST: exit 0" || fail "mysql POST: exit $rc"
if python3 tests/check_report.py "$WORK/mysql.json" mysql 'flag{mysql_lab_ok}' time >"$WORK/mysql.check" 2>&1; then
    ok "mysql POST: informe completo + time ($(cat "$WORK/mysql.check"))"
else
    fail "mysql POST: $(cat "$WORK/mysql.check")"
fi

# 3. Página no inyectable: no debe dar falso positivo
OUT=$(./vaccine -o "$WORK/safe.json" "http://sqlite-lab:8000/safe?name=alice" 2>&1)
rc=$?
[ "$rc" -eq 0 ] && ok "URL no vulnerable: exit 0" || fail "URL no vulnerable: exit $rc"
if python3 -c "import json,sys; s=json.load(open('$WORK/safe.json'))['scans'][-1]; sys.exit(0 if s['injectable'] is False and not s['techniques'] else 1)"; then
    ok "URL no vulnerable: injectable=false, sin técnicas"
else
    fail "URL no vulnerable: falso positivo"
fi

# 4. El fichero de almacenamiento por defecto se crea en la primera ejecución
mkdir -p "$WORK/fresh"
(cd "$WORK/fresh" && /app/vaccine "http://sqlite-lab:8000/item?id=2" >/dev/null 2>&1)
if [ -f "$WORK/fresh/vaccine_data.json" ]; then
    ok "vaccine_data.json por defecto creado en la primera ejecución"
else
    fail "no se creó vaccine_data.json por defecto"
fi

# 5. Bonus: User-Agent y cabecera extra quedan registrados
./vaccine -o "$WORK/ua.json" -A "VaccineTest/9.9" -H "X-Lab: 42" \
          "http://sqlite-lab:8000/item?id=1" >/dev/null 2>&1
if python3 -c "import json; r=json.load(open('$WORK/ua.json'))['scans'][-1]['request']; assert r['user_agent']=='VaccineTest/9.9' and r['headers'].get('X-Lab')=='42'"; then
    ok "bonus: -A (User-Agent) y -H (cabecera) registrados"
else
    fail "bonus: -A / -H no quedaron registrados"
fi

# 6. Acumulación: dos scans en el mismo fichero
./vaccine -o "$WORK/sqlite.json" "http://sqlite-lab:8000/item?id=3" >/dev/null 2>&1
n=$(python3 -c "import json;print(len(json.load(open('$WORK/sqlite.json'))['scans']))")
[ "$n" -eq 2 ] && ok "el almacenamiento acumula scans (2 en sqlite.json)" \
    || fail "se esperaban 2 scans en sqlite.json, hay $n"

if [ "$FAIL" -eq 0 ]; then
    echo "== RESULTADO: OK =="
    exit 0
fi
echo "== RESULTADO: FALLOS =="
exit 1
