#!/usr/bin/env python3
"""Vectores de los RFC 4226/6238 y casos límite de la semilla."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ftotp import hotp

# La semilla de los apéndices de los dos RFC: los 20 bytes ASCII de
# "12345678901234567890".
RFC_KEY = b"12345678901234567890"

# Semilla del proyecto: 32 bytes (64 caracteres hexadecimales).
SEED64 = "3132333435363738393031323334353637383930313233343536373839303132"


class TestHotp(unittest.TestCase):
    def test_rfc4226_appendix_d(self):
        expected = ["755224", "287082", "359152", "969429", "338314",
                    "254676", "287922", "162583", "399871", "520489"]
        self.assertEqual([hotp.hotp(RFC_KEY, counter) for counter in range(10)],
                         expected)

    def test_rfc6238_appendix_b_sha1(self):
        cases = [
            (59, "94287082"),
            (1111111109, "07081804"),
            (1111111111, "14050471"),
            (1234567890, "89005924"),
            (2000000000, "69279037"),
            (20000000000, "65353130"),
        ]
        for moment, code in cases:
            self.assertEqual(hotp.hotp(RFC_KEY, moment // 30, digits=8), code)

    def test_leading_zeros_are_kept(self):
        # Los dos salen con ceros delante: es el fallo más común del módulo.
        self.assertEqual(hotp.hotp(RFC_KEY, 30), "026920")
        self.assertEqual(hotp.hotp(RFC_KEY, 36), "003784")

    def test_counter_uses_eight_bytes(self):
        # 2**32 no cabe en cuatro bytes; el código tiene que salir igualmente.
        self.assertEqual(len(hotp.hotp(RFC_KEY, 2 ** 32)), 6)
        self.assertEqual(len(hotp.hotp(RFC_KEY, 2 ** 63)), 6)

    def test_counter_out_of_range(self):
        with self.assertRaises(ValueError):
            hotp.hotp(RFC_KEY, -1)
        with self.assertRaises(ValueError):
            hotp.hotp(RFC_KEY, 2 ** 64)

    def test_number_of_digits(self):
        self.assertEqual(len(hotp.hotp(RFC_KEY, 0, digits=8)), 8)
        self.assertEqual(hotp.hotp(RFC_KEY, 0, digits=8), "84755224")


class TestTotp(unittest.TestCase):
    def test_totp_is_hotp_with_the_clock(self):
        for moment in (59, 1111111109, 1700000000):
            self.assertEqual(hotp.totp(RFC_KEY, at=moment),
                             hotp.hotp(RFC_KEY, moment // 30))

    def test_known_values_for_our_seed(self):
        key = hotp.load_secret(SEED64)
        self.assertEqual(hotp.totp(key, at=1111111109), "138967")
        self.assertEqual(hotp.totp(key, at=1111111111), "201283")
        self.assertEqual(hotp.totp(key, at=1111111260), "026349")

    def test_same_code_inside_one_step(self):
        key = hotp.load_secret(SEED64)
        self.assertEqual(hotp.totp(key, at=1111111110), hotp.totp(key, at=1111111139))

    def test_different_code_next_step(self):
        key = hotp.load_secret(SEED64)
        self.assertNotEqual(hotp.totp(key, at=1111111109), hotp.totp(key, at=1111111111))

    def test_step_and_start(self):
        key = hotp.load_secret(SEED64)
        self.assertEqual(hotp.totp(key, at=120, step=60), hotp.hotp(key, 2))
        self.assertEqual(hotp.totp(key, at=120, step=30, start=30), hotp.hotp(key, 3))

    def test_seconds_left(self):
        self.assertEqual(hotp.seconds_left(at=100), 20)
        self.assertEqual(hotp.seconds_left(at=90), 30)
        self.assertEqual(hotp.seconds_left(at=119), 1)


class TestLoadSecret(unittest.TestCase):
    def test_64_characters(self):
        self.assertEqual(hotp.load_secret(SEED64), bytes.fromhex(SEED64))

    def test_longer_than_64_uses_everything(self):
        long_seed = SEED64 * 2
        self.assertEqual(len(hotp.load_secret(long_seed)), 64)
        self.assertNotEqual(hotp.load_secret(long_seed), hotp.load_secret(SEED64))

    def test_uppercase(self):
        self.assertEqual(hotp.load_secret(SEED64.upper()), hotp.load_secret(SEED64))

    def test_whitespace_is_ignored(self):
        broken = "\n".join([SEED64[:32], SEED64[32:]]) + "\n"
        self.assertEqual(hotp.load_secret(broken), hotp.load_secret(SEED64))
        self.assertEqual(hotp.load_secret("  " + SEED64 + "  "), hotp.load_secret(SEED64))

    def test_too_short(self):
        with self.assertRaises(hotp.SecretError):
            hotp.load_secret(SEED64[:63])
        with self.assertRaises(hotp.SecretError):
            hotp.load_secret("")

    def test_not_hexadecimal(self):
        with self.assertRaises(hotp.SecretError):
            hotp.load_secret("z" * 64)

    def test_odd_length(self):
        with self.assertRaises(hotp.SecretError):
            hotp.load_secret(SEED64 + "a")


class TestEncoding(unittest.TestCase):
    def test_base32_has_no_padding(self):
        self.assertEqual(hotp.to_base32(RFC_KEY),
                         "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ")
        self.assertEqual(hotp.to_base32(b"\x00" * 20).find("="), -1)

    def test_provisioning_uri(self):
        uri = hotp.provisioning_uri(hotp.load_secret(SEED64))
        self.assertTrue(uri.startswith("otpauth://totp/"))
        self.assertIn("secret=GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQGEZA", uri)
        self.assertIn("digits=6", uri)
        self.assertIn("period=30", uri)
        self.assertIn("algorithm=SHA1", uri)


if __name__ == "__main__":
    unittest.main()
