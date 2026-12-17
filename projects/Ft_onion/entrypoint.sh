#!/bin/sh
# ft_onion — arranque del contenedor.
#   1) claves de host SSH
#   2) sshd en 127.0.0.1:4242
#   3) nginx en 127.0.0.1:80
#   4) tor en primer plano (PID 1): crea el .onion y publica 80 y 4242

set -eu

# HiddenServiceDir: tor (usuario debian-tor) exige 0700 y dueño propio.
mkdir -p /var/lib/tor/hidden_service /run/sshd
chown -R debian-tor:debian-tor /var/lib/tor/hidden_service
chmod 0700 /var/lib/tor/hidden_service

# Claves de host de SSH si la imagen aún no las tiene.
ssh-keygen -A >/dev/null

nginx -t
nginx

/usr/sbin/sshd

echo "[ft_onion] servicios locales arriba: nginx 127.0.0.1:80, sshd 127.0.0.1:4242"
echo "[ft_onion] esperando a que tor genere /var/lib/tor/hidden_service/hostname ..."

# tor se queda como proceso principal; sus logs van a stdout (Log notice stdout).
exec tor -f /etc/tor/torrc
