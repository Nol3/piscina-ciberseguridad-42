# ft_onion — empieza aquí

> Módulo 3 de la Piscine de Ciberseguridad de 42. Subject v1.00.
> Un servicio oculto de Tor con nginx (HTTP 80) y sshd (SSH 4242).

## 1. Qué hay hecho y verificado

| Comprobación | Resultado | Dónde |
|---|---|---|
| Entorno completo | `make up` construye y arranca en un contenedor | `docker-compose.yml` |
| Verificación automática | **9/9 OK** | `make check` (`tests/verify.sh`) |
| `.onion` v3 | 56 caracteres, generado por tor | `make hostname` |
| HTTP por `.onion` | 200, 1235 bytes | cliente Tor SOCKS en el contenedor |
| Puertos publicados al host | ninguno (`docker port` vacío) | `docker port ft-onion` |
| Listeners | solo `127.0.0.1:80` y `127.0.0.1:4242` | `/proc/net/tcp` |
| SSH en 4242 | `ssh-keyscan` devuelve claves | `tests/verify.sh` |
| Bootstrap de tor | `Bootstrapped 100%` | `docker logs ft-onion` |

## 2. Cómo estudiarlo en tres pasadas

### Pasada 1 — el contrato (15 min)

Lee el subject (`../../piscine-cibersecurity/subjects/onion.pdf`, 6 páginas) y
luego `01_EL_SUBJECT.md`. Cierra todo y contesta en papel:

- ¿Cuáles son los **cuatro ficheros** que pide el subject y qué hace cada uno?
- ¿Qué **servidor web** está permitido? ¿Cuántos?
- ¿En qué **puertos** deben estar HTTP y SSH?
- ¿Qué **no** debes hacer con puertos/firewall?
- ¿Cuándo se evalúa el bonus?

### Pasada 2 — la arquitectura (45 min)

Abre `torrc`, `nginx.conf`, `sshd_config`, `Dockerfile` y `entrypoint.sh` a la vez
y lee `02_GUIA_DE_ESTUDIO.md`. Dibuja este flujo de un tirón:

```
Internet/Tor  ──►  .onion:80   ──►  tor (HiddenServicePort)  ──►  127.0.0.1:80  ──►  nginx  ──►  /var/www/html/index.html
Internet/Tor  ──►  .onion:4242 ──►  tor (HiddenServicePort)  ──►  127.0.0.1:4242 ─►  sshd   ──►  user student
```

**Objetivo:** poder explicar por qué `ports:` del compose no aparece y por qué
eso *es* correcto.

### Pasada 3 — demo en vivo (15 min)

1. `make down && make up && sleep 20 && make check`
2. `make hostname` → lee el `.onion` en voz alta.
3. Abre el `.onion` en Tor Browser (o `torsocks curl http://<onion>/`).
4. `docker exec -it ft-onion sh` y muestra:
   - `cat /var/lib/tor/hidden_service/hostname`
   - `ps aux` (o `ls /proc`) → nginx, sshd, tor
   - `cat /etc/tor/torrc`
5. `docker port ft-onion` → vacío; `docker compose ps` → sin columnas de puertos.

## 3. Las tres decisiones que te van a preguntar

1. **Escuchar en `127.0.0.1` dentro del contenedor** en vez de `0.0.0.0`:
   sólo tor puede conectar; no hay puertos extra abiertos.
2. **`User debian-tor` + `chmod 700`** sobre `HiddenServiceDir`: si el directorio
   es de root, tor se niega a arrancar (`is not owned by this user`).
3. **Sin `ports:`/`EXPOSE`**: publicar 80 o 4242 al host sería exactamente lo que
   el subject prohíbe («should not open any ports»); la entrada es el `.onion`.

Sigue con `03_DEFENSA.md` antes de la evaluación.
