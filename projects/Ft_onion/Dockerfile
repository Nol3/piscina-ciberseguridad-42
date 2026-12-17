# ft_onion — imagen única con nginx + openssh-server + tor.
# Debian bookworm-slim: los tres paquetes son los de la distribución.

FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        nginx \
        tor \
        openssh-server \
        curl \
 && rm -rf /var/lib/apt/lists/*

# Usuario para el acceso SSH que pide el subject (puerto 4242).
# Credenciales de laboratorio: student / student.
RUN useradd --create-home --shell /bin/bash student \
 && echo 'student:student' | chpasswd \
 && passwd -u student >/dev/null 2>&1 || true

# Página estática + configuración (los cuatro ficheros que pide el subject).
COPY index.html   /var/www/html/index.html
COPY nginx.conf   /etc/nginx/nginx.conf
COPY sshd_config  /etc/ssh/sshd_config
COPY torrc        /etc/tor/torrc

COPY entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod 0755 /usr/local/bin/entrypoint.sh \
 && mkdir -p /run/sshd /var/lib/tor/hidden_service \
 && chown -R debian-tor:debian-tor /var/lib/tor/hidden_service \
 && chmod 0700 /var/lib/tor/hidden_service

# Sin EXPOSE ni ports en compose: nada se publica al host. Lo único accesible
# desde fuera es el servicio oculto que anuncia tor.

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
