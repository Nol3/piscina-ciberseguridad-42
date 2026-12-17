"""Tests unitarios de Vaccine (sin red): motores, HTTP, dialectos y CLI."""

import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from vaccine_lib import engines, http as http_mod  # noqa: E402
from vaccine_lib.dumper import Dumper  # noqa: E402
from vaccine_lib.scanner import Target, targets_from  # noqa: E402


def load_cli():
    path = os.path.join(ROOT, "vaccine")
    loader = importlib.machinery.SourceFileLoader("vaccine_cli", path)
    spec = importlib.util.spec_from_loader("vaccine_cli", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


class TestEngines(unittest.TestCase):
    def test_detect_mysql(self):
        text = "You have an error in your SQL syntax; check the manual... near '1'''"
        self.assertEqual(engines.detect_engine(text), "mysql")
        self.assertEqual(engines.detect_engine("(1064, 'You have an error in your SQL syntax')"), "mysql")
        self.assertEqual(engines.detect_engine(
            "The used SELECT statements have a different number of columns"), "mysql")

    def test_detect_sqlite_postgres_mssql_oracle(self):
        self.assertEqual(engines.detect_engine("sqlite3.OperationalError: unrecognized token: \"'1'\""), "sqlite")
        self.assertEqual(engines.detect_engine('ERROR: syntax error at or near "\'"'), "postgres")
        self.assertEqual(engines.detect_engine("Unclosed quotation mark after the character string ''."), "mssql")
        self.assertEqual(engines.detect_engine("ORA-00933: SQL command not properly ended"), "oracle")

    def test_no_false_engine(self):
        self.assertIsNone(engines.detect_engine("todo correcto, ningún error"))


class TestHttp(unittest.TestCase):
    def test_split_and_build_keep_order(self):
        base, params = http_mod.split_url("http://h/p?a=1&b=2&a=3#frag")
        self.assertEqual(base, "http://h/p")
        self.assertEqual(params, [("a", "1"), ("b", "2"), ("a", "3")])
        url = http_mod.build_url(base, [list(p) for p in params])
        self.assertEqual(url, "http://h/p?a=1&b=2&a=3")

    def test_parse_forms(self):
        html = """<html><body>
        <form method="POST" action="/login">
          <input name="user" value="bob">
          <input type="password" name="pass">
          <input type="submit" name="go" value="OK">
        </form></body></html>"""
        forms = http_mod.parse_forms(html, "http://h/page")
        self.assertEqual(len(forms), 1)
        f = forms[0]
        self.assertEqual(f["method"], "post")
        self.assertEqual(f["action"], "http://h/login")
        self.assertEqual(f["inputs"], [["user", "bob"], ["pass", ""]])

    def test_similar(self):
        a = http_mod.Response(200, b"hola  mundo", {}, 0.01, "u")
        b = http_mod.Response(200, b"hola mundo\n", {}, 0.01, "u")
        c = http_mod.Response(200, b"0 resultados", {}, 0.01, "u")
        self.assertTrue(http_mod.similar(a, b))
        self.assertFalse(http_mod.similar(a, c))

    def test_targets_get(self):
        class FakeClient(object):
            def get(self, url):
                raise AssertionError("no debe pedir la página si ya hay query")
            def send(self, *a, **k):
                raise AssertionError
        targets = targets_from("http://h/item?id=1&x=2", "GET", FakeClient())
        self.assertEqual(len(targets), 1)
        self.assertEqual(targets[0].method, "GET")
        self.assertEqual(targets[0].params, [["id", "1"], ["x", "2"]])
        self.assertEqual(targets[0].display_url(), "http://h/item?id=1&x=2")
        params = targets[0].with_value(0, "1'")
        self.assertEqual(params[0], ["id", "1'"])


class TestDialects(unittest.TestCase):
    def test_cat_and_marked(self):
        self.assertEqual(engines.SQLDialect("mysql").marked("1"),
                         "CONCAT('VAX[', (1), ']VAX')")
        self.assertTrue(engines.SQLDialect("sqlite").marked("1").startswith("('VAX[')"))

    def test_group_concat_and_row(self):
        self.assertEqual(engines.SQLDialect("mysql").group_concat("x"),
                         "GROUP_CONCAT(x SEPARATOR '@@')")
        self.assertEqual(engines.SQLDialect("sqlite").group_concat("x"),
                         "GROUP_CONCAT(x, '@@')")
        self.assertEqual(engines.SQLDialect("postgres").group_concat("x"),
                         "STRING_AGG(x, '@@')")
        self.assertIn("CONCAT_WS('|'", engines.SQLDialect("mysql").row(["a", "b"]))
        self.assertIn("|| '|' ||", engines.SQLDialect("sqlite").row(["a", "b"]))

    def test_ascii_and_length(self):
        self.assertEqual(engines.SQLDialect("sqlite").length("x"), "LENGTH((x))")
        self.assertEqual(engines.SQLDialect("sqlite").ascii("x", 2), "UNICODE(SUBSTR((x), 2, 1))")
        self.assertEqual(engines.SQLDialect("mysql").ascii("x", 2), "ASCII(SUBSTRING((x), 2, 1))")
        self.assertEqual(engines.SQLDialect("mssql").length("x"), "LEN((x))")


class TestSqliteSchemaParse(unittest.TestCase):
    def test_parse_create_tables(self):
        schema = (
            'CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT, email TEXT)'
            '@@CREATE TABLE "secrets" (id INT, label TEXT, value TEXT, '
            'FOREIGN KEY (id) REFERENCES users(id))'
            '@@CREATE TABLE t (a INT, b INT, PRIMARY KEY (a, b))'
        )
        cols = Dumper._parse_sqlite_schema(schema)
        self.assertEqual(cols["users"], ["id", "name", "email"])
        self.assertEqual(cols["secrets"], ["id", "label", "value"])
        self.assertEqual(cols["t"], ["a", "b"])


class TestCliPieces(unittest.TestCase):
    def test_parse_headers_and_storage(self):
        cli = load_cli()
        self.assertEqual(cli.parse_headers(["X-A: 1", "X-B: dos: tres"]),
                         {"X-A": "1", "X-B": "dos: tres"})
        with self.assertRaises(ValueError):
            cli.parse_headers(["sin dos puntos"])
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "sub", "data.json")
            data = cli.load_storage(path)
            self.assertTrue(os.path.exists(path))
            self.assertEqual(data["scans"], [])
            data["scans"].append({"x": 1})
            cli.save_storage(path, data)
            again = cli.load_storage(path)
            self.assertEqual(again["scans"], [{"x": 1}])
            # fichero corrupto: no revienta
            with open(path, "w") as fh:
                fh.write("{no es json")
            self.assertEqual(cli.load_storage(path)["scans"], [])

    def test_help_and_usage_through_subprocess(self):
        env = dict(os.environ, PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "vaccine"), "-h"],
                           capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 0)
        self.assertIn("usage", r.stdout.lower())
        r = subprocess.run([sys.executable, os.path.join(ROOT, "vaccine"),
                            "-X", "PUT", "http://x/"], capture_output=True,
                           text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 2)
        r = subprocess.run([sys.executable, os.path.join(ROOT, "vaccine")],
                           capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(r.returncode, 2)


if __name__ == "__main__":
    unittest.main()
