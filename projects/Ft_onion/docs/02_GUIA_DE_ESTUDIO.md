# ft_onion — guía de estudio: cómo funciona por dentro

Lee este documento con `torrc`, `nginx.conf`, `sshd_config`, `Dockerfile`,
`entrypoint.sh` y `docker-compose.yml` abiertos al lado.

---

## 1. El problema: publicar algo sin abrir puertos

Un servidor normal se publica con una IP (o nombre DNS) y un puerto abierto en
el firewall. Tor le da la vuelta: tú **no** abres nada; tu máquina abre
conexiones **salientes** hacia la red Tor y se registra como *servicio oculto*
(u oficina: *onion service*). Quien te quiera visitar pide la dirección
`<56 chars>.onion` por la misma red y Tor hace de intermediario sin que
ninguno de los dos sepa la IP del otro.

Ese es el motivo de «You should not open any ports or set any firewall rules»:
si publicas tu `80` al mundo, ya no es un servicio oculto, es un servidor web
normal con un alias `.onion` de adorno.

```
 ┌───────────────── contenedor ft-onion ─────────────────┐
 │                                                       │
 │   nginx  ←── 127.0.0.1:80   ←──┐                      │
 │                                ├── tor (PID 1)        │
 │   sshd   ←── 127.0.0.1:4242 ←──┘     │                │
 │                                       │ conexiones    │
 └───────────────────────────────────────┼───────────────┘
                                         ▼
                               red Tor (3 saltos)
                                         ▲
                                         │
                          cliente: Tor Browser / torsocks
                          http://<56chars>.onion/
                          ssh -p 4242 student@<56chars>.onion
```

---

## 2. Las piezas, una a una

### 2.1 `torrc` — el contrato del hidden service

```
SocksPort 0
Log notice stdout
User debian-tor
DataDirectory /var/lib/tor

HiddenServiceDir /var/lib/tor/hidden_service/
HiddenServiceVersion 3
HiddenServicePort 80 127.0.0.1:80
HiddenServicePort 4242 127.0.0.1:4242
```

- **`HiddenServiceDir`**: carpeta donde tor guarda la clave privada ed25519,
  la pública, y `hostname` (la dirección `.onion`). Debe pertenecer al usuario
  con el que corre tor y tener permisos `0700`; si no, tor se niega a arrancar.
- **`HiddenServiceVersion 3`**: las direcciones v3 son 56 caracteres base32
  (de una curva ed25519 + checksum). Las v2 (16 caracteres) están retiradas.
- **`HiddenServicePort 80 127.0.0.1:80`**: «cuando un cliente pida el puerto 80
  de mi `.onion`, mándalo a 127.0.0.1:80 de esta máquina». El primer número es
  el puerto del lado Tor, el segundo es el destino local.
- **`SocksPort 0`**: tor no abre proxy SOCKS; solo es servidor.
- **`Log notice stdout`**: los logs válidos para la demo salen por docker logs.
- **`User debian-tor`**: baja privilegios; necesario para que el dueño de
  `HiddenServiceDir` coincida.

### 2.2 `nginx.conf` — el servidor web mínimo

```
user www-data;
worker_processes auto;
pid /run/nginx.pid;
events { worker_connections 256; }
http {
    include /etc/nginx/mime.types;
    server {
        listen 127.0.0.1:80 default_server;
        server_name _;
        root /var/www/html;
        index index.html;
        location / { try_files $uri $uri/ =404; }
        location ~ /\. { deny all; }
    }
}
```

- **`listen 127.0.0.1:80`**: solo acepta conexiones locales. Como en Docker
  cada contenedor tiene su propio *network namespace*, `127.0.0.1` es el
  loopback **del contenedor**, al que solo llega tor.
- **`root /var/www/html`** es donde el Dockerfile copia el `index.html`.
- **`server_tokens off`** y **`location ~ /\.`** evitan filtrar versión y
  ficheros ocultos (`.git`, `.env`, etc.). No es obligatorio en este subject,
  pero es lo que se espera de un servidor bien configurado.
- **`daemon`** por defecto: nginx se queda como demonio; el entrypoint no
  necesita `&`.

### 2.3 `sshd_config` — SSH en 4242, solo local

Puntos clave:

```
Port 4242
ListenAddress 127.0.0.1
PermitRootLogin no
AllowUsers student
PasswordAuthentication yes
UsePAM yes
```

- **`Port 4242`** y **`HiddenServicePort 4242 127.0.0.1:4242`**: el mismo
  número en los dos lados. Si uno baila, el SSH no responde por el `.onion`.
- **`ListenAddress 127.0.0.1`**: igual que nginx, fuera de tor no existe.
- **`UsePAM yes`**: en Debian, sin esto la autenticación por contraseña con
  `sshd` puede fallar (PAM es quien valida contra `/etc/shadow`).
- **`AllowUsers student`** deja fuera a cualquier otra cuenta (root incluido).
- **`KbdInteractiveAuthentication no`** evita que un cliente pida códigos de
  teclado; contraseña directa, que es lo que se evalúa.
- **`X11Forwarding no`, `AllowTcpForwarding no`**: superficie mínima.

### 2.4 `Dockerfile` — la imagen

```
FROM debian:bookworm-slim
RUN apt-get install -y --no-install-recommends nginx tor openssh-server curl
RUN useradd ... student && echo 'student:student' | chpasswd
COPY index.html  /var/www/html/index.html
COPY nginx.conf  /etc/nginx/nginx.conf
COPY sshd_config /etc/ssh/sshd_config
COPY torrc       /etc/tor/torrc
COPY entrypoint.sh /usr/local/bin/entrypoint.sh
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
```

