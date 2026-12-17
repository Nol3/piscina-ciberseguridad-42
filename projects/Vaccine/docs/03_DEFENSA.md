# Vaccine — guion de defensa

## 1. Demo en 2 comandos

```bash
cd projects/Vaccine
make test        # 13/13 unitarios
make lab-test    # 13/13 con SQLite + MySQL/MariaDB reales en Docker
```

Manual:

```bash
docker compose up -d --build
docker compose run --rm --no-deps scanner \
  ./vaccine -o /tmp/r.json "http://sqlite-lab:8000/item?id=1"
docker compose run --rm --no-deps scanner \
  ./vaccine -o /tmp/r.json -X POST "http://mysql-lab:8000/"
docker compose run --rm --no-deps scanner \
  ./vaccine "http://sqlite-lab:8000/safe?name=alice"
docker compose down
```

Enseña el JSON (`cat /tmp/r.json`) y el informe de pantalla: parámetro,
payloads, técnicas, motor, bases, tablas, columnas y filas.

## 2. Matriz requisito → prueba

| El evaluador pide… | Tú haces… | Qué se ve |
|---|---|---|
| `./vaccine URL` | GET al sqlite-lab | `INYECTABLE — parámetro: id` |
| `-X POST` | POST al mysql-lab desde la página del formulario | detecta el `<form>` y lo envía |
| `-o` | `-o /tmp/r.json` | el JSON se escribe ahí |
| `-o` por defecto | ejecutar en un dir vacío | aparece `vaccine_data.json` |
| ≥2 técnicas | informe | `error, boolean, union` (y `time` en MySQL) |
| ≥2 motores | `engine` | `sqlite` / `mysql` (+ PG/MSSQL/Oracle en el código) |
| parámetro + payload | JSON `parameter`, `payloads` | p. ej. `1'` y el UNION |
| bases, tablas, columnas | `dump.*` | `main`/`vulnlab`, `users`, `secrets`, columnas |
| dump completo | `dump.data` | filas con `alice`, `bob`, `flag{…}` |
| no falso positivo | `/safe?name=alice` | `no se ha detectado inyección` |
| bonus UA | `-A Test/1.0` | `request.user_agent` en el JSON |
| bonus motores/métodos | `engines.py` | 5 motores, 4+blind métodos |

## 3. Las tres frases de memoria

1. **Qué hace**: «dada una URL, prueba un parámetro con error, boolean, union
   y time, identifica el motor y, si hay inyección, vuelca bases, tablas,
   columnas y filas a un JSON».
2. **Cómo se usa**: «`./vaccine [-o fichero] [-X GET|POST] URL`; el GET lleva
   los parámetros en la query, el POST usa el formulario de la página».
3. **Por qué así**: «urllib y html.parser, sin librerías de SQLi; UNION con
   token en mayúsculas para no caer en el eco; dialectos por motor; el dump
   va en la columna visible envuelto en marcadores VAX[…]VAX».

## 4. Preguntas trampa

**P: ¿Qué diferencia hay entre error-based y union-based?**
R: Error-based solo necesita que el motor devuelva un error visible (la firma
delata el motor). UNION-based además exige que el resultado de la consulta se
refleje en la página y que el número de columnas encaje; a cambio permite
leer datos directamente.

**P: ¿Y boolean-based? ¿En qué se diferencia de blind?**
R: Boolean es una técnica **ciega**: no ves datos; comparas la respuesta de
una condición verdadera (`AND 1=1`, igual que la original) con una falsa
(`AND 1=2`, distinta). Blind es la **explotación** de ese oráculo: preguntar
bit a bit/carácter a carácter (`ASCII(SUBSTR(...)) > mid`) para extraer datos
sin verlos.

**P: ¿Por qué `-- -` como comentario y no `#`?**
R: `#` solo vale en MySQL; `-- -` (dos guiones, espacio, guion) funciona en
MySQL, SQLite, PostgreSQL, MSSQL y Oracle. En MySQL `--` exige un espacio o
tab después; el `-` final lo garantiza.

**P: ¿Cómo sabes el número de columnas del SELECT original?**
R: Pruebas `UNION SELECT NULL` × 1..12: el primer número que no produce
error del motor es el correcto (cuando el UNION tiene el mismo número de
columnas que el SELECT de la izquierda).

