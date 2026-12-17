# Arachnida — aprendizaje (el punto final del proyecto)

> El proyecto está terminado cuando puedes **explicarlo y reproducirlo sin
> leer**. Este documento cierra la parte técnica y te lleva a la nota de
> estudio: `docs/02_GUIA_DE_ESTUDIO.md`.

## 1. Checklist: lo que tienes que saber hacer

- [ ] Escribir las dos invocaciones exactas del contract (`spider` y `scorpion`)
      y los tres flags con sus **valores por defecto** (`-r`, `-l 5`, `-p ./data/`).
- [ ] Explicar **por qué BFS** y qué significa `-l 5` (niveles 0..5).
- [ ] Explicar la deduplicación de URLs, la regla de **mismo host** y el
      saneado de nombres (`../`, basename repetido → hash).
- [ ] Decir por qué se elige extensión por `Content-Type` si la URL no la tiene
      y por qué se comprueban los **magic bytes** antes de guardar.
- [ ] Parsear un JPEG a mano: `SOI`, `APP1` (EXIF→TIFF→IFD0/ExifIFD/GPSIFD),
      `SOF`, `SOS`; y reconocer PNG/GIF/BMP por cabecera.
- [ ] Explicar el bonus `-d`: qué bytes se quitan y por qué los píxeles no
      cambian; cómo lo verificas (`maxdiff 0`).
- [ ] Ejecutar `make test` (26 tests) y `make demo` sin internet.

## 2. Autoexamen de cierre (sin mirar)

1. ¿Qué recorre exactamente `-l 2`: cuántos niveles de páginas y de enlaces?
2. ¿Qué se hace con un enlace externo y con una URL repetida con `#fragmento`?
3. ¿Cómo distingues un `.png` que en realidad devuelve HTML?
4. ¿Dónde está la fecha de creación y qué haces si no hay EXIF?
5. ¿Qué porcentaje del flujo JPEG tocas en `-d` y cómo demuestras que la imagen
   es idéntica?
6. ¿Qué tarea haría `wget` que aquí está prohibido y por qué puntúa 0?

Respuestas razonadas: `docs/03_DEFENSA.md` y la guía de estudio.

## 3. Micro-reto (opcional, para tocar código)

Añade a `spider` un volcado `manifest.json` con `{url_pagina, imagen,
bytes, content_type}` por imagen descargada, y un test que compruebe que el
JSON cuadra con los ficheros en `-p`. Obliga a entender el bucle BFS y la
estructura de datos de descargas.

## 4. Mapa de estudio

| Documento | Para qué |
|---|---|
| [`00_EMPEZAR_AQUI.md`](00_EMPEZAR_AQUI.md) | estado verificado y plan en 3 pasadas |
| [`01_EL_SUBJECT.md`](01_EL_SUBJECT.md) | contrato, decisiones y trampas |
| [`02_GUIA_DE_ESTUDIO.md`](02_GUIA_DE_ESTUDIO.md) | el código por dentro (HTTP, BFS, EXIF) |
| [`03_DEFENSA.md`](03_DEFENSA.md) | demo y preguntas de peer-evaluation |
| [`NOTAS.md`](NOTAS.md) | teoría de fondo y glosario |
| Guía de estudio | `docs/02_GUIA_DE_ESTUDIO.md` |

## 5. Siguiente paso

[[02 - ft_otp]] — mismo patrón de estudio; cambia HTTP/EXIF por HMAC/HOTP.
