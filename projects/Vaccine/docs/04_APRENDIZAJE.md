# Vaccine — aprendizaje (el punto final del proyecto)

> Cierras cuando puedes explicar por qué una página que refleja el parámetro
> engaña a un detector de UNION y cómo lo evitas. Nota de estudio:
> `docs/02_GUIA_DE_ESTUDIO.md`.

## 1. Checklist: lo que tienes que saber hacer

- [ ] Enumerar las opciones (`-o`, `-X GET|POST`, `-A`, `-H`, `-t`, `-v`) y
      decir dónde se guarda el almacén y cuándo se crea.
- [ ] Explicar cómo se obtienen los parámetros: query para GET; `<form
      method=post>` parseado con `HTMLParser` para POST.
- [ ] Explicar las 4 técnicas (error, boolean, union, time) y en qué se
      distingue boolean de blind.
- [ ] Explicar el sondeo de UNION: `NULL × n` (1..12), columna visible con
      `UPPER('vax…')`, y **por qué UPPER** evita el falso positivo del eco.
- [ ] Explicar `SQLDialect`: concatenación, `GROUP_CONCAT`/`STRING_AGG`/
      `LISTAGG`, `information_schema` vs `sqlite_master`, `LIMIT` dentro de la
      subconsulta, `COALESCE`.
- [ ] Explicar el volcado con marcadores `VAX[ … ]VAX`, el parseo de
      `CREATE TABLE` en SQLite y el respaldo blind.
- [ ] Ejecutar `make test` (13) y `make lab-test` (13: SQLite GET + MySQL POST
      + no-vulnerable + almacén + bonus).

## 2. Autoexamen de cierre (sin mirar)

1. ¿Diferencia entre error-based, boolean-based y union-based?
2. ¿Por qué `-- -` y no `#` como comentario?
3. ¿Cómo se cuenta el número de columnas y cómo se elige la visible?
4. ¿Qué pasó con `/safe?name=alice` y qué cambió en el código para arreglarlo?
5. ¿Cómo se limita el volcado de cada tabla y por qué el `LIMIT` va dentro?
6. ¿Qué pone `vaccine_data.json` de cada scan y cómo se acumula?

Respuestas: `docs/03_DEFENSA.md` y la guía de estudio.

## 3. Micro-reto (opcional, para tocar código)

Añade un segundo blanco legal al laboratorio: levanta **DVWA** en el compose
(reutiliza la imagen de `../lab/`) y ejecuta `./vaccine -X GET ...` con la
URL de SQL Injection en nivel Low (necesitará cookie de sesión — tendrás que
añadir una opción `-C/--cookie` y registrar la cabecera). Documenta qué técnicas
saltan y cuáles no.

## 4. Mapa de estudio

| Documento | Para qué |
|---|---|
| [`00_EMPEZAR_AQUI.md`](00_EMPEZAR_AQUI.md) | estado verificado y plan |
| [`01_EL_SUBJECT.md`](01_EL_SUBJECT.md) | contrato, decisiones, trampas |
| [`02_GUIA_DE_ESTUDIO.md`](02_GUIA_DE_ESTUDIO.md) | HTTP/forms, scanner, dumper, lab |
| [`03_DEFENSA.md`](03_DEFENSA.md) | demo y preguntas |
| [`NOTAS.md`](NOTAS.md) | SQLi, técnicas, defensa, glosario |
| Guía de estudio | `docs/02_GUIA_DE_ESTUDIO.md` |

## 5. Siguiente paso

Has terminado los 8 módulos. Vuelve a [[00_INDICE_Y_MAPA_MENTAL]] y haz el
repaso final: una demo de 2 minutos de cada uno, en voz alta y sin leer.
