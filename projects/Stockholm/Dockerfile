# Stockholm — laboratorio aislado (Debian + Python 3).
# Solo se usa para probar el programa: NO montes tu $HOME real dentro.

FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --shell /bin/bash student

WORKDIR /app
COPY . /app
RUN chmod 0755 /app/stockholm /app/demo/demo.sh

USER student
ENV HOME=/home/student
CMD ["bash"]
