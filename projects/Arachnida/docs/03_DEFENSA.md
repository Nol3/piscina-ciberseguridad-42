# Defensa: guion, matriz y preguntas

> Dos evaluadores, tu repo delante, una terminal. Esto es lo que va a pasar y
> cómo tenerlo ensayado. No es un examen teórico: es una demo con preguntas.

---

## 0. Antes de la defensa (5 minutos)

- [ ] `git status` limpio; nada de `data/`, `__pycache__` ni `.bak` sin querer.
- [ ] `make fclean && make test` → **26 tests OK**.
- [ ] El repo se clona en una carpeta nueva y arranca desde ahí (prueba tú mismo).
- [ ] `python3 --version` en la máquina del evaluador (si es Linux/macOS, `./spider`).
- [ ] Terminal con fuente grande; dos pestañas: una para el servidor de demo, otra
      para los comandos.
- [ ] `make demo` funcionando (sin Internet).
- [ ] Este documento abierto en otra pestaña, por si te quedas en blanco.

> No hace falta memorizar el código. Hace falta saber **señalar** la función y
> explicar la decisión. Si no recuerdas una línea, ábrela: es tu repo.

---

## 1. Guion de demo (10–12 minutos)

### 1.1 Presentación (30 s)

> «Arachnida son dos programas en Python 3, sin dependencias externas: `spider`
> descarga imágenes de una web de forma recursiva, y `scorpion` lee EXIF y otros
> metadatos. El mandatory está completo y probado; el bonus de borrado de
> metadatos está implementado. Los tests son 25 y hay un sitio de demo offline
> para no depender de Internet.»

### 1.2 Tests (1 min)

```bash
make fclean
make test
```

Qué decir: «26 tests: 12 del spider con un servidor HTTP local y 14 del scorpion
con fixtures de EXIF conocido. También pasan en Linux.»

### 1.3 El contrato del spider (4 min)

En la pestaña del servidor:

```bash
make demo          # http://127.0.0.1:8000
```

En la otra pestaña:

```bash
# 1. sin -r: solo la portada
rm -rf /tmp/d0 && ./spider -p /tmp/d0 http://127.0.0.1:8000/
ls /tmp/d0
# a.png, a_<hash>.png, image.php.png

# 2. -r -l 1: portada + enlaces directos (level1 y gallery)
rm -rf /tmp/d1 && ./spider -r -l 1 -p /tmp/d1 http://127.0.0.1:8000/
ls /tmp/d1
# + b.jpg, e.jpeg, logo.png, logo_<hash>.png, UPPER.JPG

# 3. -r -l 2: añade level2 (c.gif)
rm -rf /tmp/d2 && ./spider -r -l 2 -p /tmp/d2 http://127.0.0.1:8000/

# 4. -r sin -l: default 5, llega a level3 (d.bmp)
rm -rf /tmp/d5 && ./spider -r -p /tmp/d5 http://127.0.0.1:8000/
ls /tmp/d5
```

Qué decir mientras:

- «La URL de entrada es profundidad 0; sus enlaces, profundidad 1. Una página en
  el límite se parsea, pero sus enlaces no se siguen.»
- «`-r` sin `-l` usa 5, el default del subject. `-l` sin `-r` implica recursión:
  es una decisión documentada.»
- «La misma URL dos veces se descarga una vez; `?cache=1` es otra URL y se guarda
  con un hash para no sobrescribir.»
- «`image.php?id=7` no tiene extensión: se acepta por el `Content-Type` y se
  guarda como `.png`.»
- «`fake.png` devuelve 200 con `text/html`: se rechaza por magic bytes.»
- «No salgo del host; el enlace a `other.invalid` no se sigue.»

### 1.4 Scorpion (3 min)

```bash
./scorpion /tmp/d5/b.jpg
./scorpion /tmp/d5/c.gif
./scorpion /tmp/d5/d.bmp
```

Qué decir: «`b.jpg` es la foto con EXIF: Make, Model, fecha, exposición, ISO,
GPS. `c.gif` muestra el comentario; `d.bmp`, dimensiones y bits. El formato de
salida es libre; este es texto alineado.»

