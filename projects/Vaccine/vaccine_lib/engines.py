"""Firmas de error, comentarios y expresiones SQL por motor de base de datos."""

import re

ENGINES = ("mysql", "sqlite", "postgres", "mssql", "oracle")

# Patrones que delatan el motor en un mensaje de error (sin distinguir caja).
ERROR_PATTERNS = {
    "mysql": [
        r"you have an error in your sql syntax",
        r"\b1064\b",
        r"mysql_fetch|mysqli_|mysql_num_rows",
        r"the used SELECT statements have a different number of columns",
        r"\bMariaDB\b",
    ],
    "sqlite": [
        r"sqlite3\.operationalerror",
        r"sqlite_error",
        r"unrecognized token",
        r"no such column",
        r"no such table",
        r"sqlite.*syntax error",
    ],
    "postgres": [
        r"PG::SyntaxError",
        r"syntax error at or near",
        r"psql:.*ERROR",
        r"ERROR:\s+syntax error",
        r"unterminated quoted string",
        r"each UNION query must have the same number of columns",
    ],
    "mssql": [
        r"unclosed quotation mark",
        r"System\.Data\.SqlClient",
        r"Incorrect syntax near",
        r"Microsoft OLE DB.*SQL Server",
        r"SqlException",
    ],
    "oracle": [
        r"ORA-\d{5}",
        r"quoted string not properly terminated",
        r"ORA-00933",
        r"ORA-01756",
    ],
}

COMMENTS = {
    "mysql": "-- -",
    "sqlite": "--",
    "postgres": "--",
    "mssql": "--",
    "oracle": "--",
}


def detect_engine(text):
    """Devuelve el nombre del motor si el texto contiene una firma de error."""
    if not text:
        return None
    for engine in ENGINES:
        for pattern in ERROR_PATTERNS[engine]:
            if re.search(pattern, text, re.IGNORECASE | re.DOTALL):
                return engine
    return None


def concat(*parts):
    """Expresión SQL que concatena partes (devuelve un par (mysql, ansi))."""
    return list(parts)


class SQLDialect(object):
    """Piezas SQL que cambian entre motores."""

    def __init__(self, engine):
        self.engine = engine

    # -- concatenación de varias expresiones en una cadena -----------------
    def cat(self, *parts):
        if self.engine in ("mysql", "mssql"):
            return "CONCAT(%s)" % ", ".join(parts)
        return " || ".join("(%s)" % p for p in parts)

    # -- 'VAX[' || expr || ']VAX'  con marcadores --------------------------
    def marked(self, expr):
        return self.cat("'VAX['", "(%s)" % expr, "']VAX'")

    def literal(self, text):
        return "'%s'" % text.replace("'", "''")

    # -- concatenar muchas filas en una sola cadena -----------------------
    def group_concat(self, expr):
        if self.engine == "mysql":
            return "GROUP_CONCAT(%s SEPARATOR '@@')" % expr
        if self.engine == "sqlite":
            return "GROUP_CONCAT(%s, '@@')" % expr
        if self.engine == "postgres":
            return "STRING_AGG(%s, '@@')" % expr
        if self.engine == "mssql":
            return "STRING_AGG(%s, '@@')" % expr
        return "LISTAGG(%s, '@@') WITHIN GROUP (ORDER BY 1)" % expr

    # -- concatenar columnas con '|' ---------------------------------------
    def row(self, columns):
        if self.engine == "mysql":
            return "CONCAT_WS('|', %s)" % ", ".join(columns)
        if self.engine == "mssql":
            casted = ["COALESCE(CAST(%s AS NVARCHAR(MAX)), '')" % c for c in columns]
            return "CONCAT_WS('|', %s)" % ", ".join(casted)
        if self.engine == "postgres":
            casted = ["COALESCE(CAST(%s AS TEXT), '')" % c for c in columns]
            return "CONCAT_WS('|', %s)" % ", ".join(casted)
        if self.engine == "oracle":
            casted = ["COALESCE(TO_CHAR(%s), '')" % c for c in columns]
            return " || '|' || ".join("(%s)" % c for c in casted)
        # sqlite
        casted = ["COALESCE(CAST(%s AS TEXT), '')" % c for c in columns]
        return " || '|' || ".join("(%s)" % c for c in casted)

    # -- LIMIT / TOP --------------------------------------------------------
    def limit(self, n=100):
        if self.engine == "mssql":
            return "TOP %d " % n
        if self.engine == "oracle":
            return "FETCH FIRST %d ROWS ONLY " % n
        return "LIMIT %d " % n

    # -- longitud, subcadena y código ASCII (para el blind) ---------------
    def length(self, expr):
        if self.engine == "mssql":
            return "LEN((%s))" % expr
        return "LENGTH((%s))" % expr

    def substr(self, expr, pos):
        if self.engine in ("sqlite", "postgres", "oracle"):
            return "SUBSTR((%s), %d, 1)" % (expr, pos)
        return "SUBSTRING((%s), %d, 1)" % (expr, pos)

    def ascii(self, expr, pos):
        one = self.substr(expr, pos)
        if self.engine in ("sqlite", "mssql"):
            return "UNICODE(%s)" % one
        return "ASCII(%s)" % one

    # -- expresiones de volcado ---------------------------------------------
    def databases_expr(self):
        return {
            "mysql": "SELECT GROUP_CONCAT(schema_name) FROM information_schema.schemata",
            "sqlite": "SELECT 'main'",
            "postgres": "SELECT STRING_AGG(datname, '@@') FROM pg_database",
            "mssql": "SELECT STRING_AGG(name, '@@') FROM sys.databases",
            "oracle": "SELECT LISTAGG(owner, '@@') WITHIN GROUP (ORDER BY owner) "
                      "FROM (SELECT DISTINCT owner FROM all_tables)",
        }[self.engine]

    def tables_expr(self):
        if self.engine == "mysql":
            return ("SELECT GROUP_CONCAT(table_name SEPARATOR '@@') "
                    "FROM information_schema.tables WHERE table_schema = DATABASE()")
        if self.engine == "sqlite":
            return ("SELECT GROUP_CONCAT(name, '@@') FROM sqlite_master "
                    "WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        if self.engine == "postgres":
            return ("SELECT STRING_AGG(table_name, '@@') FROM information_schema.tables "
                    "WHERE table_schema = 'public'")
        if self.engine == "mssql":
            return "SELECT STRING_AGG(table_name, '@@') FROM information_schema.tables"
        return ("SELECT LISTAGG(table_name, '@@') WITHIN GROUP (ORDER BY table_name) "
                "FROM (SELECT DISTINCT table_name FROM all_tables)")

    def columns_expr(self):
        if self.engine == "mysql":
            return ("SELECT GROUP_CONCAT(CONCAT(table_name, ':', column_name) "
                    "SEPARATOR '@@') FROM information_schema.columns "
                    "WHERE table_schema = DATABASE()")
        if self.engine == "sqlite":
            return ("SELECT GROUP_CONCAT(sql, '@@') FROM sqlite_master "
                    "WHERE type='table' AND name NOT LIKE 'sqlite_%'")
        if self.engine == "postgres":
            return ("SELECT STRING_AGG(table_name || ':' || column_name, '@@') "
                    "FROM information_schema.columns WHERE table_schema = 'public'")
        if self.engine == "mssql":
            return ("SELECT STRING_AGG(table_name + ':' + column_name, '@@') "
                    "FROM information_schema.columns")
        return ("SELECT LISTAGG(table_name || ':' || column_name, '@@') "
                "WITHIN GROUP (ORDER BY table_name) FROM all_tab_columns")
