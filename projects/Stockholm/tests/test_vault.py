"""Tests del formato de fichero cifrado (vault)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ctf import vault


KEY = "ClaveDePruebaDe16+"


class TestVault(unittest.TestCase):
    def test_roundtrip(self):
        data = b"hola mundo" * 100
        blob = vault.encrypt_bytes(data, KEY, 1700000000, 0o644)
        self.assertEqual(blob[:4], vault.MAGIC)
        self.assertNotIn(b"hola mundo", blob)
        plain, mtime, mode = vault.decrypt_bytes(blob, KEY)
        self.assertEqual(plain, data)
        self.assertEqual(mtime, 1700000000)
        self.assertEqual(mode, 0o644)

    def test_empty_file_roundtrip(self):
        blob = vault.encrypt_bytes(b"", KEY, 0, 0o600)
        plain, _, _ = vault.decrypt_bytes(blob, KEY)
        self.assertEqual(plain, b"")

    def test_each_file_gets_fresh_salt_and_nonce(self):
        a = vault.encrypt_bytes(b"x" * 64, KEY, 0, 0o644)
        b = vault.encrypt_bytes(b"x" * 64, KEY, 0, 0o644)
        self.assertNotEqual(a[4:20], b[4:20])           # salt distinta
        self.assertNotEqual(a[20:32], b[20:32])         # nonce distinto
        self.assertNotEqual(a[76:], b[76:])             # ciphertext distinto

    def test_wrong_key_is_rejected_without_touching_data(self):
        blob = vault.encrypt_bytes(b"secreto", KEY, 0, 0o644)
        with self.assertRaises(vault.VaultError):
            vault.decrypt_bytes(blob, "OtraClaveDe16Car+")

    def test_tampering_is_detected(self):
        blob = bytearray(vault.encrypt_bytes(b"secreto", KEY, 0, 0o644))
        blob[-1] ^= 0x01                                 # flip de un bit
        with self.assertRaises(vault.VaultError):
            vault.decrypt_bytes(bytes(blob), KEY)

    def test_bad_magic_and_short_input(self):
        with self.assertRaises(vault.VaultError):
            vault.decrypt_bytes(b"no soy un ft" * 20, KEY)
        with self.assertRaises(vault.VaultError):
            vault.decrypt_bytes(b"corto", KEY)

    def test_short_key_rejected(self):
        with self.assertRaises(vault.VaultError):
            vault.encrypt_bytes(b"x", "corta", 0, 0o644)


if __name__ == "__main__":
    unittest.main()
