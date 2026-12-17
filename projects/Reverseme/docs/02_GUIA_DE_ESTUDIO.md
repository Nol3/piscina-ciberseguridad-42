# Reverse me — guía de estudio: leer los binarios

Herramientas usadas: `file`, `readelf`, `objdump`, `nm`, `gdb` (opcional),
`strings` (opcional; en este entorno se usó `objdump -s -j .rodata`).

---

## 1. Qué es un ELF, en 10 líneas

Un **ELF** (Executable and Linkable Format) es el formato de ejecutables de
Linux. Tiene:

- una **cabecera** (`readelf -h`): arquitectura, tipo (EXEC, DYN=PIE), punto
  de entrada;
- **program headers** (`readelf -l`): segmentos que se cargan en memoria
  (`LOAD`) con su `offset` de fichero y su `vaddr` virtual;
- **secciones** (`readelf -S`): `.text` (código), `.rodata` (constantes),
  `.data`, `.bss`, `.got`, `.plt`…
- **símbolos** (`nm`): nombres → direcciones, si no está *stripped*.

**PIE** (Position Independent Executable) = el binario puede cargarse a
cualquier dirección; las direcciones que ves en `objdump` son *offsets*
relativos a la base. Para leer estáticamente da igual; en `gdb` se usa
`break main` por nombre, no por dirección fija.

### De dirección virtual a offset de fichero

`objdump` da direcciones virtuales. Para parchear bytes quieres **offsets de
fichero**:

```bash
readelf -l level1/level1 | grep -A1 LOAD
#  LOAD  0x001000 0x00001000 ... R E   0x1000
#          offset    vaddr
# file_offset = vaddr - vaddr_segmento + offset_segmento = 0x1244 - 0x1000 + 0x1000
```

En estos tres binarios `offset == vaddr` para la sección de código
(`0x1000 → 0x1000`), pero eso hay que **verificarlo**, no suponerlo.

---

## 2. Nivel 1 — `strcmp` a la vista

```bash
file level1/level1
objdump -s -j .rodata level1/level1 | head
#   2006 5f5f737461636b5f636865636b00 ... "__stack_check"
objdump -d -M intel level1/level1 | sed -n '/<main>:/,/^$/p'
```

Trozos relevantes del `main`:

```
1217: lea eax,[ebp-0x6c]        ; value (buffer de scanf)
1227: call <__isoc99_scanf>
1232: lea edx,[ebp-0x7a]        ; la constante copiada de .rodata
1237: mov [eax+4],edx
123a: mov [eax],ecx             ; args de strcmp: value, "__stack_check"
123c: call <strcmp@plt>
1241: cmp eax,0x0
1244: jne 1260                  ; != 0 -> "Nope."
124a: ...                       ; == 0 -> "Good job."
```

**Conclusión:** la clave es `__stack_check`. `source.c` es el mismo programa
sin ofuscación.

---

## 3. Nivel 2 — bloques de 3 → `atoi`

```bash
nm level2/level2 | grep -E ' (no|ok|main)$'
# 1220 T no     (puts("Nope."); exit(1))
# 12a0 T ok     (puts("Good job."); return)
# 12d0 T main
objdump -d -M intel level2/level2 | sed -n '/<main>:/,/^$/p'
```

Lee del `main`:

| Dirección | Instrucción | Traducción |
|---|---|---|
| 132c | `movsx ecx, byte ptr [ebp-0x34]` | `value[1]` |
| 1330-1337 | `cmp eax,0x30; je` | debe ser `'0'`; si no, `call no` |
| 1345-1350 | `movsx ecx, byte ptr [ebp-0x35]` | `value[0]`, también `'0'` |
| 1397 | `mov byte ptr [ebp-0x1d],0x64` | `result[0] = 'd'` |
| 139f-13a6 | `i=2`, `a=1` | índices |
| 13ad-13c6 | `strlen(result) < 8` | condición de parada (hay 8 chars) |
| 13fe-1431 | copia **3 bytes** desde `value+i` a `number` | bloque |
| 1434-1438 | `call atoi` | número |
| 1443 | `result[a] = al` | guarda el byte |
| 1447-145c | `i += 3`, `a++`, bucle | |
| 1465-146d | `call strcmp` con `.rodata` `"delabere"` (`0x...`) | comparación final |

Con `result = "delabere"` y `result[0]='d'`, los 7 bytes siguientes son
`elabere` = `101 108 097 098 101 114 101`. La clave queda:

```
00 + 101 + 108 + 097 + 098 + 101 + 114 + 101
= 00101108097098101114101
```

`atoi("101") = 101 = 'e'`. Ojo: `00` inicial y **sin separadores**; cada
bloque mide exactamente 3.

