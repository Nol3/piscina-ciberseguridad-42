# Iron Dome — notas de fondo: detección de anomalías en Linux

## 1. ¿Qué es detectar anomalías?

No hay una firma de «esto es ransomware». Lo que hay son **señales**:

- un proceso lee el disco mucho más de lo normal;
- un proceso usa criptografía y se come la CPU;
- los ficheros cambian de entropía rápida y masivamente;
- aparecen ficheros nuevos con nombres raros y contenido aleatorio.

Iron Dome vigila esas señales y escribe alertas; no bloquea nada (no es un
antivirus ni un EDR completo).

## 2. `/proc`: el sistema de ficheros virtual

Linux expone procesos y kernel en `/proc` sin necesidad de herramientas:

| Ruta | Qué da |
|---|---|
| `/proc/<pid>/comm` | nombre corto del proceso (15 chars) |
| `/proc/<pid>/cmdline` | línea de órdenes (args separados por `\0`) |
| `/proc/<pid>/stat` | estado + tiempos `utime`, `stime` (en ticks) |
| `/proc/<pid>/io` | bytes leídos/escritos: `rchar`, `read_bytes`, `write_bytes`… |
| `/proc/<pid>/status` | VmRSS, uid, etc. |
| `/proc/diskstats` | contadores de I/O por dispositivo |
| `/proc/loadavg`, `/proc/meminfo` | carga y memoria global |
| `/proc/sys/fs/file-nr` | ficheros abiertos |

Conversión de ticks a segundos: `SC_CLK_TCK` (normalmente 100) ticks/s.

## 3. La entropía de Shannon

- Mide el **desorden** de una secuencia de bytes; `H ∈ [0, 8]` bits/byte.
- `H = 0`: todos los bytes iguales. `H = 8`: los 256 valores equiprobables.
- Texto: ~4–5. Código/bases de datos: ~5–6. Comprimido/cifrado: ~7.9–8.
- Por eso el cifrado de un fichero se «nota»: el contenido pasa a parecer
  ruido.

Ojo: un fichero ya comprimido (zip, jpg, mp4) tiene H alta de serie; por eso
se compara contra la línea base y se mira «nuevo respecto a antes».

## 4. Técnicas de detección equivalentes en el mundo real

- **EDR / antivirus**: protege procesos, hooks de sistema, firmas + heurística.
- **Honeypots de ficheros**: ficheros señuelo que nadie debería tocar; si se
  abren, alerta (otra forma de detectar ransomware).
- **Backup / snapshots**: la defensa real; si tienes copia offline, el
  ransomware no hace daño.
- **Alertas por cambios de extensión**: crear `x.ft` masivamente (patrón de
  WannaCry). Implementable en Iron Dome escaneando nombres, pero se sale del
  mínimo.
- **Auditd / inotify**: alternativas del kernel para vigilar un directorio
  con eventos (más exacto, más específico de Linux).

## 5. Demonios en UNIX: receta

1. **Doble fork** + `setsid()`: crear una sesión sin terminal de control.
2. `chdir("/")`: no mantener ocupado el directorio de trabajo (evita
   bloquear puntos de montaje).
3. `umask(0o027)`: permisos razonables para los ficheros que cree.
4. Redirigir stdin/stdout/stderr a `/dev/null`: sin terminal no hay donde
   escribir.
5. Escribir un **pid file** (`/run/irondome.pid`) para que otros lo encuentren.
6. Capturar `SIGTERM`/`SIGINT` para parar de forma limpia; ignorar `SIGHUP`.
7. Registrar el arranque y la parada en el log.

## 6. `systemd` vs. daemon propio

El subject pide que el programa **sea** un daemon (el propio proceso se
demoniza). En un sistema moderno lo normal sería un servicio `systemd`
(`Type=simple`, `Restart=always`), sin doble fork. Aquí se hace a mano
porque es lo que se evalúa.

## 7. Glosario

- **Demonio (daemon)**: proceso que corre en segundo plano sin terminal.
- **`/proc`**: sistema de ficheros virtual con información del kernel y de
  los procesos.
- **Entropía de Shannon**: medida de desorden en bits por byte.
- **Línea base**: foto del estado inicial con la que comparar.
- **`rchar`**: bytes leídos por un proceso (incluye caché).
- **`read_bytes`**: bytes que un proceso leyó realmente del disco.
- **sector**: unidad de 512 bytes en `/proc/diskstats`.
- **ticks**: unidades de tiempo de CPU (`SC_CLK_TCK` por segundo).
- **doble fork**: técnica clásica para demonizar en UNIX.
- **pid file**: fichero con el PID del demonio.
- **RSS**: memoria residente de un proceso (VmRSS en `/proc/<pid>/status`).
