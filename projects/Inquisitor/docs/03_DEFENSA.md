# Inquisitor — guion de defensa

## 1. Demo en 3 comandos

```bash
cd projects/Inquisitor
make test        # 8/8 argumentos
make lab-test    # 14/14 con Docker y FTP real (deja el lab apagado)
```

Para enseñarlo en vivo:

```bash
docker compose up -d --build
MC=$(docker exec inquisitor-client cat /sys/class/net/eth0/address | tr -d '\r\n')
MS=$(docker exec inquisitor-ftp cat /sys/class/net/eth0/address | tr -d '\r\n')
docker exec inquisitor-client python3 -c "import socket;s=socket.create_connection(('10.77.0.30',21),3);s.close()"
docker exec -it inquisitor-attacker ./inquisitor -v -i eth0 10.77.0.20 $MC 10.77.0.30 $MS
# en otra terminal:
docker exec inquisitor-client python3 /tests/client.py
# y el ARP:
docker exec inquisitor-client cat /proc/net/arp        # IP ftp -> MAC atacante
# Ctrl+C en la sesión del inquisitor -> "ARP tables restored"
docker exec inquisitor-client cat /proc/net/arp        # IP ftp -> MAC real
docker compose down
```

## 2. Matriz requisito → prueba

| El evaluador pide… | Tú haces… | Qué se ve |
|---|---|---|
| 4 parámetros | `./inquisitor` con basura | exit 2 y usage |
| solo IPv4 | IP `999.1.1.1` | exit 2 |
| full duplex | `/proc/net/arp` de las dos víctimas | las dos apuntan al atacante |
| sniffing FTP | `client.py` mientras corre | `[FTP] STOR …`, `[FTP] RETR …` |
| `-v` login | log con `-v` | `USER anonymous`, `PASS …` |
| restaurar | Ctrl+C | log `ARP tables restored`; ARP vuelve |
| no rompe la red | `client.py` otra vez | sube y baja sin problema |
| entorno sin intervención | `make lab-test` | levanta, prueba y apaga |
| bonus | `-v` | todo el tráfico C:/S: |

## 3. Las tres frases de memoria

1. **Qué hace**: «envenena el ARP de dos víctimas en ambos sentidos para
   colocarse en medio; reenvía el tráfico y con libpcap lee el canal de
   control FTP para mostrar los nombres de fichero en tiempo real; al parar
   restaura las tablas ARP».
2. **Cómo se usa**: «`./inquisitor [-v] <IP-src> <MAC-src> <IP-target>
   <MAC-target>`; `make lab-test` lo demuestra de principio a fin».
3. **Por qué así**: «ARP no se autentica; hacen falta los dos venenos y
   `ip_forward=1`; para no bloquear Ctrl+C la captura va en no bloqueante con
   poll; al salir se mandan replies con las MAC verdaderas».

## 4. Preguntas trampa

**P: ¿Por qué envenenar en los dos sentidos?**
R: Porque el cliente tiene que enviar al atacante lo que va al servidor y el
servidor lo que va al cliente. Si solo envenenas al cliente, las respuestas
del servidor van directas y el FTP no completa (el three-way handshake no
termina).

**P: ¿Por qué `ip_forward=1`? Si no, ¿qué pasa?**
R: El kernel del atacante recibe paquetes cuya IP destino no es la suya. Sin
forwarding los descarta y la víctima pierde la conexión. El compose lo fija
con `sysctls`, y el programa lo comprueba y lo restaura si lo cambia.

**P: ¿Qué campos lleva un ARP reply?**
R: Ethernet dst (MAC víctima), Ethernet src (nuestra MAC), EtherType 0x0806;
htype 1, ptype 0x0800, hlen 6, plen 4, op 2; sender MAC/IP (lo que la víctima
va a creer), target MAC/IP (la víctima). 42 bytes.

**P: ¿Por qué se manda unicast y no broadcast?**
R: Porque sabemos la MAC de la víctima (es un parámetro). Unicast es más
limpio, no despierta al resto de la red y no ensucia. Los switches lo entregan
solo a ella.

**P: ¿Por qué no `arpspoof`?**
R: Porque el subject pide un programa propio y `arpspoof` no muestra nombres
FTP. Aquí los frames ARP se construyen a mano y el sniffer es nuestro.

**P: ¿Cómo sabes qué paquetes son FTP?**
R: Filtro BPF `tcp and port 21` y, en el procesado, se comprueba que el
puerto 21 esté en origen o destino. Además se separa la dirección: `dport 21`
es cliente→servidor; `sport 21` es servidor→cliente.

**P: ¿De dónde salen los nombres de fichero, del canal de datos?**
R: No: del canal de control (puerto 21). En FTP el cliente manda
`RETR nombre.pdf` o `STOR nombre.txt` por el control; el canal de datos solo
lleva el contenido. Buscar en el 21 es lo correcto y además funciona con
cualquier modo (activo/pasivo).

**P: ¿Qué pasa si un comando viene partido en dos paquetes?**
R: `struct ftpflow` guarda un buffer de línea por flujo y por dirección; el
payload se va acumulando hasta que llega `\n`. Así se reensambla el comando
aunque llegue en dos segmentos.

**P: ¿Por qué no usas `pcap_loop`?**
R: Porque `pcap_loop` bloquea hasta que llegan paquetes y Ctrl+C no se
atendería hasta el siguiente paquete (o nunca, con mmap ignorando el
timeout). Con modo no bloqueante y `poll` de 200 ms, el bucle comprueba
`g_stop` constantemente. Lo descubrí en las pruebas: el SIGINT no paraba el
programa.

**P: ¿Cómo restauras exactamente?**
R: Al recibir SIGINT/SIGTERM se pone `g_stop=1`; el hilo de veneno termina;
`restore_arp` manda 5 pares de ARP replies: a A con `sha=MAC_B, spa=IP_B` y a
B con `sha=MAC_A, spa=IP_A`. Las víctimas actualizan su caché a las MAC
reales. En el test se ve en `/proc/net/arp` del cliente y el FTP vuelve a
funcionar.

**P: ¿Y si matan el proceso con SIGKILL?**
R: No hay handler posible; las víctimas quedarían apuntando al atacante hasta
que expiren o reciban un ARP correcto. En el lab se arregla reiniciando los
contenedores. Se documenta como limitación.

**P: ¿Por qué hilo para el veneno y no el mismo bucle?**
R: Porque el bucle principal está esperando en `poll` la captura. El hilo
repite el veneno cada segundo mientras tanto. Se une con `pthread_join` al
salir para no restaurar mientras todavía se esté enviando un veneno.

**P: ¿Cómo se compila y qué dependencias tiene?**
R: `make` → `gcc -O2 -Wall -Wextra -Wpedantic -std=c11 -o inquisitor
src/inquisitor.c -lpcap -lpthread`. Solo libpcap y pthreads (en Debian:
`libpcap-dev`). El Dockerfile lo compila todo.

**P: ¿Por qué elegiste 10.77.0.0/24 en el compose?**
R: Porque Docker asigna automáticamente /16 en 172.17-172.31 y puede solapar
con otra red. 10.77.0.0/24 es privada, no usada por Docker y más que
suficiente para tres contenedores; con IPs fijas las MAC y los ARP son
estables.
