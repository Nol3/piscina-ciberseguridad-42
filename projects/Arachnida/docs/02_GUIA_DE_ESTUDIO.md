# Guía de estudio: cómo funciona y por qué

> Recorrido del código por etapas. En cada una: **la pregunta**, **la idea**,
> **el código real**, **por qué está así**, **cómo comprobarlo** y **qué te
> preguntarán**. Lee con `spider` y `scorpion` abiertos al lado.
>
> Convención: `[CÓDIGO]` es un extracto literal (a veces recortado); `[POR QUÉ]`
> es la decisión; `[PRUEBA]` es la orden que lo demuestra.

---

## 0. Mapa mental antes de empezar

`spider` es una tubería de cinco pasos. Cada paso puede fallar sin tumbar los
demás:

```
URL inicial
   │
   ▼
[1] HTTP GET ──────────► status, headers, bytes
   │                         │
   │                         ├─ no es HTML → se descarta la página
   │                         ▼
[2] parsear HTML ──────► enlaces <a>, imágenes <img>, <base>
   │
   ├──────────────► [3] resolver URLs (urljoin + normalizar)
   │                         │
   │                         ├─ imagen → [4] descargar, verificar, guardar
   │                         └─ página → [5] encolar si depth < max
   ▼
siguiente URL de la cola (BFS)
```

`scorpion` es otra tubería, esta vez sobre bytes:

```
fichero
   │
   ▼
[1] sniff_format (magic bytes) ──► jpeg / png / gif / bmp
   │
   ▼
[2] parser de contenedor ──► dimensiones, comentarios, chunks, segmento APP1
   │
   ▼
[3] si hay EXIF: TIFF → IFD0 → ExifIFD / GPS / IFD1
   │
   ▼
[4] formatear valores (rationals, DMS, enums) y imprimir
```

Si puedes dibujar estos dos diagramas en una pizarra, ya tienes la arquitectura.

---

## 1. El contrato: argparse y los defaults

### La pregunta

¿Cómo se traduce `./spider [-rlp] URL` en variables de Python sin escribir un
parser a mano?

### La idea

`argparse` convierte flags en atributos, genera `-h` y errores de uso, y permite
validar tipos en el momento del parseo. Los **defaults del subject** se aplican
después, para poder distinguir «no me han pasado `-l`» de «me han pasado 5».

### El código

```python
def parse_args(argv):
    parser = argparse.ArgumentParser(
        prog="spider",
        usage="%(prog)s [-r] [-l N] [-p PATH] URL",
        description="Download the images of URL, recursively with -r.",
    )
    parser.add_argument("url", metavar="URL", type=validate_url, help="page to start from")
    parser.add_argument("-r", dest="recursive", action="store_true",
                        help="follow links and download images recursively")
    parser.add_argument("-l", dest="depth", metavar="N", type=positive_int, default=None,
                        help="maximum recursion depth (default 5, implies -r)")
    parser.add_argument("-p", dest="path", metavar="PATH", default="./data/",
                        help="destination directory (default ./data/)")
    ...
    args = parser.parse_args(argv)

    if args.depth is not None and not args.recursive:
        args.recursive = True                             # -l N already means "go deep"
    if args.depth is None:
        args.depth = 5
```

### Por qué

- **`default=None` y luego 5**: si el default fuera 5 directamente, no podrías
  saber si el usuario pasó `-l 5` o no. Con `None` puedes aplicar la regla
  «`-l` implica `-r`» solo cuando el flag aparece.
- **`validate_url`**: acepta `example.com` y le añade `http://`; rechaza `ftp://`
  y cualquier cosa sin host. Un error de uso es un `exit 2` claro, no un
  traceback.
- **`positive_int`**: rechaza `-l -1` y `-l abc` antes de entrar en el crawler.
- **`-p` default `"./data/"`**: literal del subject, con barra final. `os.path.join`
  normaliza; no hay que preocuparse por barras dobles.
- **`-e`**: extra nuestro para cambiar extensiones. No rompe el contrato y
  demuestra que el filtro no está cableado. Si el evaluador pregunta, di que es
  una extensión, no un requisito.

### Cómo comprobarlo

```bash
./spider -h
./spider -l abc https://example.com     # exit 2, mensaje claro
./spider ftp://example.com/x            # exit 2, "not an http(s) URL"
```

### Si te preguntan

- **¿Por qué no parseas `sys.argv` a mano?** Porque argparse ya resuelve `-l5`,
  `-l 5`, `--help`, errores y tipos; escribir eso a mano es más código y más bugs.
- **¿Qué pasa con `-l 0`?** Es válido: profundidad 0, solo la portada.
- **¿Y `-l` sin `-r`?** Implica recursión; está documentado y probado.

---

## 2. HTTP sin magia

### La pregunta

¿Qué hay entre `urlopen(url)` y los bytes que llegan?

### La idea

HTTP es texto: una petición con método, ruta, cabeceras y cuerpo; una respuesta
con código, cabeceras y cuerpo. `urllib` hace el transporte; **nosotros**
decidimos qué hacer con el código, el `Content-Type`, el charset y los límites.

### El código

```python
def http_get(url, limit):
    """Return (final_url, headers, body). Raises on network/HTTP errors."""
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,image/*;q=0.8,*/*;q=0.5",
        },
    )
    with urlopen(request, timeout=TIMEOUT) as response:
        # read a little more than the limit so we can detect truncation
        body = response.read(limit + 1)
        if len(body) > limit:
            body = body[:limit]
        return response.geturl(), response.headers, body
```

Y el manejo de errores del bucle principal:

```python
try:
    final_url, headers, body = http_get(url, MAX_PAGE_BYTES)
except HTTPError as exc:
    print("[error] {} -> HTTP {}".format(url, exc.code), file=sys.stderr)
    errors += 1
    continue
except (URLError, OSError, ValueError) as exc:
    print("[error] {} -> {}".format(url, getattr(exc, "reason", exc)), file=sys.stderr)
    errors += 1
    continue
```

### Por qué