**P: ¿Cómo sabes qué columna se ve en la página?**
R: En cada posición pones `UPPER('vax<hex>')` y buscas `VAX<HEX>` en la
respuesta. Si aparece, esa columna se refleja. El `UPPER` evita que el eco del
payload (que lleva el token en minúsculas) cuente como éxito.

**P: ¿Por qué usaste `UPPER`? ¿Qué pasaba antes?**
R: La página `/safe` refleja el parámetro en el HTML. Con el token normal
(`'vax…'`), el eco contenía el token y el escáner creía que había UNION
(lo detectó el test de la URL no vulnerable). Con `UPPER(...)` el eco lleva
`vax…` en minúsculas y solo el SQL ejecutado devuelve `VAX…` en mayúsculas.

**P: ¿Cómo sacas la lista de bases de datos en MySQL?**
R: `SELECT GROUP_CONCAT(schema_name) FROM information_schema.schemata` como
subconsulta escalar dentro de la columna visible del UNION, envuelta en
`CONCAT('VAX[', (…), ']VAX')`, y extraigo con regex lo que hay entre
`VAX[` y `]VAX`.

**P: ¿Y en SQLite, que no tiene information_schema?**
R: Las tablas salen de `sqlite_master` (`type='table'`); las columnas, de
parsear las sentencias `CREATE TABLE` que devuelve `GROUP_CONCAT(sql)`
(`_parse_sqlite_schema`). La «base de datos» es `main`.

**P: ¿Cómo limitas el dump?**
R: Cada tabla usa una subconsulta con `LIMIT 100` (MySQL/SQLite/PG),
`TOP 100` (MSSQL) o `FETCH FIRST 100 ROWS ONLY` (Oracle). El LIMIT tiene que
ir dentro de la subconsulta: fuera limitaría la única fila del agregado.

**P: ¿Por qué `COALESCE` en las columnas del dump?**
R: Porque `CONCAT_WS` se salta los NULL y `||` con NULL da NULL: se perderían
campos. `COALESCE(CAST(col AS TEXT),'')` (o `CONCAT_WS` de MySQL) mantiene
los `|` en su sitio.

**P: ¿Cómo funciona el blind si no hay UNION?**
R: Con el oráculo booleano guardado (`r_true`, `r_false`): primero la
longitud con `LENGTH((expr)) > mid`, y cada carácter con
`ASCII(SUBSTR((expr), i, 1)) > mid` (búsqueda binaria de 0 a 127). Es lento
pero no necesita ver datos.

**P: ¿Por qué no usas sqlmap/requests/BeautifulSoup?**
R: El subject prohíbe librerías que automaticen la inyección; `urllib` y
`html.parser` son stdlib y la lógica (detección, dialectos, dump) es propia.
Así funciona en la iMac del campus sin `pip install`.

**P: ¿Qué pasa con GET por defecto y POST?**
R: Con `-X GET` los parámetros salen de la query de la URL. Con `-X POST` la
URL es la página que contiene un `<form method="post">`: se hace un GET, se
parsea el formulario (action + inputs) y se envían esos campos como
`application/x-www-form-urlencoded`.

**P: ¿Qué guarda el fichero de almacenamiento? ¿Cuándo se crea?**
R: `vaccine_data.json` (o `-o`): un JSON con `scans[]`; cada scan incluye
URL, método, User-Agent/cabeceras, parámetro, motor, técnicas, payloads y el
dump. `load_storage` lo crea en la primera ejecución si no existe y los scans
se van acumulando.

**P: ¿Qué pasa si la URL no es vulnerable?**
R: Se guarda igualmente el scan con `injectable: false` y `techniques: []`;
el programa sale con 0. En el lab se comprueba con `/safe?name=alice`.

**P: ¿Qué es el contexto "string" vs "numeric"?**
R: Si el parámetro va entre comillas en la consulta (`WHERE id = 'X'`) hay que
cerrar la comilla: `X' AND …`. Si va sin comillas (`WHERE id = X`) se inyecta
directamente `X AND …`. El escáner prueba las dos variantes y se queda con la
que funciona.

**P: ¿Qué cubre el bonus?**
R: Más motores (5 en total: MySQL, SQLite, PostgreSQL, MSSQL, Oracle),
métodos (error, boolean, union, time + blind) y edición de cabeceras de la
petición con `-A` (User-Agent) y `-H` (cabeceras adicionales), que quedan
registradas en el JSON.
