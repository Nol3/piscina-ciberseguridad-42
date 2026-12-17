# Inquisitor — aprendizaje (el punto final del proyecto)

> Cierras cuando puedes explicar el ciclo ARP→veneno→forward→sniff→restauración
> y por qué el `SIGINT` funciona con `poll`. Nota de estudio:
> `docs/02_GUIA_DE_ESTUDIO.md`.

## 1. Checklist: lo que tienes que saber hacer

- [ ] Construir un ARP reply de 42 bytes: eth dst/src, EtherType `0x0806`,
      htype/ptype/hlen/plen, op 2, sha/spa/tha/tpa.
- [ ] Explicar el **full duplex**: qué reply va a cada víctima y por qué
      faltando uno no se completa el TCP.
- [ ] Explicar `ip_forward=1` (y cómo el compose lo fija con `sysctls`), y por
      qué sin él la víctima pierde la conexión.
- [ ] Explicar el filtro BPF `tcp and port 21`, el parseo de `sport`/`dport` y
      por qué los nombres están en el **canal de control**.
- [ ] Explicar `pcap_setnonblock` + `pcap_get_selectable_fd` + `poll(200 ms)`:
      por qué sin eso `Ctrl+C` no se atiende.
- [ ] Explicar el reensamblado por flujo (`ftpflow`) y `-v` (logueo de login).
- [ ] Restaurar: replies con las MAC verdaderas ×5, `ip_forward` al valor
      previo, cierre de pcap; verificado en `/proc/net/arp`.
- [ ] Ejecutar `make test` (8) y `make lab-test` (14).

## 2. Autoexamen de cierre (sin mirar)

1. ¿Qué campos lleva el ARP reply y qué MAC/IP va en cada uno?
2. ¿Por qué el atacante necesita `cap_add: [NET_RAW, NET_ADMIN]` y red propia?
3. ¿Por qué se busca `RETR`/`STOR` en el 21 y no en el canal de datos?
4. ¿Qué pasó con el primer diseño del bucle de captura y cómo se arregló?
5. ¿Cómo se calcula/verifica la restauración de las tablas ARP?
6. ¿Por qué el compose usa 10.77.0.0/24 y no una 172.x?

Respuestas: `docs/03_DEFENSA.md` y la guía de estudio.

## 3. Micro-reto (opcional, para tocar código)

En modo `-v`, añade a `handle_ftp_line()` el reconocimiento de `LIST`, `CWD`,
`TYPE` y `PWD` para etiquetarlos con un prefijo (`[FTP] cmd ...`). Añade una
prueba en `tests/test_args.sh` que no aplique (es de red): pruébalo a mano con
`make lab-test` y documenta la salida.

## 4. Mapa de estudio

| Documento | Para qué |
|---|---|
| [`00_EMPEZAR_AQUI.md`](00_EMPEZAR_AQUI.md) | estado verificado y plan |
| [`01_EL_SUBJECT.md`](01_EL_SUBJECT.md) | contrato, decisiones, trampas |
| [`02_GUIA_DE_ESTUDIO.md`](02_GUIA_DE_ESTUDIO.md) | ARP, libpcap, FTP, lab |
| [`03_DEFENSA.md`](03_DEFENSA.md) | demo y preguntas |
| [`NOTAS.md`](NOTAS.md) | ARP, MITM, FTP, defensa, glosario |
| Guía de estudio | `docs/02_GUIA_DE_ESTUDIO.md` |

## 5. Siguiente paso

[[08 - Vaccine]] — de interceptar el paquete a explotar la aplicación.