- **`HTTPError` antes que `URLError`**: `HTTPError` es subclase de `URLError`.
  Si capturas primero la madre, te tragas el código 404 y no puedes informar de
  él. El orden de los `except` importa.
- **`timeout=15`**: sin timeout, un servidor que acepta la conexión y no responde
  cuelga el programa para siempre. El timeout de `urlopen` es por operación de
  socket, no total; para este proyecto es suficiente.
- **`limit + 1` y recorte**: una página de 2 GB no debe llenar la RAM. Se lee un
  byte de más para saber que había más, y se corta. No es streaming, pero acota
  el daño.
- **`User-Agent` propio**: identificarse es cortesía y evita el bloqueo por
  defecto de algunas librerías. El subject no lo pide; es buena práctica.
- **`response.geturl()`**: si hubo redirección, devuelve la URL final. Es la base
  correcta para resolver enlaces relativos (`final_url`, no la URL pedida).
- **No comprobamos `status` a mano**: `urlopen` lanza `HTTPError` para 4xx/5xx;
  el `200` y los `3xx` ya siguen redirección solos. Si quisiéramos ver el 3xx,
  habría que desactivar el handler.

### Cómo comprobarlo

```bash
./spider https://www.python.org/                 # 200, descarga
./spider https://httpbin.org/status/404          # error limpio, exit 1
./spider https://esto-no-existe.invalid/         # DNS, error limpio
```

### Si te preguntan

- **¿Por qué `urllib` y no `requests`?** `requests` no está en la stdlib; el
  evaluador tendría que `pip install`. `urllib` elimina ese fallo y el subject
  permite librerías de HTTP, así que no perdemos nada.
- **¿Qué pasa con un 403?** `HTTPError` con código 403; se informa y se sigue.
- **¿Y un 429?** Igual, pero un crawler educado debería leer `Retry-After` y
  esperar. No está implementado; dilo si te lo preguntan.

---

## 3. HTML: qué se parsea y qué no

### La pregunta

¿Cómo se extraen enlaces e imágenes sin un navegador y sin BeautifulSoup?

### La idea

`html.parser.HTMLParser` es un parser **push**: le das texto y llama a métodos
cuando ve una etiqueta. No construye un árbol; para dos etiquetas no hace falta.
Lo importante es no perder los atributos donde los sitios modernos esconden las
imágenes.

### El código

```python
class LinkExtractor(HTMLParser):
    """Collects <a href>, <img src|data-src|srcset> and <base href>."""

    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.links = []
        self.images = []
        self.base = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "base":
            if self.base is None and a.get("href"):
                self.base = a["href"].strip()
        elif tag == "a":
            href = (a.get("href") or "").strip()
            if href:
                self.links.append(href)
        elif tag == "img":
            for attr in ("src", "data-src", "data-original", "data-lazy-src"):
                if a.get(attr):
                    self.images.append(a[attr].strip())
                    break
            srcset = a.get("srcset") or a.get("data-srcset")
            if srcset:
                for candidate in srcset.split(","):
                    candidate = candidate.strip()
                    if candidate:
                        self.images.append(candidate.split()[0])
        elif tag == "source":
            srcset = a.get("srcset")
            ...
    handle_startendtag = handle_starttag
```

### Por qué

- **`<a href>`**: son las páginas que se encolan.
- **`<img src>`**: la imagen normal.
- **`data-src`, `data-original`, `data-lazy-src`**: lazy loading. Muchos sitios
  no ponen la URL real en `src` hasta que haces scroll; si solo miras `src`,
  descargas un placeholder o nada.
- **`srcset`**: imágenes responsive. El formato es `url 1x, url 2x`; se parte
  por comas y se toma el primer token de cada candidato. Limitación: una URL con
  coma en el query rompería el split; para el subject es aceptable.
- **`<base href>`**: cambia la base contra la que se resuelven **todas** las URLs
  relativas. Se guarda el primero y se resuelve con `urljoin(final_url, base)`.
  Si lo ignoras, una web con `<base href="https://cdn...">` te da 404 en masa.
- **`convert_charrefs=True`**: convierte `&amp;` en `&`; los atributos ya vienen
  desescapados por el parser.
- **`handle_startendtag = handle_starttag`**: `<img/>` (XHTML) llama al método
  de etiqueta autocerrada, no al de inicio; sin esta línea te pierdes esas
  imágenes.
- **No hay árbol DOM**: no necesitamos padres, hijos ni CSS. Si el subject pidiera
  «la imagen dentro de un `<article>`», habría que usar un parser de árbol
  (`html.parser` + pila propia, o `lxml`).

### Cómo comprobarlo

```bash
# el sitio de demo tiene srcset, data-src, <base> no (para no romper el local)
make demo
./spider -r -l 1 -p /tmp/fotos http://127.0.0.1:8000/
# en /tmp/fotos deben aparecer e.jpeg (srcset) y b.jpg (data-src)
```

### Si te preguntan

- **¿Por qué no regex?** Porque el HTML no es regular: atributos sin comillas,
  mayúsculas, comentarios, `>` dentro de un valor. Un parser tolerante es más
  corto y más correcto.
- **¿Por qué no BeautifulSoup?** No hace falta para dos etiquetas y añade una
  dependencia. Si el subject lo permitiera, sería válido; pero `html.parser`
  demuestra que entiendes el parseo.
- **¿Y el JavaScript?** No se ejecuta. Si la web construye las imágenes con JS,
  el spider no las ve. Un crawler real usaría un navegador headless; el subject
  no lo pide.

---

## 4. URLs: la parte que más bugs da

### La pregunta

¿Cómo se pasa de `href="../../foto.jpg?x=1#top"` a una URL absoluta y a un
nombre de fichero seguro?

### La idea

Una URL tiene esquema, host, puerto, path, query y fragmento. **Nunca** se
concatena con `+`: se resuelve con `urljoin` y se normaliza para comparar.

### El código

```python
def normalize(url):
    """Drop the fragment and normalise scheme/host so A#x and A count as one."""
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    netloc = parts.netloc.lower()
    path = parts.path or "/"
    return urlunsplit((scheme, netloc, path, parts.query, ""))


def is_crawlable(url):
    parts = urlsplit(url)
    return parts.scheme in ("http", "https") and bool(parts.netloc)
```

