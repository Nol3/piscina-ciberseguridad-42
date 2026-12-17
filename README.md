# Piscina de Ciberseguridad 42

Los **8 módulos** de la Piscine Pedago de Ciberseguridad de 42 (Málaga)
resueltos, verificados y explicados, más un anexo de investigación. Cada
proyecto es autocontenido: su programa o laboratorio, sus tests y una carpeta
`docs/` con el subject, la guía de estudio, el guion de defensa y el aprendizaje
final.

**[Portal web](https://nol3.vercel.app/piscina-ciberseguridad-42/)** ·
[Caso de estudio](https://nol3.vercel.app/piscina-ciberseguridad-42/caso-estudio/) ·
[Repositorio](https://github.com/Nol3/piscina-ciberseguridad-42) · Licencia MIT
(espejo en [GitHub Pages](https://nol3.github.io/piscina-ciberseguridad-42/))

> Material **educativo de laboratorio**. Los PDFs de los subjects de 42 no se
> incluyen; los documentos los citan por nombre y versión para trazabilidad.
> Todo lo ofensivo (ARP poisoning, ransomware, SQLi) está pensado para
> entornos aislados y blancos autorizados.

## Catálogo (orden de la piscine)

| # | Proyecto | Qué hace | Stack | Verificado | README |
|---|---|---|---|---|---|
| 1 | **Arachnida** | Crawler de imágenes (`spider -r -l N -p`) + lector/borrador de metadatos EXIF (`scorpion`) | Python 3 stdlib | 26 tests | [Leer](projects/Arachnida/README.md) |
| 2 | **ft_otp** | TOTP/HOTP desde cero; semilla cifrada en `ft_otp.key`; QR y GUI | Python 3 stdlib · tkinter | 80 tests · oathtool 6/6 | [Leer](projects/Ft_otp/README.md) |
| 3 | **ft_onion** | Página nginx + SSH 4242 como servicio oculto Tor v3, sin abrir puertos | Docker · Tor · nginx · OpenSSH | 9/9 checks | [Leer](projects/Ft_onion/README.md) |
| 4 | **Reverse me** | 3 binarios ELF resueltos (`password` + `source.c`) y parcheados en el bonus | C · objdump · readelf · Python | 16/16 checks | [Leer](projects/Reverseme/README.md) |
| 5 | **Stockholm** | Ransomware didáctico: ChaCha20 + PBKDF2 + HMAC sobre `~/infection` | Python 3 stdlib | 24 tests | [Leer](projects/Stockholm/README.md) |
| 6 | **Iron Dome** *(opcional)* | Daemon de detección: lectura masiva, cripto y entropía de Shannon | Python 3 stdlib · `/proc` · Docker | 27 checks | [Leer](projects/Iron_dome/README.md) |
| 7 | **Inquisitor** | ARP poisoning full-duplex + sniffer de FTP con libpcap que restaura al salir | C11 · libpcap · Docker lab | 22 checks | [Leer](projects/Inquisitor/README.md) |
| 8 | **Vaccine** | Escáner de SQLi (error, boolean, union, time) con volcado multi-motor | Python 3 stdlib · SQLite · MariaDB | 26 checks | [Leer](projects/Vaccine/README.md) |
| — | **ft_otp_research** | Anexo: investigación de repos y kit de verificación (oráculo, reloj congelado, 13 checks) | Python 3 stdlib · Docker · oathtool | oráculo = oathtool | [Leer](projects/ft_otp_research/README.md) |

**Total: 9 proyectos · 230 comprobaciones en verde.**

## Estructura

```
piscina-ciberseguridad-42/
├── README.md                     # este catálogo
├── LICENSE                       # MIT
├── data/projects.json            # fuente única de las fichas del portal
├── scripts/
│   ├── build_site_data.py        # data/projects.json → docs/assets/projects.js
│   ├── check_site.py             # QA: datos, READMEs, enlaces, higiene
│   └── sync_portal.py            # espeja docs/ al subsitio del portfolio (--check / --target)
├── docs/                         # portal estático (Vercel + espejo GitHub Pages)
│   ├── index.html
│   ├── caso-estudio/index.html   # caso de estudio (Article + FAQPage + BreadcrumbList)
│   └── assets/{styles.css,article.css,app.js,projects.js,og.png,captura-portal.png}
├── projects/
│   ├── Arachnida/                # módulo 1
│   ├── Ft_otp/                   # módulo 2
│   ├── Ft_onion/                 # módulo 3
│   ├── Reverseme/                # módulo 4
│   ├── Stockholm/                # módulo 5
│   ├── Iron_dome/                # módulo 6 (opcional)
│   ├── Inquisitor/               # módulo 7
│   ├── Vaccine/                  # módulo 8
│   └── ft_otp_research/          # anexo del módulo 2
└── .github/workflows/ci.yml      # QA de datos/enlaces + suites unitarias
```

Cada proyecto repite la misma estructura:

```
README.md            ficha uniforme: qué hace, stack, puntos de interés, verificación
docs/
  00_EMPEZAR_AQUI.md   estado verificado y plan de estudio en 3 pasadas
  01_EL_SUBJECT.md     contrato del subject, decisiones y trampas
  02_GUIA_DE_ESTUDIO.md recorrido del código por dentro
  03_DEFENSA.md        guion de demo y preguntas de peer-evaluation
  04_APRENDIZAJE.md    checklist final, autoexamen y micro-reto
  NOTAS.md             teoría de fondo y glosario
tests/               pruebas y laboratorio
Makefile / Dockerfile / docker-compose.yml
```

## Cómo verificar cada proyecto

| Proyecto | Comando | Necesita |
|---|---|---|
| Arachnida | `python3 -m unittest discover -s tests` | Python 3.8+ |
| ft_otp | `python3 -m unittest discover -s tests` | Python 3.8+ (tkinter para la GUI) |
| ft_onion | `make up && sleep 25 && make check` | Docker |
| Reverse me | `ORIG=/ruta/a/reverseme sh tests/verify.sh` | Linux/WSL, gcc, binarios del subject |
| Stockholm | `make test` · `make docker-test` | Python 3.8+ y Docker (opcional) |
| Iron Dome | `make test` · `make docker-test` | Python 3.8+ y Docker (integración root) |
| Inquisitor | `make test` · `make lab-test` | Docker (el lab levanta 3 contenedores) |
| Vaccine | `make test` · `make lab-test` | Python 3.8+ y Docker (SQLite + MariaDB) |
| ft_otp_research | `python3 tools/oracle.py --help` · `python3 tools/check_ft_otp.py --prog …` | Python 3.8+; Docker para `bin_check.sh` |

El detalle de cada suite (qué cubre y con qué resultado) está en su README y en
`docs/00_EMPEZAR_AQUI.md`.

## Portal web (`docs/`)

Sitio estático sin dependencias ni build: `docs/index.html` + CSS + dos scripts
y un JSON generado. Se sirve como subsitio dentro del portfolio de Vercel en
**https://nol3.vercel.app/piscina-ciberseguridad-42/** (y tiene espejo en
GitHub Pages, rama `main`, carpeta `/docs`). Incluye portada con catálogo
filtrable, fichas modales, ruta de estudio y **caso de estudio** en
`docs/caso-estudio/` (Article + FAQPage + BreadcrumbList, imagen Open Graph
1200×630 en `docs/assets/og.png`).

```bash
python3 scripts/build_site_data.py          # regenera docs/assets/projects.js
python3 scripts/build_site_data.py --check  # verifica que está al día
python3 scripts/check_site.py               # QA completo (datos, READMEs, enlaces, secretos)
python3 scripts/sync_portal.py --check      # 0 = portal idéntico al subsitio del portfolio
python3 scripts/sync_portal.py              # copia docs/ → ../Portfolio_Nol3/public/piscina-ciberseguridad-42
python3 -m unittest discover -s scripts -p 'test_*.py' -v  # 4 tests del espejo (destino temporal)
python3 -m http.server -d docs 8000         # previsualizar en http://127.0.0.1:8000/
```

`sync_portal.py` copia `docs/index.html`, `docs/caso-estudio/` y `docs/assets/` (no `robots.txt`
ni `sitemap.xml` de la raíz) y compara SHA-256: con `--check` sale con código 1 y lista los
ficheros que faltan, sobran o difieren; sin él deja un espejo exacto. Acepta `--target RUTA` para
otro destino.

**Moverlo a un subdominio propio.** El sitio usa rutas relativas, así que puede
servirse en la raíz de cualquier subdominio sin tocar enlaces: añade `docs/CNAME`
con el nombre (p. ej. `piscina.tudominio.dev`), crea un registro DNS `CNAME`
apuntando a `nol3.github.io` y declara el mismo dominio en GitHub → *Settings →
Pages → Custom domain* (o en el proyecto de Vercel correspondiente).

## Releases por módulo

Cada módulo y el anexo tienen su propia release en GitHub con el resumen, las
cifras verificadas y los enlaces a su README:

| Módulo | Release |
|---|---|
| 1 · Arachnida | [modulo-01-arachnida](https://github.com/Nol3/piscina-ciberseguridad-42/releases/tag/modulo-01-arachnida) |
| 2 · ft_otp | [modulo-02-ft-otp](https://github.com/Nol3/piscina-ciberseguridad-42/releases/tag/modulo-02-ft-otp) |
| 3 · ft_onion | [modulo-03-ft-onion](https://github.com/Nol3/piscina-ciberseguridad-42/releases/tag/modulo-03-ft-onion) |
| 4 · Reverse me | [modulo-04-reverseme](https://github.com/Nol3/piscina-ciberseguridad-42/releases/tag/modulo-04-reverseme) |
| 5 · Stockholm | [modulo-05-stockholm](https://github.com/Nol3/piscina-ciberseguridad-42/releases/tag/modulo-05-stockholm) |
| 6 · Iron Dome | [modulo-06-iron-dome](https://github.com/Nol3/piscina-ciberseguridad-42/releases/tag/modulo-06-iron-dome) |
| 7 · Inquisitor | [modulo-07-inquisitor](https://github.com/Nol3/piscina-ciberseguridad-42/releases/tag/modulo-07-inquisitor) |
| 8 · Vaccine | [modulo-08-vaccine](https://github.com/Nol3/piscina-ciberseguridad-42/releases/tag/modulo-08-vaccine) |
| Anexo · ft_otp_research | [anexo-ft-otp-research](https://github.com/Nol3/piscina-ciberseguridad-42/releases/tag/anexo-ft-otp-research) |

## Seguridad y ética

- **Solo laboratorio.** Inquisitor, Stockholm y Vaccine son PoCs educativas con
  instrucciones y créditos del subject de 42. Usarlas fuera de un entorno
  aislado o contra sistemas sin autorización es ilegal.
- **Credenciales de juguete.** `student:student` (ft_onion), `labpass`
  (MariaDB de Vaccine) y las claves de `tests/` son credenciales fijas de
  laboratorio, no secretos reales.
- **Nada de secretos.** El repo no contiene `.env`, claves privadas ni tokens;
  `scripts/check_site.py` falla si detecta patrones de credenciales o rutas
  personales.
- **Binarios del intra fuera del repo.** Reverse me no distribuye los binarios
  del subject; se pasan por `ORIG=`.
- **Aviso por proyecto** en la sección *Notas de seguridad y ética* de cada
  README.

## Licencia

[MIT](LICENSE) © 2026 Alejandro Cárdenas (Nol3).
