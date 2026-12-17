# ft_onion — aprendizaje (el punto final del proyecto)

> Cierras cuando puedes dibujar el flujo `.onion → tor → 127.0.0.1 → nginx/sshd`
> y justificar cada `listen`. Nota de estudio:
> `docs/02_GUIA_DE_ESTUDIO.md`.

## 1. Checklist: lo que tienes que saber hacer

- [ ] Nombrar los 4 ficheros que pide el subject y qué hace cada uno.
- [ ] Explicar un hidden service v3: `HiddenServiceDir`, clave ed25519,
      descriptor, 56 caracteres, `HiddenServicePort 80 127.0.0.1:80`.
- [ ] Justificar por qué nginx y sshd escuchan en `127.0.0.1` y por qué **no**
      hay `ports:`/`EXPOSE` (el subject: no abrir puertos ni firewall).
- [ ] Explicar `User debian-tor` + `chown` + `chmod 700` y el error real si
      falta.
- [ ] Enseñar `sshd_config`: `Port 4242`, `ListenAddress`, `AllowUsers`,
      `UsePAM yes`, `PermitRootLogin no`.
- [ ] Ejecutar `make check` (9/9) y probar el `.onion` con un cliente Tor
      (`curl --socks5-hostname`), no solo `curl 127.0.0.1`.
- [ ] Conectar por SSH a través de Tor con `ProxyCommand`/torsocks.

## 2. Autoexamen de cierre (sin mirar)

1. ¿Por qué `curl http://127.0.0.1/` no demuestra que el `.onion` funciona?
2. ¿Cuántos caracteres tiene un `.onion` v3 y de qué es la clave?
3. ¿Qué pasa si tor corre como root con el `HiddenServiceDir` de `debian-tor`?
4. ¿Dónde está la clave privada y qué pasa con el `.onion` al recrear el
   contenedor? ¿Cómo lo harías persistente?
5. ¿Por qué `SocksPort 0` en el tor del servicio?
6. ¿Para qué quiere `UsePAM yes` sshd en Debian?

Respuestas: `docs/03_DEFENSA.md` y la guía de estudio.

## 3. Micro-reto (opcional, para tocar código)

Añade un **volumen** para `/var/lib/tor/hidden_service` en el compose, recrea
el contenedor (`make down && make up`) y comprueba que `make hostname` devuelve
el mismo `.onion`. Explica qué fichero del directorio es el que se conserva.

## 4. Mapa de estudio

| Documento | Para qué |
|---|---|
| [`00_EMPEZAR_AQUI.md`](00_EMPEZAR_AQUI.md) | estado verificado y plan en 3 pasadas |
| [`01_EL_SUBJECT.md`](01_EL_SUBJECT.md) | contrato y decisiones |
| [`02_GUIA_DE_ESTUDIO.md`](02_GUIA_DE_ESTUDIO.md) | tor, nginx, sshd, Docker paso a paso |
| [`03_DEFENSA.md`](03_DEFENSA.md) | demo y preguntas |
| [`NOTAS.md`](NOTAS.md) | Tor, onion services, glosario |
| Guía de estudio | `docs/02_GUIA_DE_ESTUDIO.md` |

## 5. Siguiente paso

[[04 - Reverse me]] — bajar del servicio al binario.
