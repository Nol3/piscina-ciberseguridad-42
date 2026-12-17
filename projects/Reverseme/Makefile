# Reverseme (42 Cybersecurity Piscine, module 4)
# Los binarios originales NO viven en este repo: están en el intra.
# Por defecto se buscan en el clon de referencia que ya tienes al lado.

ORIG ?= ../../piscine-cibersecurity/ex04/reverseme

.PHONY: all test patch clean help

all: test

## test: compila los source.c y verifica passwords + bonus (necesita gcc y los binarios del intra)
test:
	ORIG="$(ORIG)" sh tests/verify.sh

## patch: parchea los 3 binarios para aceptar cualquier contraseña (bonus) en ./patched
patch:
	-rm -rf patched
	python3 bonus/patch.py "$(ORIG)" patched
	@echo "binarios parcheados en ./patched/levelN/levelN"

## clean: borra lo generado por test/patch
clean:
	-rm -rf patched __pycache__ bonus/__pycache__

help:
	@grep -E '^## ' $(MAKEFILE_LIST) | sed 's/^## /  /'
