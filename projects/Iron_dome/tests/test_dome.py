"""Tests de Iron Dome: entropía, /proc simulado y las tres detecciones."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dome import entropy, monitor, procs


def make_fake_proc(proc_root, pid, comm="python3", cmdline="python3 app.py", ticks=0):
    """Crea /proc/<pid>/{stat,cmdline} falsos para probar sin tocar el real."""
    folder = os.path.join(proc_root, str(pid))
    os.makedirs(folder, exist_ok=True)
    rest = ["S", "1", "1", "1", "0", "-1", "4194304", "0", "0", "0", "0",
            str(ticks), "0"]
    with open(os.path.join(folder, "stat"), "w") as fh:
        fh.write("%d (%s) %s\n" % (pid, comm, " ".join(rest)))
    with open(os.path.join(folder, "cmdline"), "wb") as fh:
        fh.write(cmdline.encode() + b"\x00")
    return folder


class TestEntropy(unittest.TestCase):
    def test_known_values(self):
        self.assertEqual(entropy.shannon_entropy(b""), 0.0)
        self.assertEqual(entropy.shannon_entropy(b"a" * 1000), 0.0)
        self.assertAlmostEqual(entropy.shannon_entropy(bytes(range(256))), 8.0, places=6)
        # dos simbolos equiprobables -> 1 bit
        self.assertAlmostEqual(entropy.shannon_entropy(b"ab" * 500), 1.0, places=6)

    def test_random_data_is_high_entropy(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "random.bin")
            with open(path, "wb") as fh:
                fh.write(os.urandom(4096))
            self.assertGreater(entropy.file_entropy(path), 7.5)

    def test_text_is_low_entropy(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "nota.txt")
            with open(path, "w") as fh:
                fh.write("hola mundo " * 200)
            self.assertLess(entropy.file_entropy(path), 5.0)


class TestProcs(unittest.TestCase):
    def test_diskstats_solo_discos_completos(self):
        lines = [
            "   8       0 sda 100 0 2048 0 0 0 0 0 0 0 0 0 0\n",
            "   8       1 sda1 100 0 999999 0 0 0 0 0 0 0 0\n",
            " 259       0 nvme0n1 5 0 100 0 0 0 0 0 0 0 0\n",
            " 259       1 nvme0n1p1 5 0 777777 0 0 0 0 0 0 0\n",
            "   7       0 loop0 1 0 555555 0 0 0 0 0 0 0 0\n",
        ]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "diskstats")
            with open(path, "w") as fh:
                fh.writelines(lines)
            self.assertEqual(procs.read_disk_sectors(path), 2048 + 100)

    def test_missing_diskstats_is_none(self):
        self.assertIsNone(procs.read_disk_sectors("/no/existe/diskstats"))

    def test_crypto_keywords(self):
        self.assertEqual(procs.crypto_activity("openssl", "openssl speed"), "openssl")
        self.assertEqual(procs.crypto_activity("gpg", "gpg --encrypt"), "gpg")
        self.assertIsNone(procs.crypto_activity("python3", "python3 app.py"))
        self.assertIsNone(procs.crypto_activity("nginx", "nginx -g daemon off"))

    def test_scan_and_disk_io_fake_proc(self):
        with tempfile.TemporaryDirectory() as root:
            make_fake_proc(root, 100, comm="openssl", cmdline="openssl speed", ticks=5)
            make_fake_proc(root, 101, comm="python3", cmdline="python3 x.py", ticks=1)
            with open(os.path.join(root, "not_a_pid"), "w") as fh:
                fh.write("x")
            scan = {p["pid"]: p for p in procs.scan_processes(root)}
            self.assertEqual(scan[100]["crypto"], "openssl")
            self.assertEqual(scan[100]["cpu_ticks"], 5)
            self.assertIsNone(scan[101]["crypto"])
            # io: rchar
            io_path = os.path.join(root, "100", "io")
            with open(io_path, "w") as fh:
                fh.write("rchar: 12345\nwchar: 1\nread_bytes: 7\n")
            self.assertEqual(procs.proc_io_read_bytes(100, root), 12345)


class TestMonitor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = os.path.join(self.tmp.name, "watch")
        os.makedirs(self.dir)
        self.log_path = os.path.join(self.tmp.name, "irondome.log")
        self.log = monitor.AlertLog(self.log_path)

    def tearDown(self):
        self.tmp.cleanup()

    def lines(self):
        try:
            with open(self.log_path, "r", encoding="utf-8") as fh:
                return fh.read()
        except OSError:
            return ""

    def test_entropy_change_and_new_high_entropy_file(self):
        target = os.path.join(self.dir, "datos.txt")
        with open(target, "wb") as fh:
            fh.write(b"texto repetido " * 500)
        mon = monitor.Monitor([self.dir], self.log, interval=1.0, entropy_delta=0.5)
        self.assertEqual(mon.baseline(), 1)
        mon.check_entropy()
        self.assertNotIn("ALERT", self.lines())          # sin cambios, sin ruido

        with open(target, "wb") as fh:                   # "cifrado" el fichero
            fh.write(os.urandom(8192))
        mon.check_entropy()
        text = self.lines()
        self.assertIn("entropy change", text)
        self.assertIn("datos.txt", text)

        newfile = os.path.join(self.dir, "nuevo.bin")
        with open(newfile, "wb") as fh:
            fh.write(os.urandom(4096))
        mon.check_entropy()
        self.assertIn("new high-entropy file", self.lines())
        self.assertIn("nuevo.bin", self.lines())

    def test_disk_read_rate_alert(self):
        stats = os.path.join(self.tmp.name, "diskstats")
        with open(stats, "w") as fh:
            fh.write("   8       0 sda 1 0 0 0 0 0 0 0 0 0 0\n")
        mon = monitor.Monitor([self.dir], self.log, interval=1.0,
                              read_rate_mb=10.0, diskstats=stats)
        mon.check_disk()                                  # primera medida: prev
        with open(stats, "w") as fh:                      # +30000 sectores = 15.36 MB
            fh.write("   8       0 sda 1 0 30000 0 0 0 0 0 0 0 0\n")
        mon.check_disk()
        self.assertIn("disk_read", self.lines())
        self.assertIn("disk read abuse", self.lines())

    def test_process_read_abuse_alert(self):
        proc_root = os.path.join(self.tmp.name, "proc")
        os.makedirs(proc_root)
        folder = make_fake_proc(proc_root, 4242, comm="cat", cmdline="cat big.bin")
        io = os.path.join(folder, "io")
        with open(io, "w") as fh:
            fh.write("rchar: 0\n")
        mon = monitor.Monitor([self.dir], self.log, interval=1.0,
                              proc_read_mb=1.0, proc_root=proc_root)
        mon.check_proc_reads()                            # fija prev=0
        with open(io, "w") as fh:                         # 5 MB en un intervalo
            fh.write("rchar: %d\n" % (5 * 1024 * 1024))
        mon.check_proc_reads()
        text = self.lines()
        self.assertIn("process read abuse", text)
        self.assertIn("pid=4242", text)
        self.assertIn("comm=cat", text)

    def test_crypto_cpu_alert(self):
        proc_root = os.path.join(self.tmp.name, "proc")
        os.makedirs(proc_root)
        make_fake_proc(proc_root, 777, comm="openssl", cmdline="openssl speed", ticks=0)
        mon = monitor.Monitor([self.dir], self.log, interval=1.0,
                              crypto_cpu_pct=20.0, proc_root=proc_root)
        mon.check_crypto()                                # primera vez: prev=0
        make_fake_proc(proc_root, 777, comm="openssl", cmdline="openssl speed",
                       ticks=mon._clk_tck)                # 1 s de CPU en 1 s -> 100 %
        mon.check_crypto()
        text = self.lines()
        self.assertIn("cryptographic activity", text)
        self.assertIn("pid=777", text)
        self.assertIn("keyword=openssl", text)

    def test_step_never_raises_with_broken_proc(self):
        mon = monitor.Monitor([self.dir], self.log, interval=1.0,
                              proc_root="/no/existe", diskstats="/no/existe")
        mon.baseline()
        mon.step()                                        # no debe lanzar


if __name__ == "__main__":
    unittest.main()
