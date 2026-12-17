#!/usr/bin/env python3
"""QA estático del monorepo y del portal de la Piscina de Ciberseguridad 42.

Comprueba, sin dependencias externas:
  * data/projects.json: esquema, ids, orden, filtros y suma de comprobaciones.
  * Que docs/assets/projects.js esté generado desde el JSON.
  * Que cada proyecto tenga README uniforme, docs/04_APRENDIZAJE.md y enlaces válidos.
  * Que la web (docs/index.html + assets) referencie lo que existe.
  * Que no haya rutas personales ni patrones de secretos en el texto versionado.

Uso: python3 scripts/check_site.py   (sale con 1 si hay errores)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
ERRORS: list[str] = []
REL_LINKS = 0
TEXT_EXT = {".md", ".txt", ".py", ".sh", ".c", ".yml", ".yaml", ".conf", ".html", ".js", ".css", ".json", ".in"}
SKIP_DIRS = {".git", "__pycache__", "node_modules", ".pytest_cache"}
SECRET_PATTERNS = [
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"), "token de GitHub"),
    (re.compile(r"sk-[A-Za-z0-9_-]{20,}"), "clave tipo sk-…"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "access key de AWS"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "clave privada PEM"),
]
PERSONAL_PATTERNS = [
    (re.compile(r"C:[\\/]Users[\\/]", re.I), "ruta personal C:/Users"),
    (re.compile(r"Aprender[\\/]5\."), "referencia al vault personal Aprender"),
    (re.compile(r"Desktop[\\/](?:Ciber|Aprender|github)", re.I), "ruta local Desktop"),
]


def fail(message: str) -> None:
    ERRORS.append(message)


def walk_files() -> list[Path]:
    out = []
    for p in ROOT.rglob("*"):
        if p.is_file() and not any(part in SKIP_DIRS for part in p.parts):
            out.append(p)
    return sorted(out)


def strip_fences(text: str) -> str:
    return re.sub(r"```.*?```", "", text, flags=re.S)


def check_relative_links() -> None:
    global REL_LINKS
    link_re = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
    for md in sorted(ROOT.rglob("*.md")):
        if any(part in SKIP_DIRS for part in md.parts):
            continue
        text = strip_fences(md.read_text(encoding="utf-8"))
        for raw in link_re.findall(text):
            target = raw.strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "data:", "#")):
                continue
            target = unquote(target.split("#", 1)[0])
            if not target:
                continue
            REL_LINKS += 1
            resolved = (md.parent / target).resolve()
            if not resolved.exists():
                fail(f"enlace roto en {md.relative_to(ROOT).as_posix()}: {raw}")


def read_png_size(path: Path):
    head = path.read_bytes()[:24]
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def ld_json_blocks(html: str) -> list[str]:
    return re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, flags=re.S)


def check_html_links() -> None:
    global REL_LINKS
    attr_re = re.compile(r'(?:href|src)="([^"]+)"')
    for htmlfile in sorted((ROOT / "docs").rglob("*.html")):
        text = htmlfile.read_text(encoding="utf-8")
        for raw in attr_re.findall(text):
            target = raw.strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "data:", "#")):
                continue
            path = target.split("#", 1)[0].split("?", 1)[0]
            if not path:
                continue
            REL_LINKS += 1
            if not (htmlfile.parent / path).resolve().exists():
                fail(f"enlace roto en {htmlfile.relative_to(ROOT).as_posix()}: {raw}")


def check_text_hygiene(files: list[Path]) -> None:
    for p in files:
        if p.suffix.lower() not in TEXT_EXT:
            continue
        rel = p.relative_to(ROOT).as_posix()
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            fail(f"no UTF-8: {rel}")
            continue
        for rx, why in PERSONAL_PATTERNS:
            if rx.search(text):
                fail(f"{rel}: {why}")
        for rx, why in SECRET_PATTERNS:
            if rx.search(text):
                fail(f"{rel}: posible secreto ({why})")


def main() -> int:
    # --- datos ---
    data_path = ROOT / "data" / "projects.json"
    if not data_path.exists():
        fail("falta data/projects.json")
        return finish()
    try:
        data = json.loads(data_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        fail(f"data/projects.json no es JSON válido: {exc}")
        return finish()

    meta = data.get("meta") or {}
    projects = data.get("projects") or []
    filters = data.get("filters") or []
    filter_ids = {f["id"] for f in filters if isinstance(f, dict) and "id" in f}
    if "all" not in filter_ids:
        fail("filtros: falta el filtro 'all'")
    for key in ("title", "repo", "repoLabel", "branch", "author", "license"):
        if not meta.get(key):
            fail(f"meta: falta {key}")
    if meta.get("repoLabel") and meta["repo"].split("github.com/")[-1] != meta["repoLabel"]:
        fail("meta.repo y meta.repoLabel no coinciden")

    if len(projects) != 9:
        fail(f"se esperaban 9 proyectos y hay {len(projects)}")
    modules = [p for p in projects if p.get("kind") == "module"]
    if [p.get("order") for p in modules] != list(range(1, 9)):
        fail("los 8 módulos deben tener order 1..8")
    if len(modules) != 8:
        fail(f"se esperaban 8 módulos y hay {len(modules)}")
    ids = [p.get("id") for p in projects]
    if len(set(ids)) != len(ids):
        fail("ids de proyecto repetidos")

    required = ("id", "order", "module", "kind", "name", "path", "accent", "icon", "domain",
                "tags", "tagline", "summary", "stack", "highlights", "verified",
                "verifiedDetail", "metrics", "docs", "checks")
    total_checks = 0
    for p in projects:
        pid = p.get("id", "?")
        for key in required:
            if key not in p:
                fail(f"{pid}: falta el campo {key}")
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(p.get("accent", ""))):
            fail(f"{pid}: accent debe ser #rrggbb")
        for tag in p.get("tags", []):
            if tag not in filter_ids:
                fail(f"{pid}: tag '{tag}' sin filtro en data/projects.json")
        if not p.get("tagline") or not p.get("summary"):
            fail(f"{pid}: tagline/summary vacíos")
        if len(p.get("stack", [])) < 2 or len(p.get("highlights", [])) < 3:
            fail(f"{pid}: stack o highlights demasiado cortos")
        if not isinstance(p.get("checks"), int):
            fail(f"{pid}: checks debe ser entero")
        else:
            total_checks += p["checks"]
        for m in p.get("metrics", []):
            if not (isinstance(m, list) and len(m) == 2):
                fail(f"{pid}: métrica con formato inválido")

        pdir = ROOT / p.get("path", "")
        readme = pdir / "README.md"
        if not pdir.is_dir():
            fail(f"{pid}: no existe la carpeta {p.get('path')}")
            continue
        if not readme.exists():
            fail(f"{pid}: falta README.md")
        else:
            text = readme.read_text(encoding="utf-8")
            first = text.splitlines()[0] if text else ""
            checks = {
                "H1 con 'Piscina de Ciberseguridad 42'": "Piscina de Ciberseguridad 42" in first,
                "ficha (Módulo/Anexo + Stack + Puntos de interés + Verificado)": all(s in text for s in ("**Stack:**", "**Puntos de interés:**", "**Verificado:**")) and ("**Módulo " in text or "**Anexo" in text),
                "sección Aprendizajes clave": "## Aprendizajes clave" in text,
                "sección Notas de seguridad y ética": "## Notas de seguridad y ética" in text,
                "sección Punto final — aprendizaje": "## Punto final — aprendizaje" in text and "docs/04_APRENDIZAJE.md" in text,
            }
            for name, ok in checks.items():
                if not ok:
                    fail(f"{pid}: README sin {name}")
            if pid == "stockholm" and len(text.splitlines()) > 50:
                fail(f"stockholm: README de {len(text.splitlines())} líneas (> 50 del subject)")
        if not (pdir / "docs" / "04_APRENDIZAJE.md").exists():
            fail(f"{pid}: falta docs/04_APRENDIZAJE.md")
        for d in p.get("docs", []):
            if not (ROOT / d.get("path", "")).exists():
                fail(f"{pid}: doc inexistente {d.get('path')}")

    if total_checks != 230:
        fail(f"suma de checks = {total_checks}, el portal anuncia 230")

    # --- sitio ---
    site = ROOT / "docs"
    index = site / "index.html"
    if not index.exists():
        fail("falta docs/index.html")
    else:
        html = index.read_text(encoding="utf-8")
        for needle in ('lang="es"', 'assets/styles.css', 'assets/projects.js', 'assets/app.js',
                       'name="description"', "application/ld+json"):
            if needle not in html:
                fail(f"index.html: falta {needle}")
        for dom_id in ("inicio", "proyectos", "filters", "search", "project-grid",
                       "result-count", "empty", "ruta", "route", "monorepo", "detail",
                       "detail-title", "detail-body", "detail-close"):
            if f'id="{dom_id}"' not in html:
                fail(f"index.html: falta id=\"{dom_id}\"")
        html_ids = set(re.findall(r'\bid="([^"]+)"', html))
        for anchor in re.findall(r'href="#([^"]+)"', html):
            if anchor not in html_ids:
                fail(f"index.html: ancla #{anchor} sin destino")
        if str(total_checks) not in html:
            fail(f"index.html: no aparece el total de comprobaciones ({total_checks})")
        if meta.get("repo") and meta["repo"] not in html:
            fail("index.html: no contiene la URL del repositorio (meta.repo)")
        for asset in ("styles.css", "app.js", "projects.js"):
            if not (site / "assets" / asset).exists():
                fail(f"docs/assets/{asset} no existe")

    # --- caso de estudio, Open Graph y sitemap ---
    site_url = (meta.get("site") or "").rstrip("/")
    if not site_url.startswith("https://"):
        fail("meta.site debe ser una URL https del portal")
    else:
        case_url = site_url + "/caso-estudio/"
        if meta.get("caseStudy") and meta["caseStudy"] != case_url:
            fail("meta.caseStudy no coincide con meta.site + /caso-estudio/")
        og = site / "assets" / "og.png"
        if not og.exists():
            fail("falta docs/assets/og.png")
        else:
            dims = read_png_size(og)
            if dims != (1200, 630):
                fail(f"docs/assets/og.png: dimensiones {dims}, se esperaban 1200x630")
        if index.exists():
            html = index.read_text(encoding="utf-8")
            for needle in (f'<link rel="canonical" href="{site_url}/">',
                           f'<meta property="og:url" content="{site_url}/">',
                           f'<meta property="og:image" content="{site_url}/assets/og.png">',
                           'name="twitter:card"', 'href="caso-estudio/"'):
                if needle not in html:
                    fail(f"index.html: falta {needle}")
            try:
                for block in ld_json_blocks(html):
                    json.loads(block)
            except json.JSONDecodeError as exc:
                fail(f"index.html: JSON-LD inválido: {exc}")
        case = site / "caso-estudio" / "index.html"
        if not case.exists():
            fail("falta docs/caso-estudio/index.html")
        else:
            chtml = case.read_text(encoding="utf-8")
            for needle in (f'<link rel="canonical" href="{case_url}">',
                           f'<meta property="og:url" content="{case_url}">',
                           f'<meta property="og:image" content="{site_url}/assets/og.png">',
                           'href="../assets/styles.css"', 'href="../assets/article.css"',
                           'src="../assets/captura-portal.png"', 'href="../"'):
                if needle not in chtml:
                    fail(f"caso-estudio: falta {needle}")
            if chtml.count('class="faq"') < 5:
                fail("caso-estudio: menos de 5 preguntas frecuentes")
            try:
                types = [json.loads(b).get("@type") for b in ld_json_blocks(chtml)]
                for t in ("Article", "FAQPage", "BreadcrumbList"):
                    if t not in types:
                        fail(f"caso-estudio: falta JSON-LD {t}")
            except json.JSONDecodeError as exc:
                fail(f"caso-estudio: JSON-LD inválido: {exc}")
            if not (site / "assets" / "captura-portal.png").exists():
                fail("falta docs/assets/captura-portal.png")
        for name in ("sitemap.xml", "robots.txt"):
            pf = site / name
            if not pf.exists():
                fail(f"falta docs/{name}")
            elif site_url not in pf.read_text(encoding="utf-8"):
                fail(f"docs/{name}: no contiene {site_url}")
        sm = site / "sitemap.xml"
        if sm.exists() and (site_url + "/caso-estudio/") not in sm.read_text(encoding="utf-8"):
            fail("docs/sitemap.xml: falta la URL del caso de estudio")
        stale_domain = re.compile(r"(?:https?://|www\.)[a-z0-9.-]*nol3\.tech", re.I)
        for pf in site.rglob("*.html"):
            if stale_domain.search(pf.read_text(encoding="utf-8")):
                fail(f"{pf.relative_to(ROOT).as_posix()}: enlace a nol3.tech (dominio caducado)")

    # projects.js al día
    js_path = site / "assets" / "projects.js"
    if js_path.exists():
        sys.path.insert(0, str(ROOT / "scripts"))
        try:
            import build_site_data  # type: ignore
            expected = build_site_data.render(data)
            if js_path.read_text(encoding="utf-8") != expected:
                fail("docs/assets/projects.js no está al día (ejecuta scripts/build_site_data.py)")
        except Exception as exc:  # noqa: BLE001
            fail(f"no se pudo comprobar projects.js: {exc}")

    # --- higiene de texto y enlaces ---
    files = walk_files()
    check_text_hygiene(files)
    check_relative_links()
    check_html_links()

    return finish()


def finish() -> int:
    if ERRORS:
        print(f"FALLO: {len(ERRORS)} problema(s)")
        for e in ERRORS:
            print(" -", e)
        return 1
    data = json.loads((ROOT / "data" / "projects.json").read_text(encoding="utf-8"))
    total = sum(p["checks"] for p in data["projects"])
    print(f"OK: {len(data['projects'])} proyectos · {total} comprobaciones · "
          f"{REL_LINKS} enlaces relativos válidos · sin rutas personales ni secretos")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
