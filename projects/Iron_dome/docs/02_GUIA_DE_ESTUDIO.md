# Iron Dome — guía de estudio: cómo funciona por dentro

Lee con `irondome`, `dome/entropy.py`, `dome/procs.py`, `dome/monitor.py` y
`dome/daemon.py` abiertos.

---

## 1. Panorama

```
irondome (CLI)
  │  root? rutas?  →  Monitor(paths, AlertLog(log))
  │  monitor.baseline()      ← foto inicial de entropía
  │  daemonize() (doble fork) o --foreground
  ▼
bucle cada `interval` segundos:
  monitor.step()
     ├── check_disk()        /proc/diskstats  → MB/s global
     ├── check_proc_reads()  /proc/*/io rchar → MB/s por proceso
     ├── check_crypto()      /proc/* comm+cmdline+stat → % CPU cripto
     └── check_entropy()     snapshot vs baseline → cambios / nuevos raros
  │
  ▼
/var/log/irondome/irondome.log
2026-12-17T12:00:00Z [ALERT] entropy: entropy change: /tmp/w/a.txt 4.21 -> 7.98 bits/byte
```

---

## 2. Entropía de Shannon

Para un fichero de `n` bytes, con `p_i = nº de bytes iguales a i / n`:

```
H = - Σ  p_i · log2(p_i)        (bits por byte, de 0 a 8)
```

- Un fichero de ceros: `p_0 = 1`, resto 0 → `H = 0`.
- Texto en español/inglés: ~4–5 bits/byte.
- Datos comprimidos, imágenes, cifrado: ~7.9–8.0.
- Implementación (`dome/entropy.py`): cuenta 256 enteros, suma `-p*log2(p)`.
  `math.log2` está en la stdlib.

**Muestra**: se leen como mucho 128 KiB por fichero (`SAMPLE_BYTES`). En un
fichero cifrado, el principio ya es uniforme; leer más solo gasta tiempo. Un
fichero de 10 GB con 1 KiB visible sale igual.

---

## 3. Línea base y detección de cambios

```python
def baseline(self):          # al arrancar
    self._baseline = self.snapshot()   # {path: (size, mtime_ns, H)}

def check_entropy(self):     # cada pasada
    snap = self.snapshot()
    for path, (size, mtime, h) in snap.items():
        if path in base:
            if abs(h - base[path][2]) >= self.entropy_delta: alert(...)
        elif h >= 7.5:
            alert("new high-entropy file ...")
    self._baseline = snap
```

- **Cambio**: el mismo fichero pasa de H0 a H → alerta si el salto ≥ 0.5.
- **Nuevo**: fichero que no estaba en la línea base con H ≥ 7.5 → alerta.
  Es el patrón típico de ransomware: `foto.jpg` desaparece y aparece
  `foto.jpg.ft` con entropía 8.
- **Se actualiza la base** tras cada pasada → cada cambio alerta una vez.
- Los symlinks se ignoran (`os.path.islink`); si no, un enlace a `/dev/urandom`
  daría infinitas alertas y se podría salir del árbol vigilado.
- `max_files = 20000`: tope de entradas para no crecer sin límite (los
  ficheros «de más» se ignoran silenciosamente).

---

## 4. /proc sin librerías

### `/proc/diskstats`

Formato por línea:

```
major minor name reads reads_merged sectors_read writes writes_merged ...
  8     0    sda   100     0         2048           ...
```

- Se suman los `sectors_read` (campo índice 5 de `line.split()`) **solo** de
  discos completos (regex `sd[a-z]+|vd[a-z]+|xvd[a-z]+|hd[a-z]+|nvme\d+n\d+|mmcblk\d+`).
  Las particiones (`sda1`, `nvme0n1p1`) se quedan fuera para no contar dos
  veces el mismo byte.
- Los sectores son de **512 bytes** en Linux (`SECTOR_BYTES`).
- `rate = delta_sectores × 512 / interval` → MB/s. Primer lectura = `prev`.
- En algunos contenedores `/proc/diskstats` da ceros o el contador del host;
  el detector sigue sin romperse, y por eso hay además la vía por proceso.

### `/proc/<pid>/io`

Campos (unidades: bytes):

```
rchar       bytes leídos con read()/pread()  (incluye caché)
wchar       bytes escritos
syscr/syscw  nº de llamadas
read_bytes  fixes desde el disco   (solo I/O real)
write_bytes ...
```

Se usa **`rchar`** para el abuso de lectura: leer 200 MB de caché también es
leer 200 MB, y un atacante no se libra por calentar la caché.

### `/proc/<pid>/stat`

El nombre de proceso puede contener espacios y paréntesis
(`(Web Content)`), así que **no** se hace `split()` a lo bruto: se busca el
último `)` con `line.rfind(")")` y a partir de ahí se cuentan campos:

- field 3 = estado (`rest[0]`)
- field 14 = `utime` → `rest[11]`
- field 15 = `stime` → `rest[12]`

