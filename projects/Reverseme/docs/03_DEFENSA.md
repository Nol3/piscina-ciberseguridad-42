# Reverse me — guion de defensa

> El evaluador abre tu repo: verá `level1/`, `level2/`, `level3/` con
> `password` y `source.c`, y el bonus. Prepara la demo en Linux/WSL.

## 1. Demo en 6 pasos

```bash
cd projects/Reverseme
ls -R level1 level2 level3
cat level1/password          # __stack_check
cat level2/password          # 00101108097098101114101
cat level3/password          # 42042042042042042042042

B=../../piscine-cibersecurity/ex04/reverseme
cat level1/password | $B/level1/level1        # Good job.
cat level2/password | $B/level2/level2        # Good job.
cat level3/password | $B/level3/level3        # Good job.

make test                    # 16/16: originales, source.c y parches
make patch
printf 'x\n' | ./patched/level1/level1        # Good job.
printf 'x\n' | ./patched/level2/level2        # Good job.
printf 'x\n' | ./patched/level3/level3        # Good job.
```

Si te piden `source.c` en vivo: `gcc -o /tmp/l2 level2/source.c && printf '%s\n'
"$(cat level2/password)" | /tmp/l2`.

## 2. Matriz requisito → prueba

| Pide… | Enseñas… |
|---|---|
| `levelN/password` | `ls levelN; cat levelN/password` |
| `levelN/source.c` | `wc -l levelN/source.c`; `gcc` y ejecutar |
| «¿y el binario?» | «son del intra, no se entregan; los busco con `ORIG=`» |
| «¿cómo lo encontraste?» | `objdump -s -j .rodata` y `objdump -d -M intel` |
| bonus | `bonus/patch.py` + `bonus/README.md` |

## 3. Las tres frases de memoria

1. **Qué hace**: «cada nivel lee una clave, la transforma y la compara; la
   contraseña es la entrada que hace que la comparación sea igual.»
2. **Cómo se usa**: «`cat levelN/password | levelN/levelN` → Good job; y
   `source.c` compila a un programa con la misma lógica.»
3. **Por qué así**: «todo es lectura estática: `.rodata` para las constantes y
   `objdump` para la lógica; en el bonus parcheo los bytes que deciden
   bien/mal, sin `LD_PRELOAD`.»

## 4. Preguntas trampa

**P: ¿Por qué el nivel 2 no es simplemente sacar "delabere" de `.rodata`?**
R: Porque el binario no compara la entrada con "delabere": construye un
`result` a partir de la entrada: `'d'` fijo + el `atoi` de bloques de 3
caracteres. La entrada tiene que ser `00` + la representación decimal de cada
letra en 3 cifras.

**P: ¿Por qué `source.c` del nivel 2 usa `atoi` sobre 3 bytes y no `sscanf`?**
R: Para reproducir exactamente la lógica del original: copia 3 bytes a un
buffer terminado en `\0` y llama a `atoi`. Cualquier otra forma de parsear
daría el mismo resultado con la clave buena, pero no sería la misma lógica.

**P: En el nivel 3, ¿qué hace `scanf("%23s")`?**
R: Limita la lectura a 23 caracteres. Por eso la solución encaja exacto: 2 +
7×3 = 23. Si el formato fuera `%s`, la longitud máxima sería la del buffer.

**P: ¿Diferencia entre `___syscall_malloc` y `____syscall_malloc`?**
R: Solo el nombre (dos vs tres guiones bajos), puro despiste. La primera
imprime "Nope." y hace `exit(1)`; la segunda imprime "Good job." y devuelve.

**P: ¿Por qué hay funciones `nice`, `try`, `but`…?**
R: Señuelos para hacer perder el tiempo con `strings`. No las llama nadie:
`nm` da sus direcciones pero no aparecen en ningún `call` del `main`.

**P: ¿Por qué el `jne` del nivel 1 se convierte en NOP y no en `jmp`?**
R: Hay dos ramas. El `jne` salta a la mala; tras el `jne` está la buena. Si
lo sustituyo por NOP, el flujo continúa a la buena. Un `jmp` también
funcionaría, pero NOP es más simple y no cambia el tamaño.

**P: ¿Por qué parchear `no()` en el nivel 2 y no el `strcmp`?**
R: Porque antes del `strcmp` hay tres `if` que llaman a `no()` y hacen
`exit(1)`. Parchear solo el `strcmp` no evita esos. Redirigir `no()` a `ok()`
cubre todos los caminos de fallo.

**P: ¿Cómo calculas el `rel32` de un `jmp`?**
R: `e9` + 4 bytes little-endian con `destino − (dirección_del_jmp + 5)`.
Nivel 2: `0x12a0 − 0x1225 = 0x7b`. Nivel 3: `0x1300 − 0x12e5 = 0x1b`.

**P: ¿Cómo sabes que los offsets del parche son los de ese binario y no de otro?**
R: `patch.py` lee la nota GNU de BuildID y exige el del subject; además
compara los bytes originales en el offset. Si algo no coincide, no parchea.

**P: ¿Qué es PIE y por qué importa en el reversing?**
R: Position Independent Executable: el código se carga en una dirección
aleatoria (ASLR). Las direcciones de `objdump` son relativas; en `gdb` se
rompe por nombre (`b main`) y el offset de fichero se calcula con los program
headers, no con la dirección en ejecución.

**P: ¿Diferencia entre `jne` y `je` tras `cmp eax, 0`?**
R: `cmp eax,0` pone ZF=1 si `eax==0`. `je` salta si ZF=1 (iguales);
`jne` salta si ZF=0 (distintos). En el nivel 1 `strcmp` devuelve 0 cuando
las cadenas son iguales, así que `jne` salta al "Nope." si son distintas.

**P: ¿Por qué los binarios originales no están en el repo y los parcheados sí
pueden estarlo en el momento de la evaluación?**
R: El subject pide solo `password` y `source.c`; los binarios son propiedad
del intra y no se entregan. El bonus pide «el parche»: aquí es el script y la
explicación; los binarios parcheados se generan con `make patch`.
