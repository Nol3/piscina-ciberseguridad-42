# arachnida — empieza aquí

> Módulo 1 de la Piscine de Ciberseguridad de 42. Subject v1.00.
> Dos programas: `spider` (descarga imágenes de una web) y `scorpion` (lee sus metadatos).
> Esta carpeta contiene la implementación, las pruebas y la documentación para
> **entenderla y defenderla**, no solo para que pase.

---

## 1. Qué hay hecho (y verificado hoy)

| Comprobación | Resultado | Dónde |
|---|---|---|
| Suite de tests en Windows | **26 tests, OK** (4,1 s) | `make test` |
| Suite de tests en Linux (WSL Ubuntu, Python 3.12.3) | **26 tests, OK** (1,9 s) | misma orden |
| Crawl real contra `python.org` (profundidad 1) | 64 páginas, 34 imágenes, 2,0 MB | `./spider -r -l 1 ...` |
| Sitio de demo offline, profundidad por defecto 5 | 5 páginas, 10 imágenes | `make demo` |
| Bonus de borrado de metadatos | JPEG/PNG/GIF **idénticos píxel a píxel** tras borrar | `./scorpion -d` |
| `wget` / `scrapy` | no se importan ni se ejecutan (solo se mencionan en un docstring) | `grep -nE "import .*(wget\|scrapy)"` |

El subject avisa de que el bonus **solo se evalúa si el mandatory está perfecto**.
Por eso el orden de este proyecto es: mandatory completo y probado → bonus → documentación.

---

## 2. Cómo estudiar esto en tres pasadas

No leas los documentos de arriba abajo como una novela. Haz tres pasadas con el
código abierto al lado:

### Pasada 1 — el contrato (20 min)

1. Lee el subject original: `../../../Subjects/Cybersecurity - arachnida - Web.pdf`.
2. Lee `01_EL_SUBJECT.md`.
3. Cierra todo y escribe en un papel, de memoria:
   - las dos invocaciones,
   - los tres flags del spider y sus valores por defecto,
   - las cuatro extensiones,
   - qué es el bonus y cuándo se evalúa.
4. Compara con el documento. Lo que falles, vuelve a leerlo.

**Objetivo:** que ninguna pregunta de contrato te pille.

### Pasada 2 — el código y el porqué (90 min)

Lee `02_GUIA_DE_ESTUDIO.md` con `spider` y `scorpion` abiertos en el editor.
Cada etapa tiene: idea → código → por qué → cómo comprobarlo. Al terminar cada
etapa, tapa el documento y explícala en voz alta en 60 segundos. Si no te sale,
no avances: esa es exactamente la pregunta que te harán.

**Objetivo:** poder señalar una función y decir qué hace, por qué está así y qué
alternativa descartaste.

### Pasada 3 — la defensa (40 min)

Lee `03_DEFENSA.md` y **ejecuta** el guion completo en una terminal limpia,
incluido el servidor de demo. Cronométralo. Después responde las preguntas
rápidas sin mirar. Si fallas una, vuelve a la etapa correspondiente de la guía.

**Objetivo:** que la demo salga sola y que las preguntas te resulten familiares.

---

## 3. Mapa de documentos

| Documento | Para qué | Cuándo leerlo |
|---|---|---|
| `01_EL_SUBJECT.md` | Qué pide exactamente el subject, qué es ambiguo y qué decidimos | Pasada 1 |
| `02_GUIA_DE_ESTUDIO.md` | Recorrido del código por etapas: HTTP, HTML, URLs, BFS, JPEG/EXIF, bonus | Pasada 2 |
| `03_DEFENSA.md` | Guion de demo, matriz requisito→prueba, preguntas y trampas | Pasada 3 |
| `NOTAS.md` | Teoría de fondo: HTTP, EXIF/TIFF, glosario, preguntas largas | Consulta |
| `../README.md` | Uso rápido, estructura y decisiones de diseño en una página | Referencia |
| `../demo/serve.py` | Sitio offline con todos los casos límite, para la defensa | Al ensayar |

---

## 4. Quickstart (5 minutos)

```bash
cd projects/arachnida

make test                 # 26 tests, sin dependencias

# demo offline en otra terminal
make demo                 # deja el servidor en http://127.0.0.1:8000

# en la primera terminal
./spider -r -l 1 -p /tmp/fotos http://127.0.0.1:8000/
./scorpion /tmp/fotos/*

# borrado de metadatos (bonus), sobre una copia
cp tests/fixtures/photo.jpg /tmp/f.jpg
./scorpion -d /tmp/f.jpg
./scorpion /tmp/f.jpg | grep EXIF      # none
```

> En Windows, usa `python spider` si tu shell no respeta el shebang; en Linux y
> macOS, `./spider` funciona tal cual.

---

## 5. La idea que hay que llevarse

Un crawler no es «descargar imágenes»: es **decidir qué URLs visitar, en qué
orden, con qué límite y qué hacer cuando algo falla**. Y un lector de EXIF no es
«llamar a una librería»: es **recorrer un contenedor binario y un árbol de
estructuras con offsets**, comprobando límites en cada lectura.

Si puedes explicar esas dos frases con tus palabras y señalar dónde están en el
código, tienes el módulo.
