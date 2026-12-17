# Inquisitor — el subject, analizado

> Fuente: `piscine-cibersecurity/subjects/inquisitor.pdf` (v1.00).

## 1. Requisitos [PDF]

- Programa llamado **`inquisitor`**, Linux (dentro de contenedor o VM).
- Con contenedores: incluir **Dockerfile o docker-compose.yaml** y un
  **Makefile** que levante todo el entorno **sin intervención del usuario**.
- Recibe **al menos estos 4 parámetros**:
  `<IP-src> <MAC-src> <IP-target> <MAC-target>`
- **Solo IPv4**.
- **Nunca debe pararse inesperadamente** y debe manejar los errores de entrada.
- Debe:
  - hacer **ARP poisoning en los dos sentidos (full duplex)**;
  - al parar el ataque (**CTRL+C**), **restaurar las tablas ARP**;
  - ver **los nombres de ficheros intercambiados** entre cliente y servidor
    FTP **en tiempo real**.
- Se puede usar **libpcap** para snifar (C, C++, Python…).
- Hay que **probar que funciona** con una **suite de tests con una conexión
  FTP real**, además del resto de tests.
- Bonus: **`-v` (verbose)** que muestra **todo** el tráfico FTP, incluido el
  login.

## 2. Contrato → cómo se cumple

| Requisito | Dónde |
|---|---|
| `inquisitor` Linux | `src/inquisitor.c` → binario `inquisitor` |
| 4 parámetros | `main()`: exactamente 4 posicionales; `-i` y `-v` extra |
| solo IPv4 | `inet_pton(AF_INET, ...)`; valida y rechaza otra cosa |
| maneja errores | validación → exit 2; `pcap_*`/`ioctl` → mensajes y exit 1 |
| no se para | Señales INT/TERM controladas; errores de pcap se reportan; nunca `abort` |
| full duplex | `poison_once()`: ARP reply a src (dice target→MAC atacante) y a target (dice src→MAC atacante) |
| restaurar al parar | `restore_arp()` con las MAC verdaderas ×5; `SIGINT`/`SIGTERM` → `g_stop` |
| nombres FTP en tiempo real | pcap `tcp and port 21` + reensamblado + `RETR/STOR/APPE/STOU` |
| libpcap | `pcap_open_live`, `pcap_compile`, `pcap_inject`, `pcap_next_ex` |
| Docker + Makefile sin intervención | `docker-compose.yml` (3 servicios, IPs fijas), `make lab-test` |
| tests con FTP real | `tests/lab_test.sh` (14 checks), `tests/client.py` + `ftp_server.py` |
| bonus `-v` | todas las líneas `C:`/`S:`, incluidas `USER`, `PASS` |

## 3. Decisiones

### 3.1 C + libpcap (y no Python/scapy)

- El subject nombra libpcap; en C se ve el frame a pelo (estructura ARP de
  42 bytes), el filtro BPF y el control de pcap.
- Scapy sería más corto, pero añade dependencia y esconde el protocolo; y el
  bonus de «entender lo que haces» se defiende peor.
- Compilado en Debian con `gcc -O2 -Wall -Wextra -Wpedantic` (sin warnings).

### 3.2 Direcciones del ataque

Con `A = (IP-src, MAC-src)` y `B = (IP-target, MAC-target)`, el atacante M:
- a **A**: reply `sha=MAC_M, spa=IP_B, tha=MAC_A, tpa=IP_A` →
  A apunta `IP_B → MAC_M`.
- a **B**: reply `sha=MAC_M, spa=IP_A, tha=MAC_B, tpa=IP_B` →
  B apunta `IP_A → MAC_M`.

Y al restaurar, con las MAC reales:
- a **A**: `sha=MAC_B, spa=IP_B, tha=MAC_A, tpa=IP_A` → `IP_B → MAC_B`.
- a **B**: `sha=MAC_A, spa=IP_A, tha=MAC_B, tpa=IP_B` → `IP_A → MAC_A`.

Los replies van *unicast* a cada víctima (eth_dst = su MAC), no broadcast.

### 3.3 Reenviar sin cortar la conexión

Sin `ip_forward=1` las víctimas pierden la conexión y el evaluador lo nota.
`set_ip_forward()` lee `/proc/sys/net/ipv4/ip_forward`; si ya es 1 (el compose
lo fija con `sysctls`) no escribe; si no, escribe 1 y guarda el valor previo
para restaurarlo al salir. Si `/proc/sys` es de solo lectura y el valor no era
1, avisa pero sigue (mejor degradar que abortar).

### 3.4 Qué interfaz usar

