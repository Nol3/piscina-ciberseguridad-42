# El subject, analizado línea a línea

> Fuente: `Subjects/Cybersecurity - arachnida - Web.pdf` (v1.00) y
> `Subjects/en.subject.pdf` (reglas de la piscina). Todo lo marcado **[PDF]** es
> texto literal o paráfrasis directa; lo marcado **[decisión]** es una elección
> nuestra donde el subject no impone una única respuesta.

---

## 1. Dónde encaja este módulo

`en.subject.pdf` define la piscina como una sucesión de módulos, uno por noción,
y fija el orden. **No se puede registrar el módulo N si el N−1 no está validado.**

```
1. arachnida        ← estás aquí
2. ft_otp
3. ft_onion
4. Reverse me
5. Stockholm
6. Iron Dome        (opcional)
7. Inquisitor
8. Vaccine
```

### 1.1 Mapa rápido de los ocho módulos

| # | Módulo | Qué construyes | Trampa principal |
|---|---|---|---|
| 1 | arachnida | crawler de imágenes + lector de EXIF | profundidad, dedup, path traversal |
| 2 | ft_otp | HOTP/TOTP desde cero, clave cifrada, 6 dígitos | hex vs ASCII, `%06d`, contador |
| 3 | ft_onion | servicio oculto Tor con nginx y SSH 4242 | puertos internos, no abrir nada al host |
| 4 | Reverse me | 3 crackmes: contraseña + `source.c` equivalente | 2 niveles bastan; el fuente debe reproducir la lógica |
| 5 | Stockholm | ransomware didáctico en `~/infection`, reversible | no salir de la carpeta, no cifrar `.ft`, README ≤50 líneas |
| 6 | Iron Dome (opcional) | daemon que detecta disco/cripto/entropía | daemonizar de verdad, <100 MB, test suite |
| 7 | Inquisitor | ARP poisoning full-duplex + sniffing FTP | forwarding, restaurar ARP, canal de control |
| 8 | Vaccine | detector de SQLi con dump, GET y POST | nada de sqlmap, 2 motores, uso legal |

La ficha detallada de cada uno (requisitos literales, trampas y preguntas de
defensa) está en `../../../GUIA_PISCINE_CIBER.md`, sección 5.

Reglas de la piscina que se suspenden por ignorar **[PDF]**:

1. No se valida haciendo solo uno o dos módulos.
2. Entrega todos los días, aunque esté a medias.
3. Mínimo dos semanas de trabajo.
4. **Cada repositorio inicializado se cierra automáticamente tras un día.**
5. **Dos días para hacer las peer-evaluations** de cada módulo.
6. Se puede reintentar sin esperar.
7. Recomiendan hacerla con varios estudiantes.

Consecuencia práctica: el módulo 1 no es «un trabajo para el viernes». Es la
puerta de entrada y, si no lo validas, no puedes registrar el 2.

---

## 2. Lo que pide arachnida, literalmente

### 2.1 Mandatory part **[PDF]**

> «You must create two programs. The two programs can be scripts or binaries.
> In the case of compiled languages, you must include all the source code and
> compile it during evaluation. You can use functions or libraries that allow
> you to create HTTP requests and handle files, but the logic of each program
> must be developed by yourself.»

> «So, using `wget` or `scrapy` will be considered cheating and this project
> will be graded 0.»

### 2.2 Spider **[PDF]**

> «The spider program allow you to extract all the images from a website,
> recursively, by providing a url as a parameter.»

```
./spider [-rlp] URL
```

| Flag | Texto del subject | Default |
|---|---|---|
| `-r` | descarga las imágenes de forma recursiva | — |
| `-r -l [N]` | profundidad máxima de la descarga recursiva | **5** si no se indica |
| `-p [PATH]` | carpeta donde se guardan los ficheros | **`./data/`** |

Extensiones por defecto **[PDF]**: `.jpg`/`.jpeg`, `.png`, `.gif`, `.bmp`.

### 2.3 Scorpion **[PDF]**

> «The second scorpion program receive image files as parameters and must be
> able to parse them for EXIF and other metadata, displaying them on the
> screen. The program must at least be compatible with the same extensions that
> spider handles. It display basic attributes such as the creation date, as well
> as EXIF data. The output format is up to you.»

```
./scorpion FILE1 [FILE2 ...]
```

### 2.4 Bonus **[PDF]**

Dos opciones, **una basta**:

1. Una opción que permita **modificar o borrar** los metadatos de un fichero.
2. Una interfaz gráfica «bonita» para ver y gestionar metadatos.

> «The bonus part will only be assessed if the mandatory part is PERFECT. […]
> If you have not passed ALL the mandatory requirements, your bonus part will
> not be evaluated at all.»

