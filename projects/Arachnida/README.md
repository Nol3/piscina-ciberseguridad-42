# Arachnida · Piscina de Ciberseguridad 42

> **Módulo 1 de 8 · Web y OSINT · Python 3 (solo stdlib) · 26 tests OK**
>
> - **Qué hace:** descarga las imágenes de una web y lee (o borra) sus metadatos.
> - **Stack:** Python 3.8+ (stdlib: `urllib`, `html.parser`, `struct`, `zlib`); EXIF/TIFF, PNG, GIF y BMP parseados a mano.
> - **Puntos de interés:** crawler BFS con `-l`/`-p`, mismo host, magic bytes, EXIF (IFD0, ExifIFD, GPS) y borrado de metadatos sin recomprimir.
> - **Verificado:** 26 tests (12 spider + 14 scorpion) y crawl real a python.org (64 páginas, 34 imágenes).

Dos programas, sin dependencias externas (solo Python 3 y su librería estándar).

```
./spider [-r] [-l N] [-p PATH] URL     # descarga las imágenes de una web
./scorpion FILE1 [FILE2...]            # muestra sus metadatos / EXIF
./scorpion -d FILE1 [FILE2...]         # bonus: borra los metadatos (deja FILE.bak)
```

## Empieza por aquí

Si vas a **defender** el proyecto, no leas solo el código:

| Documento | Qué contiene |
|---|---|
| [`docs/00_EMPEZAR_AQUI.md`](docs/00_EMPEZAR_AQUI.md) | Estado verificado y cómo estudiar en 3 pasadas |
| [`docs/01_EL_SUBJECT.md`](docs/01_EL_SUBJECT.md) | Subject analizado, requisitos y decisiones |
| [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md) | Recorrido del código: HTTP, HTML, URLs, BFS, EXIF, bonus |
| [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md) | Guion de demo, matriz requisito→prueba, preguntas |
| [`docs/NOTAS.md`](docs/NOTAS.md) | Teoría de fondo y glosario |

## Requisitos

Python 3.8 o superior. Nada más: no hay `requirements.txt` que instalar, no hay
`pip install`, no hay dependencias del sistema. Funciona en la iMac del campus
tal cual.

## Uso

```bash
# las imágenes de una sola página, en ./data/
./spider https://www.python.org/

# recursivo, 2 niveles, en ./fotos/
./spider -r -l 2 -p ./fotos/ https://www.python.org/

# recursivo con la profundidad por defecto (5)
./spider -r https://www.python.org/

# metadatos de una o varias imágenes
./scorpion foto.jpg
./scorpion *.png *.gif

# bonus: borrar metadatos
./scorpion -d foto.jpg          # deja foto.jpg.bak con el original
```

En Windows, si tu shell no respeta el shebang, usa `python spider ...` y
`python scorpion ...`; en Linux y macOS, `./spider` funciona tal cual.

Salida de `spider`: una línea por página visitada, una por imagen guardada y un
resumen final (páginas, imágenes, bytes, errores). Código de salida 0 si se pudo
leer al menos la página inicial, 1 si no. `scorpion` devuelve 0 si procesó todos
los ficheros y 1 si alguno falló.

## Demo sin Internet

`make demo` levanta un sitio local de cuatro niveles con todos los casos límite:
imágenes de los cuatro formatos, una repetida, dos con el mismo basename,
`srcset`, `data-src`, una URL sin extensión, un `.txt`, un `.png` que devuelve
HTML y un enlace externo. Es la forma de ensayar la defensa sin depender de la
red del campus.

```bash
make demo          # terminal 1: http://127.0.0.1:8000
./spider -r -l 1 -p /tmp/fotos http://127.0.0.1:8000/   # terminal 2
```

## Estructura

```
.
├── spider              # programa 1 (script ejecutable, Python 3)
├── scorpion            # programa 2 (script ejecutable, Python 3)
├── README.md
├── Makefile            # test, lint, demo, clean, fclean
├── demo/
│   └── serve.py        # sitio de demo offline (usa tests/fixtures)
├── docs/
│   ├── 00_EMPEZAR_AQUI.md
│   ├── 01_EL_SUBJECT.md
│   ├── 02_GUIA_DE_ESTUDIO.md
│   ├── 03_DEFENSA.md
│   └── NOTAS.md
└── tests/
    ├── test_spider.py  # 12 tests con un servidor HTTP local
    ├── test_scorpion.py# 14 tests con fixtures de EXIF conocido
    └── fixtures/       # imágenes generadas con metadatos controlados
```

## Tests

```bash
make test          # o: python3 -m unittest discover -s tests -v
```

