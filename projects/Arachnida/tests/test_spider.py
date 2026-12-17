#!/usr/bin/env python3
"""Tests del spider: servidor HTTP local con un sitio de profundidad conocida."""

import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPIDER = os.path.join(ROOT, "spider")
FIXTURES = os.path.join(ROOT, "tests", "fixtures")


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def guess_type(self, path):
        # a server that lies: HTML served under a .png URL
        if str(path).endswith("fake.png"):
            return "text/html"
        return SimpleHTTPRequestHandler.guess_type(self, path)


def build_site(root):
    """index -> p1 -> ... -> p6, una imagen por página, más trampas."""
    os.makedirs(os.path.join(root, "img"), exist_ok=True)
    for name in ("a.png", "b.jpg", "c.gif", "d.bmp", "e.jpeg", "f.png", "g.png", "evil.png"):
        shutil.copy(os.path.join(FIXTURES, {"a.png": "textured.png", "b.jpg": "photo.jpg",
                                            "c.gif": "animated.gif", "d.bmp": "picture.bmp",
                                            "e.jpeg": "plain.jpg", "f.png": "textured.png",
                                            "g.png": "textured.png", "evil.png": "textured.png"}[name]),
                    os.path.join(root, "img", name))

    pages = {
        "index.html": """
            <html><body>
              <img src="img/a.png">
              <img src="img/a.png">                 <!-- duplicada: una sola descarga -->
              <img src="img/a.png?cache=1">         <!-- misma imagen, otra URL -->
              <img src="notes.txt">                 <!-- no es imagen -->
              <img src="img/fake.png">              <!-- HTML servido como .png -->
              <a href="p1.html">one</a>
              <a href="http://localhost:PORT/external.html">otro host</a>
              <a href="mailto:a@b.c">mail</a>
              <a href="#anchor">anchor</a>
            </body></html>""",
        "p1.html": """<html><body><img src="/img/b.jpg"><a href="p2.html">two</a></body></html>""",
        "p2.html": """<html><body><img src="../img/c.gif"><a href="p3.html">three</a></body></html>""",
        "p3.html": """<html><body><img src="/img/d.bmp"><a href="p4.html">four</a></body></html>""",
        "p4.html": """<html><body><img src="/img/e.jpeg"><a href="p5.html">five</a></body></html>""",
        "p5.html": """<html><body><img src="/img/f.png"><a href="p6.html">six</a></body></html>""",
        "p6.html": """<html><body><img src="/img/g.png"></body></html>""",
        "external.html": """<html><body><img src="/img/evil.png"></body></html>""",
        "notes.txt": "no soy una imagen",
        "img/fake.png": "<html><body>404 but with status 200</body></html>",
    }
    for name, html in pages.items():
        with open(os.path.join(root, name), "w", encoding="utf-8") as handle:
            handle.write(html)


def run_spider(*args, **kwargs):
    cwd = kwargs.pop("cwd")
    return subprocess.run([sys.executable, SPIDER] + list(args), cwd=cwd,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=90, text=True)


class SpiderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.site = tempfile.mkdtemp(prefix="arachnida-site-")
        build_site(cls.site)
        handler = partial(QuietHandler, directory=cls.site)
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:{}".format(cls.port)
        # sustituye el puerto real en el enlace "otro host"
        path = os.path.join(cls.site, "index.html")
        with open(path, encoding="utf-8") as handle:
            html = handle.read()
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(html.replace("PORT", str(cls.port)))

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        shutil.rmtree(cls.site, ignore_errors=True)

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="arachnida-run-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def downloaded(self, directory="./data"):
        folder = os.path.join(self.tmp, directory)
        if not os.path.isdir(folder):
            return set()
        return set(os.listdir(folder))

    def test_without_r_only_start_page(self):
        result = run_spider(self.base + "/index.html", cwd=self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        names = self.downloaded()
        self.assertIn("a.png", names)
        self.assertNotIn("b.jpg", names, "sin -r no debe seguir enlaces")

    def test_duplicates_downloaded_once(self):
        run_spider("-r", "-l", "1", self.base + "/index.html", cwd=self.tmp)
        names = self.downloaded()
        self.assertEqual(len([n for n in names if n.startswith("a")]), 2,
                         "a.png y a.png?cache=1 son dos URLs distintas: {}".format(names))

    def test_depth_1(self):
        run_spider("-r", "-l", "1", self.base + "/index.html", cwd=self.tmp)
        names = self.downloaded()
        self.assertTrue({"a.png", "b.jpg"} <= names, names)
        self.assertNotIn("c.gif", names, "profundidad 2 no pedida")

    def test_depth_2(self):
        run_spider("-r", "-l", "2", self.base + "/index.html", cwd=self.tmp)
        names = self.downloaded()
        self.assertTrue({"a.png", "b.jpg", "c.gif"} <= names, names)
        self.assertNotIn("d.bmp", names)

    def test_default_depth_is_5(self):
        run_spider("-r", self.base + "/index.html", cwd=self.tmp)
        names = self.downloaded()
        self.assertTrue({"a.png", "b.jpg", "c.gif", "d.bmp", "e.jpeg", "f.png"} <= names, names)
        self.assertNotIn("g.png", names, "g.png está en profundidad 6: el default es 5")

    def test_custom_output_path(self):
        run_spider("-r", "-l", "1", "-p", "salida/fotos", self.base + "/index.html", cwd=self.tmp)
        self.assertTrue(os.path.isdir(os.path.join(self.tmp, "salida", "fotos")))
        names = set(os.listdir(os.path.join(self.tmp, "salida", "fotos")))
        self.assertIn("a.png", names)
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "data")),
                         "no debe crear ./data/ si se pasa -p")

    def test_non_image_extension_skipped(self):
        run_spider("-r", "-l", "1", self.base + "/index.html", cwd=self.tmp)
        self.assertNotIn("notes.txt", self.downloaded())

    def test_html_disguised_as_png_is_rejected(self):
        run_spider("-r", "-l", "1", self.base + "/index.html", cwd=self.tmp)
        self.assertNotIn("fake.png", self.downloaded(),
                         "un 200 con HTML en una URL .png no es una imagen")

    def test_l_without_r_implies_recursion(self):
        run_spider("-l", "1", self.base + "/index.html", cwd=self.tmp)
        self.assertIn("b.jpg", self.downloaded())

    def test_other_host_not_followed(self):
        # el enlace apunta a localhost:PORT (mismo servidor, otro nombre de host)
        run_spider("-r", "-l", "3", self.base + "/index.html", cwd=self.tmp)
        names = self.downloaded()
        self.assertNotIn("evil.png", names, "no debe salir del host inicial")

    def test_404_is_reported_but_does_not_crash(self):
        result = run_spider(self.base + "/does-not-exist.html", cwd=self.tmp)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("404", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_invalid_url_rejected(self):
        result = run_spider("ftp://example.com/x", cwd=self.tmp)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("http", result.stderr.lower())


if __name__ == "__main__":
    unittest.main(verbosity=2)