### 2.5 Entrega **[PDF]**

> «Turn in your assignment in your Git repository as usual. Only the work inside
> your repository will be evaluated during the defense.»

No hay nombres de carpeta impuestos más allá de los dos ejecutables. Nuestra
estructura está en `../README.md`.

---

## 3. Requisitos, uno a uno, y dónde se cumplen

| ID | Requisito | Cumplimiento | Prueba |
|---|---|---|---|
| R1 | Dos programas ejecutables | `spider`, `scorpion` con shebang `python3` | `./spider --version` |
| R2 | Pueden ser scripts | son scripts Python 3, sin compilación | `file spider` |
| R3 | Solo stdlib para HTTP/ficheros; lógica propia | `urllib`, `html.parser`, `struct`; crawler y EXIF escritos a mano | `grep import` |
| R4 | Prohibido `wget`/`scrapy` | solo una mención en un docstring; no se importan ni ejecutan | `grep -nE "import .*(wget\|scrapy)"` |
| R5 | `spider [-rlp] URL` | argparse con esos tres flags | `./spider -h` |
| R6 | `-r` recursivo | BFS que sigue enlaces del mismo host | `test_depth_1` |
| R7 | `-l N` profundidad, default 5 | `-l` sin valor → 5 | `test_default_depth_is_5` |
| R8 | `-p PATH`, default `./data/` | `-p` crea la carpeta; sin `-p` usa `./data/` | `test_custom_output_path`, `test_without_r_only_start_page` |
| R9 | Extensiones `.jpg/.jpeg/.png/.gif/.bmp` | filtro por extensión + `Content-Type` de respaldo | `test_depth_*`, demo |
| R10 | `scorpion FILE1 [FILE2...]` | argparse `nargs="+"` | `test_several_files_at_once` |
| R11 | Compatible con las mismas extensiones | JPEG, PNG, GIF, BMP por magic bytes | 4 fixtures |
| R12 | Muestra fecha de creación | ctime/mtime del sistema + `DateTimeOriginal` de EXIF | salida de `photo.jpg` |
| R13 | Muestra EXIF y otros metadatos | IFD0, ExifIFD, GPS, IFD1, `tEXt`, `tIME`, comentario GIF | `test_jpeg_exif_values` |
| R14 | Formato de salida libre | texto alineado, legible, estable | `./scorpion tests/fixtures/photo.jpg` |
| R15 | Bonus: borrar/modificar metadatos | `scorpion -d`, deja `.bak` | `test_bonus_strip_*` |

---

## 4. Ambigüedades del subject y decisiones tomadas

### D1. ¿Qué significa exactamente «profundidad»?

**[Decisión]** La URL de entrada es profundidad **0**. Sus enlaces son
profundidad 1. Una página en profundidad N se **parsea** (sus imágenes se
descargan) pero sus enlaces **no se encolan**.

```
depth 0:  index          imágenes sí, enlaces a depth 1
depth 1:  level1         imágenes sí, enlaces a depth 2
...
depth N:  levelN         imágenes sí, enlaces NO
```

Por qué: es la única lectura que hace que `-l 0` signifique «solo la portada» y
que `-l 1` incluya las imágenes de los enlaces directos. Está probado en
`test_depth_1`, `test_depth_2` y `test_default_depth_is_5`.

Alternativa descartada: contar la portada como profundidad 1. Con `-l 0` no
visitarías ni la portada, lo que contradice la invocación.

### D2. `-l` sin `-r`

**[Decisión]** `-l N` implica recursión. Si el usuario pide profundidad, quiere
recorrer enlaces; abortar con un error sería hostil y ignorarlo sería mentir.

**[PDF]** El subject solo documenta `-r -l [N]`, así que esta combinación no está
prohibida: es una extensión coherente. Está en `test_l_without_r_implies_recursion`.

### D3. `-r` sin `-l`

**[PDF]** Default 5. Implementado en `parse_args` (`if args.depth is None: args.depth = 5`).

### D4. ¿Se puede salir del host inicial?

**[PDF]** No lo dice. **[Decisión]** No se sale: se compara el nombre de host y
se descartan enlaces externos. Razones:

- sin límite de host, un enlace a otra web convierte el programa en un crawler
  de Internet entero;
- el subject habla de «a website», no de «the web»;
- el crawl sigue siendo finito aunque no se pase `-l`.

Si el evaluador pregunta «¿y si quiero seguir un CDN?», la respuesta es: es una
decisión de alcance, se podría añadir un flag `--allow-host`; no está en el
subject.

### D5. ¿Qué es «all the images»?

**[PDF]** Las cuatro familias de extensiones. **[Decisión]**:

