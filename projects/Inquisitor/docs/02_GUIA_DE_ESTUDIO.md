# Inquisitor — guía de estudio: ARP, MITM y libpcap

Lee con `src/inquisitor.c` abierto. El programa son ~600 líneas de C; aquí
está lo importante de cada bloque.

---

## 1. ARP: por qué el ataque funciona

**ARP** (Address Resolution Protocol) traduce IP → MAC dentro de una red
Ethernet. Cuando una máquina quiere hablar con `10.77.0.30`:

1. Mira su tabla ARP; si no está, manda un *request* broadcast:
   «¿quién tiene 10.77.0.30?» (eth dst `ff:ff:ff:ff:ff:ff`).
2. El dueño contesta con un *reply* unicast: «yo, mi MAC es `aa:bb:…`».
3. La máquina guarda `10.77.0.30 → aa:bb:…` en su caché ARP.

**El fallo de diseño**: ARP no autentica. Cualquiera puede mandar un *reply*
no solicitado y la víctima actualiza su caché (el kernel acepta replies
aunque no haya pedido nada). Eso es el ARP spoofing/poisoning.

### Formato del frame (42 bytes, `build_arp`)

```
offset  tamaño  campo
 0      6       Ethernet dst MAC
 6      6       Ethernet src MAC
12      2       EtherType = 0x0806 (ARP)
14      2       htype = 1 (Ethernet)
16      2       ptype = 0x0800 (IPv4)
18      1       hlen = 6
19      1       plen = 4
20      2       op = 2 (reply)
22      6       sender MAC   (sha)
28      4       sender IP    (spa)
32      6       target MAC   (tha)
38      4       target IP    (tpa)
```

`build_arp()` rellena todo eso en un `uint8_t f[42]`. Las IPs van en orden
de red (ya están en `network byte order`), así que `memcpy(&f[28], &spa, 4)`
funciona tal cual.

---

## 2. Full duplex: los dos venenos

Con `A = (IP-src, MAC-src)` y `B = (IP-target, MAC-target)`, y el atacante `M`:

| Lo que envías | Ethernet dst | sha / spa | tha / tpa | Efecto |
|---|---|---|---|---|
| a **A** | `MAC_A` | `MAC_M` / `IP_B` | `MAC_A` / `IP_A` | A cree: `IP_B → MAC_M` |
| a **B** | `MAC_B` | `MAC_M` / `IP_A` | `MAC_B` / `IP_B` | B cree: `IP_A → MAC_M` |

`poison_once()` manda los dos replies. El hilo `poison_loop` lo repite cada
1 s (con `usleep` en trozos de 100 ms para mirar `g_stop`).

### Restauración

`restore_arp()` manda las verdades:

| a | sha / spa | Efecto |
|---|---|---|
| A | `MAC_B` / `IP_B` | `IP_B → MAC_B` |
| B | `MAC_A` / `IP_A` | `IP_A → MAC_A` |

5 pares de replies, 100 ms entre ellos. Al `Ctrl+C` (`SIGINT`) o `SIGTERM`,
`on_signal` pone `g_stop = 1`, el bucle sale, `pthread_join` espera al hilo
de veneno, se restaura y se sale con 0.

### `ip_forward`

Reenviar es del kernel: `net.ipv4.ip_forward=1`. Sin eso, el atacante recibe
los paquetes, ve que la IP destino no es suya y los tira → la víctima pierde
la conexión. `set_ip_forward()` lee el valor; si ya es 1 (el compose lo fija
con `sysctls`) no toca nada; si era 0 intenta escribir 1 y al salir lo deja
como estaba. Si `/proc/sys` es de solo lectura avisa y sigue.

### Cómo elegir la interfaz

`pick_iface()` recorre `getifaddrs()`: para cada IPv4 no loopback y UP,
compara `(addr & mask)` con `(IP_src & mask)` → la interfaz en la subred de
las víctimas. Si ninguna, la primera no loopback. Se puede forzar con `-i`.
`get_iface_info()` saca la MAC con `ioctl(SIOCGIFHWADDR)` y la IP con
`SIOCGIFADDR`.

---

## 3. Capturar con libpcap

```c
pcap_t *cap = pcap_open_live(c->iface, 65535, 1 /*promisc*/, 200, errbuf);
pcap_compile(cap, &fp, "tcp and port 21", 1, PCAP_NETMASK_UNKNOWN);
pcap_setfilter(cap, &fp);
pcap_setnonblock(cap, 1, errbuf);
int fd = pcap_get_selectable_fd(cap);
```

- **`pcap_open_live`**: abre un socket de captura en modo promiscuo. Necesita
  `CAP_NET_RAW` (en Docker: `cap_add: [NET_RAW]`).
- **Filtro BPF** `tcp and port 21`: el propio kernel descarta lo que no sea
  TCP del puerto 21; el proceso no se despierta por el resto del tráfico.
- **`pcap_setnonblock` + `poll`** (la parte que costó): con captura por mmap,
  `pcap_next_ex` puede quedarse esperando aunque el timeout expirase, y el
  `Ctrl+C` no se atiende hasta que pase un paquete. Con nonblock + poll de
  200 ms, el bucle revisa `g_stop` siempre. Cuando `poll` dice que hay datos,
  se drena el buffer con `while (pcap_next_ex(...) == 1)`.
- **`pcap_inject`** en un **segundo** handle (`send_handle`) manda los frames
  ARP sin interferir con el de captura.

### `pcap_open_live(iface, 68, 0, 1, errbuf)` para inyectar

