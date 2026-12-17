"""Tests del núcleo ChaCha20 contra los vectores del RFC 8439."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ctf import chacha20


class TestChaCha20RFC8439(unittest.TestCase):
    def test_block_vector_section_2_3_2(self):
        # RFC 8439 §2.3.2: clave 00..1f, counter 1, nonce 000000090000004a00000000
        key = bytes(range(32))
        nonce = bytes.fromhex("000000090000004a00000000")
        expected = bytes.fromhex(
            "10f1e7e4d13b5915500fdd1fa32071c4"
            "c7d1f4c733c068030422aa9ac3d46c4e"
            "d2826446079faa0914c2d705d98b02a2"
            "b5129cd1de164eb9cbd083e8a2503c4e"
        )
        self.assertEqual(chacha20.block(key, 1, nonce), expected)

    def test_encrypt_vector_section_2_4_2(self):
        # RFC 8439 §2.4.2
        key = bytes(range(32))
        nonce = bytes.fromhex("000000000000004a00000000")
        plaintext = (
            b"Ladies and Gentlemen of the class of '99: If I could offer you "
            b"only one tip for the future, sunscreen would be it."
        )
        expected = bytes.fromhex(
            "6e2e359a2568f98041ba0728dd0d6981"
            "e97e7aec1d4360c20a27afccfd9fae0b"
            "f91b65c5524733ab8f593dabcd62b357"
            "1639d624e65152ab8f530c359f0861d8"
            "07ca0dbf500d6a6156a38e088a22b65e"
            "52bc514d16ccf806818ce91ab7793736"
            "5af90bbf74a35be6b40b8eedf2785e42"
            "874d"
        )
        self.assertEqual(chacha20.chacha20_xor(key, nonce, plaintext, counter=1), expected)

    def test_roundtrip_and_stream_continuity(self):
        key = os.urandom(32)
        nonce = os.urandom(12)
        data = os.urandom(300)                       # varios bloques (64 B)
        encrypted = chacha20.chacha20_xor(key, nonce, data)
        self.assertNotEqual(encrypted, data)
        self.assertEqual(chacha20.chacha20_xor(key, nonce, encrypted), data)
        # cifrar en dos trozos equivale a cifrar de una vez solo si se ajusta
        # el contador; el bloque 1 no debe coincidir con el 2.
        self.assertNotEqual(chacha20.block(key, 1, nonce), chacha20.block(key, 2, nonce))

    def test_rejects_bad_sizes(self):
        with self.assertRaises(ValueError):
            chacha20.block(b"short", 0, b"\0" * 12)
        with self.assertRaises(ValueError):
            chacha20.block(b"\0" * 32, 0, b"short")
        with self.assertRaises(ValueError):
            chacha20.block(b"\0" * 32, -1, b"\0" * 12)


if __name__ == "__main__":
    unittest.main()
