# arachnida — apuntes para entenderlo y defenderlo

> Todo lo de aquí es el «por qué» del código. Los requisitos exactos están en
> `subjects/arachnida.pdf` (v1.00); esto es la teoría que hay detrás.

---

## 1. El contrato, en una tabla

| | Spider | Scorpion |
|---|---|---|
| Invocación | `./spider [-rlp] URL` | `./scorpion FILE1 [FILE2...]` |
| `-r` | descarga recursiva | — |
| `-l N` | profundidad máxima, **default 5** | — |
| `-p PATH` | carpeta de salida, **default `./data/`** | — |
| Extensiones | `.jpg/.jpeg`, `.png`, `.gif`, `.bmp` | al menos las mismas |
| Salida | ficheros en disco | metadatos por pantalla |
| Prohibido | `wget`, `scrapy` (nota 0) | — |
| Bonus | — | opción para modificar/borrar metadatos, o GUI |

Regla de oro del subject, repetida en los 8 módulos: **el bonus solo se evalúa
si el mandatory está PERFECTO**.

---

## 2. HTTP sin magia

Cuando escribes `urllib.request.urlopen("https://x.com/a")` pasa esto:

```
   tú                      servidor
   │  GET /a HTTP/1.1        │
   │  Host: x.com            │
   │  User-Agent: ...        │
   ├────────────────────────►│
   │                         │
   │  200 OK                 │
   │  Content-Type: text/html│
   │  Content-Length: 12345  │
   │◄────────────────────────┤
   │  <html>...</html>       │
```

Lo que importa a un crawler:

- **Status**: `200` bien, `301/302` redirección (urllib la sigue sola y
  `response.geturl()` te da la URL final), `403` te han bloqueado, `404` no
  existe, `429` vas demasiado rápido, `500` la ha liado el servidor.
- **`Content-Type`**: `text/html; charset=utf-8` es una página; `image/png` es
  una imagen. Si no es HTML, no hay enlaces que parsear: se salta.
- **`charset`**: el cuerpo son bytes; para leerlo hay que decodificarlo. Si el
  header no lo dice, se prueban `utf-8` y `latin-1` (nunca falla).
- **`User-Agent`**: identificarte es de buena educación; muchos sitios
  rechazan el UA por defecto de las librerías.
- **Timeout**: sin él, un servidor colgado cuelga tu programa para siempre.
- **Tamaño**: se lee con un tope (`MAX_PAGE_BYTES`, `MAX_IMAGE_BYTES`); un
  `Content-Length` mentiroso o un vídeo disfrazado de imagen no debe llenar la
  RAM.

¿Por qué `urllib` y no `requests`? Porque así el repo no depende de `pip` en la
máquina de evaluación. Es una decisión defendible y elimina el fallo más tonto
posible: «no me arranca porque no tengo la librería».

---

## 3. HTML: qué se parsea y qué no

Una página es un árbol. Lo que nos interesa son dos etiquetas:

```html
<a href="pagina2.html">siguiente</a>          <!-- enlace: siguiente página -->
<img src="fotos/gato.jpg" alt="gato">         <!-- imagen: lo que descargamos -->
```

Detalles que separan un spider de juguete de uno que aprueba:

- **`srcset`**: imágenes responsive. `<img srcset="a.jpg 1x, b.jpg 2x">` — si no
  lo miras, te pierdes la mitad.
- **Lazy loading**: muchas webs no ponen la URL en `src` hasta que haces scroll;
  la dejan en `data-src`, `data-original` o `data-lazy-src`. El spider las lee.
- **`<base href="...">`**: cambia la base contra la que se resuelven todas las
  URLs relativas. Si lo ignoras, descargas 404 a mansalva.
- **HTML roto**: `html.parser` es tolerante, pero un `try/except` alrededor del
  `feed()` evita que un documento raro tumbe el crawler.

No usamos `BeautifulSoup` porque no hace falta para dos etiquetas y porque
`html.parser` demuestra que sabes lo que estás haciendo. (Si el subject te
dejara, `bs4` también sería válido: es una librería de parseo, no un crawler.)

---

## 4. URLs: la parte que más bugs da

```
https://usuario:pass@www.example.com:8443/a/b/foto.jpg?size=big&v=2#top
└─┬─┘   └──────┬─────┘ └──────┬──────┘└┬─┘└─────┬─────┘└──────┬──────┘└┬─┘
scheme        userinfo       host      port     path          query   fragment
```

- **Absoluta vs relativa**: `foto.jpg`, `/foto.jpg`, `../foto.jpg` y
  `//cdn.x.com/foto.jpg` son relativas. `urljoin(base, href)` las resuelve
  contra la URL de la página (o contra `<base href>` si existe). Nunca concatenes
  strings: `base + "/" + href` produce `//` dobles y pierde el query.
