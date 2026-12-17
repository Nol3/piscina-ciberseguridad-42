#!/usr/bin/env python3
"""El fichero cifrado: ida y vuelta, manipulación y permisos."""

import os
import stat
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftotp import vault

PASSPHRASE = "correct horse battery staple"
SEED = bytes(range(32))


class TestRoundtrip(unittest.TestCase):
    def test_encrypt_then_decrypt(self):
        blob = vault.encrypt(SEED, PASSPHRASE)
        self.assertEqual(vault.decrypt(blob, PASSPHRASE), SEED)

    def test_salt_and_nonce_change_every_time(self):
        first = vault.encrypt(SEED, PASSPHRASE)
        second = vault.encrypt(SEED, PASSPHRASE)
        self.assertNotEqual(first, second)
        self.assertNotEqual(first[8:24], second[8:24])      # sal
        self.assertNotEqual(first[24:36], second[24:36])    # nonce

    def test_two_passphrases_give_different_files(self):
        first = vault.encrypt(SEED, "uno")
        second = vault.encrypt(SEED, "otro")
        self.assertNotEqual(first[36:], second[36:])

    def test_empty_seed(self):
        self.assertEqual(vault.decrypt(vault.encrypt(b"", PASSPHRASE), PASSPHRASE), b"")

    def test_long_seed(self):
        seed = bytes(range(64))
        self.assertEqual(vault.decrypt(vault.encrypt(seed, PASSPHRASE), PASSPHRASE), seed)


class TestRejection(unittest.TestCase):
    def test_wrong_passphrase(self):
        blob = vault.encrypt(SEED, PASSPHRASE)
        with self.assertRaises(vault.VaultError):
            vault.decrypt(blob, "otra cosa")

    def test_empty_passphrase(self):
        with self.assertRaises(vault.VaultError):
            vault.encrypt(SEED, "")
        with self.assertRaises(vault.VaultError):
            vault.decrypt(vault.encrypt(SEED, PASSPHRASE), "")

    def test_truncated(self):
        blob = vault.encrypt(SEED, PASSPHRASE)
        with self.assertRaises(vault.VaultError):
            vault.decrypt(blob[:40], PASSPHRASE)

    def test_bad_magic(self):
        blob = bytearray(vault.encrypt(SEED, PASSPHRASE))
        blob[0] = ord("X")
        with self.assertRaises(vault.VaultError):
            vault.decrypt(bytes(blob), PASSPHRASE)

    def test_unsupported_version(self):
        blob = bytearray(vault.encrypt(SEED, PASSPHRASE))
        blob[4] = 99
        with self.assertRaises(vault.VaultError):
            vault.decrypt(bytes(blob), PASSPHRASE)

    def test_unsupported_kdf(self):
        blob = bytearray(vault.encrypt(SEED, PASSPHRASE))
        blob[5] = 7
        with self.assertRaises(vault.VaultError):
            vault.decrypt(bytes(blob), PASSPHRASE)

    def test_any_flipped_byte_is_detected(self):
        blob = bytearray(vault.encrypt(SEED, PASSPHRASE))
        # una posición de cada zona: sal, nonce, ciphertext, etiqueta
        for position in (10, 20, 40, len(blob) - 1):
            damaged = bytearray(blob)
            damaged[position] ^= 0x01
            with self.assertRaises(vault.VaultError, msg="byte %d" % position):
                vault.decrypt(bytes(damaged), PASSPHRASE)

    def test_header_layout(self):
        blob = vault.encrypt(SEED, PASSPHRASE)
        magic, version, kdf, reserved = struct.unpack(">4sBBH", blob[:8])
        self.assertEqual(magic, b"FOTP")
        self.assertEqual(version, 1)
        self.assertEqual(kdf, 1)
        self.assertEqual(reserved, 0)
        self.assertEqual(len(blob), 36 + len(SEED) + 32)


class TestNoPlaintext(unittest.TestCase):
    def test_seed_is_not_in_the_file(self):
        blob = vault.encrypt(SEED, PASSPHRASE)
        self.assertNotIn(SEED, blob)
        self.assertNotIn(SEED.hex().encode(), blob)
        self.assertNotIn(SEED.hex().upper().encode(), blob)

    def test_passphrase_is_not_in_the_file(self):
        blob = vault.encrypt(SEED, PASSPHRASE)
        self.assertNotIn(PASSPHRASE.encode(), blob)


class TestFiles(unittest.TestCase):
    def test_write_and_read(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ft_otp.key")
            blob = vault.encrypt(SEED, PASSPHRASE)
            vault.write(path, blob)
            self.assertEqual(vault.read(path), blob)

    @unittest.skipUnless(os.name == "posix", "los permisos POSIX no existen en Windows")
    def test_mode_is_0600(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ft_otp.key")
            vault.write(path, vault.encrypt(SEED, PASSPHRASE))
            mode = stat.S_IMODE(os.stat(path).st_mode)
            self.assertEqual(mode, 0o600, oct(mode))

    def test_write_replaces_old_content(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "ft_otp.key")
            vault.write(path, b"basura")
            blob = vault.encrypt(SEED, PASSPHRASE)
            vault.write(path, blob)
            self.assertEqual(vault.read(path), blob)


if __name__ == "__main__":
    unittest.main()
