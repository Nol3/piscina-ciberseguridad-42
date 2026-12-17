"""Entropía de Shannon y muestreo de ficheros para Iron Dome."""

import math
import os

# Muestra como mucho 128 KiB por fichero: suficiente para que un fichero
# cifrado (bytes uniformes) dé ~8 bits/byte sin leer gigas en cada pasada.
SAMPLE_BYTES = 128 * 1024
HIGH_ENTROPY = 7.5          # a partir de aquí, "parece cifrado/aleatorio"


def shannon_entropy(data):
    """Entropía de Shannon en bits por byte (0.0 .. 8.0)."""
    if not data:
        return 0.0
    counts = [0] * 256
    for byte in data:
        counts[byte] += 1
    total = float(len(data))
    entropy = 0.0
    for count in counts:
        if count:
            p = count / total
            entropy -= p * math.log2(p)
    return entropy


def file_entropy(path, sample_bytes=SAMPLE_BYTES):
    """Entropía de los primeros `sample_bytes` del fichero (None si no se puede leer)."""
    try:
        with open(path, "rb") as fh:
            data = fh.read(sample_bytes)
    except OSError:
        return None
    return shannon_entropy(data)


def is_regular(path):
    try:
        return os.path.isfile(path) and not os.path.islink(path)
    except OSError:
        return False
