# Inquisitor — empieza aquí

> Módulo 7 de la Piscine de Ciberseguridad de 42. Subject v1.00.
> ARP poisoning full-duplex + nombres de fichero FTP en tiempo real.

## 1. Estado verificado

| Comprobación | Resultado |
|---|---|
| Compilación (Debian, gcc, `-Wall -Wextra -Wpedantic`) | sin warnings |
| Argumentos inválidos (8 casos) | **8/8 OK** |
| Laboratorio Docker (`make lab-test`) | **14/14 OK** |
| ARP envenenado en el cliente | IP servidor → MAC atacante |
| FTP real a través del atacante | subida y descarga OK |
| Sniffer | `STOR secreto_42.txt`, `RETR informe.pdf` |
| Bonus `-v` | `USER`, `PASS`, respuestas `S:` |
| `SIGINT` | para, restaura ARP y la conectividad sigue |
| ARP restaurado | IP servidor → MAC real del servidor |

## 2. Plan de estudio en tres pasadas

### Pasada 1 — el contrato (10 min)

`01_EL_SUBJECT.md`: 4 parámetros (`IP-src`, `MAC-src`, `IP-target`,
`MAC-target`), solo IPv4, nunca pararse, ARP en **ambos sentidos**, restaurar
al parar, nombres de fichero FTP con libpcap, Dockerfile/compose + Makefile,
tests con FTP real, bonus `-v`.

### Pasada 2 — ARP y libpcap (50 min)

Con `02_GUIA_DE_ESTUDIO.md`:

1. **ARP**: qué es, por qué no tiene autenticación, qué campos tiene un
   *reply* y cómo se construye el frame de 42 bytes (`build_arp`).
2. **Full duplex**: a `src` se le dice «IP-target está en mi MAC»; a `target`,
   «IP-src está en mi MAC». Sin las dos, solo va en una dirección.
3. **Reenvío**: `ip_forward=1`; si no, la víctima pierde la conexión.
4. **Captura**: `pcap_open_live` + filtro `tcp and port 21`; **modo no
   bloqueante + `poll(200 ms)`** para atender Ctrl+C siempre.
5. **FTP**: el canal de control lleva `USER`, `PASS`, `RETR nombre`,
   `STOR nombre`…; se reensambla por flujo (cliente, puerto; servidor) y se
   imprimen las líneas con `RETR/STOR/APPE/STOU`.
6. **Restauración**: mismos frames con las MAC verdaderas; `SIGTERM/SIGINT`
   activan `g_stop` y el hilo de veneno se une (`pthread_join`).

### Pasada 3 — demo (10 min)

```bash
make test        # 8 checks de argumentos
make lab-test    # 14 checks con Docker (FTP real)
```

O a mano: `docker compose up -d`, `docker exec -it inquisitor-attacker bash`,
y dentro:

```bash
./inquisitor -v -i eth0 10.77.0.20 <mac-client> 10.77.0.30 <mac-ftp>
# en otra terminal:
docker exec inquisitor-client python3 /tests/client.py
# Ctrl+C en la primera; mira /proc/net/arp del cliente antes y después
```

## 3. Las decisiones que te van a preguntar

1. **Captura no bloqueante + poll**: `pcap_next_ex` con mmap puede ignorar el
   timeout; sin esto, Ctrl+C no se atiende hasta que pase un paquete.
2. **Hilo para el veneno** cada 1 s (las víctimas pueden re-aprender la MAC
   buena si reinician su tabla) y **restauración con las MAC reales** al salir.
3. **Dos handles de pcap** (uno para capturar, otro para inyectar): no se
   mezcla la captura con el envío.
4. **Reensamblado por flujo** de las líneas FTP: un comando puede llegar
   partido en dos segmentos TCP.

Sigue `03_DEFENSA.md`.
