# Vaccine · Piscina de Ciberseguridad 42

> **Módulo 8 de 8 · Web / SQL injection · Python 3 (solo stdlib) · 26 checks OK**
>
> - **Qué hace:** detecta SQLi (error, boolean, union, time) y vuelca bases, tablas, columnas y filas a un JSON.
> - **Stack:** Python 3 stdlib (`urllib`, `html.parser`); dialectos SQL por motor; laboratorio Docker con SQLite y MariaDB.
> - **Puntos de interés:** 5 motores, sondeo de columnas con `UNION SELECT NULL`, token `UPPER('vax…')` anti-eco, `LIMIT` dentro de la subconsulta, modo blind binario.
> - **Verificado:** 13 tests unitarios + 13 de laboratorio (SQLite GET y MySQL/MariaDB POST; URL no vulnerable sin falso positivo).

Escáner **didáctico** de inyección SQL en Python 3 (solo librería estándar).
Detecta con **error**, **boolean**, **union** y **time**, reconoce **5 motores**
(MySQL, SQLite, PostgreSQL, MSSQL, Oracle) y, si la URL es vulnerable, hace el
**volcado completo**: bases de datos, tablas, columnas y filas.

```
./vaccine [-o ARCHIVO] [-X GET|POST] URL
./vaccine -A "MiUserAgent/1.0" URL              # bonus: cambia el User-Agent
./vaccine -H "X-Forwarded-For: 127.0.0.1" URL   # bonus: cabeceras extra
```

- `-o` fichero de almacenamiento JSON (defecto `vaccine_data.json`; se crea en
  la primera ejecución y va acumulando scans).
- `-X` método: `GET` (defecto) o `POST`. En POST, la URL es la página que
  contiene el formulario; el escáner lo parsea y envía sus campos.
- `-A`, `-H`, `-t` (timeout), `-v` (verbose), `-h`, `--version`.

## Qué hace paso a paso

1. **Parámetros**: query de la URL (GET) o campos del `<form method="post">`
   de la página (POST).
2. **Error-based**: una comilla rompe la consulta; el mensaje del motor
   (firma en `vaccine_lib/engines.py`) identifica MySQL/SQLite/PostgreSQL/
   MSSQL/Oracle.
3. **Boolean-based**: compara la respuesta de `AND 1=1` (≈ original) con
   `AND 1=2` (distinta) → inyectable a ciegas.
4. **UNION-based**: cuenta columnas (`UNION SELECT NULL…`), busca una columna
   visible con un token en **mayúsculas** (`UPPER('vax…')`) — así no engaña a
   un eco del payload — y lo usa para extraer datos.
5. **Time-based**: `SLEEP(2)` / `pg_sleep(2)` / `WAITFOR DELAY` para confirmar
   a ciegas y distinguir el motor.
6. **Volcado** (`vaccine_lib/dumper.py`): bases de datos → tablas → columnas →
   filas, por UNION (o boolean-blind carácter a carácter si no hay UNION
   reflejado). En SQLite las columnas salen de `sqlite_master`.

## Laboratorio y tests

```bash
make test        # 13 tests unitarios + py_compile (sin red)
make lab-test    # laboratorio Docker: SQLite + MySQL/MariaDB reales (13 checks)
```

`make lab-test` levanta en `labnet`:

| servicio | qué es |
|---|---|
| `sqlite-lab` | app Python vulnerable con SQLite (GET y POST, tabla users y secrets) |
| `mysql-db` + `mysql-lab` | MariaDB 11 + app Python (pymysql) con el mismo esquema |
| `scanner` | ejecuta `vaccine` contra las dos apps |

Resultado verificado: **13/13 OK**:

- SQLite por GET: `error, boolean, union` → `main`, `users, secrets`,
  columnas y 3 filas de `users` + 2 de `secrets` (incluida `flag{sqlite_lab_ok}`).
- MySQL por POST (formulario parseado): `error, boolean, union, time` →
  `vulnlab`, tablas y datos (`flag{mysql_lab_ok}`).
- URL no vulnerable: `injectable=false`, sin falsos positivos (incluido el
  eco del payload).
- `vaccine_data.json` por defecto creado en la primera ejecución.
- `-A` y `-H` registrados en el JSON.
- El almacenamiento acumula scans.

## Estructura

```
vaccine                 CLI y almacenamiento JSON
vaccine_lib/http.py     urllib, construcción de URL, parser de formularios
vaccine_lib/engines.py  firmas de error + dialectos SQL por motor
vaccine_lib/scanner.py  error / boolean / union / time
vaccine_lib/dumper.py   bases, tablas, columnas y filas (union o blind)
tests/lab_sqlite.py     app SQLite vulnerable
tests/lab_mysql.py      app MySQL vulnerable (+ mysql_init.sql)
tests/run_checks.sh     13 comprobaciones dentro de Docker
tests/test_unit.py      13 tests unitarios sin red
docs/                   00_EMPEZAR_AQUI, 01_EL_SUBJECT, 02_GUIA, 03_DEFENSA, NOTAS
```

## Notas de seguridad y ética

Solo contra blancos **autorizados**: el laboratorio incluido, DVWA,
sqli-labs, bWAPP o PortSwigger Academy. Usarlo contra un sitio sin permiso es
un delito.

## Aprendizajes clave

- La inyección nace de concatenar datos con código; la defensa real es la consulta preparada con parámetros.
- Los motores se distinguen por firmas de error o por funciones propias (`SLEEP`, `pg_sleep`); boolean compara respuestas normalizadas y time mide latencia.
- UNION exige el mismo número de columnas: `UNION SELECT NULL × n` hasta que el motor deja de dar error.
- El eco del payload engaña al detector: `UPPER('vax…')` y buscar `VAX…` en mayúsculas lo evita.
- SQLite no tiene `information_schema`: tablas en `sqlite_master` y columnas parseando sus `CREATE TABLE`.


## Punto final — aprendizaje

El proyecto se cierra con [`docs/04_APRENDIZAJE.md`](docs/04_APRENDIZAJE.md):
checklist de lo que tienes que saber hacer, autoexamen de 6 preguntas y
micro-reto. La guía extendida está en [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md)
y el guion de defensa en [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md).