```python
def filename_for(url, content_type):
    """Human-readable name from the URL path, with a stable fallback."""
    path = unquote(urlsplit(url).path)
    name = os.path.basename(path.rstrip("/"))
    ext = guess_extension(path, content_type)

    if not name:
        name = "image" + (ext or ".bin")
    elif ext and not name.lower().endswith(ext):
        name += ext

    name = re.sub(r"[^A-Za-z0-9._-]", "_", name).strip("._") or "image"
    if len(name) > MAX_FILENAME:
        ...
    return name
```

```python
def unique_path(directory, name, url):
    """Never overwrite a different image that happens to share the basename."""
    candidate = os.path.join(directory, name)
    if not os.path.exists(candidate):
        return candidate
    stem, ext = os.path.splitext(name)
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]
    return os.path.join(directory, "{}_{}{}".format(stem, digest, ext))
```

### Por qué

- **`urljoin(base, href)`** resuelve relativas (`foto.jpg`), absolutas de path
  (`/foto.jpg`), relativas al padre (`../foto.jpg`), protocol-relative
  (`//cdn/foto.jpg`) y absolutas (`https://...`). Concatenar strings produce
  `//`, pierde el query y no resuelve `..`.
- **Quitar el fragmento**: `pagina.html#a` y `pagina.html#b` son la misma
  petición al servidor. Sin quitarlo, visitas la misma página N veces.
- **Conservar el query**: `?id=1` y `?id=2` sí son recursos distintos.
- **Minúsculas en esquema y host**: `HTTP://Example.COM` y `http://example.com`
  son el mismo origen. El **path** no se toca: en muchos servidores distingue
  mayúsculas.
- **`is_crawlable`**: descarta `mailto:`, `javascript:`, `tel:`, `data:` y `ftp:`.
  Sin esto, la cola se llena de URLs que no se pueden pedir.
- **Basename + saneado**: `../../etc/passwd` se convierte en `passwd` dentro de
  `-p`. Es la defensa contra **path traversal**. Además se eliminan caracteres
  raros (`%20` → espacio → `_`) y se limita la longitud.
- **Hash en colisión**: dos URLs distintas con el mismo basename no se
  sobrescriben. El hash es de la URL, así que es estable entre ejecuciones.
- **Extensión de respaldo**: si la URL no tiene extensión (`image.php?id=7`), se
  usa el `Content-Type` (`image/png` → `.png`). Si tampoco, se guarda sin
  extensión o `.bin`.

### Cómo comprobarlo

```bash
# el demo tiene /a/logo.png y /b/logo.png: deben convivir
./spider -r -l 1 -p /tmp/fotos http://127.0.0.1:8000/
ls /tmp/fotos | grep logo        # logo.png y logo_<hash>.png
```

### Si te preguntan

- **¿Qué pasa si la URL tiene `%2e%2e%2f`?** Se decodifica con `unquote`, se
  toma el basename y se sanea; no se puede salir de `-p`.
- **¿Por qué no borras el query?** Porque `?id=1` y `?id=2` pueden ser imágenes
  distintas; borrarlo perdería contenido.
- **¿Qué pasa con `http://` y `https://` del mismo host?** `same_host` compara
  solo el nombre, así que los considera el mismo sitio. Es una decisión: seguir
  el mismo host por ambos esquemas es razonable.

---

## 5. El crawler: BFS, profundidad y terminación

### La pregunta

¿Cómo se recorre un sitio por niveles, sin bucles y sin salirse?

### La idea

**BFS con cola explícita**: se saca por la izquierda, se mete por la derecha.
La URL inicial es profundidad 0. Una página en profundidad N se parsea (sus
imágenes se descargan) pero sus enlaces solo se encolan si `depth < max_depth`.

### El código

```python
queue = deque([(self.start_url, 0)])
self.visited_pages.add(self.start_url)

while queue:
    url, depth = queue.popleft()
    ...
    self.handle_images(extractor.images, base)

    if self.recursive and depth < self.max_depth:
        for href in extractor.links:
            link = normalize(urljoin(base, href))
            if not is_crawlable(link) or link in self.visited_pages:
                continue
            if not self.same_host(link):
                continue
            if os.path.splitext(urlsplit(link).path)[1].lower() in NON_HTML_EXTENSIONS:
                continue
            self.visited_pages.add(link)
            queue.append((link, depth + 1))
```

### Por qué

- **BFS y no DFS**: con DFS, «profundidad máxima» se convierte en «longitud
  máxima de una rama» y el resultado no es el que espera el evaluador. BFS visita
  por niveles, que es exactamente lo que significa `-l`.
- **`visited_pages` al encolar, no al desencolar**: si marcas al sacar, una
  página enlazada desde dos sitios se encola dos veces. Marcando al meter, la
  frontera no tiene duplicados.
- **Profundidad 0 para la entrada**: hace que `-l 0` sea «solo la portada» y que
  `-l 1` incluya las imágenes de los enlaces directos. Está probado.
- **Corte en `depth < max_depth`**: la página en el límite **sí** se parsea (sus
  imágenes se descargan); lo que no se hace es encolar sus enlaces. Si cortaras
  antes, `-l 5` se quedaría corto.
- **Mismo host**: el crawl no se va a Internet entera. Es una decisión de alcance
  (ver `01_EL_SUBJECT.md`, D4).
- **Filtro de extensiones no HTML**: no gastes una petición en `.txt`, `.pdf`,
  `.css`, `.js`... Se filtran antes de encolar. Las páginas sin extensión y
  `.php`/`.asp`/`.jsp` sí se permiten.
- **Terminación**: `visited` + profundidad + mismo host. Sin `-l`, el default 5
  acota. Un sitio con URLs infinitas (`?mes=1`, `?mes=2`...) sigue acotado por
  profundidad, aunque el número de páginas por nivel pueda ser grande.

### Complejidad

- Tiempo: O(P + L + I), P páginas, L enlaces, I imágenes (cada una se pide una
  vez).