Snaplen 68 (lo mínimo que libpcap acepta sin quejarse), no promiscuo, timeout
1 ms. Solo se usa `pcap_inject`.

---

## 4. Procesar un paquete TCP (`process_packet`)

1. Comprobar Ethernet ≥ 14, EtherType `0x0800` (IPv4).
2. `ihl = (pkt[14] & 0x0f) * 4`; comprobar que hay ≥ 20.
3. `pkt[14+9] == 6` → TCP.
4. `src_ip` / `dst_ip` en los offsets 12 y 16 del IP; `sport`/`dport` en los
   primeros 4 bytes del TCP.
5. Descartar si ni `sport` ni `dport` es 21.
6. `data_off = (tcp[12] >> 4) * 4`; el payload empieza en `tcp + data_off`.
7. Determinar la dirección:
   - `dport == 21` → **cliente → servidor** (`dir = 0`);
   - `sport == 21` → **servidor → cliente** (`dir = 1`).
8. `flow_get(cip, cport, sip, sport)` encuentra o crea el flujo.
9. `ftp_feed()` añade el payload al buffer de esa dirección y parte por `\n`.

### `handle_ftp_line`

- Si `from_client == 0`: en modo `-v` imprime `[FTP] S: …`; si no, no hace nada.
- Si `from_client == 1`:
  - `-v` → `[FTP] C: …` (así se ven `USER` y `PASS`, el bonus).
  - Si empieza por `RETR `, `STOR `, `APPE ` o `STOU ` → imprime
    `[FTP] CMD nombre` **siempre** (es el mandatory).
- `starts_with_ci` usa `strncasecmp` porque los comandos FTP no distinguen
  mayúsculas.

### Por qué buffers de línea por flujo

Un comando puede venir partido en dos segmentos TCP (MSS pequeño, retransmisión,
…). Si hicieras `printf` del payload crudo, perderías líneas o imprimirías
basura. El flujo guarda el sobrante hasta el siguiente `\n`.

---

## 5. Argumentos y errores

```
./inquisitor [-v] [-i IFACE] <IP-src> <MAC-src> <IP-target> <MAC-target>
```

- `-h` → ayuda, exit 0.
- 4 posicionales exactos: menos o más → exit 2.
- IPs: `inet_pton(AF_INET, …)`; si no, mensaje y exit 2.
- MAC: `sscanf("%2x:%2x:%2x:%2x:%2x:%2x%c", …)` debe leer exactamente 6 y no
  dejar sobras; si no, exit 2.
- `IP-src == IP-target` → error.
- `-i` sin argumento → error.
- Cualquier opción desconocida → error.
- `ip_forward` imposible → aviso, sigue.
- `pcap_open_live`/`pcap_setfilter` falla (permisos/interfaz) → mensaje y
  exit 1, restaurando `ip_forward` si se cambió.

---

## 6. El laboratorio y los tests

`docker-compose.yml` levanta:

- **attacker** (`10.77.0.10`): imagen con gcc + libpcap-dev; `cap_add:
  [NET_RAW, NET_ADMIN]`, `sysctls: net.ipv4.ip_forward=1`.
- **client** (`10.77.0.20`): python:3.12-slim; ejecuta `tests/client.py`.
- **ftp** (`10.77.0.30`): python + pyftpdlib anónimo con escritura.

`tests/lab_test.sh` (14 checks) hace:

1. `docker compose up -d --build` y espera al 21.
2. Lee las MAC reales de cliente y servidor dentro de los contenedores.
3. Conecta una vez (crea la entrada ARP).
4. Prueba argumentos inválidos.
5. Lanza `inquisitor -v …` en segundo plano dentro del atacante.
6. Comprueba en `/proc/net/arp` del cliente que `10.77.0.30` apunta a la MAC
   del atacante.
7. Ejecuta el cliente FTP (sube `secreto_42.txt`, baja `informe.pdf`).
8. Busca en el log del atacante `STOR secreto_42.txt`, `RETR informe.pdf`,
   `USER anonymous`, `PASS`, `S: …`.
9. `pkill -INT -x inquisitor` y espera a que termine.
10. Verifica `ARP tables restored` en el log y que `/proc/net/arp` del cliente
    vuelve a la MAC real del servidor.
11. Vuelve a ejecutar el cliente FTP para comprobar que no se rompió nada.

---

## 7. Qué se rompe y cómo se diagnostica

| Síntoma | Causa | Arreglo |
|---|---|---|
| `pcap_open_live: You don't have permission` | falta `cap_add: NET_RAW` o no eres root | añade la capability / `sudo` |
| el FTP se queda colgado al conectar | solo envenenaste una dirección, o `ip_forward=0` | revisa `poison_once` y `sysctls` |
| Ctrl+C no para | pcap bloqueante (mmap) | nonblock + poll (ya está) |
| no aparecen nombres | filtro mal, o miras el canal de datos | filtro `tcp and port 21`; `RETR/STOR` |
| `Pool overlaps` en compose | subred 172.x en uso | usa 10.77.0.0/24 (ya está) |
| el cliente ve la MAC buena tras envenenar | el veneno no llega (interfaz equivocada) | `-i eth0` o revisa `pick_iface` |
| ARP no se restaura | proceso matado con `SIGKILL` | no hay handler; reinicia el lab / mina `ip neigh` |
| `ip_forward` warning | `/proc/sys` read-only en el contenedor | el compose ya lo fija a 1; no es bloqueante |
