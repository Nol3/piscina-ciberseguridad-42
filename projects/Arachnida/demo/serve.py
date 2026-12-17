#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sitio de demostración offline para el spider (defensa de arachnida).

    python3 demo/serve.py [--port 8000]

Levanta un sitio de cuatro niveles con los casos que un evaluador suele
probar: imágenes de los cuatro formatos, una imagen repetida, dos ficheros
con el mismo nombre en carpetas distintas, srcset, lazy-loading, una URL
sin extensión que devuelve una imagen, un .txt, un .png que en realidad es
HTML, una redirección y un enlace a otro host.

El sitio se construye en un directorio temporal a partir de tests/fixtures,
así que no hay binarios duplicados en el repositorio.
"""

import argparse
import os
import shutil
import sys
import tempfile
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.path.join(ROOT, "tests", "fixtures")

PAGES = {
    "index.html": """<!doctype html>
<html><body>
  <h1>demo / level 0</h1>
  <img src="img/a.png">
  <img src="img/a.png">                       <!-- misma URL: una descarga -->
  <img src="img/a.png?cache=1">               <!-- otra URL, misma imagen -->
  <img src="image.php?id=7">                  <!-- sin extensión: manda el Content-Type -->
  <img src="img/fake.png">                    <!-- 200 + text/html: no es imagen -->
  <img src="img/vector.svg">                  <!-- extensión no pedida -->
  <a href="level1.html">level 1</a>
  <a href="gallery.html">gallery</a>
  <a href="notes.txt">notas</a>
  <a href="http://other.invalid/">otro host</a>
  <a href="#top">ancla</a>
</body></html>""",
    "level1.html": """<!doctype html>
<html><body>
  <h1>demo / level 1</h1>
  <img src="img/b.jpg">
  <a href="level2.html">level 2</a>
  <a href="../">arriba</a>
</body></html>""",
    "level2.html": """<!doctype html>
<html><body>
  <h1>demo / level 2</h1>
  <img src="img/c.gif">
  <a href="level3.html">level 3</a>
</body></html>""",
    "level3.html": """<!doctype html>
<html><body>
  <h1>demo / level 3 (el default -l 5 llega hasta aquí)</h1>
  <img src="img/d.bmp">
</body></html>""",
    "gallery.html": """<!doctype html>
<html><body>
  <h1>trampas de parseo</h1>
  <img src="img/a.png" srcset="img/a.png 1x, img/e.jpeg 2x">
  <img data-src="img/b.jpg" alt="lazy loading">
  <img src="a/logo.png">
  <img src="b/logo.png">                       <!-- mismo basename, otro contenido -->
  <img src="img/UPPER.JPG">
</body></html>""",
    "notes.txt": "esto no es una imagen\n",
    "img/a.png": None,
    "img/b.jpg": None,
    "img/c.gif": None,
    "img/d.bmp": None,
    "img/e.jpeg": None,
    "img/fake.png": "<html><body>error page served with status 200</body></html>",
    "img/vector.svg": "<svg xmlns='http://www.w3.org/2000/svg' width='1' height='1'/>",
    "a/logo.png": None,
    "b/logo.png": None,
    "img/UPPER.JPG": None,
}

COPIES = {
    "img/a.png": "textured.png",
    "img/b.jpg": "photo.jpg",
    "img/c.gif": "animated.gif",
    "img/d.bmp": "picture.bmp",
    "img/e.jpeg": "plain.jpg",
    "a/logo.png": "textured.png",
    "b/logo.png": "plain.jpg",
    "img/UPPER.JPG": "photo.jpg",
}


class DemoHandler(SimpleHTTPRequestHandler):
    """Static files plus three dynamic endpoints that a plain server can't do."""

    def log_message(self, fmt, *args):
        sys.stderr.write("[demo] {}\n".format(fmt % args))

    def guess_type(self, path):
        if str(path).endswith("fake.png"):
            return "text/html"
        return SimpleHTTPRequestHandler.guess_type(self, path)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/image.php":
            # A PNG behind a URL with no image extension.
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            data = open(os.path.join(FIXTURES, "textured.png"), "rb").read()
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        if path == "/redirect":
            self.send_response(302)
            self.send_header("Location", "/level1.html")
            self.end_headers()
            return
        return SimpleHTTPRequestHandler.do_GET(self)


def build_site(root):
    for name, content in PAGES.items():
        target = os.path.join(root, name)
        os.makedirs(os.path.dirname(target) or root, exist_ok=True)
        if content is None:
            shutil.copy(os.path.join(FIXTURES, COPIES[name]), target)
        else:
            with open(target, "w", encoding="utf-8") as handle:
                handle.write(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    site = tempfile.mkdtemp(prefix="arachnida-demo-")
    build_site(site)
    handler = partial(DemoHandler, directory=site)
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    url = "http://127.0.0.1:{}".format(httpd.server_address[1])
    print("demo site : {}".format(site))
    print("listening : {}".format(url))
    print("stop      : Ctrl+C")
    print()
    print("En otra terminal:")
    print("  ./spider -p /tmp/demo0 {}/".format(url))
    print("  ./spider -r -l 1 -p /tmp/demo1 {}/".format(url))
    print("  ./spider -r -l 2 -p /tmp/demo2 {}/".format(url))
    print("  ./spider -r -p /tmp/demo5 {}/".format(url))
    print("  ./scorpion /tmp/demo2/*")
    sys.stdout.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")
    finally:
        httpd.server_close()
        shutil.rmtree(site, ignore_errors=True)


if __name__ == "__main__":
    main()
