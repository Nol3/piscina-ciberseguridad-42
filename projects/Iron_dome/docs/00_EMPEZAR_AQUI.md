# Iron Dome — empieza aquí

> Módulo 6 (opcional) de la Piscine de Ciberseguridad de 42. Subject v1.00.
> Daemon root que detecta lectura de disco abusiva, actividad cripto intensa y
> cambios de entropía; escribe alertas en `/var/log/irondome/irondome.log`.

## 1. Estado verificado

| Comprobación | Resultado |
|---|---|
| Tests unitarios (Windows + Debian) | **12/12 OK** |
| Integración en Docker (Debian, root) | **15/15 OK** |
| Memoria del daemon | 9 MB (< 100 MB) |
| Root obligatorio | sin root → exit 1 con mensaje |
| Daemon (doble fork) + pidfile | sí; SIGTERM para y limpia pid |
| `openssl speed` detectado | sí (`crypto`) |
| `dd` 32 MB detectado | sí (`disk_read`) |
| Cambio de entropía + fichero nuevo | sí (`entropy`) |

## 2. Plan de estudio en tres pasadas

### Pasada 1 — el contrato (10 min)

`01_EL_SUBJECT.md` te da la lista: root, daemon, <100 MB, nunca morir, ruta
por argumento (o por defecto), tres detecciones, log en
`/var/log/irondome/irondome.log`, **test suite obligatoria** (es lo que se
evalúa).

### Pasada 2 — cómo lo detecta (45 min)

Con `02_GUIA_DE_ESTUDIO.md` y el código abierto:

1. **Entropía de Shannon**: `H = -Σ p·log2(p)`; texto ~4-5 bits/byte,
   aleatorio/cifrado ~8. En `dome/entropy.py`.
2. **Línea base**: `Monitor.baseline()` guarda `{path: (size, mtime, H)}`; en
   cada pasada se compara y se alerta si `|H−H0| ≥ 0.5` o si aparece un
   fichero nuevo con H ≥ 7.5.
3. **Disco**: `/proc/diskstats` (sectores leídos de discos completos) da la
   tasa global; `/proc/<pid>/io` (`rchar`) da la tasa por proceso.
4. **Cripto**: `/proc/<pid>/{comm,cmdline,stat}`; si el nombre/órdago contiene
   `openssl`, `gpg`, `cryptsetup`… y el delta de CPU supera el 50 % de un
   núcleo → alerta.
5. **Daemon**: doble fork + `setsid` + stdio a `/dev/null`; el pid en
   `/run/irondome.pid`; señales TERM/INT para parar.

### Pasada 3 — demo en Docker (10 min)

```bash
make test          # unitarios
make docker-test   # 15 comprobaciones reales como root en Debian
```

O a mano, dentro de `make up`:

```bash
mkdir -p /tmp/w && echo 'texto repetido' > /tmp/w/a.txt
python3 /app/irondome --foreground --interval 0.5 --log-file /tmp/w/log \
        --read-rate-mb 1 --proc-read-mb 1 /tmp/w &
head -c 4096 /dev/urandom > /tmp/w/a.txt   # entropía cambia
head -c 4096 /dev/urandom > /tmp/w/x.bin   # fichero nuevo raro
tail -f /tmp/w/log
```

## 3. Las tres decisiones que te van a preguntar

1. **`rchar` para el abuso por proceso** (incluye caché) y `/proc/diskstats`
   para la tasa global: dos ángulos del mismo fenómeno.
2. **Línea base + delta**: solo alerta si la entropía **cambia**; un fichero
   comprimido o una imagen ya aleatoria de antes no genera ruido.
3. **Nunca morir**: cada check va en `try/except`; el bucle también; se
   registra `[ALERT] internal` si algo falla y se sigue.

Ahora `03_DEFENSA.md`.
