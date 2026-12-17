# Vaccine (42 Cybersecurity Piscine, module 8)
# Python 3 sin dependencias: solo stdlib para `vaccine`.

PY      ?= python3
PYTHON  := $(shell command -v $(PY) 2>/dev/null || command -v python 2>/dev/null)
COMPOSE ?= docker compose

.PHONY: all test lint lab-test lab-down clean help

all: test

## test: comprueba sintaxis y ejecuta checks unitarios locales (sin red)
test:
	$(PYTHON) -m py_compile vaccine vaccine_lib/*.py tests/*.py
	$(PYTHON) -m unittest discover -s tests -p 'test_unit*.py' -v

## lint: solo sintaxis
lint:
	$(PYTHON) -m py_compile vaccine vaccine_lib/*.py tests/*.py
	@echo "sintaxis OK"

## lab-test: laboratorio completo Docker (SQLite + MySQL/MariaDB) y se apaga solo
lab-test:
	@sh tests/lab_test.sh

## lab-down: baja el laboratorio a mano
lab-down:
	$(COMPOSE) down --remove-orphans

## clean: borra __pycache__ y ficheros generados
clean:
	rm -rf __pycache__ vaccine_lib/__pycache__ tests/__pycache__ vaccine_data.json
	rm -rf *.json.tmp

help:
	@grep -E '^## ' $(MAKEFILE_LIST) | sed 's/^## /  /'
