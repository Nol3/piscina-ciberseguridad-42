#!/usr/bin/env python3
"""La ventana del bonus: que pinte el código y el QR que toca.

Se salta sola cuando no hay pantalla (SSH, contenedor sin X): la suite tiene que
poder correr en un servidor sin ventanas.
"""

import os
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ftotp import hotp

SEED = bytes.fromhex("3132333435363738393031323334353637383930313233343536373839303132")


def display_available():
    try:
        import tkinter
        root = tkinter.Tk()
        root.destroy()
        return True
    except Exception:                    # ImportError, TclError, lo que sea
        return False


@unittest.skipUnless(display_available(), "hace falta una pantalla (DISPLAY)")
class TestWindow(unittest.TestCase):
    def setUp(self):
        from ftotp import gui
        self.window = gui.OtpWindow(None)
        self.addCleanup(self.close_window)
        self.window.seed = SEED

    def close_window(self):
        try:
            self.window.destroy()
        except Exception:
            pass                     # ya estaba cerrada por el propio test

    def shown_code(self):
        return self.window.code_label.cget("text").replace(" ", "")

    def test_shows_the_current_code(self):
        self.window._tick()
        now = int(time.time()) // 30
        allowed = {hotp.hotp(SEED, now), hotp.hotp(SEED, now - 1)}
        self.assertIn(self.shown_code(), allowed)
        self.assertEqual(len(self.shown_code()), 6)

    def test_countdown_matches_the_clock(self):
        self.window._tick()
        self.assertGreaterEqual(int(self.window.progress["value"]), 0)
        self.assertLessEqual(int(self.window.progress["value"]), 30)
        self.assertIn("s left", self.window.remaining.cget("text"))

    def test_code_is_grouped_in_two_halves(self):
        self.window._tick()
        self.assertRegex(self.window.code_label.cget("text"), r"^\d{3} \d{3}$")

    def test_qr_window_renders_the_seed(self):
        self.window.show_qr()
        windows = [child for child in self.window.winfo_children()
                   if child.winfo_class() == "Toplevel"]
        self.assertEqual(len(windows), 1)
        label = windows[0].winfo_children()[0]
        self.assertGreater(label.image.width(), 100)
        self.assertEqual(label.image.width(), label.image.height())

    def test_closing_cancels_the_pending_tick(self):
        self.window._tick()
        self.window.destroy()
        self.assertIsNone(self.window._job)


if __name__ == "__main__":
    unittest.main()