- Sin `EXPOSE`: el subject prohíbe abrir puertos y `EXPOSE` no es necesario
  (además solo documenta; no publica nada).
- `curl` no es un servidor: es la herramienta de cliente que usan el test y la
  demo para pedir `http://127.0.0.1/` desde dentro.
- El `useradd` + `chpasswd` crea el usuario del SSH con contraseña conocida
  (`student:student`). En un entorno real tendría clave o contraseña fuerte;
  aquí es un contenedor de evaluación.

### 2.5 `entrypoint.sh` — el orden importa

```
mkdir -p /var/lib/tor/hidden_service /run/sshd
chown -R debian-tor:debian-tor /var/lib/tor/hidden_service
chmod 0700 /var/lib/tor/hidden_service
ssh-keygen -A
nginx -t && nginx
/usr/sbin/sshd
exec tor -f /etc/tor/torrc
```

- `ssh-keygen -A` genera las claves de host si la imagen no las trae; sin
  claves, sshd no arranca.
- `nginx -t` falla en voz alta si el `nginx.conf` tiene un error de sintaxis.
- `exec tor` sustituye al shell: tor es el **PID 1** del contenedor. Docker
  manda las señales de parada (SIGTERM) a tor; `restart: unless-stopped`
  levanta el contenedor si algo muere.
- El hostname `.onion` tarda unos **10–30 s** en aparecer (antes tor tiene que
  leer la red: `Bootstrapped 0% … 100%`). El `tests/verify.sh` espera hasta 90 s.

### 2.6 `docker-compose.yml` — sin `ports`

```
services:
  onion:
    build: .
    container_name: ft-onion
    restart: unless-stopped
```

No hay `ports:` a propósito. Si añades `ports: ["8080:80"]`, estas abriendo
un puerto al host —incumple el subject— además de permitir que cualquiera
`curl localhost:8080` sin Tor. La única entrada es `.onion`.

---

## 3. Cómo se comprueba (y qué mirar en cada salida)

`tests/verify.sh` (9 comprobaciones) hace:

| # | Comprueba | Por qué |
|---|---|---|
| 1 | `docker inspect` running | el contenedor está vivo |
| 2 | `docker port` vacío | no hay puertos publicados |
| 3 | `hostname` ∈ `[a-z2-7]{56}\.onion` | hidden service v3 válido |
| 4-5 | `/proc/net/tcp` LISTEN en `0100007F:0050` y `0100007F:1092` | nginx 127.0.0.1:80 y sshd 127.0.0.1:4242 |
| 6 | ningún otro LISTEN (salvo DNS interno 127.0.0.11) | no hay puertos extra |
| 7 | `curl 127.0.0.1/` contiene `ft_onion` | nginx sirve el index |
| 8 | `ssh-keyscan -p 4242 127.0.0.1` devuelve clave | sshd responde en 4242 |
| 9 | log `Bootstrapped 100%` | tor conectó a la red |

Extra, prueba real del `.onion` (no está en el script porque tarda ~1 min):

```bash
# dentro del contenedor, un tor cliente con SOCKS en 127.0.0.1:9050
docker exec ft-onion sh -c 'mkdir -p /tmp/torc/data && \
  printf "SocksPort 127.0.0.1:9050\nDataDirectory /tmp/torc/data\n" > /tmp/torc/torrc'
docker exec -d ft-onion tor -f /tmp/torc/torrc
sleep 15
H=$(docker exec ft-onion cat /var/lib/tor/hidden_service/hostname)
docker exec ft-onion curl -sS --socks5-hostname 127.0.0.1:9050 --max-time 120 "http://$H/" | head
# → <!DOCTYPE html> … (HTTP 200, 1235 bytes)
```

Cuando termines, **reinicia** el contenedor para que no quede el segundo tor:

```bash
docker restart ft-onion
```

---

## 4. El SSH a través de Tor (cómo se conecta el evaluador)

Un cliente SSH normal no habla Tor. Opciones:

1. **`ProxyCommand` con netcat** (si `nc` soporta SOCKS5):
   ```
   ssh -o ProxyCommand='nc -X 5 -x 127.0.0.1:9050 %h %p' -p 4242 student@<hash>.onion
   ```
   (Tor Browser escucha su SOCKS en `9150`, no en `9050`.)
2. **`torsocks ssh -p 4242 student@<hash>.onion`** si torsocks entiende SSH.
3. **Tor Browser** solo sirve para el HTTP; para SSH hace falta el proxy arriba.

Dentro del contenedor eso no hace falta: `ssh -p 4242 student@127.0.0.1` ya
habla con sshd (la protección es del hidden service, no de sshd).

---

## 5. Qué se rompe y cómo se diagnostica

| Síntoma | Causa típica | Dónde mirar |
|---|---|---|
| el contenedor reinicia en bucle | tor no arranca: dueño/permisos de `hidden_service` | `docker logs ft-onion` |
| `hostname` no aparece | tor no llegó a bootstrap o falta `HiddenServiceDir` | `docker logs`; `ls /var/lib/tor/hidden_service` |
| 502 / conexión rechazada desde Tor | `HiddenServicePort` apunta a un puerto donde no escucha nadie | `grep ' 0A ' /proc/net/tcp`; `nginx -t` |
| nginx no arranca | sintaxis de `nginx.conf` | `docker exec ft-onion nginx -t` |
| SSH no responde | `sshd_config` en otro puerto que el `torrc`, o falta `UsePAM` | `ssh-keyscan -p 4242 127.0.0.1` |
| el `.onion` tarda | tor está construyendo circuitos; normal 10–60 s | logs `Bootstrapped` |
| `make check` falla en listeners | algún proceso extra abrió puerto | `grep ' 0A ' /proc/net/tcp` dentro del contenedor |
