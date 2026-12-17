"""Demonización de Iron Dome (doble fork POSIX)."""

import os
import sys


def daemonize():
    """Doble fork + setsid + chdir("/") + stdio a /dev/null.

    Devuelve el pid del proceso demonio (en el hijo); los padres salen con
    os._exit(0). Solo POSIX (Linux).
    """
    pid = os.fork()
    if pid > 0:
        os._exit(0)                       # padre 1: termina
    os.setsid()
    pid = os.fork()
    if pid > 0:
        os._exit(0)                       # padre 2: termina
    os.umask(0o027)
    os.chdir("/")
    # redirigir stdin/stdout/stderr a /dev/null
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    devnull = os.open(os.devnull, os.O_RDWR)
    os.dup2(devnull, 0)
    os.dup2(devnull, 1)
    os.dup2(devnull, 2)
    if devnull > 2:
        os.close(devnull)
    return os.getpid()


def write_pidfile(path):
    try:
        with open(path, "w") as fh:
            fh.write("%d\n" % os.getpid())
        return True
    except OSError:
        return False


def remove_pidfile(path):
    try:
        os.unlink(path)
    except OSError:
        pass