- Memoria: O(P + I) para los `set` y el diccionario de imágenes, más la cola.
- Cuello de botella: la red, no la CPU. Es secuencial; para 10 000 páginas
  habría que paralelizar descargas y añadir rate limit.

### Cómo comprobarlo

```bash
./spider -r -l 1 -p /tmp/d1 http://127.0.0.1:8000/   # level1, no level2
./spider -r -l 2 -p /tmp/d2 http://127.0.0.1:8000/   # level2, no level3
./spider -r      -p /tmp/d5 http://127.0.0.1:8000/   # default 5: llega a level3
```

### Si te preguntan

- **¿Por qué no recursión de función?** Porque la profundidad puede ser grande y
  una cola explícita evita el límite de recursión de Python y hace visible la
  frontera.
- **¿Cómo evitas A→B→A?** `visited_pages` por URL normalizada: A ya está, no se
  reencola.
- **¿Qué pasa si el sitio tiene 1 000 000 de URLs?** La profundidad lo acota,
  pero un crawler real necesita `max_pages`, `robots.txt`, rate limit y
  reanudación. Ver etapa 12.

---

## 6. Descargar imágenes: dedup, verificación y guardado

### La pregunta

¿Cuándo sé que un enlace es una imagen, que no la he bajado ya y que lo que
llega es de verdad una imagen?

### La idea

Tres filtros en cadena: **extensión** (antes de pedir), **URL normalizada**
(para no repetir) y **magic bytes** (después de recibir). El `Content-Type` es
una pista, no una verdad.

### El código

```python
for raw in images:
    url = normalize(urljoin(base, raw))
    if not is_crawlable(url):
        continue
    path_part = urlsplit(url).path
    if not has_image_extension(path_part, self.extensions) and \
            os.path.splitext(path_part)[1].lower() not in ("", ".php", ".asp", ".aspx", ".jsp"):
        continue                                     # .txt, .pdf... not ours
    if url in self.seen_images:
        print("        duplicate: {}".format(url))
        continue
    if url in self.failed_images:
        continue
    try:
        final_url, headers, body = http_get(url, MAX_IMAGE_BYTES)
    except (HTTPError, URLError, OSError, ValueError) as exc:
        ...
        self.failed_images.add(url)
        continue

    content_type = headers.get_content_type() if headers else ""
    if not body:
        continue
    if not looks_like_image(body) and not content_type.startswith("image/"):
        print("        skipped: not an image ...", file=sys.stderr)
        continue

    saved = self.save_image(url, content_type, body)
```

```python
def looks_like_image(body):
    if any(body.startswith(magic) for magic, _ in IMAGE_MAGIC):
        return True
    return body[:2] == b"BM" and len(body) >= 30
```

### Por qué

- **Filtro por extensión antes de pedir**: ahorra peticiones. Se mira solo el
  path, no el query, y en minúsculas.
- **Excepción para `.php`, `.asp`, `.aspx`, `.jsp` y sin extensión**: hay
  imágenes servidas por scripts. Se dejan pasar y decide el `Content-Type`/magic.
- **`seen_images`**: misma URL normalizada → no se vuelve a bajar. Se informa
  `duplicate` para que se vea en la demo.
- **`failed_images`**: un 404 repetido en 20 páginas no se reintenta 20 veces.
- **Magic bytes**: un `200 OK` con HTML en `/logo.png` no es una imagen. Los
  primeros bytes son la única prueba que el servidor no puede falsear por
  accidente. Formatos: `FF D8` JPEG, `89 50 4E 47` PNG, `GIF87a/89a`, `BM` BMP.
- **`Content-Type` como respaldo**: si el cuerpo no tiene magic conocido pero el
  servidor dice `image/*`, se guarda (formatos raros o imágenes corruptas que el
  evaluador quiera ver). Si dice `text/html` y no hay magic, se descarta.
- **Guardar después de verificar**: no se crea un fichero basura que luego haya
  que borrar.

### Cómo comprobarlo

```bash
# fake.png del demo: 200 + text/html → skipped
./spider -p /tmp/f http://127.0.0.1:8000/ | grep fake
# a.png repetida → duplicate
# a.png?cache=1 → dos URLs, dos ficheros
```

### Si te preguntan

- **¿Por qué no te fías del `Content-Type`?** Porque los servidores mienten:
  devuelven `text/html` para un 404 con estado 200, o `application/octet-stream`
  para una imagen válida. Los bytes no mienten.
- **¿Qué pasa si la imagen está truncada?** Se guarda igual (no decodificamos);
  `scorpion` la reportará como corrupta sin petar. El spider no valida la
  integridad completa, solo la cabecera.
- **¿Qué pasa si dos imágenes tienen el mismo nombre?** `unique_path` añade un
  hash de la URL; nunca se sobrescribe.

---

## 7. Scorpion: recorrer un JPEG

### La pregunta

¿Cómo se encuentra el EXIF dentro de un JPEG sin una librería?

### La idea

Un JPEG es una secuencia de **segmentos**. Cada segmento empieza por `FF` y un
byte de marcador; la mayoría lleva una longitud de 2 bytes en big-endian. Se
recorre hasta `SOS` (inicio de los datos comprimidos), y ahí se para: lo que
viene después ya no son segmentos.

```
FF D8            SOI, inicio
FF E0  JFIF      APP0: versión, densidad
FF E1  Exif\0\0  APP1: aquí está el EXIF
FF DB  DQT       tabla de cuantización
FF C0  SOF0      tamaño: precisión, alto, ancho, componentes
FF C4  DHT       tablas de Huffman
FF DA  SOS       empiezan los píxeles
...              datos entrópicos
FF D9            EOI, fin
```

### El código

