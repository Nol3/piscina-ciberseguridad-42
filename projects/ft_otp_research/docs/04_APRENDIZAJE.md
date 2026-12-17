# ft_otp_research — aprendizaje (el punto final del anexo)

> No es un módulo de la piscine: es la **investigación** que alimentó `Ft_otp`.
> Cierras cuando puedes decir qué tropiezo evita cada herramienta del kit. Nota
> de estudio: `INVESTIGACION_FT_OTP.md`.

## 1. Checklist: lo que tienes que saber hacer

- [ ] Decir las 5 ambigüedades del subject y la jugada defensiva de cada una
      (`-g` fichero o hex; ≥64 entera; `fromhex`; `%06d`; cifrado real).
- [ ] Explicar por qué `oathtool` sin `-b` interpreta la clave como hex y qué
      pasa si derivas la semilla de otra forma.
- [ ] Usar `oracle.py` para una franja, un contador HOTP y un instante dado.
- [ ] Usar `run_fixed.py` para fijar el reloj de un `ft_otp` en Python.
- [ ] Pasar `check_ft_otp.py --prog …` a una implementación y explicar cada
      fallo de las 13 comprobaciones.
- [ ] Explicar para qué es `bin_check.sh` (binarios compilados, libfaketime +
      oathtool en Debian) y por qué `Ft_otp` no lo necesita.
- [ ] Contar los dos mejores repos que se leyeron (`bahbibe/ft_otp`,
      `migueldar/42Cybersec_ft_otp`) y el fallo del repo Ruby clonado
      (guarda el OTP, no la semilla).

## 2. Autoexamen de cierre (sin mirar)

1. ¿Qué mide cada una de las 13 comprobaciones del kit?
2. ¿Por qué el oráculo no es «la solución» que se entrega?
3. ¿Qué hace `run_fixed.py` con `time.time` y por qué un binario no vale?
4. ¿Qué le pasa a `Droied4/piscine-cibersecurity` (`ex02/HOTP/`, Ruby) y cómo lo detecto?
5. ¿Qué repos quedaron sin compilar y qué haría falta para cerrarlos?

Respuestas: `INVESTIGACION_FT_OTP.md`, `../Ft_otp/docs/03_DEFENSA.md` y la guía de
estudio.

## 3. Micro-reto

Clona un repo de alumno con `ft_otp` (o usa los ya clonados si aún existen en
disco), pásalo por `check_ft_otp.py` y escribe tres líneas: cuántas pasa, cuál
es el primer fallo de contrato y si su algoritmo coincide o no con `oathtool`.

## 4. Mapa de estudio

| Documento | Para qué |
|---|---|
| [`INVESTIGACION_FT_OTP.md`](../INVESTIGACION_FT_OTP.md) | la investigación completa (contrato, cripto, repos, plan) |
| [`README.md`](../README.md) | qué es cada herramienta del kit |
| `../Ft_otp/docs/` | el proyecto construido |
| Guía de estudio | `INVESTIGACION_FT_OTP.md` |

## 5. Siguiente paso

Vuelve al [[00_INDICE_Y_MAPA_MENTAL]] o pasa a [[03 - ft_onion]].
