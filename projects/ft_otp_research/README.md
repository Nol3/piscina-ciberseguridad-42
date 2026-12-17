# ft_otp_research · Piscina de Ciberseguridad 42 (anexo)

> **Anexo de investigación de ft_otp · Criptografía / OTP · Python 3 (solo stdlib) · Docker opcional**
>
> - **Qué hace:** cuaderno de campo de ft_otp (93 repos rastreados, 16 clonados, 10 ejecutados) y kit de 5 herramientas de verificación.
> - **Stack:** Python 3 stdlib; Docker + `oathtool` + libfaketime para `bin_check.sh` y `oathtool.sh`.
> - **Puntos de interés:** `oracle.py` validado contra `oathtool 2.6.7`, `run_fixed.py` (reloj congelado), `check_ft_otp.py` (13 checks), `bin_check.sh` (binarios compilados).
> - **Verificado:** oráculo = `oathtool 2.6.7` en 8 medidas; Ft_otp 13/13 en la batería de aceptación y 80 tests propios.

No es un módulo de la piscine: es el **cuaderno de campo** del módulo 2.
Contiene la investigación de los subjects/repos de compañeros y las
herramientas que usé para no equivocarme al construir `../Ft_otp/`.

`INVESTIGACION_FT_OTP.md` — qué dice el subject, las 5 ambigüedades, vectores
oficiales, qué hacen mal 16 repos clonados de GitHub (93 rastreados) y el plan
de estudio de 6 días.

## Herramientas (`tools/`)

| Fichero | Qué hace | Ejemplo |
|---|---|---|
| `oracle.py` | oráculo HOTP/TOTP en stdlib (las 6 líneas del algoritmo, no la solución). Validado contra `oathtool 2.6.7`. | `python tools/oracle.py --key $(cat key.hex) --at 1111111109` → `138967` |
| `run_fixed.py` | ejecuta un programa **Python** con `time.time()` congelado en un instante Unix (pruebas deterministas). | `python tools/run_fixed.py 1111111260 ./ft_otp.py -k ft_otp.key` |
| `check_ft_otp.py` | batería de aceptación de 13 comprobaciones del contrato, sin necesitar oathtool. | `python tools/check_ft_otp.py --prog "./ft_otp.py"` |
| `bin_check.sh` | pasa un `ft_otp` **compilado** por Docker Debian + libfaketime + `oathtool`. | `bash tools/bin_check.sh ./ft_otp` |
| `oathtool.sh` | `oathtool` sin instalarlo: en un contenedor (`debian + oathtool`). | `bash tools/oathtool.sh --totp --at 1111111260 <64-hex>` → `026349` |

## Lo que se verificó

- `oracle.py` contra `oathtool 2.6.7` real: 8 valores coinciden (claves de 64 y
  128 hex, tres franjas), más los vectores de RFC 4226 y RFC 6238.
- `Ft_otp/` (proyecto propio) pasa `check_ft_otp.py` **13/13** y `oathtool`
  en vivo; `bin_check.sh` es para binarios compilados (no se usó aquí porque
  `Ft_otp` es Python).
- Repos leídos: 16 clonados, 10 ejecutados; los datos están en la investigación.
- Límite conocido: repos en Go/C++/Rust leídos y razonados contra vectores, no
  compilados en este host (sin `go`/`g++`/`cargo`).

## Aprendizajes clave

- Los fallos más comunes de los repos de alumnos son **de contrato** (semilla, ceros, `-g`), no de criptografía.
- Congelar el reloj (`run_fixed.py`, libfaketime) convierte pruebas OTP en deterministas.
- Un oráculo mínimo no es una entrega: sirve para verificar el algoritmo, no para aprobar el proyecto.
- Un cifrado que guarda la clave al lado no es cifrado; y guardar el OTP en vez de la semilla da un código constante.

## Notas de seguridad y ética

Notas de investigación sobre repos públicos tal y como se observaron en 2026; el estado actual puede haber cambiado. Los enlaces son citas de estudio, no recomendaciones.

## Punto final — aprendizaje

El proyecto se cierra con [`docs/04_APRENDIZAJE.md`](docs/04_APRENDIZAJE.md): checklist,
autoexamen de 6 preguntas y micro-reto. La investigación completa está en
[`INVESTIGACION_FT_OTP.md`](INVESTIGACION_FT_OTP.md).
