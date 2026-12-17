#!/usr/bin/env python3
"""El codificador QR: tamaños, matriz de referencia y formato PNG/SVG."""

import hashlib
import os
import struct
import sys
import unittest
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftotp import hotp, qr

SEED = bytes.fromhex("3132333435363738393031323334353637383930313233343536373839303132")

# Huella de la matriz de "HELLO" en versión 1 con la máscara 0.  Ese dibujo se
# comparó módulo a módulo con python-qrcode (las ocho máscaras, versiones 1 a
# 10) y coincide; aquí queda fijado para detectar regresiones.
GOLDEN_HELLO = "26af6f00ea417ee57ac6e345307b4deb10c0e71916f1749ce8eab417e7b70d7f"


class TestSizes(unittest.TestCase):
    def test_version_grows_with_the_payload(self):
        cases = [(14, 21), (15, 25), (32, 29), (100, 41), (213, 57)]
        for length, side in cases:
            self.assertEqual(len(qr.encode("a" * length)), side, "%d bytes" % length)

    def test_uri_fits_in_a_version_8(self):
        self.assertEqual(len(qr.encode(hotp.provisioning_uri(SEED))), 49)

    def test_too_long(self):
        with self.assertRaises(ValueError):
            qr.encode("a" * 214)

    def test_matrix_is_square_and_boolean(self):
        matrix = qr.encode("hola")
        self.assertEqual(len(matrix), len(matrix[0]))
        self.assertTrue(all(isinstance(v, bool) for row in matrix for v in row))


class TestMatrix(unittest.TestCase):
    def test_golden_matrix(self):
        matrix = qr.encode("HELLO", mask=0)
        flat = "".join("1" if module else "0" for row in matrix for module in row)
        self.assertEqual(hashlib.sha256(flat.encode()).hexdigest(), GOLDEN_HELLO)

    def test_masks_change_the_drawing(self):
        drawings = {bytes(v for row in qr.encode("piscine", mask=m) for v in row)
                    for m in range(8)}
        self.assertEqual(len(drawings), 8)

    def test_finder_patterns_are_where_they_belong(self):
        matrix = qr.encode("HELLO")
        for x0, y0 in ((0, 0), (14, 0), (0, 14)):
            self.assertTrue(matrix[y0][x0])
            self.assertTrue(matrix[y0 + 6][x0 + 6])
            self.assertFalse(matrix[y0 + 1][x0 + 1])
            self.assertTrue(matrix[y0 + 3][x0 + 3])

    def test_timing_pattern_alternates(self):
        matrix = qr.encode("HELLO")
        for i in range(8, 13):
            self.assertEqual(matrix[6][i], i % 2 == 0)


class TestPng(unittest.TestCase):
    def test_signature_and_header(self):
        data = qr.png_bytes("HELLO", scale=4, border=2)
        self.assertEqual(data[:8], b"\x89PNG\r\n\x1a\n")
        width, height = struct.unpack(">II", data[16:24])
        self.assertEqual(width, (21 + 4) * 4)
        self.assertEqual(height, width)
        self.assertEqual(data[24], 8)          # 8 bits por píxel
        self.assertEqual(data[25], 0)          # escala de grises

    def test_pixels_are_black_or_white(self):
        data = qr.png_bytes("HELLO", scale=2, border=1)
        start = data.index(b"IDAT") + 4
        end = data.index(b"IEND") - 8
        rows = zlib.decompress(data[start:end])
        width = (21 + 2) * 2
        self.assertEqual(len(rows), width * (width + 1))
        for y in range(width):
            row = rows[y * (width + 1):(y + 1) * (width + 1)]
            self.assertEqual(row[0], 0)                      # filtro None
            self.assertTrue(set(row[1:]) <= {0, 255}, row[1:])

    def test_write_png(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "code.png")
            qr.write_png(path, "HELLO")
            self.assertGreater(os.path.getsize(path), 100)


class TestTextFormats(unittest.TestCase):
    def test_svg_has_one_rect_per_dark_module(self):
        matrix = qr.encode("HELLO")
        dark = sum(1 for row in matrix for module in row if module)
        svg = qr.to_svg("HELLO", scale=1, border=0)
        self.assertEqual(svg.count("<rect"), dark + 1)        # +1 el fondo

    def test_ascii_is_square_with_border(self):
        matrix = qr.encode("HELLO")
        lines = qr.to_ascii("HELLO", border=2).splitlines()
        self.assertEqual(len(lines), len(matrix) + 4)
        self.assertEqual(set(lines[0]), {" "})
        self.assertEqual(len(lines[-1]), len(matrix) * 2 + 8)


if __name__ == "__main__":
    unittest.main()
