# ft_onion · Piscina de Ciberseguridad 42

> **Módulo 3 de 8 · Redes y anonimato (Tor) · Docker · nginx · OpenSSH · 9/9 checks OK**
>
> - **Qué hace:** publica una página estática y SSH (4242) como servicio oculto v3 de Tor, sin abrir ningún puerto.
> - **Stack:** Debian bookworm-slim, nginx, Tor, openssh-server, Docker Compose; `nginx.conf`, `sshd_config` y `torrc` propios.
> - **Puntos de interés:** todo escucha en `127.0.0.1` (solo `tor` llega); `User debian-tor` + `HiddenServiceDir` 700; `SocksPort 0`; `.onion` v3 de 56 caracteres.
> - **Verificado:** `make check` 9/9 y HTTP 200 (1235 B) por el `.onion` con un cliente Tor SOCKS.

Una página estática servida por **nginx** como **servicio oculto v3 de Tor**, con
**SSH en el puerto 4242**, todo dentro de un solo contenedor y sin publicar
ningún puerto al host.

```
index.html      página estática (el contenido lo elige el alumno)
nginx.conf      nginx escuchando en 127.0.0.1:80
sshd_config     sshd escuchando en 127.0.0.1:4242, solo usuario student
torrc           hidden service: .onion:80 -> 127.0.0.1:80 y .onion:4242 -> 127.0.0.1:4242
Dockerfile      debian:bookworm-slim + nginx + tor + openssh-server
entrypoint.sh   arranca sshd, nginx y tor (PID 1)
docker-compose.yml
Makefile        make up / down / hostname / url / check
tests/verify.sh verificación automática del contrato
```

## Uso

```bash
make up          # construye y levanta el contenedor
make hostname    # imprime la dirección .onion generada
make url         # imprime http://<...>.onion/
make check       # ejecuta tests/verify.sh (9 comprobaciones)
make down        # para y elimina el contenedor
```

Para ver la página hace falta un cliente Tor (Tor Browser, o `torsocks curl`).
En la evaluación: pide a quien evalúa que abra `make url` y navegue al `.onion`.

Para entrar por SSH, desde una máquina con un SOCKS de Tor escuchando en
127.0.0.1:9050 (en Tor Browser es el 9150):

```bash
ssh -o ProxyCommand='nc -X 5 -x 127.0.0.1:9050 %h %p' -p 4242 student@<...>.onion
# contraseña del usuario student: student
```

## Por qué está montado así (lo que te van a preguntar)

1. **Solo nginx.** El subject lo dice literal: «Nginx will be used to configure
   the web server. No other server or framework is allowed».
2. **Todo escucha en 127.0.0.1 dentro del contenedor.** nginx en 80, sshd en
   4242, y el único que puede llegar a esos puertos es el proceso `tor`, que
   los publica como `HiddenServicePort`. No hay `ports:` en el compose ni
   `EXPOSE`: no se abre ningún puerto al host ni se toca el firewall (el
   subject lo prohíbe expresamente).
3. **`SocksPort 0`.** Este tor solo presenta el servicio; no abre además un
   proxy SOCKS al exterior. Para la prueba de cliente se arrancó un tor
   aparte con su propio `SocksPort` (verificado: HTTP 200 por el `.onion`).
4. **El `.onion` v3 dura 56 caracteres** (base32 de una clave ed25519) y se
   guarda en `/var/lib/tor/hidden_service/hostname`. Se genera la primera vez
   y se conserva mientras dure el contenedor.
5. **Permisos**: `HiddenServiceDir` debe ser del usuario `tor`
   (`debian-tor`) y modo 700. El entrypoint lo prepara y el `torrc` hace que
   tor baje privilegios con `User debian-tor`.
6. **SSH**: `Port 4242`, `ListenAddress 127.0.0.1`, `AllowUsers student`,
   contraseña activada (si no, la evaluación no puede entrar). Fortalecido
   lo básico: sin root, `MaxAuthTries 3`, sin reenvío de puertos/X11.

## Verificado en este equipo

| Comprobación | Resultado |
|---|---|
| `make up` (build Debian + arranque) | OK |
| `make check` | **9/9 OK** |
| `.onion` v3 generado | `yx3d…xpwgad.onion` (56 chars) |
| Tor bootstrap | `Bootstrapped 100% (done)` |
| HTTP por el `.onion` (cliente Tor SOCKS) | **200**, 1235 bytes = `index.html` |
| Puertos publicados al host (`docker port`) | ninguno |
| Listeners del contenedor | `127.0.0.1:80`, `127.0.0.1:4242` y el DNS interno `127.0.0.11` |

## Estructura de la documentación

- [`docs/00_EMPEZAR_AQUI.md`](docs/00_EMPEZAR_AQUI.md) — estado y plan de estudio
- [`docs/01_EL_SUBJECT.md`](docs/01_EL_SUBJECT.md) — contrato y decisiones
- [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md) — cómo funciona por dentro
- [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md) — guion de demo y preguntas
- [`docs/NOTAS.md`](docs/NOTAS.md) — Tor, onion services, glosario

## Notas de seguridad y ética

Configuración de laboratorio: la contraseña `student:student` es deliberada y
solo tiene sentido dentro de la red Tor de la evaluación. No reutilices esta
imagen como servidor expuesto a Internet.

## Aprendizajes clave

- Un hidden service v3 es una clave ed25519 en base32 (56 caracteres): no hace falta IP pública ni puerto abierto.
- `HiddenServicePort 80 127.0.0.1:80` mapea el puerto virtual del `.onion` al loopback del contenedor; con dos líneas, dos servicios.
- nginx y sshd en `127.0.0.1` y cero `ports:` en el compose: ni la red Docker queda expuesta.
- Tor rechaza un `HiddenServiceDir` de otro usuario: `User debian-tor` + `chmod 700` son requisito, no estilo.
- `curl 127.0.0.1:80` prueba nginx, no Tor: la prueba real es `curl --socks5-hostname http://<onion>/` con un cliente Tor.


## Punto final — aprendizaje

El proyecto se cierra con [`docs/04_APRENDIZAJE.md`](docs/04_APRENDIZAJE.md):
checklist de lo que tienes que saber hacer, autoexamen de 6 preguntas y
micro-reto. La guía extendida está en [`docs/02_GUIA_DE_ESTUDIO.md`](docs/02_GUIA_DE_ESTUDIO.md)
y el guion de defensa en [`docs/03_DEFENSA.md`](docs/03_DEFENSA.md).
