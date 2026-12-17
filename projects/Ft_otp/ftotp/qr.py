"""Generador de QR en Python puro (bonus del subject: "creation of a QR code").

No es una librería general: cubre exactamente lo que hace falta aquí —modo
byte, nivel de corrección M, versiones 1 a 10— para meter la URI
``otpauth://`` en un PNG que cualquier app de autenticación sepa leer.  Se
genera desde cero porque el proyecto presume de no tener dependencias: Pillow
o qrcode harían falta en la iMac del campus y aquí no se instala nada.

El codificador sigue el estándar ISO/IEC 18004: Reed-Solomon sobre GF(256),
relleno, entrelazado por bloques, colocación en zigzag, los ocho patrones de
máscara y la elección del que menos penaliza.  La parte que se puede contar en
la defensa: un QR es un mensaje con corrección de errores; el nivel M tolera
que se estropee ~15 % del símbolo, y por eso sigue leyéndose en una pegatina
sucia.
"""

import base64
import struct
import zlib

# --- GF(256), polinomio primitivo 0x11D -------------------------------------

_EXP = [0] * 512
_LOG = [0] * 256
_value = 1
for _i in range(255):
    _EXP[_i] = _value
    _LOG[_value] = _i
    _value <<= 1
    if _value & 0x100:
        _value ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gf_mul(a, b):
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def _generator(degree):
    """Coeficientes del polinomio generador, sin el término director."""
    poly = [1]
    for i in range(degree):
        root = _EXP[i]
        product = [0] * (len(poly) + 1)
        for j, coefficient in enumerate(poly):
            product[j] ^= coefficient
            product[j + 1] ^= _gf_mul(coefficient, root)
        poly = product
    return poly[1:]


def _remainder(data, degree):
    divisor = _generator(degree)
    rest = bytearray(degree)
    for byte in data:
        factor = byte ^ rest[0]
        rest = rest[1:] + bytearray(1)
        for i in range(degree):
            rest[i] ^= _gf_mul(divisor[i], factor)
    return bytes(rest)


# --- Tablas del nivel M (versiones 1..10) -----------------------------------
# versión: (codewords de corrección por bloque, [(nº bloques, datos por bloque)])

_LEVEL_M = {
    1: (10, [(1, 16)]),
    2: (16, [(1, 28)]),
    3: (26, [(1, 44)]),
    4: (18, [(2, 32)]),
    5: (24, [(2, 43)]),
    6: (16, [(4, 27)]),
    7: (18, [(4, 31)]),
    8: (22, [(2, 38), (2, 39)]),
    9: (22, [(3, 36), (2, 37)]),
    10: (26, [(4, 43), (1, 44)]),
}

_ALIGNMENT = {
    1: [],
    2: [6, 18],
    3: [6, 22],
    4: [6, 26],
    5: [6, 30],
    6: [6, 34],
    7: [6, 22, 38],
    8: [6, 24, 42],
    9: [6, 26, 46],
    10: [6, 28, 50],
}

MAX_VERSION = 10


def _data_codewords(version):
    return sum(count * size for count, size in _LEVEL_M[version][1])


class _Bits:
    """Buffer de bits: el flujo de datos del QR no está alineado a bytes."""

    def __init__(self):
        self._bits = []

    def append(self, value, length):
        for shift in range(length - 1, -1, -1):
            self._bits.append((value >> shift) & 1)

    def __len__(self):
        return len(self._bits)

    def bit(self, index):
        """Bit número `index`, o 0 cuando el flujo ya se acabó (bits de resto)."""
        return self._bits[index] if index < len(self._bits) else 0

    def to_bytes(self):
        out = bytearray()
        for i in range(0, len(self._bits), 8):
            byte = 0
            for bit in self._bits[i:i + 8]:
                byte = (byte << 1) | bit
            out.append(byte)
        return bytes(out)


def _pick_version(length):
    for version in range(1, MAX_VERSION + 1):
        count_bits = 8 if version < 10 else 16
        if 4 + count_bits + 8 * length <= _data_codewords(version) * 8:
            return version
    raise ValueError("text too long for a version %d QR code" % MAX_VERSION)


def _encode_data(payload, version):
    capacity = _data_codewords(version) * 8
    count_bits = 8 if version < 10 else 16
    bits = _Bits()
    bits.append(0b0100, 4)              # modo byte
    bits.append(len(payload), count_bits)
    for byte in payload:
        bits.append(byte, 8)
    bits.append(0, min(4, capacity - len(bits)))      # terminador
    while len(bits) % 8:
        bits.append(0, 1)
    filler = (0xEC, 0x11)
    index = 0
    while len(bits) < capacity:                       # relleno del estándar
        bits.append(filler[index % 2], 8)
        index += 1
    return bits.to_bytes()


