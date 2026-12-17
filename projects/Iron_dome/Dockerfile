# Iron Dome — laboratorio Linux. El programa exige root, así que el contenedor
# se queda como root a propósito (es un entorno de evaluación aislado).

FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 openssl procps \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . /app
RUN chmod 0755 /app/irondome /app/tests/integration.sh

CMD ["bash"]