**26 tests.** Los del spider levantan un sitio local de 7 niveles y comprueban:
sin `-r` no se sigue ningún enlace, `-l 1/2` cortan en el nivel exacto, el
default es 5, `-p` manda la salida donde toca, no se sale del host, no se bajan
`.txt`, un `.png` que devuelve HTML se rechaza, un 404 se reporta sin traza y las
URLs duplicadas se bajan una vez. Los del scorpion comprueban valores EXIF
concretos (f/2.8, 1/125 s, ISO 200, GPS 36.7225/-4.42), PNG/GIF/BMP, fichero
truncado, fichero inexistente y el bonus de borrado, incluido que los bytes de
imagen del JPEG no cambian.

Verificado en Windows 11 y en Linux (WSL Ubuntu, Python 3.12.3), y con un crawl
real contra `python.org` (64 páginas, 34 imágenes).

## Decisiones de diseño (lo que te van a preguntar)

1. **Solo stdlib.** `urllib` hace las peticiones y `html.parser` parte el HTML;
   el crawler, el filtrado, el nombrado y el parser de EXIF son míos. Es lo que
   pide el subject: «You can use functions or libraries that allow you to create
   HTTP requests and handle files, but the logic of each program must be
   developed by yourself». Y de paso `wget` y `scrapy` están prohibidos
   explícitamente (nota 0).
2. **BFS con cola explícita.** La URL que pasas es profundidad 0; sus enlaces,
   profundidad 1. Una página en la profundidad máxima se parsea (sus imágenes se
   bajan) pero no se siguen sus enlaces. Por eso `-l 5` visita 6 niveles de
   páginas: 0..5.
3. **No se sale del host inicial.** Evita que un enlace externo te lleve a
   rastrear internet entero y hace el programa finito aunque no pases `-l`.
4. **Deduplicación por URL normalizada** (sin `#fragmento`): la misma imagen
   citada dos veces se baja una vez.
5. **Nombres de fichero saneados** y con hash si dos URLs distintas comparten
   basename (`logo.png` y `logo.png?v=2`). Evita sobrescribir y evita que una
   ruta con `../` escriba fuera de `-p`.
6. **Extensiones por defecto** `.jpg .jpeg .png .gif .bmp`, pero si la URL no
   tiene extensión (típico `image.php?id=7`) se usa el `Content-Type` como
   respaldo. Si el servidor devuelve `text/html` para un `.png`, se descarta.
7. **Magic bytes, no confianza en el servidor.** Un `200 OK` con HTML en una URL
   de imagen no se guarda: se comprueban los primeros bytes.
8. **`scorpion` detecta el formato por magic bytes**, no por la extensión: así
   funciona también con `foto.jpg.bak` o con un fichero mal nombrado.
9. **Errores no abortan**: DNS, 404, timeout, HTML roto, EXIF truncado → aviso y
   siguiente. Un evaluador probará justo eso.
10. **El bonus reescribe el contenedor, no los píxeles.** JPEG: se tiran
    APP1..APP15 y COM y se copia el flujo desde `SOS` hasta el final. PNG: se
    filtran los chunks de texto. GIF: se quita el comentario. Verificado con
    Pillow: imágenes idénticas píxel a píxel.

## Notas de seguridad y ética

`spider` es una herramienta didáctica. Rastrear un sitio sin permiso puede
incumplir sus términos de uso; en la evaluación, apúntalo a sitios de pruebas o
a los que te autoricen. El subject de este módulo no exige `robots.txt`, pero
respetarlo es la respuesta correcta si te preguntan por ética.

## Aprendizajes clave

- **BFS con cola**: `-l N` significa «N niveles» y no «la rama más larga»; una página en el nivel máximo se parsea pero no se siguen sus enlaces.
- Un crawl acotado al host inicial siempre termina; sin esa regla, un enlace externo lo vuelve infinito.
- **Magic bytes**: un `.png` que devuelve HTML (200 OK) se rechaza; la extensión no prueba nada.
- EXIF es un árbol TIFF dentro de APP1 (IFD0 → ExifIFD → GPSIFD) con `offset` y `count`; se lee sin librerías.
- El bonus borra metadatos **sin recomprimir**: en JPEG se corta desde `SOS`; los píxeles quedan idénticos (verificado con Pillow).


## Punto final — aprendizaje

El proyecto se cierra con [`docs/04_APRENDIZAJE.md`](docs/04_APRENDIZAJE.md):
checklist de lo que tienes que saber hacer, autoexamen de 6 preguntas y
micro-reto. La guía extendida está en [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md)
y el guion de defensa en [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md).
