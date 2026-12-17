"""Tests del motor: solo ~/infection, solo extensiones WannaCry, .ft no se repite."""

import os
import shutil
import stat
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ctf import engine, vault

KEY = "ClaveDePruebaDe16+"


class TestEngine(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="stockholm-home-")
        self.root = os.path.join(self.home, "infection")
        os.makedirs(os.path.join(self.root, "docs"))
        self.files = {
            "a.pdf": b"%PDF-1.4 contenido importante",
            "docs/b.docx": b"documento de word " * 20,
            "docs/c.jpg": os.urandom(257),
            "empty.sql": b"",
            "notas.md": b"no tocado (extension no afectada)",
            "ya.pdf.ft": b"fichero ya .ft que no debe re-cifrarse",
        }
        for rel, data in self.files.items():
            with open(os.path.join(self.root, rel), "wb") as fh:
                fh.write(data)
        os.utime(os.path.join(self.root, "a.pdf"), (1600000000, 1600000000))
        os.chmod(os.path.join(self.root, "a.pdf"), 0o640)
        self.outside = os.path.join(self.home, "outside.pdf")
        with open(self.outside, "wb") as fh:
            fh.write(b"fuera de infection")

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def read(self, rel):
        with open(os.path.join(self.root, rel), "rb") as fh:
            return fh.read()

    def exists(self, rel):
        return os.path.exists(os.path.join(self.root, rel))

    def test_infect_only_touches_affected_files(self):
        report = engine.infect(self.root, KEY)
        self.assertEqual(sorted(report.done), ["a.pdf", "docs/b.docx", "docs/c.jpg", "empty.sql"])
        self.assertEqual(report.failed, [])
        for rel in ["a.pdf", "docs/b.docx", "docs/c.jpg", "empty.sql"]:
            self.assertTrue(self.exists(rel + ".ft"), rel)
            self.assertFalse(self.exists(rel), rel)
            self.assertNotEqual(self.read(rel + ".ft"), self.files[rel])
            self.assertEqual(self.read(rel + ".ft")[:4], vault.MAGIC)
        self.assertEqual(self.read("notas.md"), self.files["notas.md"])
        self.assertEqual(self.read("ya.pdf.ft"), self.files["ya.pdf.ft"])
        with open(self.outside, "rb") as fh:
            self.assertEqual(fh.read(), b"fuera de infection")

    def test_reverse_restores_bytes_name_mode_and_mtime(self):
        engine.infect(self.root, KEY)
        report = engine.reverse(self.root, KEY)
        self.assertEqual(sorted(report.done), ["a.pdf", "docs/b.docx", "docs/c.jpg", "empty.sql"])
        # ya.pdf.ft no es un .ft real (es basura del fixture): se reporta y se deja.
        self.assertEqual([rel for rel, _ in report.failed], ["ya.pdf.ft"])
        for rel, data in self.files.items():
            if rel.endswith(".ft"):
                continue
            self.assertEqual(self.read(rel), data, rel)
        self.assertFalse(self.exists("a.pdf.ft"))
        st = os.stat(os.path.join(self.root, "a.pdf"))
        if os.name != "nt":                      # en Windows chmod solo toca readonly
            self.assertEqual(stat.S_IMODE(st.st_mode), 0o640)
        self.assertEqual(int(st.st_mtime), 1600000000)

    def test_wrong_key_leaves_everything_intact(self):
        engine.infect(self.root, KEY)
        before = {rel: self.read(rel + ".ft") for rel in ["a.pdf", "docs/b.docx"]}
        report = engine.reverse(self.root, "OtraClaveDe16Car+")
        self.assertEqual(report.done, [])
        self.assertEqual(len(report.failed), 5)   # 4 cifrados de verdad + ya.pdf.ft
        for rel, blob in before.items():
            self.assertEqual(self.read(rel + ".ft"), blob)
            self.assertFalse(self.exists(rel))

    def test_infect_twice_does_not_rename_again(self):
        engine.infect(self.root, KEY)
        once = self.read("a.pdf.ft")
        report = engine.infect(self.root, KEY)
        self.assertEqual(report.done, [])
        self.assertEqual(self.read("a.pdf.ft"), once)     # no se ha re-cifrado

    def test_short_key_and_missing_dir_raise(self):
        with self.assertRaises(engine.EngineError):
            engine.infect(self.root, "demasiado corta")
        with self.assertRaises(engine.EngineError):
            engine.infect(os.path.join(self.home, "no-existe"), KEY)

    def test_symlinks_are_not_followed(self):
        if not hasattr(os, "symlink"):
            self.skipTest("symlink no disponible")
        link = os.path.join(self.root, "enlace.pdf")
        try:
            os.symlink(self.outside, link)
        except (OSError, NotImplementedError):
            self.skipTest("no se pueden crear symlinks en este sistema")
        report = engine.infect(self.root, KEY)
        self.assertNotIn("enlace.pdf", report.done)
        self.assertTrue(os.path.islink(link))
        with open(self.outside, "rb") as fh:
            self.assertEqual(fh.read(), b"fuera de infection")

    def test_log_callback_lists_each_file(self):
        seen = []
        engine.infect(self.root, KEY, log=seen.append)
        self.assertEqual(sorted(seen), ["a.pdf", "docs/b.docx", "docs/c.jpg", "empty.sql"])


if __name__ == "__main__":
    unittest.main()