```python
def parse_jpeg(data):
    info = {"format": "JPEG", "exif": None, "jfif": None, "comments": []}
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("not a JPEG (missing SOI)")
    index = 2
    while index + 4 <= len(data):
        if data[index] != 0xFF:
            index += 1
            continue
        marker = data[index + 1]
        index += 2
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            continue
        length = struct.unpack(">H", data[index:index + 2])[0]
        if length < 2 or index + length > len(data):
            raise ValueError("corrupt JPEG segment 0x{:02X}".format(marker))
        payload = data[index + 2:index + length]
        if marker == 0xE0 and payload[:4] == b"JFIF":
            info["jfif"] = payload
        elif marker == 0xE1 and payload[:6] == b"Exif\x00\x00":
            if info["exif"] is None:
                info["exif"] = payload[6:]
        elif marker == 0xFE:
            info["comments"].append(payload.decode("utf-8", errors="replace").strip("\x00"))
        elif 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            if len(payload) >= 5:
                info["depth"] = payload[0]
                info["height"], info["width"] = struct.unpack(">HH", payload[1:5])
                ...
        elif marker == 0xDA:
            break
        index += length
    return info
```

### Por qué

- **Se empieza en 2**: los dos primeros bytes son `FF D8` (SOI); no tienen
  longitud.
- **Marcadores sin longitud**: `SOI`, `EOI` y `RST0..RST7` no llevan longitud;
  si intentas leerla, desincronizas el parser.
- **Longitud en big-endian**: JPEG es big-endian por especificación, aunque el
  EXIF interno pueda ser little-endian. Son dos capas distintas.
- **`payload[6:]`**: el segmento APP1 empieza por `Exif\0\0`; el bloque TIFF
  empieza justo después.
- **`SOFn` para dimensiones**: no se usan las del EXIF, que pueden mentir o no
  existir. `C0..CF` excepto `C4` (DHT), `C8` (JPG) y `CC` (DAC); el payload es
  precisión (1), alto (2), ancho (2), componentes (1).
- **Parar en `SOS`**: los datos entrópicos pueden contener `FF` seguido de
  cualquier cosa; seguir buscando marcadores ahí es corromper el parseo.
- **Tolerancia**: si un segmento está corrupto, se lanza `ValueError` y
  `print_file` lo convierte en un mensaje; el programa sigue con el siguiente
  fichero. Un JPEG truncado no debe tumbar el proceso.

### Cómo comprobarlo

```bash
./scorpion tests/fixtures/photo.jpg | head -20
./scorpion tests/fixtures/plain.jpg | grep EXIF     # none
./scorpion tests/fixtures/truncated.jpg             # error, sin traceback
```

### Si te preguntan

- **¿Cómo sabes dónde acaba el EXIF?** Por la longitud del segmento APP1. No
  hay que buscar un terminador: el contenedor ya dice cuánto ocupa.
- **¿Qué pasa si hay varios APP1?** Se usa el primero con `Exif\0\0`; los demás
  se ignoran. Es lo que hacen los lectores habituales.
- **¿Y si el JPEG tiene EXIF en un APP2?** No es EXIF estándar; se ignora.

---

## 8. EXIF: un TIFF dentro de un JPEG

### La pregunta

¿Cómo se leen etiquetas, tipos y punteros de un bloque binario?

### La idea

El bloque EXIF es un **TIFF**: cabecera con orden de bytes y offset a la primera
IFD; cada IFD es una lista de entradas de 12 bytes; cada entrada dice tag, tipo,
cuántos valores y dónde están.

```
"Exif\0\0" | II/MM | 2A 00 | offset IFD0 | ...
              │       │        └─ primera lista de tags
              │       └─ 42 (0x2A), firma TIFF
              └─ II = little endian, MM = big endian
```

```
IFD:  count (2 bytes)
      entry 0: tag(2) type(2) count(4) value/offset(4)
      entry 1: ...
      next IFD offset (4 bytes)
```

### El código

```python
class Tiff(object):
    def __init__(self, data, base=0):
        if len(data) < 8:
            raise TiffError("EXIF block too short")
        self.data = data
        self.base = base
        order = data[0:2]
        if order == b"II":
            self.endian = "<"
        elif order == b"MM":
            self.endian = ">"
        else:
            raise TiffError("bad TIFF byte order {!r}".format(order))
        if self.u16(2) != 42:
            raise TiffError("bad TIFF magic")

    def bytes_at(self, offset, size):
        start = self.base + offset
        if offset < 0 or start + size > len(self.data):
            raise TiffError("offset 0x{:X} out of bounds".format(offset))
        return self.data[start:start + size]

    def u16(self, offset):
        return struct.unpack(self.endian + "H", self.bytes_at(offset, 2))[0]

    def u32(self, offset):
        return struct.unpack(self.endian + "I", self.bytes_at(offset, 4))[0]

    def ifd_entries(self, offset):
        count = self.u16(offset)
        if count > 4096:
            raise TiffError("absurd IFD entry count {} at 0x{:X}".format(count, offset))
        entries = []
        for index in range(count):
            entry = offset + 2 + index * 12
            tag = self.u16(entry)
            field_type = self.u16(entry + 2)
            n = self.u32(entry + 4)
            entries.append((tag, field_type, n, entry + 8))
        return entries
```

```python
def value(self, field_type, count, value_offset):
    size = TYPE_SIZE.get(field_type)
    if size is None:
        return "<unknown type {}>".format(field_type)
    total = size * count
    if total <= 4:
        raw = self.bytes_at(value_offset, 4)[:total]
    else:
        offset = self.u32(value_offset)
        raw = self.bytes_at(offset, total)
    ...
    if field_type in (5, 10):                 # RATIONAL / SRATIONAL
        ...
        num, den = struct.unpack(self.endian + "II", raw[index * 8:(index + 1) * 8])
        values.append((num, den))
```

### Por qué

- **`II`/`MM`**: hay cámaras y editores que escriben en los dos órdenes. Si
  asumes uno, los números salen absurdos. El endianness se guarda en la instancia
  y lo usan todos los `struct.unpack`.
- **Magic 42**: confirma que es un TIFF y que el offset 4 es válido.
- **`total <= 4` → valor inline**: si el valor cabe en 4 bytes, está en la propia
  entrada; si no, esos 4 bytes son un **offset** desde el inicio del TIFF. Este
  es el error clásico de los parsers caseros.