```bash
./scorpion /tmp/d5/a.png          # tEXt/tIME
./scorpion tests/fixtures/plain.jpg | grep EXIF   # none
./scorpion tests/fixtures/truncated.jpg           # error controlado
```

### 1.5 Bonus (2 min)

```bash
cp tests/fixtures/photo.jpg /tmp/f.jpg
./scorpion -d /tmp/f.jpg
./scorpion /tmp/f.jpg | grep EXIF          # none
ls -l /tmp/f.jpg /tmp/f.jpg.bak
```

Qué decir: «Reescribo el contenedor, no los píxeles: copio todos los segmentos
menos APP1..APP15 y COM, y desde SOS hasta el final copio el flujo tal cual. Dejo
`.bak`. Verifiqué con Pillow que los píxeles son idénticos, no solo que la imagen
abre.»

### 1.6 Código (2 min)

Abre `spider` y señala:

- `Spider.run`: la cola BFS y el corte `depth < self.max_depth`.
- `handle_images`: filtro por extensión, dedup, magic bytes.
- `filename_for` / `unique_path`: saneado y colisión.

Abre `scorpion` y señala:

- `parse_jpeg`: recorrido de segmentos.
- `Tiff.ifd_entries` / `Tiff.value`: entradas de 12 bytes, inline vs offset.
- `strip_jpeg`: el bucle que se salta APPn/COM y copia desde SOS.

No leas el código línea a línea: di **qué problema resuelve** y **por qué así**.

---

## 2. Matriz requisito → prueba

| Requisito | Comando que lo demuestra | Resultado esperado |
|---|---|---|
| Dos programas | `file spider scorpion` | scripts Python 3 ejecutables |
| Sin wget/scrapy | `grep -nE "import .*(wget\|scrapy)\|subprocess.*(wget\|scrapy)" spider scorpion` | sin resultados (solo una mención en un docstring) |
| `spider [-rlp] URL` | `./spider -h` | usage con los tres flags |
| `-r` recursivo | `./spider -r -l 1 ...` | descarga level1 |
| `-l N`, default 5 | `./spider -r ...` | llega a depth 3 del demo; test default 5 |
| `-p PATH`, default `./data/` | `./spider ...` sin `-p` | crea `./data/` |
| Extensiones | `ls /tmp/d5` | jpg, png, gif, bmp, jpeg |
| `scorpion FILE...` | `./scorpion a.jpg b.png` | dos bloques de salida |
| Mismos formatos | 4 fixtures | JPEG, PNG, GIF, BMP |
| Fecha de creación | `./scorpion photo.jpg` | Created + Creation EXIF |
| EXIF y GPS | `./scorpion photo.jpg` | f/2.8, ISO 200, 36.7225/-4.42 |
| Sin EXIF no falla | `./scorpion plain.jpg` | `EXIF : none` |
| Bonus borrar | `./scorpion -d f.jpg` | `.bak`, sin EXIF, píxeles iguales |

---

## 3. Preguntas rápidas (con respuesta de 2–4 líneas)

**1. ¿Qué hace el spider?**
Recorre una página, extrae las imágenes y las guarda. Con `-r` sigue enlaces del
mismo host hasta `-l` niveles (default 5); con `-p` cambia la carpeta (default
`./data/`).

**2. ¿Qué significa `-l 2` exactamente?**
La URL de entrada es profundidad 0. Se visitan páginas hasta dos enlaces de
distancia (0, 1 y 2). Las imágenes de la página en profundidad 2 se descargan;
sus enlaces no se siguen.

**3. ¿Por qué BFS y no DFS?**
Porque `-l` habla de profundidad, no de longitud de rama. BFS visita por niveles
y hace que el corte sea exacto; con DFS, una rama larga se comería el límite.

**4. ¿Cómo evitas bucles?**
Un `set` de URLs normalizadas, marcadas al encolar. A→B→A no reencola A. Además,
profundidad máxima y mismo host.

