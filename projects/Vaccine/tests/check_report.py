#!/usr/bin/env python3
"""Valida el JSON que genera vaccine tras escanear el laboratorio.

Uso: check_report.py <fichero.json> <motor> <marca> [tecnica_extra]
"""

import json
import sys


def main():
    if len(sys.argv) < 4:
        print("uso: check_report.py <json> <engine> <flag> [extra_technique]")
        return 2
    path, engine, flag = sys.argv[1], sys.argv[2], sys.argv[3]
    extra = sys.argv[4] if len(sys.argv) > 4 else None

    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    scans = data.get("scans") or []
    if len(scans) != 1:
        print("FAIL: se esperaba 1 scan, hay %d" % len(scans))
        return 1
    scan = scans[-1]
    errors = []

    def check(cond, message):
        if not cond:
            errors.append(message)

    check(scan.get("injectable") is True, "injectable != true")
    check(scan.get("engine") == engine, "engine %r != %r" % (scan.get("engine"), engine))
    check(scan.get("parameter") == "id", "parameter %r != 'id'" % scan.get("parameter"))
    techniques = scan.get("techniques") or []
    for needed in ("error", "boolean", "union"):
        check(needed in techniques, "falta técnica %s (tiene %s)" % (needed, techniques))
    if extra:
        check(extra in techniques, "falta técnica extra %s (tiene %s)" % (extra, techniques))
    payloads = scan.get("payloads") or {}
    for key in ("error", "boolean_true", "boolean_false", "union"):
        check(bool(payloads.get(key)), "falta payload %s" % key)

    dump = scan.get("dump") or {}
    check(scan.get("dump_technique") == "union", "dump_technique != union")
    tables = dump.get("tables") or []
    check("users" in tables, "falta tabla users en %s" % tables)
    check("secrets" in tables, "falta tabla secrets en %s" % tables)
    cols = dump.get("columns") or {}
    check(all(c in (cols.get("users") or []) for c in ("id", "name", "email")),
          "columnas de users incorrectas: %s" % cols.get("users"))
    check(all(c in (cols.get("secrets") or []) for c in ("id", "label", "value")),
          "columnas de secrets incorrectas: %s" % cols.get("secrets"))
    data_rows = dump.get("data") or {}
    users = " ".join(" ".join(r) for r in data_rows.get("users") or [])
    for name in ("alice", "bob", "carol"):
        check(name in users, "falta usuario %s en el volcado" % name)
    secrets = " ".join(" ".join(r) for r in data_rows.get("secrets") or [])
    check(flag in secrets, "no aparece la marca %s en secrets" % flag)
    check(bool(dump.get("databases")), "sin nombres de base de datos")

    if errors:
        for err in errors:
            print("FAIL: " + err)
        return 1
    print("OK %s: engine=%s tecnicas=%s tablas=%s users=%d secrets=%d"
          % (path, engine, ",".join(techniques), ",".join(tables),
             len(data_rows.get("users") or []), len(data_rows.get("secrets") or [])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