- **Tipos**: `1 BYTE, 2 ASCII, 3 SHORT, 4 LONG, 5 RATIONAL, 6 SBYTE, 7 UNDEFINED,
  8 SSHORT, 9 SLONG, 10 SRATIONAL, 11 FLOAT, 12 DOUBLE`. Un `RATIONAL` son dos
  LONG: numerador y denominador. `1/125` es el tiempo de exposición; `28/10` es
  f/2.8.
- **`count > 4096`**: un fichero malicioso puede declarar 65535 entradas y
  hacerte leer fuera de rango. El límite convierte un posible crash en un error
  controlado.
- **`bytes_at` comprueba límites en cada lectura**: un offset negativo o que se
  salga del bloque lanza `TiffError`, no un `IndexError` raro.
- **Punteros**: `0x8769` (ExifIFD) y `0x8825` (GPS) son tags de IFD0 cuyo valor
  es un offset a otra IFD. Se recorren aparte.
- **IFD1**: el `next IFD offset` de IFD0 suele apuntar a la miniatura. Se muestra
  si existe.

### GPS: de grados/minutos/segundos a decimal

```python
def dms(values):
    deg, minutes, seconds = [n / float(d) if d else 0.0 for n, d in values]
    decimal = deg + minutes / 60.0 + seconds / 3600.0
    return "{} deg {}' {}\" = {:.6f}".format(deg, minutes, seconds, decimal)

def gps_decimal(entries):
    ...
    la = sum(n / float(d) / (60.0 ** i) for i, (n, d) in enumerate(lat))
    lo = sum(n / float(d) / (60.0 ** i) for i, (n, d) in enumerate(lon))
    if str(lat_ref).upper().startswith("S"):
        la = -la
    if str(lon_ref).upper().startswith("W"):
        lo = -lo
    return la, lo
```

`36°43'21"N` = `36 + 43/60 + 21/3600 = 36.7225`. `4°25'12"W` = `-(4 + 25/60 + 12/3600) = -4.42`.
La referencia `S`/`W` es la que pone el signo; sin ella, la coordenada está
incompleta.

### Cómo comprobarlo

```bash
./scorpion tests/fixtures/photo.jpg | grep -A3 GPS
# 36 deg 43' 21" = 36.722500 (N/S)
# 4 deg 25' 12" = 4.420000 (E/W)
# GPS decimal              : 36.722500, -4.420000
```

### Si te preguntan

- **¿Por qué no usas Pillow/exifread?** Porque el objetivo del módulo es
  entender el formato, y porque así el repo no depende de `pip`. Si preguntan si
  estaría permitido: el subject permite librerías de ficheros, pero la lógica de
  leer EXIF es el corazón del ejercicio; hacerlo a mano es la opción defendible.
- **¿Qué pasa con un EXIF truncado?** `bytes_at` lanza `TiffError`; `print_file`
  lo captura y muestra `EXIF : unreadable (...)`. El resto del fichero se sigue
  mostrando.
- **¿Qué es `base`?** El offset donde empieza el bloque TIFF dentro del fichero.
  En un JPEG es 0 porque `parse_jpeg` ya recorta el payload; el parámetro existe
  para poder reutilizar el lector con un bloque embebido en otro contenedor.

---

## 9. PNG, GIF y BMP

### La pregunta

¿Cómo se leen metadatos de formatos que no son JPEG?

### La idea

Cada contenedor tiene su estructura, pero todos son listas de bloques con
longitud:

- **PNG**: `firma | chunk*`, chunk = longitud (4 BE) + tipo (4) + datos + CRC (4).
- **GIF**: cabecera + descriptor lógico + bloques (`0x21` extensión, `0x2C`
  imagen, `0x3B` fin), con sub-bloques terminados en 0.
- **BMP**: cabecera `BM`, tamaño de cabecera, ancho/alto, bits por píxel.

### El código (PNG)

```python
if kind == b"IHDR" and length >= 13:
    (info["width"], info["height"], info["depth"],
     color_type) = struct.unpack(">IIBB", payload[:10])
elif kind == b"tEXt" and b"\x00" in payload:
    key, _, text = payload.partition(b"\x00")
    info["text"][key.decode("latin-1")] = text.decode("latin-1", errors="replace")
elif kind == b"tIME" and length >= 7:
    year, month, day, hour, minute, second = struct.unpack(">HBBBBB", payload[:7])
    info["time"] = "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d} UTC".format(...)
```

### Por qué

- **PNG**: `IHDR` da dimensiones y tipo de color; `tEXt`/`iTXt` son texto libre
  (autor, software, comentario); `tIME` es la fecha de modificación. `zTXt` está
  comprimido con zlib; mostrarlo como `<compressed>` evita depender de `zlib`
  para un dato secundario (se podría descomprimir, es stdlib).
- **GIF**: el comentario es una extensión `0x21 0xFE`; los sub-bloques llevan
  tamaño y terminan en 0. Hay que saltarse la tabla de colores global y local,
  o el parser se desincroniza.
- **BMP**: no tiene contenedor de metadatos; se muestran dimensiones y bits por
  píxel. El ancho/alto son enteros con signo (pueden ser negativos si la imagen
  está invertida).
- **`sniff_format` por magic bytes**: así `scorpion foto.jpg.bak` funciona, y un
  PNG renombrado a `.jpg` también. La extensión solo se usa en el mensaje de
  error.

### Cómo comprobarlo

```bash
./scorpion tests/fixtures/textured.png
./scorpion tests/fixtures/animated.gif
./scorpion tests/fixtures/picture.bmp
```

### Si te preguntan

- **¿Por qué no usas la extensión para elegir el parser?** Porque miente. Los
  magic bytes son la identidad real; la extensión es una sugerencia.
- **¿Qué pasa con un PNG truncado?** `parse_png` lanza `ValueError` con el chunk
  que falta; `print_file` lo muestra y sigue.
- **¿Qué metadatos tiene BMP?** Prácticamente ninguno; la cabecera y poco más.
  Se dice y ya está.

---

## 10. El bonus: borrar metadatos sin romper la imagen

### La pregunta

¿Cómo se quita el EXIF sin decodificar ni recodificar los píxeles?

### La idea