- **`#fragmento`** no viaja al servidor. `pagina.html#a` y `pagina.html#b` son la
  misma página: se normaliza quitándolo, o visitarás la misma página N veces.
- **Query string**: `?id=1` y `?id=2` **sí** son recursos distintos. Se conserva.
- **Host**: se compara solo el nombre (`www.example.com`), no el esquema, para no
  salir del sitio. `http://` y `https://` del mismo host cuentan como el mismo.
- **Esquemas**: `mailto:`, `javascript:`, `tel:`, `data:` no son crawlables.
- **Rutas con `../` en el path de una imagen**: pueden intentar escribir fuera de
  `-p`. Por eso el nombre final se sanea (`[^A-Za-z0-9._-] → _`) y se queda solo
  el basename. Esto es **path traversal** y es la trampa clásica del módulo.

---

## 5. Crawling: BFS, profundidad y deduplicación

```
profundidad 0:  index.html          ← la URL que pasas
                 ├── img/a.png      ← se descarga
                 └── p1.html        ← profundidad 1
                      ├── img/b.jpg
                      └── p2.html   ← profundidad 2
                           └── ...
```

- **BFS (cola, `deque.popleft()`)**: visita por niveles. Es lo que necesita `-l`:
  con DFS y una pila, «profundidad máxima» se convierte en «longitud máxima de
  una rama» y el resultado no es el que espera el evaluador.
- **Visitados**: un `set` de URLs normalizadas. Sin él, un menú que enlaza a
  todas las páginas entre sí genera un bucle infinito.
- **Corte**: si `depth == max_depth`, se parsea la página (imágenes sí) pero no se
  encolan sus enlaces. Si cortas antes, `-l 5` se queda corto.
- **Frontera acotada**: aunque el host sea el mismo, un calendario con enlaces a
  «mes siguiente» genera infinitas URLs. Aquí lo corta la profundidad; en un
  crawler real se añade un límite de páginas y `robots.txt`.
- **Cortesía** (no lo pide el subject, pero es la respuesta correcta si te
  preguntan): `robots.txt`, 1 petición/segundo, y no rastrear lo que no te
  interesa.

---

## 6. Guardar ficheros sin romper nada

1. **Nombre**: el basename de la URL, decodificado (`%20` → espacio) y saneado.
2. **Colisión**: dos URLs distintas pueden llamarse igual (`/a/logo.png` y
   `/b/logo.png`). Si el fichero existe, se añade un hash corto de la URL:
   `logo_9ea003fc.png`. Nunca se sobrescribe.
3. **Extensión**: si la URL no la trae, se deduce del `Content-Type`.
4. **Carpeta**: `-p` se crea si no existe (`os.makedirs`). Si `-p` apunta a un
   fichero, error claro en vez de traza.
5. **Duplicados**: misma URL normalizada → no se vuelve a bajar (se informa
   `duplicate`).

---

## 7. EXIF: datos dentro de la foto

EXIF es un bloque de metadatos que la cámara escribe en el fichero: modelo,
fecha, exposición, **y coordenadas GPS**. Es la parte «de verdad» del módulo 2 y
la que más se pregunta en la defensa.

### 7.1 Dónde vive en un JPEG

Un JPEG es una cadena de segmentos, cada uno `FF <marker> <longitud> <datos>`:

```
FF D8            SOI, inicio de imagen
FF E0  JFIF      APP0: versión, densidad
FF E1  Exif\0\0  APP1: AQUÍ está el EXIF
FF DB  DQT       tabla de cuantización
FF C0  SOF0      tamaño de la imagen (alto, ancho, componentes)
FF C4  DHT       tablas de Huffman
FF DA  SOS       empiezan los datos comprimidos
...
FF D9            EOI, fin
```

`scorpion` recorre esos segmentos, se queda con el APP1 cuyo payload empieza por
`Exif\0\0` y lee lo que hay detrás. El `SOFn` es de donde salen las dimensiones
(no del EXIF, que puede mentir).

### 7.2 El bloque EXIF es un TIFF

```
"Exif\0\0" | II/MM | 2A 00 | offset IFD0 | ...
              │       │        └─ dónde empieza la primera lista de tags
              │       └─ 42 (0x2A), la firma TIFF
              └─ orden de bytes: II = little endian, MM = big endian
```

Cada IFD es una lista de entradas de 12 bytes:

```
tag (2) | type (2) | count (4) | valor u offset (4)
```

- Si el valor ocupa ≤ 4 bytes, va ahí mismo.
- Si ocupa más, esos 4 bytes son un **offset** desde el inicio del bloque TIFF.
- Tras las entradas hay un `next IFD offset` (la miniatura suele ser IFD1).

