"""Lógica de «infección» y reversión de Stockholm.

Reglas del subject que se aplican aquí:
  * solo se trabaja dentro de $HOME/infection (y subcarpetas);
  * solo se cifran ficheros con extensión de WannaCry (wannacry.EXTENSIONS);
  * los ficheros que ya terminan en .ft no se vuelven a cifrar;
  * no se siguen enlaces simbólicos (ni de ficheros ni de directorios): un
    enlace podría apuntar fuera de ~/infection y esa es la trampa clásica;
  * ningún error en un fichero aborta el proceso: se anota y se sigue.
"""

import os
import stat
import tempfile

from . import vault, wannacry

SUFFIX = ".ft"


class EngineError(Exception):
    """Error de entorno (no existe ~/infection, clave inválida...)."""


def infection_dir(home=None):
    base = home if home is not None else os.path.expanduser("~")
    return os.path.join(base, "infection")


def _regular_files(root):
    """Itera ficheros regulares bajo root sin seguir symlinks (orden estable)."""
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(
            d for d in dirnames if not os.path.islink(os.path.join(dirpath, d))
        )
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            if os.path.islink(full) or not os.path.isfile(full):
                continue
            yield full


def _write_atomic(directory, target, data, prefix=".stockholm-"):
    """Escribe data en target de forma atómica (tmp en el mismo dir + replace)."""
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=prefix)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
        os.replace(tmp, target)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _encrypt_one(path, password):
    st = os.stat(path)
    with open(path, "rb") as fh:
        data = fh.read()
    blob = vault.encrypt_bytes(data, password, st.st_mtime, stat.S_IMODE(st.st_mode))
    _write_atomic(os.path.dirname(path), path + SUFFIX, blob)
    os.unlink(path)


def _decrypt_one(path, password):
    with open(path, "rb") as fh:
        blob = fh.read()
    data, mtime, mode = vault.decrypt_bytes(blob, password)
    target = path[:-len(SUFFIX)]
    if os.path.exists(target):
        raise vault.VaultError("destination already exists: %s" % target)
    _write_atomic(os.path.dirname(path), target, data)
    os.chmod(target, mode & 0o7777)
    os.utime(target, (mtime, mtime))
    os.unlink(path)


class Report(object):
    def __init__(self):
        self.done = []      # rutas relativas cifradas/restauradas
        self.skipped = []   # (ruta, motivo)
        self.failed = []    # (ruta, motivo)


def _relative(root, path):
    return os.path.relpath(path, root).replace(os.sep, "/")


def infect(root, password, log=None):
    """Cifra los ficheros afectados de `root`. Devuelve un Report."""
    if len(password) < vault.MIN_KEY_LEN:
        raise EngineError("key must be at least %d characters" % vault.MIN_KEY_LEN)
    if not os.path.isdir(root):
        raise EngineError("directory does not exist: %s" % root)
    report = Report()
    for path in _regular_files(root):
        name = os.path.basename(path)
        if name.endswith(SUFFIX):
            report.skipped.append((_relative(root, path), "already .ft"))
            continue
        if not wannacry.is_affected(name):
            report.skipped.append((_relative(root, path), "extension not in WannaCry list"))
            continue
        try:
            _encrypt_one(path, password)
        except Exception as exc:                      # nunca abortar
            report.failed.append((_relative(root, path), str(exc)))
            continue
        rel = _relative(root, path)
        report.done.append(rel)
        if log is not None:
            log(rel)
    return report


def reverse(root, password, log=None):
    """Descifra los .ft de `root` con `password`. Devuelve un Report."""
    if len(password) < vault.MIN_KEY_LEN:
        raise EngineError("key must be at least %d characters" % vault.MIN_KEY_LEN)
    if not os.path.isdir(root):
        raise EngineError("directory does not exist: %s" % root)
    report = Report()
    for path in _regular_files(root):
        if not path.endswith(SUFFIX):
            continue
        try:
            _decrypt_one(path, password)
        except Exception as exc:                      # clave mala: intacto
            report.failed.append((_relative(root, path), str(exc)))
            continue
        rel = _relative(root, path[:-len(SUFFIX)])
        report.done.append(rel)
        if log is not None:
            log(rel)
    return report