**5. ¿Por qué no sales del host?**
Para que el crawl sea finito y no se convierta en un crawler de Internet. El
subject dice «a website», no «the web». Es una decisión de alcance documentada.

**6. ¿Cómo resuelves URLs relativas?**
Con `urljoin(base, href)`, donde la base es la URL final tras redirecciones o el
`<base href>` si existe. Nunca concateno strings.

**7. ¿Qué haces con `#fragmento`?**
Lo quito al normalizar: no viaja al servidor y dos fragmentos distintos son la
misma página.

**8. ¿Qué haces con `?id=1` y `?id=2`?**
Los conservo: pueden ser recursos distintos. Solo quito el fragmento.

**9. ¿Cómo decides que algo es una imagen?**
Por extensión antes de pedir; después, por magic bytes (`FF D8`, `89 50 4E 47`,
`GIF8`, `BM`). El `Content-Type` es respaldo, no verdad.

**10. ¿Qué pasa si el servidor devuelve HTML en un `.png`?**
Se descarta: `looks_like_image` es falso y el `Content-Type` es `text/html`. Está
probado con `fake.png`.

**11. ¿Cómo evitas sobrescribir imágenes?**
Si el basename ya existe, añado un hash de 8 caracteres de la URL. Nunca se
sobrescribe; se puede comprobar con `/a/logo.png` y `/b/logo.png`.

**12. ¿Puede escribir fuera de `-p`?**
No. Solo uso el basename, decodifico `%xx`, saneo a `[A-Za-z0-9._-]` y uno con
`-p`. Un `../../etc/passwd` acaba como `passwd` dentro de la carpeta.

**13. ¿Qué pasa con un 404 o un timeout?**
Se informa en stderr y se sigue con la siguiente URL. El programa solo devuelve 1
si no pudo leer ni la página inicial.

**14. ¿Por qué no usas `requests` o `BeautifulSoup`?**
Para no depender de `pip` en la máquina del evaluador. `urllib` y `html.parser`
son stdlib y el subject permite librerías de HTTP; la lógica (cola, profundidad,
filtrado, EXIF) es nuestra.

**15. ¿Qué es el EXIF?**
Metadatos dentro del fichero: cámara, fecha, exposición, ISO, GPS. En JPEG está
en el segmento APP1, con la firma `Exif\0\0`, y dentro hay un TIFF con IFDs.

**16. ¿Qué es una IFD?**
Image File Directory: un contador de 2 bytes y entradas de 12 bytes (tag, tipo,
count, valor u offset). IFD0 es la principal; ExifIFD y GPS IFD cuelgan de
punteros; IFD1 suele ser la miniatura.

**17. ¿Cómo lees un RATIONAL?**
Dos enteros de 4 bytes: numerador y denominador. `1/125` es el tiempo de
exposición; `28/10` es f/2.8. El endianness lo marca la cabecera TIFF (`II` o
`MM`).

**18. ¿Cómo calculas el GPS decimal?**
`grados + minutos/60 + segundos/3600`, con signo negativo si la referencia es
`S` o `W`. `36°43'21"N` → `36.7225`; `4°25'12"W` → `-4.42`.

**19. ¿Qué pasa si no hay EXIF?**
Se muestra `EXIF : none` y el programa sigue. Un fichero sin EXIF no es un error;
es lo normal en PNG/GIF/BMP.

**20. ¿Qué hace el bonus?**
`scorpion -d` reescribe el contenedor sin metadatos: en JPEG tira APP1..APP15 y
COM; en PNG filtra chunks de texto; en GIF quita el comentario. Deja `.bak` y no
toca los píxeles.

**21. ¿Cómo sabes que no rompes la imagen?**
Comparo los bytes desde `SOS` hasta el final: deben ser idénticos. Además,
verificación con Pillow: `maxdiff 0`. El tamaño no es prueba suficiente.

**22. ¿Qué mejorarías con más tiempo?**
`robots.txt`, `--max-pages`, rate limit, concurrencia con pool, reanudación de la
frontera y salida JSON para scorpion. La semántica de profundidad y dedup no
cambiaría.

