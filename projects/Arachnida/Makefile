# arachnida (42 Cybersecurity Piscine, module 1)
# Sin dependencias: solo hace falta python3.

PY      ?= python3
PYTHON  := $(shell command -v $(PY) 2>/dev/null || command -v python 2>/dev/null)

.PHONY: all test lint demo clean fclean help

all: test

## test: ejecuta la suite completa (26 tests)
test:
	$(PYTHON) -m unittest discover -s tests -v

## demo: levanta un sitio local para probar sin internet (Ctrl+C para parar)
demo:
	$(PYTHON) demo/serve.py

## lint: comprueba la sintaxis de los dos programas
lint:
	$(PYTHON) -m py_compile spider scorpion
	@echo "sintaxis OK"

## clean: borra lo que generan los tests y las descargas de prueba
clean:
	rm -rf data .live .strip __pycache__ tests/__pycache__

## fclean: clean + ficheros .bak de las fixtures
fclean: clean
	find . -name '*.bak' -delete

help:
	@grep -E '^## ' $(MAKEFILE_LIST) | sed 's/^## /  /'
