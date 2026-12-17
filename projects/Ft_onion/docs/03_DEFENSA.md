# ft_onion — guion de defensa

> 10 minutos de demo + preguntas. Ensaya una vez de principio a fin.

## 1. Demo en 5 pasos (orden exacto)

```bash
cd projects/Ft_onion
make down
make up                 # construye y arranca
sleep 25                # tor necesita ~10-30 s para Bootstrapped 100%
make check              # 9/9 OK
make hostname           # p.ej. yx3d...xpwgad.onion
make url
```

Después:

- Abrir `make url` en Tor Browser (o `torsocks curl "$(make url)"`): **la página se ve**.
- `docker exec ft-onion sh -c "cat /var/lib/tor/hidden_service/hostname"`.
- `docker port ft-onion` → **vacío**.
- `docker compose ps` → sin puertos publicados.
- `docker exec ft-onion sh -c "grep ' 0A ' /proc/net/tcp"` → 127.0.0.1:80,
  127.0.0.1:4242 y el DNS de Docker.
- `docker logs ft-onion | tail` → `Bootstrapped 100% (done)`.
- (Opcional) `docker exec -it ft-onion sh` → `nginx -t`, `cat /etc/tor/torrc`.

## 2. Matriz requisito → prueba (para responder sin dudar)

| El evaluador pide… | Tú haces… | Qué se ve |
|---|---|---|
| `index.html` estático | `ls; head index.html` | un solo HTML, CSS inline |
| servidor nginx | `docker exec ft-onion nginx -t` | «syntax is ok / test is successful» |
| HTTP 80 | `curl -s http://127.0.0.1/` dentro | el `index.html` |
| SSH 4242 | `ssh-keyscan -p 4242 127.0.0.1` | claves de host |
| `.onion` | `make hostname` | 56 chars + `.onion` |
| no hay puertos abiertos | `docker port ft-onion` | vacío |
| ficheros del subject | `ls index.html nginx.conf sshd_config torrc` | los 4 presentes |

## 3. Las tres frases que tienes que decir de memoria

1. **Qué hace**: «un servicio oculto de Tor con nginx sirviendo un `index.html`
   en el 80 y sshd en el 4242; los dos puertos solo escuchan en `127.0.0.1`
   del contenedor y los publica tor».
2. **Cómo se usa**: «`make up`, `make hostname`, se abre en Tor Browser;
   `make check` valida el contrato».
3. **Por qué así**: «no hay `ports:` porque el subject prohíbe abrir puertos;
   la entrada es el hidden service; `User debian-tor` y `chmod 700` porque tor
   exige que `HiddenServiceDir` sea suyo».

## 4. Preguntas trampa y respuestas

**P: ¿Por qué no publicas los puertos 80/4242 en docker-compose?**
R: El subject dice literalmente "You should not open any ports or set any
firewall rules". Publicarlos al host convertiría el contenedor en un servidor
web normal accesible fuera de Tor. Dentro, cada servicio escucha solo en
`127.0.0.1` y tor los publica como hidden service.

**P: ¿Por qué el hidden service tiene dos `HiddenServicePort` y no dos `.onion`?**
R: Un `HiddenServiceDir` = un `.onion`. Bajo él se pueden mapear varios puertos;
aquí 80→nginx y 4242→sshd. Dos `.onion` serían dos identidades distintas, no
lo que pide el subject.

**P: ¿Qué pasa si tor se para?**
R: Es el PID 1 (`exec tor`); si cae, cae el contenedor y `restart: unless-stopped`
lo vuelve a lanzar. Sin tor no hay servicio oculto, así que que caiga el
contenedor es lo correcto.

**P: ¿Por qué `SocksPort 0`?**
R: El tor del servidor no necesita hacer de proxy SOCKS. Dejarlo abierto
añadiría un puerto y una función que no usamos. Para la prueba de cliente se
arranca otro tor con SOCKS en el test, no en el servicio.

**P: ¿Quién es `debian-tor` y por qué importa?**
R: El usuario que crea el paquete Debian. Tor se niega a usar un
`HiddenServiceDir` que no sea de su usuario (vimos el error real en las
pruebas). Por eso `torrc` lleva `User debian-tor` y el entrypoint hace
`chown` + `chmod 700`.

**P: ¿La clave privada del `.onion`, dónde está?**
R: En `/var/lib/tor/hidden_service/hs_ed25519_secret_key`, modo 600, dueño
`debian-tor`. Nunca se sube al repositorio: el repo solo tiene configuración,
no el estado del contenedor.

**P: ¿Cómo prueba que el `.onion` de verdad responde?**
R: Con un cliente Tor: un tor auxiliar con SOCKS en 127.0.0.1:9050 y
`curl --socks5-hostname http://<onion>/` → HTTP 200, 1235 bytes. `curl` a
127.0.0.1:80 solo demuestra nginx, no el camino Tor.

**P: ¿Por qué `UsePAM yes` en sshd?**
R: En Debian sshd delega la comprobación de contraseña en PAM. Sin `UsePAM`,
con `PasswordAuthentication yes` muchas veces el login falla. La contraseña
está en `/etc/shadow` y la valida PAM.

**P: ¿Qué has fortificado para el bonus?**
R: `PermitRootLogin no`, `AllowUsers student`, `MaxAuthTries 3`,
`LoginGraceTime 30`, `ClientAlive*`, sin X11 ni forwarding, `server_tokens off`.
No hay aplicación interactiva: el subject la da como bonus opcional y el
mandatory es lo primero.

**P: ¿Cómo cambiarías el `.onion` o lo harías persistente entre reconstrucciones?**
R: El `.onion` deriva de la clave ed25519 guardada en `HiddenServiceDir`. Si se
borra el contenedor, se pierde y cambia. Para persistirla, montaría un volumen
en `/var/lib/tor/hidden_service`. Así el `.onion` sobrevive a `docker compose
down/up`.

**P: ¿Qué es un servicio oculto v3 y cuántos caracteres tiene la dirección?**
R: Un servicio que se anuncia en la red Tor mediante descriptores firmados; la
dirección es la clave pública ed25519 en base32 (56 caracteres) más `.onion`.
El cliente solo puede conectar si el descriptor está publicado y el servicio
construye circuitos hasta sus *introduction points*.

**P: ¿Funciona tu página si apagas el Wi-Fi normal?**
R: Sí, mientras tor tenga conexión a la red Tor (necesita Internet, pero no
que tu IP sea accesible entrante). La página no carga recursos externos: CSS
inline, sin JS ni fuentes.
