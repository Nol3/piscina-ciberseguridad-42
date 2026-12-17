# Inquisitor · Piscina de Ciberseguridad 42

> **Módulo 7 de 8 · Redes / MITM · C11 · libpcap · Docker lab · 22 checks OK**
>
> - **Qué hace:** envenena ARP en ambos sentidos, reenvía el tráfico y muestra en tiempo real los ficheros FTP.
> - **Stack:** C11 (`-Wall -Wextra -Wpedantic`), libpcap, pthreads; laboratorio Docker de 3 contenedores en `10.77.0.0/24`.
> - **Puntos de interés:** ARP reply de 42 bytes, full-duplex + `ip_forward`, BPF `tcp and port 21`, reensamblado por flujo, captura no bloqueante con `poll`.
> - **Verificado:** 8 checks de argumentos + 14 de laboratorio; ARP restaurado al `SIGINT`.

ARP poisoning **full-duplex** entre dos víctimas IPv4 + sniffing de FTP en
tiempo real con **libpcap**. En C, compilado con `gcc`. Incluye un
laboratorio Docker (cliente FTP real, servidor FTP real, atacante) y pruebas.

```
./inquisitor [-v] [-i IFACE] <IP-src> <MAC-src> <IP-target> <MAC-target>
```

- `-v` (bonus): muestra todo el tráfico FTP, incluido el login (`USER`/`PASS`) y
  las respuestas del servidor.
- `-i IFACE`: interfaz (por defecto se elige la de la subred de `IP-src`).

Qué hace:

1. Envía cada segundo dos **ARP replies** (una a cada víctima): dice que la IP
   de la otra víctima está en la MAC del atacante.
2. Activa `ip_forward` para reenviar el tráfico entre ambas.
3. Captura con `pcap` el puerto TCP 21 y, reensamblando por flujo, imprime en
   tiempo real los nombres de fichero de `RETR` / `STOR` / `APPE` / `STOU`.
4. Con **Ctrl+C** (`SIGINT`) o `SIGTERM`: para, **restaura** las tablas ARP de
   las dos víctimas con sus MAC reales y devuelve `ip_forward` a su valor.

## Laboratorio y tests (un comando)

```bash
make test        # compila y prueba argumentos (exporta_args: 8 checks)
make lab-test    # levanta Docker, envenena, transfiere por FTP, restaura y baja
```

`make lab-test` ejecuta `tests/lab_test.sh` (14 comprobaciones):

| # | Comprobación |
|---|---|
| 1 | servidor FTP escuchando en `10.77.0.30:21` |
| 2 | ARP inicial del cliente apunta al servidor real |
| 3 | argumentos inválidos → exit 2 |
| 4 | `inquisitor` arranca |
| 5 | ARP envenenado en el cliente (IP servidor → MAC del atacante) |
| 6 | FTP real a través del atacante: sube y baja ficheros |
| 7 | sniffer muestra `STOR secreto_42.txt` y `RETR informe.pdf` |
| 8 | `-v` muestra `USER`, `PASS` y respuestas del servidor |
| 9 | `SIGINT` para el programa |
| 10 | log: `ARP tables restored` |
| 11 | ARP del cliente vuelve a la MAC real del servidor |
| 12 | el FTP sigue funcionando después |

Resultado verificado: **14/14 OK**.

## Topología del laboratorio

```
 10.77.0.20 client (ftplib)  ◄──── envenenada ────►  attacker 10.77.0.10
                                                      (inquisitor, NET_RAW+NET_ADMIN,
                                                       ip_forward=1)
 10.77.0.30 ftp (pyftpdlib)  ◄──── envenenada ────►        │
                                                           └── escucha tcp/21 ──► nombres
```

- `docker-compose.yml`: red propia `10.77.0.0/24`, IPs fijas, `sysctls:
  net.ipv4.ip_forward=1`, `cap_add: [NET_RAW, NET_ADMIN]`.
- `tests/ftp_server.py` (pyftpdlib, anónimo con escritura) y
  `tests/client.py` (ftplib: `STOR secreto_42.txt`, `RETR informe.pdf`).

## Decisión clave: cómo se captura sin bloquearse

`pcap_next_ex` con captura por mmap puede bloquearse ignorando el timeout
cuando no pasa tráfico. Por eso la captura se pone en **modo no bloqueante** y
el bucle espera con `poll(fd, 200 ms)`: así **Ctrl+C se atiende siempre**, haya
o no paquetes. (Fue un fallo real detectado en las pruebas: el SIGINT no paraba
el programa.)

## Estructura

```
src/inquisitor.c      todo el programa (C11, libpcap, pthreads)
Makefile              gcc -O2 -Wall -Wextra -Wpedantic; test; lab-test
Dockerfile            debian + gcc + libpcap-dev
docker-compose.yml    attacker + client + ftp en 10.77.0.0/24
tests/test_args.sh    8 comprobaciones de argumentos
tests/lab_test.sh     prueba de integración (14 checks)
tests/ftp_server.py   servidor FTP del lab
tests/client.py       cliente FTP del lab
docs/                 00_EMPEZAR_AQUI, 01_EL_SUBJECT, 02_GUIA, 03_DEFENSA, NOTAS
```

## La idea en 3 frases (defensa)

1. **Qué hace**: «envenena el ARP de dos máquinas en los dos sentidos para que
   su tráfico pase por mí, reenvía los paquetes y escucha el canal de control
   FTP para enseñar los nombres de fichero; con Ctrl+C restaura las tablas».
2. **Cómo se usa**: «`./inquisitor [-v] <ip-src> <mac-src> <ip-target> <mac-target>`;
   `make lab-test` demuestra el ciclo completo».
3. **Por qué así**: «ARP no tiene autenticación → replies falsos; full-duplex
   porque hay que envenenar a las dos; `ip_forward` para no cortar la
   conectividad; libpcap para capturar; restaurar con las MAC reales al salir».

## Notas de seguridad y ética

Solo para el laboratorio aislado del subject. En una red ajena es un ataque
(interceptación) y es ilegal.

## Aprendizajes clave

- ARP no se autentica: un reply no solicitado reescribe la caché de la víctima con la MAC del atacante.
- Full-duplex: si solo envenenas a una víctima, el handshake TCP no se completa; hacen falta los dos sentidos.
- El nombre del fichero FTP viaja en el canal de control (puerto 21), no en el de datos.
- `pcap_next_ex` con captura por mmap puede ignorar el timeout → `pcap_setnonblock` + `poll(200 ms)` para atender `SIGINT`.
- Restaurar las tablas ARP con las MAC reales es parte del contrato, no un extra.


## Punto final — aprendizaje

El proyecto se cierra con [`docs/04_APRENDIZAJE.md`](docs/04_APRENDIZAJE.md):
checklist de lo que tienes que saber hacer, autoexamen de 6 preguntas y
micro-reto. La guía extendida está en [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md)
y el guion de defensa en [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md).
