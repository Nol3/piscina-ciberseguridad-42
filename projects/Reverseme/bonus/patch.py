#!/usr/bin/env python3
"""Reverse me — bonus: parchea los 3 binarios para aceptar cualquier contraseña.

Uso:
    python3 bonus/patch.py <carpeta_con_level1_level2_level3> <carpeta_salida>

No toca los originales: copia cada binario a la carpeta de salida y le aplica
un parche de bytes en el sitio exacto donde el binario decide «bien / mal».

Método (lo que se explica en la evaluación):

  nivel 1 — tras `call strcmp`, el binario hace `cmp eax, 0` y `jne <Nope>`.
            Se sustituye el salto condicional `0f 85 16 00 00 00` (6 bytes)
            por 6 NOP (`90`): caiga como caiga strcmp, se sigue de largo hacia
            la rama que imprime "Good job.".

  nivel 2 — todas las comprobaciones llaman a `no()` (que imprime "Nope." y
            hace exit(1)). Se reescribe el inicio de `no()` con un salto
            relativo a `ok()`: `e9 7b 00 00 00` (jmp 0x12a0). Cualquier
            camino de fallo acaba imprimiendo "Good job.".

  nivel 3 — las ramas de fallo llaman a `___syscall_malloc` (0x12e0) y la de
            éxito a `____syscall_malloc` (0x1300). Se parchea el primero con
            un salto al segundo: `e9 1b 00 00 00` (jmp 0x1300).

Las direcciones son las de los binarios del subject (BuildID:
level1 eb5da614..., level2 4f93a29c..., level3 26a7c615...). El script
comprueba el BuildID y los bytes originales antes de escribir nada.
"""

import os
import shutil
import sys

# nivel -> (buildid, offset, bytes_originales, bytes_nuevos, explicación)
PATCHES = {
    "level1": (
        "eb5da614822252396c09636a0c179de2fe79938c",
        0x1244,
        bytes.fromhex("0f8516000000"),          # jne 0x1260 (Nope)
        bytes.fromhex("909090909090"),          # 6 x nop
        "NOP al jne posterior a strcmp: siempre cae en la rama 'Good job.'",
    ),
    "level2": (
        "4f93a29c6ef8b50e3469da56eea26c4b0110edd0",
        0x1220,
        bytes.fromhex("5589e55383ec14"),          # prólogo de no()
        bytes.fromhex("e97b0000009090"),          # jmp 0x12a0 (ok) + 2 nops
        "no() salta a ok(): cualquier fallo imprime 'Good job.'",
    ),
    "level3": (
        "26a7c615f73fac182924d75acbfbe7363560cdb2",
        0x12e0,
        bytes.fromhex("554889e5"),                # prólogo de ___syscall_malloc (Nope)
        bytes.fromhex("e91b000000"),              # jmp 0x1300 (Good job)
        "___syscall_malloc (Nope) salta a ____syscall_malloc (Good job)",
    ),
}


def build_id(data: bytes) -> str:
    """Saca el BuildID (nota GNU de tipo NT_GNU_BUILD_ID) sin usar binutils."""
    pos = 0
    while True:
        i = data.find(b"GNU\x00", pos)
        if i < 0:
            return ""
        pos = i + 4
        if i < 12:
            continue
        namesz = int.from_bytes(data[i - 12:i - 8], "little")
        descsz = int.from_bytes(data[i - 8:i - 4], "little")
        note_type = int.from_bytes(data[i - 4:i], "little")
        if namesz == 4 and note_type == 3:      # NT_GNU_BUILD_ID
            return data[i + 4:i + 4 + descsz].hex()


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__.strip().splitlines()[0])
        print("Uso: python3 bonus/patch.py <dir_originales> <dir_salida>")
        return 2
    src_dir, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    ok = True
    for level, (bid, off, old, new, why) in PATCHES.items():
        src = os.path.join(src_dir, level, level)
        if not os.path.exists(src):
            print("FALTA %s" % src)
            ok = False
            continue
        data = bytearray(open(src, "rb").read())
        got_bid = build_id(bytes(data))
        if bid and got_bid != bid:
            print("%s: BuildID distinto (%s != %s); no parcheo" % (level, got_bid[:12], bid[:12]))
            ok = False
            continue
        if data[off:off + len(old)] != old:
            print("%s: los bytes en 0x%x no son los esperados: %s" % (level, off, data[off:off + len(old)].hex()))
            ok = False
            continue
        data[off:off + len(new)] = new
        dst = os.path.join(out_dir, level)
        os.makedirs(dst, exist_ok=True)
        dst_file = os.path.join(dst, level)
        with open(dst_file, "wb") as fh:
            fh.write(data)
        os.chmod(dst_file, 0o755)
        print("%s: parcheado en 0x%x -> %s  (%s)" % (level, off, dst_file, why))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
