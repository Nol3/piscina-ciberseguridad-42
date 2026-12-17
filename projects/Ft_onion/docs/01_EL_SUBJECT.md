# ft_onion — el subject, analizado

> Fuente: `piscine-cibersecurity/subjects/onion.pdf` (v1.00), leído completo.
> Lo marcado **[PDF]** es literal del subject; **[criterio]** es interpretación.

## 1. Resumen [PDF]

- «You must run a web server that shows a webpage on the Tor network.»
- Web estática: **un único `index.html`**, accesible en una URL `xxxxxxxxx.onion`.
- **Nginx** para configurar el servidor web. **Ningún otro servidor o framework**.
- HTTP en el puerto **80**.
- SSH en el puerto **4242**.
- «You should not open any ports or set any firewall rules.»
- Ficheros a entregar: **`index.html`, `nginx.conf`, `sshd_config`, `torrc`**.
- «You need to justify your choices and add what is needed to your repository»
  (Docker/máquina). Si es VM, no hace falta subirla.
- Bonus: **fortificar SSH** (se prueba a fondo) y/o **aplicación interactiva**.

## 2. Contrato → cómo lo cumple este repo

| Requisito [PDF] | Dónde se cumple |
|---|---|
| `index.html` estático | `index.html` (raíz), copiado a `/var/www/html/index.html` |
| solo nginx | `Dockerfile` instala nginx; es el único servidor web |
| HTTP 80 | `nginx.conf`: `listen 127.0.0.1:80`; `torrc`: `HiddenServicePort 80 127.0.0.1:80` |
| SSH 4242 | `sshd_config`: `Port 4242`, `ListenAddress 127.0.0.1`; `torrc`: `HiddenServicePort 4242 127.0.0.1:4242` |
| no abrir puertos ni firewall | compose **sin `ports:`**; Dockerfile sin `EXPOSE`; nada de `ufw`/`iptables` |
| `nginx.conf` | raíz del repo, copiado a `/etc/nginx/nginx.conf` |
| `sshd_config` | raíz, copiado a `/etc/ssh/sshd_config` |
| `torrc` | raíz, copiado a `/etc/tor/torrc` |
| justificar y añadir lo necesario | `Dockerfile` + `docker-compose.yml` + `entrypoint.sh` + `Makefile` + docs |

## 3. Decisiones y sus porqués

### 3.1 Un solo contenedor con tres procesos

No hace falta un contenedor por servicio: nginx, sshd y tor conviven en
`debian:bookworm-slim`. El `entrypoint.sh` arranca sshd y nginx, y termina con
`exec tor` para que **tor sea el PID 1**. Si tor cae, el contenedor cae (y
`restart: unless-stopped` lo levanta): tiene sentido, porque sin tor no hay
servicio oculto.

### 3.2 Todo escucha en loopback

`nginx` → `127.0.0.1:80`; `sshd` → `127.0.0.1:4242`. El hidden service de tor
es el único punto de entrada. Es la traducción literal de «no abrir puertos»:
ni siquiera dentro de la red de Docker queda un puerto al que llegar sin pasar
por Tor. En `docker-compose.yml` no hay sección `ports`.

### 3.3 El hidden service: dos reenviados

`torrc`:

```
HiddenServiceDir /var/lib/tor/hidden_service/
HiddenServiceVersion 3
HiddenServicePort 80 127.0.0.1:80
HiddenServicePort 4242 127.0.0.1:4242
```

El primer número es el **puerto que ve el cliente Tor** en `.onion`; el segundo
es el destino local. Un solo `.onion` sirve ambos puertos porque los dos
`HiddenServicePort` están bajo el mismo `HiddenServiceDir`.

### 3.4 `User debian-tor` y permisos

El paquete `tor` de Debian crea el usuario `debian-tor`. Si tor corre como root
y el `HiddenServiceDir` es de `debian-tor`, falla con:

```
[warn] /var/lib/tor/hidden_service/ is not owned by this user (root, 0) but by debian-tor (100)
[err] Reading config failed--see warnings above.
```

Solución: `User debian-tor` en `torrc` y, en el entrypoint,
`chown -R debian-tor:debian-tor` + `chmod 700` sobre `hidden_service`.

### 3.5 `SocksPort 0`

El tor del servidor no necesita proxy SOCKS; desactivarlo evita un listener
extra. Para la prueba de cliente se arrancó otro tor con su `SocksPort` y se
pidió el `.onion` con `curl --socks5-hostname` (HTTP 200, 1235 bytes).

### 3.6 `entrypoint.sh`

1. Prepara `hidden_service` (dueño/modo) y `/run/sshd`.
2. `ssh-keygen -A` si faltan las claves de host.
3. `nginx -t` (valida) y `nginx`.
4. `/usr/sbin/sshd`.
5. `exec tor -f /etc/tor/torrc`.

Los logs de tor van a stdout (`Log notice stdout`) y se ven con `make logs`.

### 3.7 SSH: usuario y credenciales

`AllowUsers student`, `PasswordAuthentication yes`, `PermitRootLogin no`. El
usuario se crea en el `Dockerfile` con contraseña `student` (es un entorno de
evaluación aislado). `UsePAM yes` es necesario para autenticación por contraseña
en Debian. El `sshd_config` desactiva X11 y `AllowTcpForwarding`: cuanto menos
pueda hacer quien entra, mejor; el bonus de fortificación está cubierto en lo
básico.

## 4. Bonus

| Bonus [PDF] | Estado | Cómo se demuestra |
|---|---|---|
| Fortificación de SSH | Parcial: `PermitRootLogin no`, `AllowUsers`, `MaxAuthTries 3`, `LoginGraceTime 30`, sin X11 ni forwarding | `cat sshd_config`; `ssh -p 4242` con root falla |
| Aplicación interactiva | No hecha (la web es estática) | — |

**Regla**: el bonus solo se evalúa si el mandatory es perfecto. Primero los 4
ficheros y los dos puertos; el bonus después.

## 5. Trampas conocidas

- Poner `ports: "8080:80"` en el compose «para probar» → incumple el subject
  («should not open any ports»).
- `HiddenServicePort 4242 127.0.0.1:22` (mapear al sshd por defecto) cuando
  `sshd_config` dice 4242 → SSH inaccesible.
- No crear el usuario SSH o dejar `PasswordAuthentication no` sin claves → el
  evaluador no puede entrar.
- `HiddenServiceDir` de root con tor como `debian-tor` → tor no arranca.
- `index.html` con recursos externos (CSS/JS de CDN): la página depende de la
  red normal y en Tor es lenta o no carga. Aquí el CSS va inline.
- Decir «el .onion funciona» sin haberlo pedido nunca por Tor: la prueba es
  `curl --socks5-hostname` (o Tor Browser), no `curl 127.0.0.1`.