def _interleave(codewords, version):
    ec_count, groups = _LEVEL_M[version]
    blocks = []
    offset = 0
    for count, size in groups:
        for _ in range(count):
            blocks.append(codewords[offset:offset + size])
            offset += size
    corrections = [_remainder(block, ec_count) for block in blocks]

    out = bytearray()
    for i in range(max(len(block) for block in blocks)):
        for block in blocks:
            if i < len(block):
                out.append(block[i])
    for i in range(ec_count):
        for block in corrections:
            out.append(block[i])
    return bytes(out)


# --- Matriz -----------------------------------------------------------------

class _Grid:
    def __init__(self, size):
        self.size = size
        self.dark = [[False] * size for _ in range(size)]
        self.fixed = [[False] * size for _ in range(size)]

    def set(self, x, y, dark=True):
        self.dark[y][x] = bool(dark)
        self.fixed[y][x] = True


def _draw_finder(grid, x0, y0):
    for dy in range(-1, 8):
        for dx in range(-1, 8):
            x, y = x0 + dx, y0 + dy
            if not (0 <= x < grid.size and 0 <= y < grid.size):
                continue
            inside = 0 <= dx <= 6 and 0 <= dy <= 6
            ring = dx in (0, 6) or dy in (0, 6)
            core = 2 <= dx <= 4 and 2 <= dy <= 4
            grid.set(x, y, inside and (ring or core))


def _draw_patterns(grid, version):
    size = grid.size
    _draw_finder(grid, 0, 0)
    _draw_finder(grid, size - 7, 0)
    _draw_finder(grid, 0, size - 7)

    for i in range(size):                    # sincronización
        if not grid.fixed[6][i]:
            grid.set(i, 6, i % 2 == 0)
        if not grid.fixed[i][6]:
            grid.set(6, i, i % 2 == 0)

    centers = _ALIGNMENT[version]
    for row in centers:
        for column in centers:
            if (row, column) in ((6, 6), (6, centers[-1]), (centers[-1], 6)):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    edge = max(abs(dx), abs(dy))
                    grid.set(column + dx, row + dy, edge != 1)


def _format_bits(mask):
    data = mask                              # nivel M = 0b00, máscara = 3 bits
    remainder = data << 10
    for bit in range(14, 9, -1):
        if remainder & (1 << bit):
            remainder ^= 0x537 << (bit - 10)
    return ((data << 10) | (remainder & 0x3FF)) ^ 0x5412


def _version_bits(version):
    remainder = version << 12
    for bit in range(17, 11, -1):
        if remainder & (1 << bit):
            remainder ^= 0x1F25 << (bit - 12)
    return (version << 12) | (remainder & 0xFFF)


def _draw_format(grid, mask):
    bits = _format_bits(mask)
    size = grid.size

    def bit(index):
        return (bits >> index) & 1

    for i in range(6):
        grid.set(8, i, bit(i))
    grid.set(8, 7, bit(6))
    grid.set(8, 8, bit(7))
    grid.set(7, 8, bit(8))
    for i in range(9, 15):
        grid.set(14 - i, 8, bit(i))

    for i in range(8):
        grid.set(size - 1 - i, 8, bit(i))
    for i in range(8, 15):
        grid.set(8, size - 15 + i, bit(i))
    grid.set(8, size - 8)                    # módulo oscuro


