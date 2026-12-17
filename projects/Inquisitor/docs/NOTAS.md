# Inquisitor — notas de fondo: ARP, MITM y FTP

## 1. Capas de red: dónde encaja ARP

- **Capa 2 (enlace)**: Ethernet, direcciones MAC. ARP vive aquí (sobre
  Ethernet, con EtherType 0x0806).
- **Capa 3 (red)**: IP, direcciones lógicas. Dentro de una LAN, para enviar un
  paquete IP a una IP vecina, la máquina necesita la MAC de esa IP → ARP.
- **Capa 4 (transporte)**: TCP (puertos) y UDP.
- **Capa 7**: FTP, HTTP…

Un *switch* reenvía por MAC; un *router* por IP. ARP solo actúa dentro de la
misma subred (broadcast). Por eso el laboratorio pone las tres máquinas en
`10.77.0.0/24`.

## 2. ARP en detalle

- **Request**: eth dst broadcast, op=1, tha/tpa a cero o rellenos; «¿quién
  tiene esta IP?».
- **Reply**: unicast, op=2; dice «esta IP es esta MAC».
- **Caché ARP**: tabla IP→MAC con caducidad (decenas de segundos en Linux,
  `gc_stale_time`). Por eso el veneno se reenvía cada segundo.
- **Gratuitous ARP**: un reply no solicitado; Linux lo acepta y actualiza la
  caché. Es lo que explota el ataque.
- **Mitigación**: *Dynamic ARP Inspection* (DAI) en switches gestionados,
  entradas ARP estáticas en hosts críticos, segmentación VLAN, o cifrado
  (TLS/SSH) para que escuchar no sirva de nada.

## 3. Ataque de intermediario (MITM)

Fases típicas del ARP MITM:

1. **Reconocimiento**: descubrir víctimas y sus MAC (`ip neigh`, `arp -a`,
   `nmap -sn`).
2. **Envenenamiento**: ARP replies falsos en ambos sentidos (full duplex).
3. **Reenvío**: `ip_forward=1` (o forwarding en espacio de usuario) para no
   cortar la conexión.
4. **Interceptación**: sniffer (libpcap, tcpdump, Wireshark) o modificación.
5. **Restauración**: al terminar, devolver las entradas a sus MAC reales.

Riesgos de «no reenviar»: la víctima pierde conectividad; el usuario sospecha.
Riesgos de no restaurar: dejas la red rota y es fácil de detectar.

## 4. FTP: dos conexiones

FTP es peculiar: usa **dos** conexiones TCP.

1. **Control** (puerto 21): comandos y respuestas en texto: `USER`, `PASS`,
   `SYST`, `PWD`, `TYPE`, `PASV`, `RETR nombre`, `STOR nombre`, `QUIT`…
2. **Datos** (puerto 20 en modo activo, o un puerto efímero elegido por el
   servidor en modo pasivo `PASV`): contenido del fichero o listados.

Por eso el nombre del fichero solo se ve en el canal de control. El contenido
va en claro en FTP clásico (sin TLS): una razón más para usar SFTP/FTPS.

### Detalles del control

- Cada comando es una línea terminada en `\r\n`.
- El servidor responde con código de 3 dígitos (`220`, `331`, `230`, `150`,
  `226`, `530`…).
- `RETR` = descargar; `STOR` = subir; `APPE` = añadir; `STOU` = subir con
  nombre único; `LIST`/`NLST` = listados.
- El login va antes: `USER anonymous`, `PASS correo`. En claro. Es lo que
  enseña el `-v` (bonus).

## 5. libpcap

- API C para capturar e inyectar paquetes (base de tcpdump, Wireshark, …).
- `pcap_open_live(iface, snaplen, promisc, to_ms, errbuf)`: abre captura.
- `pcap_compile` + `pcap_setfilter`: filtro **BPF** compilado (los filtros de
  tcpdump: `tcp and port 21`).
- `pcap_next_ex`: siguiente paquete (1), timeout (0), error (-1). Con mmap
  puede bloquearse y no respetar el timeout → usar `pcap_setnonblock` +
  `pcap_get_selectable_fd` + `poll`.
- `pcap_inject`: envía un frame por la interfaz (como si saliera de la máquina).
- Requiere `CAP_NET_RAW` (o root).

## 6. Docker: lo que hace falta para ARP

- **Misma red L2**: una red `bridge` propia con IPAM fijo. Sin NAT de por
  medio entre víctimas.
- **`cap_add: NET_RAW`**: para sockets crudos / pcap.
- **`cap_add: NET_ADMIN`** + `sysctls: net.ipv4.ip_forward=1`: para que el
  kernel enrute.
- **IPs fijas**: `/proc/net/arp` y las MAC deben ser estables entre pruebas.
- **Subred fuera de 172.17-172.31**: Docker crea redes /16 por defecto y
  puede solapar (`Pool overlaps with other one`).

## 7. Detección y defensa (Blue Team)

- **ARP estático** en routers/servidores o **DAI** en el switch.
- **Detección**: dos MAC distintas para una IP; ARP replies no solicitados;
  cambios frecuentes de la tabla ARP; herramientas como `arpwatch`.
- **Cifrado** de extremo a extremo (TLS, SSH, SFTP): el MITM ve texto cifrado.
- **Segmentación** de red; no mezclar invitados con servidores.
- **Monitorización**: NIDS como Suricata/Zeek detectan ARP flux y exceso de
  replies.

## 8. Glosario

- **ARP**: protocolo de resolución de direcciones IP→MAC.
- **ARP poisoning/spoofing**: enviar ARP falsos para manipular la caché de otra máquina.
- **MITM**: man in the middle.
- **full duplex** (aquí): envenenar a ambas víctimas.
- **ip_forward**: bit del kernel que permite reenviar paquetes entre interfaces.
- **BPF**: filtro de paquetes (tcpdump syntax).
- **libpcap**: librería de captura de paquetes.
- **promiscuo**: modo en que la interfaz entrega todo el tráfico del segmento.
- **MAC**: dirección física de 48 bits.
- **FTP control / data**: puertos 21 y 20 (activo) o efímero (pasivo).
- **PASV**: modo pasivo de FTP (el servidor abre el puerto de datos).
- **DAI**: Dynamic ARP Inspection.
