#!/usr/bin/env python3
"""Genera docs/assets/projects.js a partir de data/projects.json.

data/projects.json es la única fuente de verdad de las fichas del portal.
Uso:
    python3 scripts/build_site_data.py          # regenera projects.js
    python3 scripts/build_site_data.py --check  # verifica que está al día
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "projects.json"
OUT = ROOT / "docs" / "assets" / "projects.js"
HEADER = ("/* Generado por scripts/build_site_data.py desde data/projects.json"
          " — no editar a mano. */\n")


def render(data: dict) -> str:
    return HEADER + "window.PISCINA_DATA = " + json.dumps(data, ensure_ascii=False, indent=2) + ";\n"


def main(argv: list[str]) -> int:
    data = json.loads(SRC.read_text(encoding="utf-8"))
    expected = render(data)
    if "--check" in argv:
        actual = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if actual != expected:
            print("ERROR: docs/assets/projects.js no está al día; ejecuta scripts/build_site_data.py")
            return 1
        print("OK: docs/assets/projects.js coincide con data/projects.json")
        return 0
    OUT.write_text(expected, encoding="utf-8", newline="\n")
    print(f"escrito {OUT.relative_to(ROOT)} ({len(expected)} bytes, {len(data.get('projects', []))} proyectos)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
