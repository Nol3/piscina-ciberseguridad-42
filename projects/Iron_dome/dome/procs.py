"""Lectura de /proc: disco, IO por proceso y procesos con actividad cripto."""

import os
import re

SECTOR_BYTES = 512

# Nombres de dispositivo "de disco entero" (sin particiones) que aparecen en
# /proc/diskstats. Se descartan particiones (sda1, nvme0n1p2...) y loop/ram.
_WHOLE_DEVICE = re.compile(r"^(sd[a-z]+|vd[a-z]+|xvd[a-z]+|hd[a-z]+|nvme\d+n\d+|mmcblk\d+)$")

# Binarios / subcomandos que delatan actividad criptográfica intensa.
CRYPTO_KEYWORDS = (
    "openssl", "gpg", "gpg2", "gpgsm", "cryptsetup", "encfs", "gocryptfs",
    "ccrypt", "veracrypt", "truecrypt", "age", "sops", "ssh-keygen",
    "openssh", "7z", "zip", "unzip", "rar", "unrar",
)


def read_disk_sectors(path="/proc/diskstats"):
    """Sectores leídos (campo 6) sumando solo discos completos.

    Devuelve None si no se puede leer /proc/diskstats. En contenedores sin
    discos visibles puede devolver 0.
    """
    total = 0
    try:
        with open(path, "r") as fh:
            lines = fh.readlines()
    except OSError:
        return None
    for line in lines:
        parts = line.split()
        if len(parts) < 6:
            continue
        name = parts[2]
        if not _WHOLE_DEVICE.match(name):
            continue
        try:
            total += int(parts[5])          # sectors read
        except ValueError:
            continue
    return total


def read_proc_io(path):
    """Devuelve rchar (bytes leídos, incluida caché) de un /proc/<pid>/io.

    rchar cuenta todo lo leído con read()/pread(); read_bytes solo lo que
    vino de disco. Para "abuso de lectura" usar rchar es más sensible: si un
    proceso lee 200 MB aunque estén en caché, eso es lectura masiva igual.
    """
    try:
        with open(path, "r") as fh:
            for line in fh:
                if line.startswith("rchar:"):
                    return int(line.split()[1])
    except (OSError, ValueError, IndexError):
        return None
    return None


def proc_io_read_bytes(pid, proc_root="/proc"):
    return read_proc_io(os.path.join(proc_root, str(pid), "io"))


def _stat_fields(pid, proc_root="/proc"):
    """(comm, utime+stime en ticks) de /proc/<pid>/stat, o (None, None)."""
    try:
        with open(os.path.join(proc_root, str(pid), "stat"), "r") as fh:
            line = fh.read()
    except OSError:
        return None, None
    left = line.find("(")
    right = line.rfind(")")
    if left < 0 or right < 0 or right < left:
        return None, None
    comm = line[left + 1:right]
    rest = line[right + 2:].split()
    if len(rest) < 13:
        return None, None
    try:
        utime = int(rest[11])
        stime = int(rest[12])
    except ValueError:
        return None, None
    return comm, utime + stime


def _cmdline(pid, proc_root="/proc"):
    try:
        with open(os.path.join(proc_root, str(pid), "cmdline"), "rb") as fh:
            raw = fh.read(4096)
    except OSError:
        return ""
    return raw.replace(b"\x00", b" ").decode("utf-8", "replace").strip()


def crypto_activity(comm, cmdline):
    """Devuelve la palabra clave que delata cripto, o None."""
    haystack = ("%s %s" % (comm or "", cmdline or "")).lower()
    for keyword in CRYPTO_KEYWORDS:
        # palabra completa o nombre con extensión; evita falsos positivos raros
        if keyword in haystack:
            return keyword
    return None


def scan_processes(proc_root="/proc"):
    """Lista de dicts {pid, comm, cmdline, cpu_ticks, crypto} para /proc."""
    result = []
    try:
        names = os.listdir(proc_root)
    except OSError:
        return result
    for name in names:
        if not name.isdigit():
            continue
        pid = int(name)
        comm, ticks = _stat_fields(pid, proc_root)
        if comm is None:
            continue
        cmdline = _cmdline(pid, proc_root)
        result.append({
            "pid": pid,
            "comm": comm,
            "cmdline": cmdline,
            "cpu_ticks": ticks,
            "crypto": crypto_activity(comm, cmdline),
        })
    return result
