# inquisitor — imagen del atacante: gcc + libpcap, y el binario compilado.

FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        gcc make libpcap-dev iproute2 iputils-ping procps ca-certificates \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY . /app
RUN make

CMD ["sleep", "infinity"]
