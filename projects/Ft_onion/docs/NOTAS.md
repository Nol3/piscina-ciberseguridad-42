# ft_onion — notas de fondo

## 1. Tor en una página

- **Tor** es una red de enrutado en cebolla (onion routing). Los clientes
  construyen circuitos de 3 nodos (guard, middle, exit); cada nodo conoce solo
  al anterior y al siguiente. Nadie del camino conoce a la vez origen y destino.
- Para sitios normales se usa un **exit node**; para **servicios ocultos** no
  hay exit: cliente y servicio se conectan a través de *introduction points* y
  *rendezvous points*.
- **Servicio oculto** = servicio que anuncia su existencia en la red Tor y
  escucha conexiones sin tener puerto abierto ni IP pública.

## 2. El ciclo de vida de un onion service

1. El servicio **publica un descriptor** firmado (su clave pública, los
   introduction points que ha elegido y la versión del protocolo) en la
   *distributed hash table* de Tor.
2. El cliente conoce la dirección `.onion` = clave pública v3 (56 chars).
   Pide el descriptor (con privacidad: sin revelar la dirección al principio).
3. Cliente y servicio montan un **rendezvous circuit** a través de un punto de
   encuentro. A partir de ahí, la conversación va por ese circuito.
4. El servicio recibe en `127.0.0.1` el puerto configurado en
   `HiddenServicePort` y reenvía al destino local.

Consecuencias prácticas: el `.onion` **no resuelve por DNS**, no se puede
`ping`, y la primera petición puede tardar decenas de segundos mientras se
descargan descriptores y se construyen circuitos.

## 3. ¿Por qué v3?

| | v2 | v3 |
|---|---|---|
| Longitud | 16 chars | **56 chars** (base32) |
| Cripto | RSA-1024 | **ed25519** |
| Estado | retirado (2021) | actual |

En los subjects y en todo Tor actual, «un `.onion`» significa v3.

## 4. nginx mínimo: qué hace cada directiva

| Directiva | Efecto |
|---|---|
| `user www-data` | baja privilegios tras abrir el puerto (80 no necesita root en el contenedor, pero es el estándar) |
| `worker_processes auto` | un worker por CPU |
| `listen 127.0.0.1:80 default_server` | solo loopback, cualquier `Host` cae aquí |
| `root /var/www/html` | carpeta servida |
| `index index.html` | fichero por defecto en `/` |
| `try_files $uri $uri/ =404` | sirve el fichero tal cual; si no existe, 404 (sin listados) |
| `server_tokens off` | no revela la versión de nginx en respuestas/errores |
| `location ~ /\. { deny all; }` | bloquea `.git`, `.env`, `.htaccess`… |
| `access_log`, `error_log` | a `/var/log/nginx/` (se ven con `docker exec` o `docker logs` no: van a fichero) |

## 5. sshd: qué hace cada directiva usada

| Directiva | Efecto |
|---|---|
| `Port 4242` | puerto de escucha (lo exige el subject) |
| `ListenAddress 127.0.0.1` | solo loopback del contenedor |
| `HostKey` | claves de host (ed25519 y rsa) |
| `PermitRootLogin no` | root no entra por SSH |
| `AllowUsers student` | lista blanca de una sola cuenta |
| `PasswordAuthentication yes` | login con contraseña (necesario para la evaluación) |
| `KbdInteractiveAuthentication no` | sin desafío teclado/contraseña por PAM interactivo |
| `UsePAM yes` | valida contra `/etc/shadow` vía PAM |
| `MaxAuthTries 3`, `LoginGraceTime 30` | contra fuerza bruta y conexiones colgadas |
| `ClientAliveInterval 300`, `ClientAliveCountMax 2` | echa sesiones muertas |
| `X11Forwarding no`, `AllowTcpForwarding no` | sin reenvíos |
| `Subsystem sftp …` | sftp opcional (no hace daño) |

## 6. Docker: contenedor, red y puertos

- Cada contenedor tiene su propio **network namespace**: `127.0.0.1` dentro no
  es el `127.0.0.1` del host. Por eso nginx/sshd en loopback son inaccesibles
  desde fuera aunque el contenedor tenga IP en la red de Docker.
- `ports:` en compose crea una regla DNAT en el host (lo que el subject llama
  «abrir puertos»). No usarlo es la decisión correcta.
- **`EXPOSE`** en un Dockerfile no publica nada: es metadato/documentación.
  Aquí ni se pone, para no dar lugar a dudas.
- `docker port <contenedor>` imprime los puertos publicados → vacío = nada abierto.

## 7. Glosario

- **Hidden service / onion service**: servicio al que solo se accede por Tor.
- **`.onion`**: nombre (no DNS) derivado de la clave pública ed25519 del
  servicio; 56 caracteres + sufijo.
- **Descriptor**: documento firmado que publica el servicio en la DHT de Tor.
- **Introduction point**: nodo Tor con el que el servicio mantiene un circuito
  para que los clientes lo localicen.
- **Rendezvous point**: nodo donde cliente y servicio se encuentran.
- **Bootstrap**: proceso de tor al arrancar para descargar consenso y
  descriptores; termina con `Bootstrapped 100% (done)`.
- **SOCKS5**: proxy para clientes; `SocksPort` de tor lo ofrece en localhost.
- **`hidden_service/hostname`**: fichero con la dirección `.onion` generada.
- **ed25519**: criptografía de curva elíptica usada por v3.
