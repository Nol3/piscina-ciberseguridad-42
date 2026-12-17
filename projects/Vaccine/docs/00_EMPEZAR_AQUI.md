# Vaccine — empieza aquí

> Módulo 8 (último) de la Piscine de Ciberseguridad de 42. Subject v1.00.
> Escáner de SQLi con volcado de datos; 2 técnicas y 2 motores como mínimo.

## 1. Estado verificado

| Comprobación | Resultado |
|---|---|
| Tests unitarios (host) | **13/13 OK** |
| Laboratorio Docker (SQLite + MySQL/MariaDB reales) | **13/13 OK** |
| SQLite GET | `error, boolean, union` → volcado de `users` y `secrets` |
| MySQL POST (formulario) | `error, boolean, union, time` → volcado de `vulnlab` |
| Motores reconocidos | 5: MySQL, SQLite, PostgreSQL, MSSQL, Oracle |
| URL no vulnerable | `injectable=false`, sin falsos positivos (eco del payload incluido) |
| Almacén JSON | `vaccine_data.json` por defecto; se crea en la 1.ª ejecución |
| Bonus | `-A` User-Agent + `-H` cabeceras extra |

## 2. Plan de estudio en tres pasadas

### Pasada 1 — el contrato (10 min)

`01_EL_SUBJECT.md`: `./vaccine [-oX] URL`, `-o` archivo de datos, `-X` GET|POST,
≥2 técnicas (union, error, boolean, time, blind), ≥2 motores, y si es
vulnerable: parámetro, payload, bases, tablas, columnas y **dump completo**.

### Pasada 2 — cómo funciona (60 min)

Con `02_GUIA_DE_ESTUDIO.md` y el código abierto:

1. **Parámetros**: `http.split_url` (GET) y `http.parse_forms` (POST).
2. **Error**: firma del motor en el cuerpo de la respuesta.
3. **Boolean**: `AND 1=1` ≈ baseline y `AND 1=2` distinto.
4. **UNION**: contar columnas con `NULL`, y encontrar la columna visible con
   `UPPER('vax…')` (inmune al eco del payload).
5. **Time**: `SLEEP(2)` / `pg_sleep` / `WAITFOR DELAY`.
6. **Volcado**: expresiones por motor (`GROUP_CONCAT`/`STRING_AGG`/`LISTAGG`,
   `CONCAT`/`||`, `information_schema`/`sqlite_master`), marcadores
   `VAX[ … ]VAX` para extraer el valor de la respuesta.
7. **Blind** (respaldo): si no hay UNION reflejado, extracción carácter a
   carácter con `ASCII(SUBSTR(...)) > mid` (búsqueda binaria).
8. **Almacén**: JSON cargado/creado/guardado por `load_storage`/`save_storage`.

### Pasada 3 — demo (10 min)

```bash
make test        # 13 unitarios
make lab-test    # 13 checks con SQLite y MySQL reales en Docker
```

O a mano:

```bash
docker compose up -d --build
docker compose run --rm --no-deps scanner sh -c \
  './vaccine -o /tmp/r.json "http://sqlite-lab:8000/item?id=1" && cat /tmp/r.json'
docker compose down
```

## 3. Las decisiones que te van a preguntar

1. **UNION con token en mayúsculas (`UPPER`)**: evita que una página que
   refleje el parámetro haga creer que hay UNION. Lo descubrimos con el test
   de la URL no vulnerable.
2. **Solo stdlib**: `urllib` + `html.parser`; nada de `requests`/`sqlmap`.
3. **Dialectos por motor** (`engines.py`): una sola clase `SQLDialect` que
   encapsula concatenación, agregados, identificadores y `LIMIT`.
4. **Volcado por expresiones escalares** metidas en la columna visible del
   UNION (`(SELECT …)`), con marcadores `VAX[...]VAX` en la respuesta.

Sigue `03_DEFENSA.md`.