Tipos: `1 BYTE, 2 ASCII, 3 SHORT, 4 LONG, 5 RATIONAL, 6 SBYTE, 7 UNDEFINED,
8 SSHORT, 9 SLONG, 10 SRATIONAL, 11 FLOAT, 12 DOUBLE`. Un `RATIONAL` son dos
LONG: numerador y denominador. `1/125` es el tiempo de exposición; `28/10` es
f/2.8.

Las tres IFD que se muestran:

| IFD | Qué hay |
|---|---|
| IFD0 | fabricante, modelo, orientación, software, fecha, autor, copyright |
| ExifIFD (tag 0x8769) | fecha original, exposición, apertura, ISO, flash, objetivo, dimensiones |
| GPS IFD (tag 0x8825) | latitud, longitud, altitud, fecha UTC |

**Endianness**: si tu parser asume little endian y la foto viene de una cámara
que escribe `MM`, te salen números absurdos. Mi lector guarda `self.endian` y
todos los `struct.unpack` lo usan.

**GPS**: la latitud son 3 RATIONAL (grados, minutos, segundos) y una referencia
`N/S`; la longitud igual con `E/W`. Se pasa a decimal:

```
36 + 43/60 + 21/3600 = 36.7225      (N → positivo)
 4 + 25/60 + 12/3600 =  4.42        (W → negativo → -4.42)
```

Eso es lo que enseña la salida: `36.722500, -4.420000`. Y es exactamente el
motivo por el que publicar fotos sin limpiar metadatos puede revelar tu casa.

### 7.3 Otros formatos

- **PNG**: chunks `longitud | tipo | datos | CRC`. `IHDR` da ancho/alto/
  profundidad/color; `tEXt`/`iTXt`/`zTXt` son texto libre (Software, Author,
  Comment); `tIME` es la fecha de modificación.
- **GIF**: cabecera `GIF87a/GIF89a`, ancho y alto en los 4 bytes siguientes
  (little endian), y bloques de extensión; `0x21 0xFE` es un comentario.
- **BMP**: `BM`, tamaño de cabecera, ancho y alto en `offset 18` (enteros con
  signo), bits por píxel en `offset 28`. No tiene contenedor de metadatos.

---

## 8. El bonus: borrar metadatos

No hay que «reescribir la imagen»: hay que **quitar contenedores**.

- **JPEG**: se copian todos los segmentos menos `APP1..APP15` y `COM`, y desde
  `SOS` hasta el final se copia el flujo tal cual. El resultado es un JPEG
  válido, más pequeño, sin EXIF. Verificado: 29 156 → 28 394 bytes y **píxeles
  idénticos** a la imagen original (Pillow, `maxdiff 0`), no solo «abre».
- **PNG**: se filtran los chunks; se conservan `IHDR/PLTE/IDAT/IEND/tRNS/gAMA/
  sRGB/iCCP/cHRM/sBIT/pHYs` y se tiran `tEXt/iTXt/zTXt/tIME/eXIf`.
- **GIF**: se elimina la extensión de comentario (`0x21 0xFE`).
- **BMP**: no tiene nada que quitar; se dice y ya está.
- **Backup**: se escribe `FILE.bak` antes de tocar nada, y solo si no existía.

> Lección aprendida: una versión anterior reconstruía el segmento `SOS` y
> saltaba dos bytes de más. El JPEG se abría y conservaba las dimensiones, así
> que el test pasaba, pero los píxeles estaban corruptos. «Abre» no es «es la
> misma imagen»: hay que comparar los bytes de imagen o los píxeles.

---

## 9. Cómo probarlo tú mismo (5 minutos)

```bash
# 1. los tests (26)
make test

# 2. una página real, sin recursión
./spider -p /tmp/prueba https://www.python.org/
ls /tmp/prueba

# 3. recursivo, 2 niveles, y mira el resumen
./spider -r -l 2 -p /tmp/prueba2 https://www.python.org/

# 4. metadatos: usa las fixtures, que tienen valores conocidos
./scorpion tests/fixtures/photo.jpg

# 5. quita los metadatos y comprueba que desaparecen
cp tests/fixtures/photo.jpg /tmp/f.jpg
./scorpion -d /tmp/f.jpg
./scorpion /tmp/f.jpg | grep EXIF

# 6. casos límite que el evaluador probará
./spider https://esto-no-existe.invalid/         # error limpio, exit 1
./spider -r -l 0 https://www.python.org/         # solo la portada
./scorpion tests/fixtures/truncated.jpg          # aviso, exit 1, sin traza
```

---

## 10. Defensa: las preguntas y sus respuestas

**1. ¿Por qué no usaste wget/scrapy?**
Está prohibido en el subject y da nota 0. Además el objetivo del módulo es
escribir la lógica: cola, profundidad, filtrado, nombrado.