---

## 4. Preguntas trampa

### «¿Esto no es hacer trampa? Usas `urllib`, que ya hace las peticiones.»

El subject lo permite expresamente: «You can use functions or libraries that
allow you to create HTTP requests and handle files, but the logic of each program
must be developed by yourself». Lo prohibido es `wget` y `scrapy`, que son
crawlers completos. Aquí la lógica —cola, profundidad, dedup, filtrado, nombres,
EXIF— está escrita a mano.

### «¿Por qué no respetas `robots.txt`?»

No lo pide el subject, y el spider es didáctico. En producción lo añadiría con
`urllib.robotparser` y un rate limit; si me lo piden, lo explico y lo implemento.
Reconocer la limitación es mejor que inventar que la cumple.

### «¿Qué pasa si la web usa JavaScript para cargar las imágenes?»

El spider no ejecuta JS: solo ve el HTML servido. Si las imágenes se crean en el
cliente, no las encuentra. Un crawler real necesitaría un navegador headless
(Playwright/Selenium); el subject no lo pide.

### «¿Cómo sé que no has copiado el código?»

Porque puedo explicar cada decisión y cada función. Si quieres, elige una función
y la recorro: `run` para el BFS, `value` para el TIFF, `strip_jpeg` para el bonus.
También puedo cambiar un comportamiento en vivo y enseñar el test que lo cubre.

### «¿Por qué el default de profundidad es 5 y no 3?»

Porque el subject lo fija: «If not indicated, it will be 5». No es una elección
nuestra; está en `parse_args` y en `test_default_depth_is_5`.

### «¿Qué pasa si `-p` es un fichero, no una carpeta?»

`parse_args` lo detecta antes de empezar y sale con un error de uso; no intenta
`makedirs` sobre un fichero.

### «¿Qué pasa si el HTML está roto?»

`html.parser` es tolerante; además el `feed()` está en un `try/except` para que
un documento raro no tumbe el crawl. Se avisa y se sigue.

### «¿Qué pasa si el servidor no manda `Content-Type`?»

Se usa la extensión para el nombre y los magic bytes para decidir si es imagen.
Si no hay ninguno de los dos, se descarta.

### «¿Qué pasa con `.JPG` en mayúsculas?»

`has_image_extension` pasa el path a minúsculas; se descarga. El demo tiene
`UPPER.JPG` y se guarda tal cual.

### «¿Qué pasa con un enlace `mailto:` o `javascript:`?»

`is_crawlable` solo acepta `http` y `https` con host; el resto se ignora.

### «¿Qué pasa con una redirección?»

`urllib` la sigue; uso `response.geturl()` como base para resolver relativas. Si
redirige a otro host, las imágenes de esa página se descargan, pero no se siguen
sus enlaces (mismo host del inicio).

### «¿Qué pasa con un 403 o un 429?»

Se informa y se sigue. Un crawler educado debería esperar `Retry-After` en 429;
no está implementado, lo digo si me lo preguntan.

### «¿Por qué no usas Pillow para el EXIF?»

Porque el objetivo es entender el formato y porque así no hay dependencias. El
subject permite librerías de ficheros, pero la lógica de leer EXIF es el corazón
del ejercicio; hacerlo a mano es la opción defendible.

### «¿Qué es el IFD1?»

El `next IFD offset` de IFD0 suele apuntar a la miniatura. Lo muestro si existe;
si no, no pasa nada.

### «¿Qué pasa si el EXIF tiene un offset fuera de rango?»

`bytes_at` lanza `TiffError`; `walk` captura por entrada y muestra `<error>` sin
abortar el fichero. Un EXIF malicioso no puede hacer un `IndexError` silencioso.

### «¿Por qué el bonus deja `.bak`?»

Para que el original no se pierda y para poder demostrar que el borrado es
reversible. Solo se crea si no existe, así una segunda pasada no machaca el
backup.

