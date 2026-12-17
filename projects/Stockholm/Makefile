# Stockholm (42 Cybersecurity Piscine, module 5)
# Programa Python sin dependencias: solo hace falta python3.

PY      ?= python3
PYTHON  := $(shell command -v $(PY) 2>/dev/null || command -v python 2>/dev/null)
COMPOSE ?= docker compose

.PHONY: all test docker-test up demo docker-test down clean help

all: test

## test: ejecuta la suite en el host (24 tests)
test:
	$(PYTHON) -m unittest discover -s tests -v

## docker-test: ejecuta la suite dentro de Debian (Linux, con permisos reales)
docker-test:
	$(COMPOSE) run --rm --no-deps lab python3 -m unittest discover -s tests -v

## demo: demo segura de 30 s dentro del contenedor
demo:
	$(COMPOSE) run --rm --no-deps lab bash demo/demo.sh

## up: construye y abre una shell en el contenedor de laboratorio
up:
	$(COMPOSE) run --rm lab

## down: elimina el contenedor (la imagen se queda)
down:
	$(COMPOSE) down

## clean: borra __pycache__ y lo generado
clean:
	rm -rf __pycache__ ctf/__pycache__ tests/__pycache__ demo/__pycache__

help:
	@grep -E '^## ' $(MAKEFILE_LIST) | sed 's/^## /  /'
