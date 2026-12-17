#!/bin/sh
# Vaccine — orquesta el laboratorio desde el host:
#   docker compose up -d --build  ->  run_checks.sh en el contenedor scanner  ->  down
# Uso:  sh tests/lab_test.sh   (o: make lab-test)

set -u
cd "$(dirname "$0")/.." || exit 1

cleanup() { docker compose down --remove-orphans >/dev/null 2>&1; }
trap cleanup EXIT

echo "== levantando laboratorio Vaccine =="
docker compose up -d --build >/dev/null 2>&1 || { docker compose up -d --build; exit 1; }

docker compose run --rm --no-deps scanner sh tests/run_checks.sh
rc=$?
exit $rc
