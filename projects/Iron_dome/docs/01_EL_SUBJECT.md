# Iron Dome — el subject, analizado

> Fuente: `piscine-cibersecurity/subjects/irondome_optional.pdf` (v1.00).

## 1. Requisitos [PDF]

- **Opcional** («does not involve any experience»… es broma del subject).
- Programa llamado **`irondome`**, para **Linux**, en VM.
- Lenguaje libre.
- **Solo puede ejecutarse como root.**
- **Nunca debe superar 100 MB de memoria** en uso.
- **Debe manejar errores y no pararse inesperadamente en ningún caso.**
- Debe:
  - ejecutarse **en segundo plano como daemon**;
  - **monitorizar un área crítica indicada como argumento**; si hay más de un
    argumento, son varios ficheros/carpetas; si no hay ninguno, **una ruta por
    defecto** (el subject sugiere añadir ideas de qué carpetas importantes
    vigilar);
  - **detectar abuso de lectura de disco**;
  - **detectar uso intensivo de actividad criptográfica**;
  - **detectar cambios de entropía en los ficheros**.
- Todas las alertas en **`/var/log/irondome/irondome.log`**.
- **Suite de tests** para comprobar todas las propiedades (es lo que se evalúa).

## 2. Contrato → cómo se cumple

| Requisito | Dónde |
|---|---|
| `irondome` Linux | `irondome` (Python 3, shebang) |
| solo root | `main()`: `os.geteuid() != 0` → mensaje y exit 1 |
| < 100 MB | Python + dicts de línea base; medido: **9 MB** VmRSS |
| nunca parar | `step()` con `try/except` por check + bucle protegido |
| daemon | `dome/daemon.py`: doble fork, `setsid`, `chdir("/")`, stdio a /dev/null |
| rutas por argumento | `irondome [RUTA ...]`; por defecto `/home` |
| abuso de lectura | `check_disk()` (`/proc/diskstats`) y `check_proc_reads()` (`/proc/<pid>/io`) |
| actividad cripto | `check_crypto()` (`comm`, `cmdline`, delta de `utime+stime`) |
| cambio de entropía | `check_entropy()` contra la línea base de `baseline()` |
| log | `AlertLog` → `/var/log/irondome/irondome.log` (crea el dir 0750) |
| test suite | `tests/test_dome.py` (12) + `tests/integration.sh` (15) |

## 3. Decisiones

### 3.1 Qué es «comportamiento anómalo» aquí

Tres señales que un ransomware produce en un sistema Linux:

1. **Lee mucho**: para cifrar muchos ficheros hay que leerlos antes.
2. **Usa criptografía intensamente**: `openssl`, `gpg`, `cryptsetup`, `7z`…
   con la CPU a tope.
3. **Cambia la entropía de los ficheros**: texto legible (~4-5 bits/byte) pasa
   a datos cifrados (~8 bits/byte); además aparecen ficheros nuevos raros.

### 3.2 Lectura de disco: dos niveles

- **Global**: `/proc/diskstats`, campo 6 (`sectors read`) de discos completos
  (`sda`, `vda`, `nvme0n1`…; se excluyen particiones para no contar dos veces).
  ×512 bytes / intervalo → MB/s. Umbral por defecto 50 MB/s.
- **Por proceso**: `/proc/<pid>/io` → `rchar` (todos los bytes leídos, con
  caché) → MB/s por proceso. Umbral 25 MB/s. `rchar` es más sensible que
  `read_bytes` y no se puede esquivar con caché; se documenta la elección.
- **Por qué no `iotop`/`dd`**: son herramientas externas; el subject pide un
  programa propio y en la iMac no están garantizadas.

### 3.3 Actividad criptográfica

- Se escanea `/proc` cada pasada: `comm` (nombre), `cmdline` (argumentos) y
  `stat` (utime+stime en ticks).
- Si `comm` o `cmdline` contienen una palabra clave (`openssl`, `gpg`,
  `gpg2`, `cryptsetup`, `encfs`, `gocryptfs`, `ccrypt`, `veracrypt`,
  `truecrypt`, `age`, `sops`, `ssh-keygen`, `7z`, `zip`, `rar`…), se vigila
  su delta de CPU.
- `% CPU = delta_ticks / CLK_TCK / intervalo × 100`; si ≥ 50 % → alerta con
  pid, comm, palabra clave y %.
- **Falso positivo**: `unzip` de un paquete grande; se acepta (es una
  alerta, no un bloqueo).

### 3.4 Entropía

- **Shannon**: `H = -Σ p_i log2 p_i` sobre los primeros 128 KiB del fichero.
  - texto normal: ~4-5 bits/byte; ya comprimido (zip/jpg): ~7.9.
  - cifrado: ~8.0.
- **Línea base** al arrancar (`baseline()`), `{path: (size, mtime_ns, H)}`.
- Cada pasada **recalcula** el snapshot y compara:
  - `|H − H0| ≥ entropy_delta` (0.5) → `entropy change`.
  - fichero nuevo no visto antes con `H ≥ 7.5` → `new high-entropy file`.
- Se **actualiza** la línea base a la última foto: un cambio se alerta una vez.
- Límite de 20 000 ficheros (`max_files`) para acotar memoria y tiempo.

### 3.5 Daemon

- **Doble fork** clásico: el primer padre sale (devuelve el control a la
  shell), `setsid()` crea sesión nueva, el segundo fork asegura que no es
  líder de sesión, `umask(0o027)`, `chdir("/")`, stdin/stdout/stderr a
  `/dev/null`.
- **PID** en `/run/irondome.pid`; `SIGTERM`/`SIGINT` activan un flag que corta
  el bucle; al salir borra el pid y escribe `shutdown` en el log.
- **`--foreground`** no demoniza (útil para depurar y para los tests).
- **Códigos de salida**: 0 normal, 1 no root/log mal, 2 ninguna ruta existe.

### 3.6 Registro

- Formato: `2026-12-17T12:00:00Z [ALERT] entropy: ...` (UTC ISO-8601).
- `AlertLog` crea el directorio con modo 0750 y el fichero 0640 si no existe.
- Si no puede escribir (disco lleno, permisos), **no lanza**: el demonio debe
  seguir vivo.

### 3.7 Tests

- **Unitarios** (`test_dome.py`): entropía con valores conocidos; `/proc`
  simulado (`stat`, `cmdline`, `io`); `diskstats` simulado; las tres alertas
  disparadas y comprobadas en el log; `step()` no lanza con `/proc` roto.
- **Integración** (`integration.sh`, dentro de Debian como root): arranca el
  daemon de verdad, comprueba memoria, dispara `openssl speed` y `dd`,
  modifica ficheros, verifica las alertas, para con SIGTERM, comprueba el
  caso sin root y la ruta inexistente.

## 4. Trampas

- Olvidar **bajar privilegios** no: aquí es al revés, el subject exige root;
  si no, exit 1.
- Demonizar sin **cerrar stdout/stderr** → la shell se queda colgada.
- No quitar el pid file / no responder a SIGTERM.
- Contar **particiones y discos** en `/proc/diskstats` (doble conteo).
- Alertar de **cualquier** fichero con alta entropía en la primera pasada
  (falsos positivos con imágenes/zip ya existentes) → por eso hay línea base.
- Leer ficheros enteros para la entropía → memoria/tiempo; muestra de 128 KiB.
- `try/except` global que se coma los errores sin dejar rastro → aquí se
  registra `[ALERT] internal`.
- Hacer `snapshot` de un árbol enorme sin límite → 20 000 ficheros.
- **No incluir tests**: el subject lo dice explícito; sin suite el módulo no
  se defiende.