`cpu_ticks = utime + stime`. Los ticks por segundo = `os.sysconf("SC_CLK_TCK")`
(normalmente 100).

### `/proc/<pid>/cmdline`

Bytes separados por `\0` (`"openssl\0speed\0-evp"`); se sustituyen por
espacios y se decodifica con `errors="replace"`.

### Clasificación cripto

```python
CRYPTO_KEYWORDS = ("openssl", "gpg", "cryptsetup", "encfs",
                   "gocryptfs", "ccrypt", "veracrypt", "age", "7z", ...)
```

Se busca la palabra en `comm` o `cmdline` en minúsculas. `openssl speed`,
`gpg --encrypt` o `cryptsetup luksFormat` entran; `nginx` no.

**% CPU** = `delta_ticks / CLK_TCK / interval × 100`. Si ≥ umbral (50 %) →
alerta con pid, comm, keyword y %.

---

## 5. El demonio (doble fork)

`dome/daemon.py`:

```python
pid = os.fork()
if pid > 0: os._exit(0)      # padre 1 → la shell recupera el control
os.setsid()                  # sesión nueva, sin terminal de control
pid = os.fork()
if pid > 0: os._exit(0)      # padre 2 → el hijo no es líder de sesión
os.umask(0o027); os.chdir("/")
os.dup2(devnull, 0/1/2)      # stdin/out/err a /dev/null
return os.getpid()
```

Por qué dos forks: tras el primer `fork`, el proceso es líder de sesión (por
`setsid`), y un líder de sesión puede volver a adquirir una terminal. El
segundo fork crea un nieto que **no** es líder de sesión → no puede recuperar
terminal. Es la receta UNIX clásica.

- **Antes** de demonizar se crea el `AlertLog` y se toma la línea base: los
  posibles errores de permisos se ven en la terminal.
- **Pid file**: `/run/irondome.pid`; `SIGTERM`/`SIGINT` ponen un flag, el
  bucle duerme en trozos de 0.1 s para reaccionar rápido, y al salir se borra
  el pid y se escribe `shutdown`.
- **`--foreground`** salta el doble fork: imprescindible para depurar y para
  el test de integración.

---

## 6. Robustez: «no debe pararse inesperadamente»

1. `Monitor.step()` envuelve cada check:

   ```python
   for check in (self.check_disk, self.check_proc_reads,
                 self.check_crypto, self.check_entropy):
       try:
           check()
       except Exception as exc:
           self.log.alert("internal", "%s: %s" % (check.__name__, exc))
   ```

2. El bucle del `main` tiene otro `try/except` que escribe `[ALERT] internal`
   y no relanza.
3. `AlertLog._write()` se come cualquier `OSError`: un disco lleno no mata
   al vigilante.
4. `snapshot()` ignora ficheros que desaparecen o no se dejan leer
   (`except OSError: continue`) — algo que pasa constantemente en `/home`.
5. `read_disk_sectors` devuelve `None` si no hay `/proc/diskstats`; `check_disk`
   simplemente vuelve.
6. Memoria acotada: `max_files` y muestras de 128 KiB.

---

## 7. Tests

| Test | Qué demuestra |
|---|---|
| `test_known_values` | entropía: 0, 8, 1 bit; texto bajo, random alto |
| `test_diskstats_solo_discos_completos` | no cuenta particiones ni loop |
| `test_crypto_keywords` | detecta `openssl`, `gpg`; no confunde `nginx` |
| `test_scan_and_disk_io_fake_proc` | parsea `stat`, `cmdline`, `io` con un `/proc` falso |
| `test_entropy_change_and_new_high_entropy_file` | alertas de entropía y fichero nuevo |
| `test_disk_read_rate_alert` | tasa global de `diskstats` |
| `test_process_read_abuse_alert` | `rchar` por proceso |
| `test_crypto_cpu_alert` | `openssl` con 100 % de CPU en un intervalo |
| `test_step_never_raises_with_broken_proc` | `/proc` inexistente no rompe |
| `integration.sh` | daemon real, memoria, `openssl speed`, `dd`, SIGTERM, root |

---

## 8. Qué se rompe y cómo se diagnostica

| Síntoma | Causa | Arreglo |
|---|---|---|
| el daemon no arranca | no eres root | `sudo` / contenedor |
| «none of the paths exist» (exit 2) | rutas mal escritas | pasa rutas existentes |
| no detecta entropía | el fichero ya era aleatorio en la línea base | cambia a un fichero de texto o crea uno nuevo |
| no detecta `openssl` | el proceso dura menos que el intervalo | baja `--interval` (0.3 s) |
| no detecta `dd` | threshold por proceso muy alto | baja `--proc-read-mb` |
| `--foreground` no sale con Ctrl+C | el terminal no manda SIGINT | `kill -TERM <pid>` |
| el pid file queda tras matar con -9 | SIGKILL no ejecuta el finalizador | borra `/run/irondome.pid` a mano |
