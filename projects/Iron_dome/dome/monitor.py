"""Monitor de Iron Dome: las tres detecciones y el registro de alertas.

Detecciones obligatorias del subject:
  1. abuso de lectura de disco      -> /proc/diskstats y /proc/<pid>/io
  2. actividad criptográfica intensa -> /proc/<pid>/{comm,cmdline,stat}
  3. cambios de entropía en ficheros -> Shannon por fichero contra la línea base

Todas las alertas van a /var/log/irondome/irondome.log (o al --log-file).
"""

import os
import time

from . import entropy, procs


class AlertLog(object):
    """Escribe líneas con marca de tiempo en el log de Iron Dome."""

    def __init__(self, path):
        self.path = path
        parent = os.path.dirname(os.path.abspath(path))
        if parent and not os.path.isdir(parent):
            os.makedirs(parent, mode=0o750, exist_ok=True)
        # si el fichero ya existe, no cambiamos sus permisos; si no, 0640
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o640)
            os.close(fd)
        except OSError:
            pass

    def _write(self, line):
        try:
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            # nunca tumbar el demonio por no poder escribir el log
            pass

    @staticmethod
    def _stamp():
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

    def alert(self, category, message):
        self._write("%s [ALERT] %s: %s" % (self._stamp(), category, message))

    def info(self, category, message):
        self._write("%s [INFO] %s: %s" % (self._stamp(), category, message))


class Monitor(object):
    """Estado entre iteraciones + un `step()` que hace una pasada completa."""

    def __init__(self, paths, log, interval=2.0,
                 read_rate_mb=50.0, proc_read_mb=25.0,
                 crypto_cpu_pct=50.0, entropy_delta=0.5,
                 max_files=20000, proc_root="/proc",
                 diskstats="/proc/diskstats"):
        self.paths = list(paths)
        self.log = log
        self.interval = max(0.05, float(interval))
        self.read_rate_bytes = float(read_rate_mb) * 1024 * 1024
        self.proc_read_bytes = float(proc_read_mb) * 1024 * 1024
        self.crypto_cpu_pct = float(crypto_cpu_pct)
        self.entropy_delta = float(entropy_delta)
        self.max_files = int(max_files)
        self.proc_root = proc_root
        self.diskstats = diskstats
        self._disk_prev = None
        self._proc_io_prev = {}      # pid -> read_bytes
        self._crypto_prev = {}       # pid -> cpu_ticks
        self._baseline = None        # path -> (size, mtime_ns, entropy)
        self._truncated = False
        try:
            self._clk_tck = os.sysconf("SC_CLK_TCK")
        except (ValueError, OSError, AttributeError):
            self._clk_tck = 100

    # ------------------------------------------------------------------ #
    # 1. abuso de lectura de disco
    # ------------------------------------------------------------------ #
    def check_disk(self):
        current = procs.read_disk_sectors(self.diskstats)
        if current is None:
            return
        if self._disk_prev is not None:
            delta = current - self._disk_prev
            if delta < 0:                      # contador reiniciado
                delta = current
            rate = (delta * procs.SECTOR_BYTES) / self.interval
            if rate >= self.read_rate_bytes:
                self.log.alert(
                    "disk_read",
                    "disk read abuse: %.1f MB/s (threshold %.1f MB/s)"
                    % (rate / (1024 * 1024), self.read_rate_bytes / (1024 * 1024)),
                )
        self._disk_prev = current

    def check_proc_reads(self):
        """Abuso de lectura por proceso: /proc/<pid>/io read_bytes."""
        current = {}
        try:
            names = os.listdir(self.proc_root)
        except OSError:
            return
        for name in names:
            if not name.isdigit():
                continue
            pid = int(name)
            value = procs.proc_io_read_bytes(pid, self.proc_root)
            if value is None:
                continue
            current[pid] = value
            old = self._proc_io_prev.get(pid)
            if old is None:
                continue
            delta = value - old
            if delta < 0:
                delta = value
            rate = delta / self.interval
            if rate >= self.proc_read_bytes:
                comm, _ = procs._stat_fields(pid, self.proc_root)
                self.log.alert(
                    "disk_read",
                    "process read abuse: pid=%d comm=%s rate=%.1f MB/s"
                    % (pid, comm or "?", rate / (1024 * 1024)),
                )
        self._proc_io_prev = current

    # ------------------------------------------------------------------ #
    # 2. actividad criptográfica intensa
    # ------------------------------------------------------------------ #
    def check_crypto(self):
        processes = procs.scan_processes(self.proc_root)
        current = {}
        for proc in processes:
            if not proc["crypto"]:
                continue
            pid = proc["pid"]
            current[pid] = proc["cpu_ticks"]
            old = self._crypto_prev.get(pid)
            if old is None:
                continue
            delta = proc["cpu_ticks"] - old
            if delta < 0:
                continue
            pct = 100.0 * delta / float(self._clk_tck) / self.interval
            if pct >= self.crypto_cpu_pct:
                self.log.alert(
                    "crypto",
                    "intensive cryptographic activity: pid=%d comm=%s "
                    "keyword=%s cpu=%.0f%%"
                    % (pid, proc["comm"], proc["crypto"], pct),
                )
        self._crypto_prev = current

    # ------------------------------------------------------------------ #
    # 3. cambios de entropía en ficheros
    # ------------------------------------------------------------------ #
    def snapshot(self):
        """Escanea las rutas y devuelve {path: (size, mtime_ns, entropy)}."""
        snap = {}
        stack = list(self.paths)
        seen = 0
        while stack:
            item = stack.pop()
            try:
                st = os.lstat(item)
            except OSError:
                continue
            if os.path.islink(item):
                continue
            if os.path.isdir(item):
                try:
                    entries = sorted(os.listdir(item))
                except OSError:
                    continue
                for name in entries:
                    stack.append(os.path.join(item, name))
                continue
            if not os.path.isfile(item):
                continue
            if seen >= self.max_files:
                self._truncated = True
                break
            seen += 1
            h = entropy.file_entropy(item)
            if h is None:
                continue
            snap[item] = (st.st_size, st.st_mtime_ns, h)
        return snap

    def check_entropy(self):
        snap = self.snapshot()
        if self._baseline is None:
            self._baseline = snap
            return
        base = self._baseline
        for path, (size, mtime_ns, h) in snap.items():
            if path in base:
                old_h = base[path][2]
                if abs(h - old_h) >= self.entropy_delta:
                    self.log.alert(
                        "entropy",
                        "entropy change: %s %.2f -> %.2f bits/byte" % (path, old_h, h),
                    )
            elif h >= entropy.HIGH_ENTROPY:
                self.log.alert(
                    "entropy",
                    "new high-entropy file: %s entropy=%.2f bits/byte size=%d"
                    % (path, h, size),
                )
        self._baseline = snap

    # ------------------------------------------------------------------ #
    def baseline(self):
        """Toma la línea base de entropía antes de empezar a vigilar."""
        self._baseline = self.snapshot()
        return len(self._baseline)

    def step(self):
        """Una pasada: las tres detecciones; nunca propaga excepciones."""
        for check in (self.check_disk, self.check_proc_reads,
                      self.check_crypto, self.check_entropy):
            try:
                check()
            except Exception as exc:              # el demonio no debe morir
                self.log.alert("internal", "%s: %s" % (check.__name__, exc))
