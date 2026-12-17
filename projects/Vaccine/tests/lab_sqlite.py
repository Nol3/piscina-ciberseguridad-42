#!/usr/bin/env python3
"""App web deliberadamente vulnerable (SQLite) para el laboratorio de Vaccine.

Rutas:
  GET  /            -> formulario POST hacia /item
  GET  /item?id=1   -> SELECT ... WHERE id = '<id>'   (inyectable)
  POST /item        -> igual, con el campo id del formulario
  GET  /safe?name=x -> página estática (no inyectable)

NO usar este código fuera del contenedor del laboratorio.
"""

import html
import sqlite3
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

LOCK = threading.Lock()
CONN = sqlite3.connect(":memory:", check_same_thread=False)
CONN.executescript(
    """
    CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT);
    INSERT INTO users VALUES
        (1, 'alice', 'alice@example.test'),
        (2, 'bob',   'bob@example.test'),
        (3, 'carol', 'carol@example.test');
    CREATE TABLE secrets (id INTEGER PRIMARY KEY, label TEXT, value TEXT);
    INSERT INTO secrets VALUES
        (1, 'flag',    'flag{sqlite_lab_ok}'),
        (2, 'api_key', 'sk-test-42');
    """
)

FORM_PAGE = """<!doctype html><html><body>
<h1>Tienda vulnerable (SQLite)</h1>
<form method="post" action="/item">
  ID del producto: <input type="text" name="id" value="1">
  <input type="submit" value="Buscar">
</form>
</body></html>"""


def page(title, body):
    return ("<!doctype html><html><head><meta charset='utf-8'><title>%s</title></head>"
            "<body><h1>%s</h1><pre>%s</pre></body></html>" % (title, title, body))


class Handler(BaseHTTPRequestHandler):
    server_version = "VulnLabSQLite/1.0"

    def log_message(self, *args):          # silencio en los tests
        pass

    def _send(self, status, body):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _item(self, raw_id):
        query = "SELECT id, name, email FROM users WHERE id = '%s'" % raw_id
        try:
            with LOCK:
                rows = CONN.execute(query).fetchall()
        except sqlite3.Error as exc:
            self._send(500, page("Error", "sqlite3.OperationalError: %s" % exc))
            return
        if not rows:
            self._send(200, page("Buscar", "0 resultados"))
            return
        lines = ["id=%s | name=%s | email=%s" % (r[0], r[1], r[2]) for r in rows]
        self._send(200, page("Buscar", "\n".join(lines)))

    def do_GET(self):
        parsed = urllib.parse.urlsplit(self.path)
        params = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
        if parsed.path in ("/", "/index.html"):
            self._send(200, FORM_PAGE)
        elif parsed.path == "/item":
            self._item(params.get("id", ["1"])[0])
        elif parsed.path == "/safe":
            name = html.escape(params.get("name", [""])[0])
            self._send(200, page("Seguro", "sin resultados para %s" % name))
        else:
            self._send(404, page("404", "no existe"))

    def do_POST(self):
        parsed = urllib.parse.urlsplit(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length).decode("utf-8", "replace")
        params = urllib.parse.parse_qs(body, keep_blank_values=True)
        if parsed.path == "/item":
            self._item(params.get("id", [""])[0])
        else:
            self._send(404, page("404", "no existe"))


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print("sqlite lab on :%d" % port)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
