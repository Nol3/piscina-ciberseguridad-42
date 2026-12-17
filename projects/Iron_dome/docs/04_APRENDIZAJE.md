# Iron Dome — aprendizaje (el punto final del proyecto)

> Cierras cuando puedes explicar por qué hay tres señales y cómo cada una
> evita los falsos positivos de las otras. Nota de estudio:
> `docs/02_GUIA_DE_ESTUDIO.md`.

## 1. Checklist: lo que tienes que saber hacer

- [ ] Leer `/proc/diskstats` (campo 6, sectores de 512 B, sin particiones) y
      `/proc/<pid>/io` (`rchar` vs `read_bytes`).
- [ ] Parsear `/proc/<pid>/stat` con paréntesis en el nombre y sacar
      `utime+stime` en ticks (`CLK_TCK`).
- [ ] Calcular la entropía de Shannon (`−Σ p log2 p`) y justificar la muestra
      de 128 KiB y la línea base.
- [ ] Explicar las tres alertas y sus umbrales (`disk_read`, `crypto`,
      `entropy`) y por qué no hay falsos positivos con imágenes/ZIP.
- [ ] Explicar el daemon: doble fork, `setsid`, `chdir("/")`, stdio a
      `/dev/null`, pidfile, `SIGTERM`/`SIGINT`, `--foreground`.
- [ ] Justificar que nunca muere (`try/except` por check, `AlertLog` tolerante)
      y que usa < 100 MB (9 MB medidos).
- [ ] Ejecutar `make test` (12) y `make docker-test` (15).

## 2. Autoexamen de cierre (sin mirar)

1. ¿Por qué se excluyen particiones y `loop` al sumar `diskstats`?
2. ¿Qué mide `rchar` que no mide `read_bytes`? ¿Cuál usarías y por qué?
3. ¿Por qué una imagen JPEG no dispara una alerta de entropía al arrancar?
4. ¿Cómo distingues «un fichero cifrado» de «un fichero comprimido nuevo»?
   ¿Es un problema?
5. ¿Por qué doble fork y no solo un fork?
6. ¿Qué aparece en el log si `/proc` no existe y el daemon sigue vivo?

Respuestas: `docs/03_DEFENSA.md` y la guía de estudio.

## 3. Micro-reto (opcional, para tocar código)

Añade un cuarto check `check_renames()` que detecte la aparición de ficheros
con extensión `.ft` (o doble extensión) y emita una alerta `ransomware` con la
ruta. Reutiliza `snapshot()` y añade un test unitario con un fichero `foto.jpg`
→ `foto.jpg.ft`.

## 4. Mapa de estudio

| Documento | Para qué |
|---|---|
| [`00_EMPEZAR_AQUI.md`](00_EMPEZAR_AQUI.md) | estado verificado y plan |
| [`01_EL_SUBJECT.md`](01_EL_SUBJECT.md) | contrato y decisiones |
| [`02_GUIA_DE_ESTUDIO.md`](02_GUIA_DE_ESTUDIO.md) | `/proc`, Shannon, daemon, tests |
| [`03_DEFENSA.md`](03_DEFENSA.md) | demo y preguntas |
| [`NOTAS.md`](NOTAS.md) | detección de anomalías y glosario |
| Guía de estudio | `docs/02_GUIA_DE_ESTUDIO.md` |

## 5. Siguiente paso

[[07 - Inquisitor]] — de vigilar el host a interceptar la red.
