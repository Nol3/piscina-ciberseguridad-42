# Vaccine — el subject, analizado

> Fuente: `piscine-cibersecurity/subjects/vaccine.pdf` (v1.00).

## 1. Requisitos [PDF]

- Programa llamado **`vaccine`**; recibe una **URL** como parámetro y realiza
  inyección SQL.
- «You must not test your program on a site where you are not authorized to do
  so.»
- «Battery of tests» contra la URL: detectar inyecciones a partir de las
  respuestas. Se puede detectar el **motor** para acertar mejor (**mínimo 2**).
- Tipos de test: **union, error, boolean, time, blind** (**mínimo 2**).
- Si la web es vulnerable, obtener:
  - parámetros vulnerables,
  - payload usado,
  - nombres de bases de datos,
  - nombres de tablas,
  - nombres de columnas,
  - **volcado completo** de la base de datos.
- **Fichero de almacenamiento** para los datos; si no existe se crea en la
  primera ejecución.
- Opciones: `./vaccine [-oX] URL`
  - **`-o`**: archivo (si no se indica, uno por defecto).
  - **`-X`**: tipo de petición ({**GET** por defecto} o POST); gestionar al
    menos GET y POST.
- No usar librerías que automaticen la inyección SQL (sqlmap y similares).
- `README.md` en la raíz + **serie de tests**.
- Bonus:
  - más motores (**+1 por motor**),
  - más métodos de inyección (**+1 por método**),
  - editar parámetros de la petición, p. ej. el **User-Agent** (1 punto máx.).

## 2. Contrato → cómo se cumple

| Requisito | Dónde |
|---|---|
| `vaccine` | script `vaccine` (Python 3, stdlib) |
| `[-oX] URL` | `-o` (default `vaccine_data.json`), `-X GET\|POST` (default GET) |
| GET | parámetros de la query (`split_url` / `build_url`) |
| POST | parsea el `<form method="post">` de la página (`parse_form`) y envía sus campos |
| ≥2 técnicas | **4**: error, boolean, union, time (+ blind de respaldo) |
| ≥2 motores | **5**: MySQL, SQLite, PostgreSQL, MSSQL, Oracle |
| parámetro vulnerable | `parameter` en el informe/JSON |
| payloads | `payloads` (error, boolean_true/false, union, time) |
| bases / tablas / columnas | `dump.databases`, `dump.tables`, `dump.columns` |
| dump completo | `dump.data` con todas las filas (hasta 100 por tabla) |
| almacén | JSON `vaccine_data.json` (o `-o`); se crea al primer uso; acumula scans |
| sin librerías de SQLi | `urllib` + `html.parser` + lógica propia |
| README + tests | `README.md`, `tests/test_unit.py`, `tests/lab_test.sh` |
| bonus motores/métodos | 5 motores; 4 métodos + blind; **-A** y **-H** |

## 3. Decisiones

### 3.1 Arquitectura

```
vaccine (CLI)
  └─ targets_from(url, method, client)     GET: query · POST: formulario
       └─ Scanner.scan(target)
            ├─ error    (comilla → firma del motor)
            ├─ boolean  (AND 1=1 vs AND 1=2)
            ├─ union    (columnas NULL → columna visible con UPPER(token))
            └─ time     (SLEEP / pg_sleep / WAITFOR)
       └─ Dumper.dump()                     bases → tablas → columnas → filas
            ├─ union-based (expresiones con marcadores VAX[ … ]VAX)
            └─ boolean-blind (si no hay UNION reflejado)
  └─ load_storage/save_storage              vaccine_data.json
```

### 3.2 Por qué 5 motores

El subject da 1 punto por motor extra. `engines.py` concentra las diferencias:

| | MySQL | SQLite | PostgreSQL | MSSQL | Oracle |
|---|---|---|---|---|---|
| concat | `CONCAT()` | `\|\|` | `\|\|` | `CONCAT()` | `\|\|` |
| group concat | `GROUP_CONCAT(x SEPARATOR y)` | `GROUP_CONCAT(x,y)` | `STRING_AGG(x,y)` | `STRING_AGG(x,y)` | `LISTAGG(x,y) WITHIN GROUP` |
| metadatos | `information_schema` | `sqlite_master` | `information_schema` | `information_schema` | `all_tables` / `all_tab_columns` |
| comentario | `-- -` | `--` | `--` | `--` | `--` |
| time | `SLEEP(2)` | — | `pg_sleep(2)` | `WAITFOR DELAY` | — |