- la extensión se mira **solo en el path**, en minúsculas; `foto.JPG` cuenta,
  `foto.jpg?w=100` también;
- una URL sin extensión (`image.php?id=7`) se acepta y se decide por
  `Content-Type` y por los **magic bytes** del cuerpo;
- SVG, WebP o AVIF **no** se descargan por defecto: no están en la lista.

### D6. ¿Qué pasa si el servidor miente?

**[Decisión]** Un `200 OK` con `Content-Type: text/html` en una URL `.png` no es
una imagen: se comprueban los primeros bytes (`FF D8`, `89 50 4E 47`, `GIF8`,
`BM`) y se descarta. Es el caso `img/fake.png` del sitio de demo y el test
`test_html_disguised_as_png_is_rejected`.

### D7. Nombres y duplicados

**[Decisión]** Se normaliza la URL (sin `#fragmento`) para no descargar dos veces
lo mismo. Si dos URLs **distintas** comparten nombre (`/a/logo.png` y
`/b/logo.png`), la segunda se guarda como `logo_<hash>.png`; nunca se sobrescribe.
El nombre se sanea a `[A-Za-z0-9._-]` y se usa solo el basename, para que un
`../` en la URL no escriba fuera de `-p` (path traversal).

### D8. «Fecha de creación» en scorpion

**[Decisión]** Se muestran dos cosas distintas y etiquetadas:

- `Created`/`Modified` del **sistema de ficheros** (`st_ctime`, `st_mtime`);
- `Creation` de **EXIF** (`DateTimeOriginal`), que es la fecha real de la foto.

En Unix `st_ctime` es la fecha de cambio del inodo, no de creación; por eso la
etiqueta dice `(filesystem ctime)`. Si solo hubiera mostrado una, la respuesta
correcta a «¿de verdad es la fecha de creación?» sería incómoda.

### D9. Formatos sin EXIF

**[Decisión]** PNG: `IHDR`, `tEXt`/`iTXt`/`zTXt`, `tIME`. GIF: dimensiones,
comentarios (`0x21 0xFE`). BMP: cabecera, dimensiones, bits por píxel. Si no hay
EXIF, se dice `EXIF : none` y el programa **no falla**.

### D10. Bonus: ¿borrar o modificar?

**[Decisión]** Borrar (`-d`), porque es más fácil de verificar y de defender:
se reescribe el contenedor sin los segmentos/chunks de metadatos y se conserva
un `.bak`. La GUI se descarta: no aporta al mandatory y el bonus no compensa.

---

## 5. Lo que el evaluador va a hacer (y lo que no)

Por experiencia de peer-evaluation, el evaluador:

1. **Clona el repo** en su máquina y ejecuta desde cero.
2. Comprueba que existen `spider` y `scorpion` y que arrancan.
3. Prueba el contrato: `-r`, `-l`, `-p`, defaults, extensiones.
4. Prueba un caso raro: 404, URL sin imágenes, fichero sin EXIF, fichero que no
   existe, imagen truncada.
5. Lee el código y pregunta **por qué** de una decisión concreta.
6. Solo si todo lo anterior está perfecto, mira el bonus.

No va a evaluar (salvo que lo ofrezcas tú): robots.txt, paralelismo, cookies,
JavaScript, HTTP/2, una GUI. No metas esas cosas a costa del mandatory.

---

## 6. Riesgos que valen un 0

| Riesgo | Cómo lo evitamos |
|---|---|
| Usar `wget`/`scrapy` | no están importados ni invocados |
| No incluir el código (compilado) | es Python, el fuente es el ejecutable |
| No arranca en la máquina del evaluador | solo stdlib; probado en Windows y Linux |
| Depender de una ruta absoluta | defaults relativos (`./data/`) |
| Petar con un 404 o un EXIF roto | errores reportados y se continúa |
| Bonus antes que mandatory | orden de trabajo y tests primero |
| Repo con `data/` o `.bak` sucios | `.gitignore` y `make fclean` |

---

## 7. Qué responder si preguntan «¿esto cumple el subject?»

Frase corta, sin recitar:

> «Sí: `spider` acepta `-r`, `-l` y `-p` con los defaults del subject, descarga
> las cuatro familias de imágenes y no usa wget ni scrapy; `scorpion` lee EXIF,
> GPS y metadatos de PNG/GIF/BMP, muestra la fecha de creación y no falla si no
> hay EXIF. El bonus de borrado está implementado y verificado sin tocar los
> píxeles. Los tests cubren cada requisito y el sitio de demo permite verlo sin
> Internet.»

Eso es el 80 % de la defensa. El 20 % restante es saber señalar el código.