**2. ¿Qué significa exactamente `-l 2`?**
La URL de entrada es profundidad 0. `-l 2` visita páginas hasta dos enlaces de
distancia (0, 1 y 2). Las imágenes de la página en profundidad 2 se descargan;
sus enlaces no se siguen. Está cubierto por `test_depth_1` y `test_depth_2`.

**3. ¿Por qué el default es 5?**
Lo fija el subject: «If not indicated, it will be 5». Test:
`test_default_depth_is_5` comprueba que llega a la página de profundidad 5 y no
a la 6.

**4. ¿Qué pasa si dos páginas enlazan la misma imagen?**
Se normaliza la URL (sin fragmento) y se guarda en un `set`; la segunda vez se
informa como `duplicate` y no se vuelve a bajar.

**5. ¿Y si dos imágenes distintas se llaman igual?**
El nombre se construye con el basename; si ya existe, se añade un hash de 8
caracteres de la URL. Nunca se sobrescribe un fichero.

**6. ¿Puede escribir fuera de `-p`?**
No. Solo se usa el basename de la ruta, se sanea todo lo que no sea
`[A-Za-z0-9._-]` y se une a `-p` con `os.path.join`. Un `../../etc/passwd` en la
URL se convierte en `passwd` dentro de la carpeta.

**7. ¿Cómo evitas bucles infinitos?**
Tres cortes: `visited` por URL normalizada, profundidad máxima y no salir del
host. Con A→B→A no se reencola A.

**8. ¿Qué haces con un 404 o un timeout?**
Se reporta en stderr y se continúa con la siguiente URL de la cola. El programa
solo devuelve 1 si no pudo leer ni la página inicial. Test:
`test_404_is_reported_but_does_not_crash`.

**9. ¿Cómo sabes que una URL es una imagen?**
Por la extensión (`.jpg/.jpeg/.png/.gif/.bmp`, sin distinguir mayúsculas y
mirando solo el path, no el query). Si la URL no tiene extensión, se usa el
`Content-Type` de la respuesta como respaldo. Si el servidor dice `text/html`
para un `.png`, se descarta.

**10. Explícame el EXIF de esta foto.**
`photo.jpg` tiene IFD0 (Make 42 School, Model PiscineCam 2000, DateTime
2026:11:21 10:30:00), ExifIFD (1/125 s, f/2.8, ISO 200, 50 mm, fecha original) y
GPS IFD (36°43'21"N 4°25'12"W → 36.7225, -4.42). Lo leo recorriendo segmentos
JPEG hasta el APP1, y dentro el TIFF: cabecera, IFD0, y los punteros 0x8769 y
0x8825 a las otras dos.

**11. ¿Por qué soportas `<base href>`?**
Porque cambia la base contra la que se resuelven las URLs relativas. Algunos
sitios lo usan para apuntar a un CDN; si lo ignoras, la mitad de las imágenes
dan 404. El parser guarda el primer `<base>` y resuelve contra él con `urljoin`.

**12. ¿Por qué sniffas el formato en vez de fiarte de la extensión?**
Porque un `.jpg` puede ser un PNG renombrado y un `.bak` interesa poder leerlo.
Se miran los magic bytes (`FF D8`, `89 50 4E 47`, `GIF8`, `BM`) y se elige el
parser. La extensión solo se usa en el mensaje de error.

**13. ¿Cómo quitas los metadatos sin romper la imagen?**
Reescribiendo el contenedor, no los píxeles: en JPEG se copian SOF/DQT/DHT/SOS y
los datos y se descartan APPn/COM; en PNG se filtran los chunks de texto. Dejo
`.bak` y lo verifico abriendo el resultado con un lector independiente.

**14. ¿Qué harías con 10 000 páginas?**
Añadiría `robots.txt`, un límite de páginas, rate limit, reanudación (guardar la
frontera), y paralelizar las descargas con un pool de hilos. La lógica de
profundidad y deduplicación no cambia.

---

## 11. Glosario mínimo

- **Crawler / spider**: programa que recorre enlaces y descarga recursos.
- **Frontera (frontier)**: la cola de URLs pendientes.
- **BFS**: recorrido por niveles (cola). **DFS**: en profundidad (pila).
- **Normalizar una URL**: dejarla en forma canónica para comparar.
- **Same-origin**: mismo esquema + host + puerto.
- **Magic bytes**: primeros bytes de un fichero que identifican su formato.
- **IFD**: Image File Directory, una lista de tags EXIF.
- **RATIONAL**: par numerador/denominador.
- **Endianness**: orden de los bytes (`II` little, `MM` big).
- **Path traversal**: usar `../` para salir de la carpeta prevista.
