#!/usr/bin/env python3
"""Sincroniza el portal de `docs/` con el subsitio estático del portfolio.

Copia `docs/index.html`, `docs/caso-estudio/` y `docs/assets/` al destino (por defecto
`../Portfolio_Nol3/public/piscina-ciberseguridad-42`). No copia `docs/robots.txt` ni
`docs/sitemap.xml` de la raíz: esos describen el dominio de Vercel/GitHub Pages del monorepo.

Uso:
  python3 scripts/sync_portal.py                 # sincroniza el destino por defecto
  python3 scripts/sync_portal.py --check         # solo comprueba; sale con 1 si hay diferencias
  python3 scripts/sync_portal.py --target RUTA   # otro destino (útil para pruebas)
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DEFAULT_TARGET = ROOT.parent / "Portfolio_Nol3" / "public" / "piscina-ciberseguridad-42"
MANAGED_DIRS = ("assets", "caso-estudio")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def source_files() -> dict[str, Path]:
    """Mapa ruta relativa (posix) → fichero origen dentro de docs/."""
    files: dict[str, Path] = {}
    index = DOCS / "index.html"
    if not index.is_file():
        sys.exit(f"ERROR: falta {index}")
    if not (DOCS / "assets" / "projects.js").is_file():
        sys.exit("ERROR: falta docs/assets/projects.js; ejecuta antes scripts/build_site_data.py")
    files["index.html"] = index
    for folder in MANAGED_DIRS:
        base = DOCS / folder
        if not base.is_dir():
            sys.exit(f"ERROR: falta la carpeta {base}")
        for path in sorted(base.rglob("*")):
            if path.is_file() and not any(part.startswith(".") for part in path.relative_to(DOCS).parts):
                files[path.relative_to(DOCS).as_posix()] = path
    return files


def target_files(target: Path) -> dict[str, Path]:
    """Ficheros gestionados que hay actualmente en el destino."""
    files: dict[str, Path] = {}
    index = target / "index.html"
    if index.is_file():
        files["index.html"] = index
    for folder in MANAGED_DIRS:
        base = target / folder
        if base.is_dir():
            for path in sorted(base.rglob("*")):
                if path.is_file():
                    files[path.relative_to(target).as_posix()] = path
    return files


def diff(target: Path, source: dict[str, Path]) -> tuple[list[str], list[str], list[str]]:
    current = target_files(target)
    missing = sorted(k for k in source if k not in current)
    extra = sorted(k for k in current if k not in source)
    changed = sorted(
        k for k in source if k in current and sha256(source[k]) != sha256(current[k])
    )
    return missing, changed, extra


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--target", type=Path, default=DEFAULT_TARGET, help="carpeta destino del subsitio")
    ap.add_argument("--check", action="store_true", help="no escribe: solo informa de diferencias")
    args = ap.parse_args()
    target = args.target.resolve()
    source = source_files()

    missing, changed, extra = diff(target, source)
    if not target.exists() and not args.check:
        target.mkdir(parents=True, exist_ok=True)

    if args.check:
        if missing or changed or extra:
            print(f"DIFIERE {target}")
            for k in missing:
                print(f"  falta:     {k}")
            for k in changed:
                print(f"  distinto:  {k}")
            for k in extra:
                print(f"  sobra:     {k}")
            return 1
        total = sum(1 for _ in source)
        print(f"OK: {total} ficheros sincronizados en {target} (SHA-256 idéntico)")
        return 0

    removed = 0
    for rel in extra:
        path = target / rel
        if path.is_file():
            path.unlink()
            removed += 1
    copied = 0
    for rel, src in source.items():
        dst = target / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.is_file() or sha256(src) != sha256(dst):
            shutil.copy2(src, dst)
            copied += 1
    # Comprobación final: el destino debe quedar idéntico al origen.
    missing2, changed2, extra2 = diff(target, source)
    if missing2 or changed2 or extra2:
        print("ERROR: el destino sigue difiriendo tras sincronizar", file=sys.stderr)
        return 2
    kept = len(source) - copied
    print(
        f"Sincronizado {target}: {len(source)} ficheros "
        f"({copied} copiados/actualizados, {kept} ya idénticos, {removed} eliminados)."
    )
    print(f"  projects.js sha256 = {sha256(target / 'assets' / 'projects.js')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