- `-i IFACE` si se pasa.
- Si no: `pick_iface()` con `getifaddrs()`, busca la interfaz no-loopback cuya
  `(ip & máscara)` coincide con `IP-src`, es decir, la que está en la misma
  subred que las víctimas.
- Si ninguna coincide, la primera no-loopback con IPv4; si no hay, exit 1.

### 3.5 Captura: no bloqueante + poll

Es el fallo que salió en las pruebas: con captura **por mmap**,
`pcap_next_ex` podía quedarse esperando **indefinidamente** aunque el timeout
fuera de 200 ms; el `SIGINT` ponía `g_stop=1` pero el `while` seguía
bloqueado en `pcap_next_ex`. La solución:

1. `pcap_setnonblock(cap, 1, ...)`.
2. `poll(pcap_get_selectable_fd(cap), POLLIN, 200 ms)`.
3. Cuando hay datos, drenar con `while ((r = pcap_next_ex(...)) == 1)`.
4. Si no hay datos, `poll` vuelve a los 200 ms y se mirra `g_stop`.

Con esto Ctrl+C responde en ≤ 200 ms pase o no tráfico.

### 3.6 Sniffing FTP: canal de control

- El filtro BPF es `tcp and port 21`. El **canal de datos** usa puertos
  PASV efímeros (21100-21110 en el lab); los **nombres** viajan en el canal de
  control: `RETR informe.pdf`, `STOR secreto_42.txt`, `APPE`, `STOU`.
- `struct ftpflow` guarda hasta 16 conexiones (IP/puerto cliente, IP/puerto
  servidor) y un buffer de línea por dirección. El payload TCP se añade al
  buffer; cada `\n` dispara `handle_ftp_line()`: así un comando partido en dos
  segmentos se imprime completo.
- `-v`: imprime `[FTP] C: <línea>` y `[FTP] S: <línea>` (login incluido).
- Sin `-v`: solo `[FTP] RETR nombre`, `[FTP] STOR nombre`, etc.

### 3.7 Señales y terminación

- `SIGINT`/`SIGTERM`: `g_stop = 1` (flag `volatile sig_atomic_t`). El bucle
  sale; se hace `pthread_join` del hilo de veneno; `restore_arp()` envía 5
  pares de replies correctos; se restaura `ip_forward`; `pcap_close`; exit 0.
- `SIGPIPE` ignorado (escribir a stdout redirigido podría matar el proceso).
- El hilo de veneno repite cada 1 s por si las víctimas re-aprenden la MAC
  real (o si su tabla expira).

### 3.8 El laboratorio Docker

| Servicio | IP | Imagen | Papel |
|---|---|---|---|
| attacker | 10.77.0.10 | build local (debian + gcc + libpcap) | inquisitor, `NET_RAW`+`NET_ADMIN`, `ip_forward=1` |
| client | 10.77.0.20 | python:3.12-slim | `ftplib`: `STOR` + `RETR` |
| ftp | 10.77.0.30 | python:3.12-slim + pyftpdlib | servidor FTP real (anónimo) |

- Red propia `10.77.0.0/24` en IPAM (no usar 172.17-172.31: Docker ya asigna
  /16 a otras redes y puede haber solape; pasó con 172.29).
- `tests/lab_test.sh` comprueba el ARP del cliente leyendo `/proc/net/arp`
  (no hay dependencias de iproute2 en el cliente), ejecuta el cliente FTP,
  valida el log del atacante y verifica la restauración.

## 4. Trampas

- **Solo envenenar una dirección** → el tráfico va en un sentido y el FTP se
  queda a medias.
- **Olvidar `ip_forward`** → la víctima pierde conectividad.
- **Restaurar solo a una víctima** → una se queda apuntando al atacante.
- **Buscar nombres en el canal de datos** (puerto 20/PASV) en vez del de
  control (21): ahí va el contenido, no el nombre.
- **No reensamblar por flujo**: comandos partidos se pierden.
- **Usar el mismo handle de pcap para capturar e inyectar** → comportamiento
  raro; mejor dos.
- **`pcap_next_ex` bloqueante + Ctrl+C**: el proceso no responde; usar
  nonblock + poll.
- **Olvidar `cap_add: NET_RAW`** (y `NET_ADMIN` para sysctls) en compose →
  `pcap_open_live: You don't have permission to capture on that device`.
- **IPs por DHCP** en el lab → las MAC cambian; usar IPs fijas.
- **No restaurar `ip_forward`** al salir (si lo cambiaste tú).
- **Argumentos sin validar**: `inet_pton`/`sscanf` y comprobar que la MAC tiene
  6 bytes; el subject exige manejar errores de entrada.
- **Red 172.29/16**: solapa con otras redes de Docker → compose falla con
  «Pool overlaps».