### 3.3 El truco del `UPPER`

La primera versión marcaba la columna visible con `'vax<hex>'` y comprobaba
que el token aparecía en la respuesta. En una página que **refleja** el
parámetro (`sin resultados para <name>`), el token aparecía siempre → falso
positivo. Solución: la columna lleva `UPPER('vax<hex>')`; el SQL ejecutado
devuelve `VAX<HEX>` en mayúsculas, el eco del payload solo contiene
`UPPER('vax<hex>')` en minúsculas. Solo cuenta si aparece `VAX<HEX>`.
Detectado y corregido gracias al test de la URL no vulnerable.

### 3.4 Volcado con marcadores

Para extraer un valor (p. ej. la lista de tablas) se inyecta en la columna
visible:

```
CONCAT('VAX[', (SELECT GROUP_CONCAT(table_name SEPARATOR '@@')
                FROM information_schema.tables WHERE table_schema=DATABASE()), ']VAX')
```

y se extrae con regex `VAX\[(.*?)\]VAX` (y `html.unescape`). Entre filas se usa
`@@`; entre campos, `|`. Las filas se limitan a 100 por tabla.

### 3.5 Tablas en SQLite

SQLite no tiene `information_schema`: las tablas salen de `sqlite_master`
(`type='table'`), y las **columnas** se sacan parseando las sentencias
`CREATE TABLE` (`_parse_sqlite_schema`): cuerpo entre el paréntesis de apertura
y el último `)`, se parte por comas de nivel 0, se descartan restricciones
(`PRIMARY KEY`, `FOREIGN KEY`, …) y se queda el primer token.

### 3.6 Blind de respaldo

Si no hay columna visible en el UNION (o no hay UNION), `Dumper` usa el
oráculo booleano: `LENGTH((expr))` y `ASCII(SUBSTR((expr), i, 1)) > mid` con
búsqueda binaria. Es lento (muchas peticiones) pero garantiza el dump cuando
solo hay boolean/time. En el laboratorio la vía usada es UNION.

### 3.7 Almacén

`vaccine_data.json`:

```json
{
  "tool": "vaccine", "version": "1.0",
  "scans": [
    { "timestamp": "...", "url": "...", "method": "GET",
      "request": {"user_agent": "...", "headers": {}},
      "injectable": true, "parameter": "id", "engine": "sqlite",
      "context": "string", "techniques": ["error","boolean","union"],
      "payloads": {...}, "dump_technique": "union",
      "dump": {"databases": [...], "tables": [...], "columns": {...}, "data": {...}} }
  ]
}
```

`load_storage` lo crea si no existe y no revienta si está corrupto (empieza
vacío sin borrar el fichero). `-o` cambia la ruta.

### 3.8 Opciones y errores

- `-X` sólo acepta GET/POST (argparse `choices` → exit 2).
- URL sin parámetros (GET) → busca formulario GET; si no, error 1.
- POST: busca el formulario con más campos; si no hay, intenta query params.
- Error de red → mensaje y exit 1.
- Todo sale también por stdout en un informe legible.

## 4. Trampas

- **Falso positivo por eco** del parámetro (lo resolvimos con `UPPER`).
- **Contar columnas mal**: con `UNION SELECT NULL` de más o de menos salta
  error del motor; hay que probar 1..12.
- **Confundir error de columnas con inyección**: el error de «distinto número
  de columnas» también es señal de UNION posible; no es la confirmación.
- **Comentar mal**: en MySQL `--` exige un espacio detrás (`-- -`); en SQLite
  `--` vale; usar `-- -` funciona en casi todos.
- **`LIMIT` dentro del agregado**: `SELECT GROUP_CONCAT(...) FROM t LIMIT 100`
  limita el resultado (1 fila), no las filas agregadas. Hay que meter el
  `LIMIT` en una subconsulta (`FROM (SELECT ... LIMIT 100) AS sub`).
- **SQLite no tiene `information_schema`** → `sqlite_master` y `PRAGMA`.
- **MySQL sin `CONCAT_WS`** en columnas con NULL: se pierden campos; usar
  `COALESCE`.
- **Probar en sitios sin permiso** → ilegal; usar el lab/DVWA/sqli-labs.
- **No guardar el almacén** o no crearlo en la primera ejecución (requisito).