### «¿Qué pasa si borro metadatos dos veces?»

La segunda pasada no encuentra APP1/COM que quitar; el fichero queda igual y el
`.bak` original se conserva.

### «¿Qué pasa con BMP en el bonus?»

No tiene contenedor de metadatos; se informa y no se toca. Es la respuesta
correcta, no un fallo.

---

## 5. Demos de fallo controlado (por si el evaluador quiere verme sufrir)

```bash
# 404
./spider http://127.0.0.1:8000/no-existe
# [error] ... HTTP 404; exit 1; sin traceback

# URL inválida
./spider ftp://example.com/x
# error de uso; exit 2

# fichero inexistente en scorpion
./scorpion /tmp/no-existe.jpg tests/fixtures/photo.jpg
# error para el primero, sigue con el segundo; exit 1

# JPEG truncado
./scorpion tests/fixtures/truncated.jpg
# Error: corrupt JPEG segment...; exit 1; sin traceback

# sin EXIF
./scorpion tests/fixtures/plain.jpg | grep EXIF
# EXIF : none (no APP1/Exif segment)

# página sin imágenes
./spider -p /tmp/vacio http://127.0.0.1:8000/notes.txt
# 0 imágenes; exit 0 si leyó la página
```

Frase: «Los errores se informan y no abortan el resto; el código de salida
distingue “no pude leer ni la portada” de “leí la portada pero alguna imagen
falló”.»

---

## 6. Autoevaluación (marca antes de defender)

| # | Puedo explicar sin mirar | ✔ |
|---|---|---|
| 1 | Qué hace `-r -l N` y por qué la entrada es depth 0 | |
| 2 | Por qué BFS y no DFS | |
| 3 | Cómo evito bucles y salir del host | |
| 4 | Cómo resuelvo URLs relativas y por qué no concateno | |
| 5 | Cómo deduplico y cómo evito sobrescribir | |
| 6 | Cómo defiendo `-p` de path traversal | |
| 7 | Por qué magic bytes y no extensión/Content-Type | |
| 8 | Qué es un segmento JPEG y dónde está el APP1 | |
| 9 | Qué es una IFD y cómo se lee una entrada de 12 bytes | |
| 10 | Qué es endianness y cómo afecta a `struct.unpack` | |
| 11 | Cómo se calcula el GPS decimal y el signo | |
| 12 | Qué hace el bonus y por qué no toca los píxeles | |
| 13 | Cómo verifiqué que el bonus no corrompe | |
| 14 | Qué pasa con 404, 403, timeout, EXIF roto | |
| 15 | Qué mejoraría con más tiempo | |

Si fallas 3 o más, vuelve a `02_GUIA_DE_ESTUDIO.md` en la etapa correspondiente.
No vayas a la defensa con dudas: los evaluadores las encuentran.

---

## 7. Después de la defensa

1. Si te piden un cambio, hazlo en el momento si es pequeño; si no, queda en el
   README como «known limitation».
2. `git status`, commit con mensaje claro, push.
3. Haz tú las dos peer-evaluations que te tocan: sin ellas no se valida el
   módulo.
4. Apunta el feedback en `docs/NOTAS.md` (sección de defensa) para el siguiente
   módulo.

---

## 8. Anexo: comandos de una línea

```bash
make fclean && make test
make demo
rm -rf /tmp/d0 /tmp/d1 /tmp/d2 /tmp/d5
./spider -p /tmp/d0 http://127.0.0.1:8000/
./spider -r -l 1 -p /tmp/d1 http://127.0.0.1:8000/
./spider -r -l 2 -p /tmp/d2 http://127.0.0.1:8000/
./spider -r -p /tmp/d5 http://127.0.0.1:8000/
./scorpion /tmp/d5/b.jpg /tmp/d5/c.gif /tmp/d5/d.bmp
cp tests/fixtures/photo.jpg /tmp/f.jpg && ./scorpion -d /tmp/f.jpg
./scorpion /tmp/f.jpg | grep EXIF
./scorpion tests/fixtures/truncated.jpg
```