No se toca la imagen: se **reescribe el contenedor**. En JPEG se copian todos
los segmentos menos `APP1..APP15` y `COM`; en PNG se filtran los chunks de texto;
en GIF se elimina la extensión de comentario. El flujo de píxeles se copia byte
a byte.

### El código (JPEG, versión correcta)

```python
def strip_jpeg(data):
    """Drop APP1..APP15 and COM, copy every other segment verbatim."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("not a JPEG (missing SOI)")
    out = bytearray(data[:2])
    index = 2
    saw_scan = False
    while index + 4 <= len(data):
        if data[index] != 0xFF:
            raise ValueError("corrupt JPEG marker at offset {}".format(index))
        marker = data[index + 1]
        if marker == 0xFF:                       # fill byte
            index += 1
            continue
        if marker == 0xD8:
            index += 2
            continue
        if marker == 0xD9:                       # EOI
            out += data[index:index + 2]
            break
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            out += data[index:index + 2]
            index += 2
            continue
        length = struct.unpack(">H", data[index + 2:index + 4])[0]
        if length < 2 or index + 2 + length > len(data):
            raise ValueError("corrupt JPEG segment 0x{:02X}".format(marker))
        end = index + 2 + length
        if marker == 0xDA:                       # SOS: el resto son píxeles
            out += data[index:]
            saw_scan = True
            break
        if not (0xE1 <= marker <= 0xEF or marker == 0xFE):
            out += data[index:end]
        index = end
    if not saw_scan:
        raise ValueError("truncated JPEG (no SOS marker)")
    return bytes(out)
```

### Por qué

- **No se decodifica**: recodificar un JPEG es con pérdida; los píxeles
  cambiarían. Además necesitarías un códec, que no está en la stdlib.
- **Se conserva todo lo que no es metadato**: `APP0` (JFIF), `DQT`, `SOF`, `DHT`,
  `DRI`, etc. Solo se tiran `APP1..APP15` y `COM`.
- **Al llegar a `SOS`, se copia el resto del fichero**: el encabezado de scan y
  los datos entrópicos son un flujo continuo; intentar trocearlos es donde se
  rompe la imagen.
- **`.bak` antes de escribir**: si algo sale mal, el original está intacto. Solo
  se crea si no existe, para no machacar el backup en una segunda pasada.

### El bug que encontramos (y la lección)

La primera versión reconstruía el segmento `SOS` y luego añadía la cola con:

```python
tail_start = data.find(b"\xff\xda")
out += data[tail_start + 4 + struct.unpack(">H", data[tail_start + 2:tail_start + 4])[0]:]
```

Ese `+ 4` saltaba **dos bytes de más**. El JPEG resultante se abría con Pillow y
conservaba las dimensiones, así que el test pasaba; pero los píxeles estaban
desplazados. Comparando con numpy:

```
maxdiff 229   meandiff 97.428   (sobre 255)
```

La imagen era basura. La causa: el tamaño total del segmento `SOS` es
`2 (marcador) + L (longitud)`, y la cola empieza en `tail_start + 2 + L`, no en
`tail_start + 4 + L`.

**Lección para la defensa:** «abre sin error» no es «es la misma imagen». Un test
debe comprobar la invariante que importa. Ahora hay dos:

1. `test_bonus_strip_jpeg_keeps_pixel_data` compara los bytes desde `SOS` hasta
   el final: deben ser **idénticos**.
2. Verificación manual con Pillow: `maxdiff 0`, imágenes idénticas píxel a píxel.

Si te preguntan «¿cómo sabes que el bonus no rompe la imagen?», esta es la
respuesta fuerte: no lo dice el tamaño, lo dice la comparación de píxeles.

### PNG y GIF

- **PNG**: se conservan `IHDR`, `PLTE`, `IDAT`, `IEND`, `tRNS`, `gAMA`, `sRGB`,
  `iCCP`, `cHRM`, `sBIT`, `pHYs`; se tiran `tEXt`, `iTXt`, `zTXt`, `tIME`,
  `eXIf`. Los chunks se copian enteros, con su CRC.
- **GIF**: se elimina la extensión de comentario (`0x21 0xFE`). Verificado con
  una imagen real: píxeles idénticos.
- **BMP**: no tiene contenedor de metadatos; se informa y no se toca.

### Cómo comprobarlo

```bash
cp tests/fixtures/photo.jpg /tmp/f.jpg
./scorpion -d /tmp/f.jpg
./scorpion /tmp/f.jpg | grep EXIF          # none
python - <<'PY'
from PIL import Image
import numpy as np
a = np.asarray(Image.open("/tmp/f.jpg.bak").convert("RGB"))
b = np.asarray(Image.open("/tmp/f.jpg").convert("RGB"))
print("idénticas:", (a == b).all())
PY
```

---

## 11. Los tests: qué prueban y qué no

### La idea

`unittest` de la stdlib, sin `pytest`. Cada test lanza el programa en un
subproceso (`sys.executable`) con un directorio temporal, para probar el
comportamiento real de la CLI, no funciones internas.

### El servidor local del spider

```python
handler = partial(QuietHandler, directory=cls.site)
cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
cls.port = cls.httpd.server_address[1]
...
cls.base = "http://127.0.0.1:{}".format(cls.port)
```

- **Puerto 0**: el sistema elige uno libre; no hay conflictos.
- **`ThreadingHTTPServer`**: atiende mientras el test ejecuta el spider.
- **`directory=...`**: sirve el sitio temporal sin `chdir`.
- **`QuietHandler`**: silencia el log; el test no se llena de líneas.
- **`guess_type` tramposo**: para `fake.png` devuelve `text/html`, y así se prueba
  el rechazo por magic bytes.

### Tabla de tests

