#!/usr/bin/env python3
"""El contrato del subject, probado como lo hará el evaluador: por línea de comandos."""

import os
import re
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAM = os.path.join(ROOT, "ft_otp")

sys.path.insert(0, ROOT)
from ftotp import hotp

PASSPHRASE = "piscine-2026"
SEED = "3132333435363738393031323334353637383930313233343536373839303132"
SIX_DIGITS = re.compile(r"^\d{6}$")


class CliTestCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = self.folder.name
        self.key_file = os.path.join(self.path, "ft_otp.key")

    def run_cli(self, *args, passphrase=PASSPHRASE, timeout=60):
        env = dict(os.environ)
        env.pop("FT_OTP_PASSPHRASE", None)
        if passphrase is not None:
            env["FT_OTP_PASSPHRASE"] = passphrase
        return subprocess.run([sys.executable, PROGRAM] + list(args),
                              cwd=self.path, capture_output=True, text=True,
                              env=env, timeout=timeout)

    def write_key(self, text=SEED, name="key.hex"):
        path = os.path.join(self.path, name)
        with open(path, "w", newline="") as handle:
            handle.write(text)
        return name

    def seed_bytes(self, text=SEED):
        return bytes.fromhex(text)

    def code_now(self, seed, attempts=4):
        """Código TOTP evitando medir a caballo entre dos franjas de 30 s."""
        for _ in range(attempts):
            before = int(time.time())
            result = self.run_cli("-k", "ft_otp.key")
            after = int(time.time())
            if before // 30 == after // 30:
                return result, hotp.hotp(seed, before // 30)
            time.sleep(0.5)
        self.skipTest("no ha habido forma de medir dentro de una sola franja")


class TestMandatory(CliTestCase):
    def test_generate_from_file(self):
        name = self.write_key()
        result = self.run_cli("-g", name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Key was successfully saved in ft_otp.key.", result.stdout)
        self.assertTrue(os.path.isfile(self.key_file))

    def test_generate_from_bare_hex(self):
        result = self.run_cli("-g", SEED)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.isfile(self.key_file))

    def test_code_is_six_digits_and_matches_the_rfc(self):
        self.run_cli("-g", self.write_key())
        result, expected = self.code_now(self.seed_bytes())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout.strip(), SIX_DIGITS)
        self.assertEqual(result.stdout.strip(), expected)

    def test_longer_key_uses_the_whole_seed(self):
        long_seed = SEED * 2
        self.run_cli("-g", long_seed)
        result = self.run_cli("-k", "ft_otp.key", "--counter", "0")
        self.assertEqual(result.stdout.strip(), hotp.hotp(bytes.fromhex(long_seed), 0))

    def test_uppercase_and_lowercase_are_the_same_key(self):
        self.run_cli("-g", SEED.upper())
        upper = self.run_cli("-k", "ft_otp.key", "--counter", "7").stdout
        self.run_cli("-g", SEED)
        lower = self.run_cli("-k", "ft_otp.key", "--counter", "7").stdout
        self.assertEqual(upper, lower)

    def test_trailing_newline_is_ignored(self):
        self.run_cli("-g", self.write_key(SEED + "\n"))
        with_newline = self.run_cli("-k", "ft_otp.key", "--counter", "3").stdout
        self.run_cli("-g", SEED)
        without = self.run_cli("-k", "ft_otp.key", "--counter", "3").stdout
        self.assertEqual(with_newline, without)

    def test_key_can_live_somewhere_else(self):
        name = self.write_key()
        self.run_cli("-g", name)
        os.rename(self.key_file, os.path.join(self.path, "otra.key"))
        result = self.run_cli("-k", "otra.key", "--counter", "0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout.strip(), SIX_DIGITS)

    def test_hotp_counter_matches_the_algorithm(self):
        self.run_cli("-g", SEED)
        seed = bytes.fromhex(SEED)
        for counter in (0, 1, 9):
            result = self.run_cli("-k", "ft_otp.key", "--counter", str(counter))
            self.assertEqual(result.stdout.strip(), hotp.hotp(seed, counter))

    def test_key_file_does_not_contain_the_seed(self):
        self.run_cli("-g", SEED)
        with open(self.key_file, "rb") as handle:
            blob = handle.read()
        self.assertNotIn(SEED.encode(), blob)
        self.assertNotIn(bytes.fromhex(SEED), blob)


class TestErrors(CliTestCase):
    def test_short_key(self):
        result = self.run_cli("-g", SEED[:63])
        self.assertEqual(result.returncode, 1)
        self.assertIn("64", result.stderr)
        self.assertFalse(os.path.exists(self.key_file))

    def test_not_hexadecimal(self):
        result = self.run_cli("-g", "z" * 64)
        self.assertEqual(result.returncode, 1)
        self.assertFalse(os.path.exists(self.key_file))

    def test_missing_file(self):
        result = self.run_cli("-g", "no_existe.hex")
        self.assertEqual(result.returncode, 1)
        self.assertIn("neither", result.stderr)

    def test_wrong_passphrase_prints_no_code(self):
        self.run_cli("-g", SEED)
        result = self.run_cli("-k", "ft_otp.key", passphrase="otra")
        self.assertEqual(result.returncode, 1)
        self.assertNotRegex(result.stdout.strip(), SIX_DIGITS)

    def test_corrupted_key_file_prints_no_code(self):
        self.run_cli("-g", SEED)
        with open(self.key_file, "r+b") as handle:
            handle.seek(40)
            byte = handle.read(1)
            handle.seek(40)
            handle.write(bytes([byte[0] ^ 0x01]))
        result = self.run_cli("-k", "ft_otp.key")
        self.assertEqual(result.returncode, 1)
        self.assertNotRegex(result.stdout.strip(), SIX_DIGITS)

    def test_truncated_key_file(self):
        self.run_cli("-g", SEED)
        with open(self.key_file, "r+b") as handle:
            handle.truncate(30)
        result = self.run_cli("-k", "ft_otp.key")
        self.assertEqual(result.returncode, 1)

    def test_missing_key_file(self):
        result = self.run_cli("-k", "no_existe.key")
        self.assertEqual(result.returncode, 1)
        self.assertNotRegex(result.stdout.strip(), SIX_DIGITS)

    def test_no_arguments(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 1)
        self.assertIn("-g", result.stderr)

    def test_negative_counter(self):
        self.run_cli("-g", SEED)
        result = self.run_cli("-k", "ft_otp.key", "--counter", "-2")
        self.assertEqual(result.returncode, 2)      # lo rechaza argparse


class TestExtras(CliTestCase):
    def test_qr_option(self):
        self.run_cli("-g", SEED, "-q", "code.png")
        path = os.path.join(self.path, "code.png")
        self.assertTrue(os.path.isfile(path))
        with open(path, "rb") as handle:
            self.assertEqual(handle.read(8), b"\x89PNG\r\n\x1a\n")

    def test_version(self):
        result = self.run_cli("--version")
        self.assertEqual(result.returncode, 0)
        self.assertIn("1.0", result.stdout)

    def test_help(self):
        result = self.run_cli("-h")
        self.assertEqual(result.returncode, 0)
        self.assertIn("-g", result.stdout)

    def test_passphrase_file(self):
        name = self.write_key()
        with open(os.path.join(self.path, "pass.txt"), "w") as handle:
            handle.write(PASSPHRASE + "\n")
        env = dict(os.environ)
        env.pop("FT_OTP_PASSPHRASE", None)
        result = subprocess.run(
            [sys.executable, PROGRAM, "-g", name, "--passphrase-file", "pass.txt"],
            cwd=self.path, capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        result = subprocess.run(
            [sys.executable, PROGRAM, "-k", "ft_otp.key", "--passphrase-file", "pass.txt"],
            cwd=self.path, capture_output=True, text=True, env=env, timeout=60)
        self.assertRegex(result.stdout.strip(), SIX_DIGITS)

    @unittest.skipUnless(os.name == "posix", "shebang y permisos: solo en Unix")
    def test_direct_execution_uses_the_shebang(self):
        result = subprocess.run(["./ft_otp", "--version"], cwd=ROOT,
                                capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("1.0", result.stdout)


if __name__ == "__main__":
    unittest.main()
