# inquisitor — compilación en C con libpcap.
CC      ?= gcc
CFLAGS  ?= -O2 -Wall -Wextra -Wpedantic -std=c11
LDFLAGS ?=
LDLIBS  ?= -lpcap -lpthread
COMPOSE ?= docker compose

SRC := src/inquisitor.c
BIN := inquisitor

.PHONY: all clean test lab-test lab-down help

all: $(BIN)

$(BIN): $(SRC)
	$(CC) $(CFLAGS) -o $@ $(SRC) $(LDFLAGS) $(LDLIBS)

## test: prueba de argumentos dentro del contenedor (no necesita gcc en el host)
test:
	$(COMPOSE) run --rm --no-deps attacker sh tests/test_args.sh

## lab-test: levanta el laboratorio Docker (cliente FTP + servidor FTP + atacante),
##           ejecuta tests/lab_test.sh y lo apaga al terminar
lab-test:
	@sh tests/lab_test.sh

## lab-down: baja el laboratorio a mano
lab-down:
	docker compose down --remove-orphans

clean:
	rm -f $(BIN) *.o

help:
	@grep -E '^## ' $(MAKEFILE_LIST) | sed 's/^## /  /'