| Test | Qué demuestra |
|---|---|
| `test_without_r_only_start_page` | sin `-r` no se siguen enlaces; default `./data/` |
| `test_duplicates_downloaded_once` | misma URL dos veces → una descarga; query distinto → dos |
| `test_depth_1` / `test_depth_2` | el corte de profundidad es exacto |
| `test_default_depth_is_5` | default 5: llega a depth 5, no a 6 |
| `test_custom_output_path` | `-p` crea la carpeta y no crea `./data/` |
| `test_non_image_extension_skipped` | `.txt` no se descarga |
| `test_html_disguised_as_png_is_rejected` | `200 + text/html` en `.png` no se guarda |
| `test_l_without_r_implies_recursion` | `-l` implica `-r` |
| `test_other_host_not_followed` | no se sale del host |
| `test_404_is_reported_but_does_not_crash` | error limpio, sin traceback |
| `test_invalid_url_rejected` | `ftp://` se rechaza |
| `test_jpeg_exif_values` | valores EXIF concretos (Make, Model, f/2.8, ISO, fecha) |
| `test_jpeg_dimensions_and_gps` | 640x480 y GPS 36.7225/-4.42 |
| `test_jpeg_without_exif_is_not_an_error` | `plain.jpg` no falla |
| `test_png_text_and_time` | `tEXt` y `tIME` |
| `test_gif_comment` | comentario GIF y dimensiones |
| `test_gif_comment_after_image_data` | segundo comentario después de los píxeles |
| `test_bmp_header` | dimensiones y bpp |
| `test_truncated_file_does_not_crash` | JPEG truncado: error, sin traceback |
| `test_several_files_at_once` | varios ficheros en una invocación |
| `test_missing_file_reports_and_continues` | fichero inexistente + siguiente válido |
| `test_unsupported_extension` | `.txt` en scorpion: error controlado |
| `test_bonus_strip_jpeg` | borra EXIF, deja `.bak`, sigue siendo JPEG |
| `test_bonus_strip_jpeg_keeps_pixel_data` | **los bytes de imagen no cambian** |
| `test_bonus_strip_png` | borra texto de PNG |

### Qué no prueban

- No prueban la velocidad ni el comportamiento con 10 000 páginas.
- No prueban un servidor que devuelve `Content-Type` mentiroso para una imagen
  (solo el caso HTML).
- No prueban todos los tags EXIF posibles, solo los de las fixtures.
- No sustituyen una demo manual: el evaluador querrá verlo en vivo.

### Cómo añadir un test

1. Añade una página o un fichero a `build_site` / `fixtures`.
2. Añade un método `test_...` que ejecute el programa con `run_spider` o
   `run_scorpion`.
3. Comprueba la salida o el sistema de ficheros.
4. `python -m unittest tests.test_spider.SpiderTest.test_mi_caso -v`.

---

## 12. Escala: qué cambiaría con 10 000 páginas

El código actual es correcto para el subject, pero secuencial y en memoria. Para
producción:

| Problema | Solución |
|---|---|
| Una petición cada vez | `ThreadPoolExecutor` o `asyncio` con límite de concurrencia |
| Sin respeto al servidor | `robots.txt` (`urllib.robotparser`), 1 req/s, `Retry-After` en 429 |
| Frontera infinita | `--max-pages`, presupuesto por host, profundidad |
| Sin reanudación | Guardar la frontera y los visitados en disco/SQLite |
| Memoria | Frontera en disco, hashes en vez de URLs completas |
| Sin métricas | Contadores, logging estructurado, tiempo por petición |
| Cortes | Reintentos con backoff exponencial, timeout por petición |
| Contenido duplicado | Hash del cuerpo, no solo de la URL |
| SSRF si se expone como servicio | Allowlist de hosts, bloquear IPs privadas, no seguir redirecciones a ellas |

Lo que **no** cambiaría: la semántica de profundidad, la deduplicación por URL
normalizada y el filtro por magic bytes. Esas decisiones son independientes de
la escala.

---

## 13. Ejercicios para tí (si quieres subir de nivel)

1. **`--max-pages N`**: corta el crawl tras N páginas. Prueba con un sitio
   cíclico y demuestra que termina.
2. **`robots.txt`**: usa `urllib.robotparser`, decide qué hacer si no existe o
   devuelve 403, y documenta la semántica.
3. **`scorpion --json`**: misma información en JSON, sin romper la salida de
   texto. Aprenderás a separar extracción de presentación.
4. **Modificar un tag en vez de borrarlo**: cambiar `Artist` dentro del APP1
   exige reconstruir longitudes y offsets. Es el verdadero ejercicio de TIFF.
5. **Concurrencia**: descarga las imágenes con un pool de 4 hilos y mide el
   tiempo en el demo; cuidado con los contadores compartidos.
6. **Tests que faltan**: path traversal (`../../etc/passwd`), `<base href>`,
   `-l 0`, colisión de basenames. Añádelos y verifica que fallan si rompes el
   código.

---

## 14. Las diez frases que hay que saber decir

1. «El spider es BFS con una cola explícita: la URL de entrada es profundidad 0,
   y una página en profundidad N se parsea pero sus enlaces no se siguen.»
2. «Sin `-r` solo se procesa la portada; con `-r` y sin `-l`, la profundidad es 5,
   como fija el subject.»
3. «No salgo del host inicial para que el crawl sea finito y no se convierta en
   un crawler de Internet entera; es una decisión de alcance, no un requisito.»
4. «Normalizo la URL quitando el fragmento y deduplico por URL; si dos URLs
   distintas comparten basename, añado un hash para no sobrescribir.»
5. «Nunca concateno URLs: uso `urljoin`, que resuelve relativas, `..` y
   protocol-relative.»
6. «El nombre del fichero es el basename saneado; un `../` en la URL no puede
   escribir fuera de `-p`.»
7. «Verifico que lo descargado es una imagen por magic bytes, no por extensión ni
   por `Content-Type`: los servidores mienten.»
8. «Un JPEG es una cadena de segmentos; el EXIF está en el APP1, y dentro hay un
   TIFF con IFDs de entradas de 12 bytes.»
9. «El endianness del TIFF puede ser `II` o `MM`; lo leo de la cabecera y lo uso
   en todos los `struct.unpack`.»
10. «El bonus reescribe el contenedor, no los píxeles: copio los segmentos que no
    son metadatos y el flujo desde `SOS` hasta el final; verifiqué que los píxeles
    son idénticos.»

Si puedes decir estas diez sin mirar, estás listo.