def _draw_version(grid, version):
    if version < 7:
        return
    bits = _version_bits(version)
    size = grid.size
    for i in range(18):
        dark = (bits >> i) & 1
        grid.set(size - 11 + i % 3, i // 3, dark)
        grid.set(i // 3, size - 11 + i % 3, dark)


def _place_data(grid, bits):
    bit = 0
    size = grid.size
    for right in range(size - 1, 0, -2):
        if right <= 6:
            right -= 1
        upward = ((right + 1) & 2) == 0
        for step in range(size):
            y = size - 1 - step if upward else step
            for offset in (0, 1):
                x = right - offset
                if grid.fixed[y][x] or bit >= len(bits):
                    continue
                grid.dark[y][x] = bool(bits.bit(bit))
                bit += 1


_MASKS = (
    lambda x, y: (x + y) % 2 == 0,
    lambda x, y: y % 2 == 0,
    lambda x, y: x % 3 == 0,
    lambda x, y: (x + y) % 3 == 0,
    lambda x, y: (x // 3 + y // 2) % 2 == 0,
    lambda x, y: x * y % 2 + x * y % 3 == 0,
    lambda x, y: (x * y % 2 + x * y % 3) % 2 == 0,
    lambda x, y: ((x + y) % 2 + x * y % 3) % 2 == 0,
)


def _apply_mask(grid, mask):
    pattern = _MASKS[mask]
    for y in range(grid.size):
        for x in range(grid.size):
            if not grid.fixed[y][x] and pattern(x, y):
                grid.dark[y][x] = not grid.dark[y][x]


def _penalty(grid):
    size = grid.size
    dark = grid.dark
    score = 0

    lines = [row for row in dark] + [[dark[y][x] for y in range(size)] for x in range(size)]
    for line in lines:
        run = 1
        for i in range(1, size):
            if line[i] == line[i - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + run - 5
                run = 1
        if run >= 5:
            score += 3 + run - 5

    for y in range(size - 1):
        for x in range(size - 1):
            corner = dark[y][x]
            if corner == dark[y][x + 1] == dark[y + 1][x] == dark[y + 1][x + 1]:
                score += 3

    finder = [True, False, True, True, True, False, True, False, False, False, False]
    for line in lines:
        for i in range(size - 10):
            window = line[i:i + 11]
            if window == finder or window == finder[::-1]:
                score += 40

    total = size * size
    filled = sum(1 for row in dark for module in row if module)
    score += abs(filled * 100 // total - 50) // 5 * 10
    return score


def _build(version, bits, mask):
    grid = _Grid(17 + 4 * version)
    _draw_patterns(grid, version)
    _draw_format(grid, 0)                    # reserva las casillas del formato
    _draw_version(grid, version)
    _place_data(grid, bits)
    _apply_mask(grid, mask)
    _draw_format(grid, mask)
    return grid


def encode(text, mask=None):
    """Matriz de módulos (True = oscuro) para `text`.

    `mask` fuerza uno de los ocho patrones; sin argumento se elige el que menos
    penaliza, que es lo que manda el estándar y lo que hace cualquier lector.
    """
    payload = text.encode("utf-8")
    version = _pick_version(len(payload))
    codewords = _interleave(_encode_data(payload, version), version)

    bits = _Bits()
    for byte in codewords:
        bits.append(byte, 8)

    if mask is not None:
        return _build(version, bits, mask).dark

    best = None
    for candidate in range(8):
        grid = _build(version, bits, candidate)
        score = _penalty(grid)
        if best is None or score < best[0]:
            best = (score, grid)
    return best[1].dark


# --- Salidas ----------------------------------------------------------------

def _scaled_rows(matrix, scale, border):
    size = len(matrix)
    width = (size + 2 * border) * scale
    for y in range(width):
        row = bytearray([0])                 # filtro "None" de PNG
        gy = y // scale - border
        for x in range(width):
            gx = x // scale - border
            inside = 0 <= gx < size and 0 <= gy < size
            row.append(0 if inside and matrix[gy][gx] else 255)
        yield bytes(row)


def png_bytes(text, scale=8, border=4):
    """PNG en escala de grises de 8 bits, sin Pillow."""
    matrix = encode(text)
    width = (len(matrix) + 2 * border) * scale
    raw = zlib.compress(b"".join(_scaled_rows(matrix, scale, border)), 9)

    def chunk(tag, payload):
        return (struct.pack(">I", len(payload)) + tag + payload
                + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", width, width, 8, 0, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", raw) + chunk(b"IEND", b""))


def write_png(path, text, scale=8, border=4):
    with open(path, "wb") as handle:
        handle.write(png_bytes(text, scale, border))


def png_data_uri(text, scale=8, border=4):
    """Para la GUI: tkinter acepta un PNG en base64."""
    return base64.b64encode(png_bytes(text, scale, border)).decode("ascii")


def to_svg(text, scale=8, border=4):
    matrix = encode(text)
    side = (len(matrix) + 2 * border) * scale
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
             'shape-rendering="crispEdges"><rect width="100%%" height="100%%" '
             'fill="#fff"/>' % (side, side)]
    for y, row in enumerate(matrix):
        for x, dark in enumerate(row):
            if dark:
                parts.append('<rect x="%d" y="%d" width="%d" height="%d" fill="#000"/>'
                             % ((x + border) * scale, (y + border) * scale, scale, scale))
    parts.append("</svg>")
    return "".join(parts)


def to_ascii(text, border=2):
    """Para la terminal: dos caracteres por módulo, para que quede cuadrado."""
    matrix = encode(text)
    size = len(matrix)
    lines = ["  " * (size + 2 * border)] * border
    for row in matrix:
        line = "  " * border
        line += "".join("##" if module else "  " for module in row)
        lines.append(line + "  " * border)
    lines += ["  " * (size + 2 * border)] * border
    return "\n".join(lines)
