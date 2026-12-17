#!/usr/bin/env python3
"""App web deliberadamente vulnerable (MySQL/MariaDB) para el laboratorio."""

import html
import os
import sys
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pymysql

DB = {
    "host": os.environ.get("MYSQL_HOST", "mysql-db"),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", "labpass"),
    "database": os.environ.get("MYSQL_DATABASE", "vulnlab"),
    "charset": "utf8mb4",
    "autocommit": True,
}

FORM_PAGE = """<!doctype html><html><body>
<h1>Tienda vulnerable (MySQL)</h1>
<form method="post" action="/item">
  ID del producto: <input type="text" name="id" value="1">
  <input type="submit" value="Buscar">
</form>
</body></html>"""


def connect():
    for _ in range(90):
        try:
            conn = pymysql.connect(**DB)
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM users")
                cur.fetchone()
            return conn
        except Exception as exc:           # DB aún arrancando
            print("waiting for mysql: %s" % exc, flush=True)
            time.sleep(1)
    raise SystemExit("cannot connect to mysql")


CONN = connect()


def page(title, body):
    return ("<!doctype html><html><head><meta charset='utf-8'><title>%s</title></head>"
            "<body><h1>%s</h1><pre>%s</pre></body></html>" % (title, title, body))


class Handler(BaseHTTPRequestHandler):
    server_version = "VulnLabMySQL/1.0"

    def log_message(self, *args):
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
            with CONN.cursor() as cur:
                cur.execute(query)
                rows = cur.fetchall()
        except Exception as exc:
            self._send(500, page("Error", "MySQL error: %s" % exc))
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
    print("mysql lab on :%d" % port, flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
