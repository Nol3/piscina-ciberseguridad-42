"""Tests de la CLI stockholm (subprocess, HOME falso)."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAM = os.path.join(ROOT, "stockholm")
KEY = "ClaveDePruebaDe16+"


class TestCli(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="stockholm-cli-")
        self.infection = os.path.join(self.home, "infection")
        os.makedirs(self.infection)
        self.env = dict(os.environ, HOME=self.home, USERPROFILE=self.home)
        self.pdf = os.path.join(self.infection, "informe.pdf")
        with open(self.pdf, "wb") as fh:
            fh.write(b"contenido del informe")

    def tearDown(self):
        shutil.rmtree(self.home, ignore_errors=True)

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, PROGRAM] + list(args),
            capture_output=True, text=True, env=self.env, timeout=60,
        )

    def test_help_and_version(self):
        r = self.run_cli("-h")
        self.assertEqual(r.returncode, 0)
        self.assertIn("Usage:", r.stdout)
        r = self.run_cli("-version")
        self.assertEqual(r.returncode, 0)
        self.assertIn("stockholm 1.0", r.stdout)

    def test_unknown_option_and_short_key(self):
        self.assertEqual(self.run_cli("-x").returncode, 2)
        r = self.run_cli("corta")
        self.assertEqual(r.returncode, 1)
        self.assertIn("at least 16", r.stderr)
        self.assertTrue(os.path.exists(self.pdf))

    def test_encrypt_then_reverse_roundtrip(self):
        r = self.run_cli(KEY)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("encrypted informe.pdf", r.stdout)
        self.assertTrue(os.path.exists(self.pdf + ".ft"))
        self.assertFalse(os.path.exists(self.pdf))
        r = self.run_cli("-r", KEY)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("restored informe.pdf", r.stdout)
        with open(self.pdf, "rb") as fh:
            self.assertEqual(fh.read(), b"contenido del informe")

    def test_silent_produces_no_output(self):
        r = self.run_cli("-s", KEY)
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout, "")
        self.assertEqual(r.stderr, "")
        self.assertTrue(os.path.exists(self.pdf + ".ft"))
        r = self.run_cli("-silent", "-reverse", KEY)
        self.assertEqual(r.stdout, "")
        self.assertTrue(os.path.exists(self.pdf))

    def test_wrong_reverse_key_reports_and_keeps_ft(self):
        self.run_cli(KEY)
        r = self.run_cli("-r", "OtraClaveDe16Car+")
        self.assertEqual(r.returncode, 1)
        self.assertIn("failed", r.stdout)
        self.assertTrue(os.path.exists(self.pdf + ".ft"))
        self.assertFalse(os.path.exists(self.pdf))

    def test_missing_infection_dir(self):
        shutil.rmtree(self.infection)
        r = self.run_cli(KEY)
        self.assertEqual(r.returncode, 1)
        self.assertIn("does not exist", r.stderr)


if __name__ == "__main__":
    unittest.main()
