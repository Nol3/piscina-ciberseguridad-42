# Iron Dome — guion de defensa

## 1. Demo en 5 pasos

```bash
cd projects/Iron_dome
make test           # 12/12 unitarios
make docker-test    # 15/15 integración como root en Debian
```

Dentro del contenedor (`make up`):

```bash
mkdir -p /tmp/w && printf 'texto repetido %.0s' $(seq 1 200) > /tmp/w/a.txt
python3 /app/irondome --foreground --interval 0.5 --log-file /tmp/w/log \
        --proc-read-mb 1 --read-rate-mb 1 /tmp/w &
# 1) cambio de entropía
head -c 20000 /dev/urandom > /tmp/w/a.txt
# 2) fichero nuevo de alta entropía
head -c 4096 /dev/urandom > /tmp/w/nuevo.bin
# 3) actividad cripto
openssl speed -seconds 2 -evp aes-256-cbc >/dev/null 2>&1 &
# 4) lectura masiva
dd if=/dev/zero of=/tmp/w/big.bin bs=1M count=32; dd if=/tmp/w/big.bin of=/dev/null bs=1M count=32
sleep 1; grep ALERT /tmp/w/log
kill %1
```

Y el daemon de verdad:

```bash
python3 /app/irondome --interval 0.3 --log-file /tmp/d.log --pid-file /tmp/d.pid /tmp/w
ps -p "$(cat /tmp/d.pid)" -o pid,stat,cmd
awk '/VmRSS/' /proc/$(cat /tmp/d.pid)/status       # < 100 MB
kill -TERM "$(cat /tmp/d.pid)"; ls /tmp/d.pid       # ya no está
```

## 2. Matriz requisito → prueba

| El evaluador pide… | Tú haces… | Qué se ve |
|---|---|---|
| root obligatorio | `su nobody -c 'python3 /app/irondome …'` | error y exit 1 |
| daemon | arrancar sin `--foreground` | vuelve la shell; `ps` lo ve; pidfile |
| < 100 MB | `awk '/VmRSS/' /proc/$PID/status` | ~9 MB |
| ruta por argumento | `irondome /tmp/w` | log `monitoring /tmp/w` |
| ruta por defecto | `irondome` (sin args) | `monitoring /home` |
| lectura abusiva | `dd` 32 MB | `[ALERT] disk_read: process read abuse …` |
| cripto intensa | `openssl speed` | `[ALERT] crypto: … keyword=openssl` |
| cambio de entropía | escribir random en `a.txt` | `[ALERT] entropy: entropy change` |
| log | `cat /var/log/irondome/irondome.log` (o `--log-file`) | líneas con fecha |
| nunca muere | `chmod 000`/borrar `/proc` en test | sigue; `[ALERT] internal` |
| tests | `make test; make docker-test` | 12 + 15 OK |

## 3. Las tres frases de memoria

1. **Qué hace**: «demonio root que vigila rutas y registra alertas si alguien
   lee mucho disco, usa criptografía intensamente o cambia la entropía de los
   ficheros».
2. **Cómo se usa**: «`sudo ./irondome [rutas]`; por defecto `/home`; logs en
   `/var/log/irondome/irondome.log`; SIGTERM para parar».
3. **Por qué así**: «lee `/proc` sin herramientas externas: `diskstats`, `io`,
   `stat`; entropía contra línea base; doble fork; todo en `try/except`».

## 4. Preguntas trampa

**P: ¿Por qué `/proc/diskstats` y no `iostat` o `iotop`?**
R: Porque el subject pide un programa propio y esas herramientas no están
garantizadas en cualquier Linux. Leer `/proc` es la fuente primaria que
esas herramientas usan.

**P: ¿Por qué excluyes particiones en `diskstats`?**
R: Porque `/proc/diskstats` lista el disco entero (`sda`) y cada partición
(`sda1`); si sumas todo cuentas cada lectura dos veces. Se aceptan solo
nombres de disco completo.

**P: ¿Diferencia entre `rchar` y `read_bytes`?**
R: `rchar` cuenta todos los bytes leídos por `read()`/`pread()`, incluida la
caché de página; `read_bytes` solo los que vinieron realmente del disco.
Para «abuso de lectura» `rchar` es más sensible y no se esquiva calentando
caché.

**P: ¿Por qué la entropía se compara con una línea base y no con un umbral fijo?**
R: Porque un JPEG o un ZIP ya tienen ~7.9 bits/byte de serie; si alertaras
por «H alta» tendrías miles de falsos positivos al arrancar. Lo que importa
es el **cambio**: texto que pasa a ~8, o un fichero nuevo con H alta que no
estaba antes.

**P: ¿Cuánto lees de cada fichero para la entropía? ¿Por qué?**
R: 128 KiB (`SAMPLE_BYTES`). En un fichero cifrado los primeros KiB ya son
uniformes; leerlo entero costaría tiempo y memoria sin mejorar la detección.

**P: ¿Cómo detectas un proceso cripto y qué umbral usas?**
R: `comm` + `cmdline` contra la lista de palabras clave (`openssl`, `gpg`,
`cryptsetup`, `7z`, `ssh-keygen`…). Del `stat` saco `utime+stime` (ticks de
CPU) y comparo con la pasada anterior: `% = delta_ticks / CLK_TCK / interval
× 100`. Si ≥ 50 % de un núcleo → alerta.

**P: ¿Y si cifran con un binario que se llama `mytool`?**
R: La detección por nombre no lo pilla; la de entropía sí, porque los
ficheros cambian de H. Las tres señales son complementarias: nombre/CPU,
lectura y entropía. Se puede añadir heurística por `write` masivo o por
`/proc/pid/syscall` pero se sale del alcance.

**P: ¿Cómo evitas que un fallo en un check pare el daemon?**
R: `step()` recorre `(check_disk, check_proc_reads, check_crypto,
check_entropy)` cada uno envuelto en `try/except` que escribe
`[ALERT] internal`; el bucle principal tiene otro `try/except`; `AlertLog`
ignora `OSError`; y el `snapshot` ignora ficheros que desaparecen.

**P: ¿Por qué doble fork?**
R: El primer fork devuelve el control a la shell y `setsid` crea una sesión
sin terminal de control. El segundo fork crea un nieto que no es líder de
sesión, así no puede volver a adquirir una terminal. Es la receta UNIX para
demonios.

**P: ¿Dónde está el pid y cómo se para?**
R: `/run/irondome.pid`. Con `kill -TERM $(cat /run/irondome.pid)`: el
handler activa un flag, el bucle sale, se escribe `shutdown` en el log y se
borra el pid file.

**P: ¿Cómo garantizas < 100 MB?**
R: No se cargan ficheros grandes en memoria (solo 128 KiB para la entropía),
la línea base es un dict de 20 000 entradas como máximo y no hay hilos. En la
práctica el proceso usa ~9 MB (medido en el test de integración).

**P: ¿Qué pasa si `/proc` no está (macOS, Windows)?**
R: Iron Dome es solo Linux (lo dice el subject). En otro sistema `read_disk_sectors`
devuelve `None` o `os.listdir('/proc')` falla y los checks de `/proc` no
hacen nada; los unitarios usan `/proc` simulado para probar la lógica en
Windows.

**P: ¿Por qué el log se escribe aunque falle el disco?**
R: `AlertLog._write` captura `OSError` y no la propaga. El subject exige que
el daemon no pare nunca; quedarse sin log es malo, pero caerse es peor. Se
podría añadir un contador de errores de log.
