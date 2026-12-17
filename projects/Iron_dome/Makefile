# Iron Dome (42 Cybersecurity Piscine, module 6, optional)
# Python 3 sin dependencias. El programa exige root; los tests de integración
# se ejecutan dentro del contenedor Debian.

PY      ?= python3
PYTHON  := $(shell command -v $(PY) 2>/dev/null || command -v python 2>/dev/null)
COMPOSE ?= docker compose

.PHONY: all test docker-test up down clean help

all: test

## test: tests unitarios en el host (12)
test:
	$(PYTHON) -m unittest discover -s tests -v

## docker-test: integración completa en Debian como root (entropía, crypto, dd, daemon)
docker-test:
	$(COMPOSE) run --rm --no-deps lab sh tests/integration.sh

## up: construye y abre shell root en el contenedor
up:
	$(COMPOSE) run --rm lab

## down: elimina el contenedor
down:
	$(COMPOSE) down

## clean: borra __pycache__
clean:
	rm -rf __pycache__ dome/__pycache__ tests/__pycache__

help:
	@grep -E '^## ' $(MAKEFILE_LIST) | sed 's/^## /  /'
