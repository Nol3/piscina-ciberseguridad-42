# ft_onion (42 Cybersecurity Piscine, module 3)
# Un contenedor: nginx (80) + openssh-server (4242) + tor (hidden service v3).

COMPOSE ?= docker compose
NAME    ?= ft-onion

.PHONY: all test up down logs hostname url sh check clean help

all: up

## test: alias de check (verificación completa)
test: check

## up: construye la imagen y arranca el contenedor en segundo plano
up:
	$(COMPOSE) up -d --build

## down: para y elimina el contenedor (la imagen se queda)
down:
	$(COMPOSE) down

## logs: logs de tor/nginx en directo
logs:
	$(COMPOSE) logs -f

## hostname: imprime la dirección .onion generada
hostname:
	@docker exec $(NAME) cat /var/lib/tor/hidden_service/hostname

## url: imprime la URL HTTP completa del servicio oculto
url:
	@printf 'http://%s/\n' "$$(docker exec $(NAME) cat /var/lib/tor/hidden_service/hostname)"

## sh: shell dentro del contenedor
sh:
	docker exec -it $(NAME) sh

## check: verificación completa (hostname, listeners, nginx y ssh)
check:
	@sh tests/verify.sh

## clean: down + borra la imagen construida
clean: down
	-docker image rm -f ft_onion:latest

help:
	@grep -E '^## ' $(MAKEFILE_LIST) | sed 's/^## /  /'
