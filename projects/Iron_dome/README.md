# Iron Dome · Piscina de Ciberseguridad 42

> **Módulo 6 de 8 (opcional) · Detección en Linux · Python 3 (solo stdlib) · 27 checks OK**
>
> - **Qué hace:** daemon root que vigila rutas y alerta de lectura masiva, actividad cripto intensa y cambios de entropía.
> - **Stack:** Python 3 stdlib (`/proc`, `signal`, `os`), Docker para la integración en Debian.
> - **Puntos de interés:** `/proc/diskstats`, `/proc/<pid>/io` (`rchar`), CPU por ticks, entropía de Shannon con línea base, doble fork y pidfile.
> - **Verificado:** 12 tests unitarios + 15 de integración en Docker (root); 9 MB de RSS; nunca muere.

Daemon Linux que vigila una o varias rutas (por defecto `/home`) y escribe
alertas en `/var/log/irondome/irondome.log` cuando detecta:

- **`disk_read`** — abuso de lectura de disco: tasa global (`/proc/diskstats`)
  o de un proceso (`/proc/<pid>/io`, campo `rchar`).
- **`crypto`** — actividad criptográfica intensa: procesos con nombre o línea
  de órdenes cripto (`openssl`, `gpg`, `cryptsetup`, `7z`, `ssh-keygen`…) que
  consumen CPU por encima del umbral.
- **`entropy`** — cambio de entropía de Shannon de un fichero respecto a la
  línea base, o fichero nuevo con entropía ≥ 7,5 bits/byte (patrón ransomware).

```
sudo ./irondome [RUTA ...]        # demoniza (doble fork) y vigila las rutas
sudo ./irondome --foreground ...  # sin demonizar (depuración / tests)
```

Solo root. Sin dependencias (Python 3 + stdlib). Memoria típica: ~9 MB.

## Opciones

| Opción | Defecto | Qué hace |
|---|---|---|
| `RUTA ...` | `/home` | ficheros/carpetas a vigilar |
| `--interval S` | 2.0 | segundos entre pasadas |
| `--read-rate-mb N` | 50 | umbral global de lectura (MB/s) |
| `--proc-read-mb N` | 25 | umbral de lectura por proceso (MB/s) |
| `--crypto-cpu N` | 50 | % de CPU (de un núcleo) para proceso cripto |
| `--entropy-delta F` | 0.5 | salto mínimo de entropía (bits/byte) |
| `--log-file PATH` | `/var/log/irondome/irondome.log` | log de alertas |
| `--pid-file PATH` | `/run/irondome.pid` | pid del demonio |
| `--foreground` | — | no demonizar |
| `-v`, `--version` | — | versión |

## Uso en la evaluación

```bash
make test            # 12 tests unitarios (también en Windows)
make docker-test     # integración real en Debian como root (15 comprobaciones)
make up              # shell root en el contenedor
```

Dentro del contenedor, demo manual:

```bash
mkdir -p /tmp/w && echo 'hola que tal' > /tmp/w/a.txt
python3 /app/irondome --foreground --interval 0.5 --log-file /tmp/w/log \
        --read-rate-mb 1 --proc-read-mb 1 /tmp/w &
dd if=/dev/urandom of=/tmp/w/a.txt bs=4k count=4     # entropía ↑
head -c 4096 /dev/urandom > /tmp/w/raro.bin          # fichero nuevo raro
tail -f /tmp/w/log
kill %1
```

## Verificado en este equipo

| Prueba | Resultado |
|---|---|
| Unitarios (Windows y Debian) | **12/12 OK** |
| Integración en Docker (Debian, root) | **15/15 OK** |
| Memoria del daemon | 9 MB (límite 100 MB) |
| Detecta `openssl speed` | sí |
| Detecta lectura masiva (`dd` 32 MB) | sí |
| Detecta cambio de entropía y fichero nuevo | sí |
| Sin root → se niega (exit 1) | sí |
| SIGTERM → para y borra pid | sí |
| Ruta inexistente → exit 2 | sí |

## Estructura

```
irondome              CLI + daemonización
dome/entropy.py       entropía de Shannon y muestreo de ficheros
dome/procs.py         /proc/diskstats, /proc/<pid>/io, /proc/<pid>/stat, cmdline
dome/monitor.py       baseline + las tres detecciones + AlertLog
dome/daemon.py        doble fork, pidfile
tests/test_dome.py    12 tests con /proc y diskstats simulados
tests/integration.sh  15 comprobaciones reales (Docker, root)
Dockerfile, docker-compose.yml, Makefile
docs/                 00_EMPEZAR_AQUI, 01_EL_SUBJECT, 02_GUIA, 03_DEFENSA, NOTAS
```

## Decisiones que te van a preguntar

1. **`rchar` y no `read_bytes`** para el abuso por proceso: `rchar` cuenta todo
   lo leído (incluida caché); `read_bytes` solo lo que vino del disco. Para
   detectar «leer mucho» lo primero es más sensible y más difícil de esquivar.
2. **Entropía con muestra de 128 KiB**: un fichero cifrado tiene ~8 bits/byte
   en cualquier trozo; no hace falta leer gigas ni consumir memoria.
3. **Línea base al arrancar**: se compara el estado actual contra el inicial;
   si el fichero ya era aleatorio de antes, no salta (no es un cambio).
4. **Nunca morir**: cada detección va en `try/except` dentro de `step()` y el
   bucle principal tiene otro `try`; un `/proc` ilegible no tumba el daemon.
5. **Doble fork**: el proceso se desprende de la terminal, `chdir("/")`,
   stdio a `/dev/null`, y deja su pid en `/run/irondome.pid`.

## Documentación

- [`docs/00_EMPEZAR_AQUI.md`](docs/00_EMPEZAR_AQUI.md)
- [`docs/01_EL_SUBJECT.md`](docs/01_EL_SUBJECT.md)
- [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md)
- [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md)
- [`docs/NOTAS.md`](docs/NOTAS.md)

## Notas de seguridad y ética

Herramienta defensiva de laboratorio; pide root porque lee `/proc`. No la uses como único sistema de detección: complementa copias 3-2-1, EDR y auditoría, y no vigiles rutas con datos personales sin autorización.

## Aprendizajes clave

- Las tres señales (lectura, CPU+nombre, entropía) se complementan: si el atacante esconde una, delata otra.
- `rchar` incluye caché y `read_bytes` solo disco: para «leer mucho» `rchar` es más sensible.
- Entropía de Shannon: texto ≈ 4–5 bits/byte, cifrado ≈ 8; con 128 KiB de muestra basta.
- La línea base evita falsos positivos con JPEG/ZIP que ya eran aleatorios; lo relevante es el cambio o un fichero nuevo raro.
- Un daemon robusto: doble fork, pidfile, señales controladas y cada comprobación dentro de `try/except`.


## Punto final — aprendizaje

El proyecto se cierra con [`docs/04_APRENDIZAJE.md`](docs/04_APRENDIZAJE.md):
checklist de lo que tienes que saber hacer, autoexamen de 6 preguntas y
micro-reto. La guía extendida está en [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md)
y el guion de defensa en [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md).
