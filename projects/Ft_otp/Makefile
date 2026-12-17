# ft_otp (42 Cybersecurity Piscine, module 2)
# Sin dependencias: solo hace falta python3.

PY      ?= python3
PYTHON  := $(shell command -v $(PY) 2>/dev/null || command -v python 2>/dev/null)
PROGRAM := ft_otp

.PHONY: all test lint demo qr clean fclean help

all: test

## test: ejecuta la suite completa (80 pruebas)
test:
	$(PYTHON) -m unittest discover -s tests -v

## lint: comprueba la sintaxis de todo lo que es Python
lint:
	$(PYTHON) -m py_compile $(PROGRAM) ftotp/*.py tests/*.py
	bash -n demo/demo.sh
	@echo "sintaxis OK"

## demo: demostración guiada para la defensa (genera una semilla de prueba)
demo:
	@bash demo/demo.sh

## qr: QR de ejemplo con la semilla de los apéndices del RFC
qr:
	@$(PYTHON) -c "from ftotp import qr, hotp; \
seed = bytes.fromhex('3132333435363738393031323334353637383930313233343536373839303132'); \
qr.write_png('qr-demo.png', hotp.provisioning_uri(seed)); \
print('qr-demo.png escrito')"

## clean: borra lo que generan los tests y las demos
clean:
	rm -rf __pycache__ ftotp/__pycache__ tests/__pycache__ demo/__pycache__
	rm -f ft_otp.key qr-demo.png qr.png key.hex

## fclean: clean + los ficheros de las pruebas manuales
fclean: clean
	rm -f *.key *.hex *.png

help:
	@grep -E '^## ' $(MAKEFILE_LIST) | sed 's/^## /  /'