**Por qué `atoi` y no `strcpy`**: el binario convierte cada bloque a número y
lo guarda como *char*. Es una forma de meter bytes no imprimibles o, como
aquí, los ASCII de `delabere` en decimal de 3 cifras.

---

## 4. Nivel 3 — ofuscación y funciones gemela

```bash
nm -C level3/level3 | grep ' T '
# nice try but this it not that easy    <- funciones señuelo
# ___syscall_malloc    (Nope + exit(1))
# ____syscall_malloc   (Good job + ret)   <- un guion bajo MÁS
```

`objdump -d -M intel level3/level3 | sed -n '/<main>:/,/^$/p'` — lo esencial:

```
133d: lea rsi,[rbp-0x40]            ; value
1341: lea rdi,[rip+0xd0e]           ; "%23s"
134a: call scanf
134f: mov [rbp-0x8],eax
1352: cmp eax,1 / je ... / call ___syscall_malloc   ; si scanf != 1 -> Nope
1365: movsx ecx, byte [rbp-0x3f]    ; value[1]
1369: cmp eax,0x32                  ; '2'
1370: je ...
137b: movsx ecx, byte [rbp-0x40]    ; value[0]
137f: cmp eax,0x34                  ; '4'
...
13b0: mov byte [rbp-0x21],0x2a      ; result[0] = '*'
13b8: mov qword [rbp-0x18],2        ; i = 2
13c0: mov dword [rbp-0xc],1         ; a = 1
13c7-13dc: strlen(result) < 8 y i < strlen(value)
1413-1431: 3 bytes -> atoi
1443: result[a] = al; i += 3; a++; bucle
146a: lea rsi, [rip+0xb93]          ; "********" (0x2004)
1475: call strcmp
147a-150d: switch(r) { -2,-1,0..5,0x73 }  ; solo r==0 va a ____syscall_malloc
```

Las cadenas del `.rodata` (`nice`, `try`, `but`, `this`, `it`, `not`, `that`,
`easy`) son **señuelos**: nadie las llama. Las dos `*_syscall_malloc` son el
verdadero «no» y «sí»; el nombre es lo de menos.

**Clave:** `"42"` + 7 bloques de 3 caracteres cuyo `atoi` sea `42` (el valor
ASCII de `'*'`). `"042"` sirve porque `atoi` ignora el cero a la izquierda.
Total 2 + 21 = **23** caracteres, justo el máximo de `%23s`.

---

## 5. El bonus: parchear con criterio

Script: `bonus/patch.py`. Ideas:

- **Nivel 1**: `0f 85 16 00 00 00` (jne) → 6 NOPs. La caída tras el `strcmp`
  va a la rama del `Good job.`.
- **Nivel 2**: el prólogo de `no()` (7 bytes) → `e9 7b 00 00 00 90 90`
  (`jmp 0x12a0` a `ok()`, y 2 NOP de relleno porque `no()` ocupa más).
  Cualquier fallo imprime `Good job.`.
- **Nivel 3**: el prólogo de `___syscall_malloc` → `e9 1b 00 00 00`
  (`jmp 0x1300`, `____syscall_malloc`). Cualquier fallo imprime `Good job.`.

`e9 rel32` es un salto relativo de 5 bytes: `rel = destino - (origen + 5)`.
Para el nivel 2: `0x12a0 - 0x1225 = 0x7b`. Para el 3: `0x1300 - 0x12e5 = 0x1b`.

**Cómo verificarlo tú mismo**

```bash
python3 bonus/patch.py ../../piscine-cibersecurity/ex04/reverseme /tmp/rmep
printf 'x\n' | /tmp/rmep/level1/level1     # Good job.
printf 'x\n' | /tmp/rmep/level2/level2     # Good job. (puede salir más de una vez)
printf 'x\n' | /tmp/rmep/level3/level3     # Good job.
```

`patch.py` no confía en las direcciones: lee el `BuildID` (nota GNU) y compara
los bytes originales antes de escribir. Si el binario no es el del subject,
falla sin tocar nada.

---

## 6. Qué se rompe y cómo se diagnostica

| Síntoma | Causa | Solución |
|---|---|---|
| `objdump` no enseña la cadena | está en `.rodata` como bytes; usa `-s -j .rodata` | o `strings` |
| gdb no encuentra `main` | binario PIE / `not stripped` igual: usa `b main` | estática primero |
| `source.c` no compila en 64 bits | `int` vs `size_t` en `strlen` | `(int)strlen(...)` o `size_t` |
| el binario parcheado peta | offset incorrecto o bytes distintos | `readelf -l`, comprobar BuildID |
| level2 con clave correcta pero `Nope` | faltan los dos `'0'` iniciales o grupos sin rellenar a 3 | `00` + 7 grupos de 3 |
| level3 con 23 chars da `Nope` | algún bloque no convierte a 42 | usa `042` |
