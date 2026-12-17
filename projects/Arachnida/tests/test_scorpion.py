#!/usr/bin/env python3
"""Tests del scorpion: valores EXIF conocidos, robustez y bonus de borrado."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORPION = os.path.join(ROOT, "scorpion")
FIXTURES = os.path.join(ROOT, "tests", "fixtures")


def run_scorpion(*args):
    return subprocess.run([sys.executable, SCORPION] + list(args),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          timeout=60, text=True)


def jpeg_scan_tail(path):
    """Bytes from the SOS marker to EOF: the entropy-coded pixels."""
    with open(path, "rb") as handle:
        data = handle.read()
    start = data.find(b"\xff\xda")
    if start < 0:
        raise AssertionError("no SOS marker in {}".format(path))
    return data[start:]


class ScorpionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="arachnida-scorpion-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def copy(self, name):
        target = os.path.join(self.tmp, name)
        shutil.copy(os.path.join(FIXTURES, name), target)
        return target

    def test_jpeg_exif_values(self):
        result = run_scorpion(os.path.join(FIXTURES, "photo.jpg"))
        self.assertEqual(result.returncode, 0, result.stderr)
        out = result.stdout
        for expected in ("42 School", "PiscineCam 2000", "f/2.8", "1/125 s",
                         "ISOSpeedRatings", "200", "50 mm", "sRGB",
                         "2026:11:21 10:30:00", "Alejandro"):
            self.assertIn(expected, out, "falta {!r} en la salida".format(expected))

    def test_jpeg_dimensions_and_gps(self):
        out = run_scorpion(os.path.join(FIXTURES, "photo.jpg")).stdout
        self.assertIn("640 x 480", out)
        self.assertIn("36.722500", out)
        self.assertIn("-4.420000", out, "la longitud Oeste debe salir negativa")

    def test_jpeg_without_exif_is_not_an_error(self):
        result = run_scorpion(os.path.join(FIXTURES, "plain.jpg"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("EXIF", result.stdout)
        self.assertIn("320 x 240", result.stdout)

    def test_png_text_and_time(self):
        out = run_scorpion(os.path.join(FIXTURES, "textured.png")).stdout
        self.assertIn("PNG", out)
        self.assertIn("200 x 150", out)
        self.assertIn("arachnida-fixtures 1.0", out)
        self.assertIn("2026-11-21 10:30:00 UTC", out)

    def test_gif_comment(self):
        out = run_scorpion(os.path.join(FIXTURES, "animated.gif")).stdout
        self.assertIn("arachnida gif comment", out)
        self.assertIn("120 x 90", out)

    def test_gif_comment_after_image_data(self):
        """El parser no debe parar en el terminador del primer comentario."""
        with open(os.path.join(FIXTURES, "animated.gif"), "rb") as handle:
            data = handle.read()
        path = os.path.join(self.tmp, "late_comment.gif")
        with open(path, "wb") as handle:
            handle.write(data[:-1] + b"\x21\xFE\x05hello\x00" + data[-1:])
        result = run_scorpion(path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("hello", result.stdout)

    def test_bmp_header(self):
        out = run_scorpion(os.path.join(FIXTURES, "picture.bmp")).stdout
        self.assertIn("64 x 48", out)
        self.assertIn("24 bpp", out)

    def test_truncated_file_does_not_crash(self):
        result = run_scorpion(os.path.join(FIXTURES, "truncated.jpg"))
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("Traceback", result.stderr)

    def test_several_files_at_once(self):
        names = ["photo.jpg", "textured.png", "animated.gif"]
        result = run_scorpion(*[os.path.join(FIXTURES, n) for n in names])
        self.assertEqual(result.returncode, 0, result.stderr)
        for name in names:
            self.assertIn(name, result.stdout)

    def test_missing_file_reports_and_continues(self):
        result = run_scorpion(os.path.join(self.tmp, "nope.jpg"),
                             os.path.join(FIXTURES, "photo.jpg"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no such file", result.stderr)
        self.assertIn("42 School", result.stdout, "el segundo fichero debe procesarse")

    def test_unsupported_extension(self):
        path = os.path.join(self.tmp, "notes.txt")
        with open(path, "w") as handle:
            handle.write("hola")
        result = run_scorpion(path)
        self.assertNotEqual(result.returncode, 0)

    def test_bonus_strip_jpeg(self):
        path = self.copy("photo.jpg")
        before = os.path.getsize(path)
        result = run_scorpion("-d", path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.exists(path + ".bak"))
        self.assertLess(os.path.getsize(path), before)
        after = run_scorpion(path)
        self.assertIn("EXIF        : none", after.stdout)
        self.assertIn("640 x 480", after.stdout, "la imagen debe seguir siendo válida")
        # el .bak conserva los metadatos originales
        self.assertIn("42 School", run_scorpion(path + ".bak").stdout)

    def test_bonus_strip_jpeg_keeps_pixel_data(self):
        """Quitar EXIF no puede tocar el flujo entrópico: de SOS al final, igual."""
        path = self.copy("photo.jpg")
        original_tail = jpeg_scan_tail(path)
        self.assertEqual(run_scorpion("-d", path).returncode, 0)
        self.assertEqual(jpeg_scan_tail(path), original_tail,
                         "los bytes de imagen (SOS..EOF) han cambiado")

    def test_bonus_strip_png(self):
        path = self.copy("textured.png")
        before = os.path.getsize(path)
        self.assertEqual(run_scorpion("-d", path).returncode, 0)
        self.assertLess(os.path.getsize(path), before)
        self.assertNotIn("arachnida-fixtures", run_scorpion(path).stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
