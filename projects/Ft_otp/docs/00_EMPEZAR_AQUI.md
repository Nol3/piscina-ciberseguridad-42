# ft_otp — empieza aquí

> Módulo 2 de la Piscine de Ciberseguridad de 42. Subject v1.00.
> Esta carpeta contiene la implementación, las pruebas y la documentación para
> **entenderla y defenderla**, no solo para que pase.

---

## 1. Qué hay hecho (y verificado)

| Comprobación | Resultado | Dónde |
|---|---|---|
| Suite completa en Windows (Python 3.14.9) | **80 tests, OK** (6,1 s) | `make test` |
| Suite completa en Linux (Debian 12, Python 3.11.2, Xvfb) | **80 tests, OK**, 0 saltados (4,8 s) | `make test` en el workbox |
| Vectores RFC 4226 (contadores 0–9) | los 10 coinciden | `tests/test_hotp.py` |
| Vectores RFC 6238 (SHA-1, 8 dígitos) | los 6 coinciden | `tests/test_hotp.py` |
| Comparación con `oathtool 2.6.7`, claves de 64 y 128 hex, 3 franjas | 6/6 medidas iguales | `tools` externos + demo |
| Batería externa de aceptación (13 casos límite) | **13/13** | `check_ft_otp.py` |
| QR contra `python-qrcode`: 6 textos × 8 máscaras | **0 módulos distintos** | comparación en Docker |
| QR leído por `zbarimg`, incluida la URI `otpauth://` | 6/6 | lectura real del PNG |
| `ft_otp.key` en Linux | 100 bytes, modo `0600`, semilla no visible | `tests/test_vault.py`, `demo/` |
| Ventana (bonus) sin pantalla física | abre, pinta el código y el QR, cierra limpia | Xvfb + captura revisada |
| Dependencias de terceros | **ninguna** (solo stdlib) | `grep import` / entorno limpio |

Cómo se hicieron esas comprobaciones, para poder repetirlas:

- **Vectores de los RFC**: están en `tests/test_hotp.py` y salen del apéndice D
  del RFC 4226 y del apéndice B del RFC 6238. No son «números que salen»: son
  los que publica el estándar.
- **`oathtool`**: instalado en un contenedor Debian (`oathtool 2.6.7`, el de
  bookworm). Se comparó el código de la misma franja para dos semillas (64 y 128
  caracteres hex) en tres instantes distintos.
- **Batería externa**: es el arnés de la investigación (`check_ft_otp.py`), que
  prueba las dos franjas, la clave de 128, mayúsculas, salto de línea final, cero
  inicial, entradas inválidas, fichero corrupto y formato de salida.
- **QR**: se comparó la matriz módulo a módulo con `python-qrcode` forzando
  versión y máscara (48 matrices) y después se leyó el PNG con `zbarimg`. Dos
  verificaciones independientes, no una.

El subject avisa: el bonus **solo se evalúa si el mandatory está perfecto**. El
orden de este proyecto ha sido mandatory completo y probado → bonus → documentos.

---

## 2. Cómo estudiar esto en tres pasadas

No leas los documentos de arriba abajo como una novela. Abre el código al lado.

### Pasada 1 — el contrato (20 min)

1. Lee el subject original: `../../../Subjects/otp.pdf`.
2. Lee `01_EL_SUBJECT.md`.
3. Cierra todo y escribe de memoria en un papel: las dos invocaciones, el mínimo
   de caracteres de la clave, qué se guarda en `ft_otp.key`, qué se imprime por
   pantalla, y qué está prohibido.
4. Compara. Lo que falles, vuelve a leerlo.

Al final de esta pasada tienes que saber contestar sin mirar: *¿por qué el
programa no puede usar `pyotp`?* (porque el subject lo prohíbe expresamente y
puntúa cero) y *¿qué diferencia hay entre HOTP y TOTP?* (el contador).

### Pasada 2 — el algoritmo (45 min)

1. Abre `ftotp/hotp.py` y lee solo `hotp()`: son seis líneas.
2. Coge papel y calcula a mano el truncado de un HMAC cualquiera: elige el
   offset con el último byte, coge cuatro bytes, quita el bit de signo, módulo
   10⁶.
3. Lee `tests/test_hotp.py` y comprueba que tus cuentas coinciden con los
   vectores del RFC.
4. Ejecuta `python3 ftotp/hotp.py` no hace nada (no tiene `main`): usa
   `python3 -c "from ftotp import hotp; print(hotp.totp(bytes.fromhex('31'*32)))"`.

Al final tienes que poder dibujar el algoritmo en una servilleta y explicar por
qué el contador son OCHO bytes y el offset se saca del ÚLTIMO byte.

### Pasada 3 — el resto del programa (60 min)

1. `ftotp/vault.py`: lee el docstring del formato y luego `encrypt()` y
   `decrypt()`. Fíjate en el orden: **primero se comprueba la etiqueta, después
   se descifra**.
2. `ft_otp`: el flujo de `-g` y de `-k`, y las tres fuentes de contraseña.
3. `ftotp/qr.py`: solo hace falta que sepas contar el recorrido: Reed-Solomon,
   relleno, entrelazado, zigzag, máscara. No memorices las tablas.
4. `ftotp/gui.py`: comprueba que no calcula nada, solo llama a `hotp.totp()`.
5. `03_DEFENSA.md`: hazte las 14 preguntas en voz alta.

---

## 3. Mapa de ficheros

```
Ft_otp/
├── ft_otp                  ejecutable: la línea de comandos
├── ftotp/
│   ├── hotp.py             HOTP (RFC 4226) + TOTP (RFC 6238) + URI otpauth
│   ├── vault.py            ft_otp.key: PBKDF2 + HMAC-CTR + etiqueta HMAC
│   ├── qr.py               codificador QR + PNG/SVG/ASCII (bonus)
│   └── gui.py              ventana tkinter (bonus)
├── tests/
│   ├── test_hotp.py        vectores de los RFC y validación de la semilla
│   ├── test_vault.py       ida y vuelta, manipulación, permisos
│   ├── test_cli.py         el contrato del subject, por subprocess
│   ├── test_qr.py          tamaños, matriz de referencia, PNG
│   └── test_gui.py         la ventana (se salta sin pantalla)
├── demo/demo.sh            demostración de 60 s para ensayar la defensa
├── docs/                   estos documentos
├── Makefile                test, lint, demo, qr, clean
└── README.md               uso y decisiones en una página
```

---

## 4. Antes de entregar

- [ ] `make test` en verde en tu máquina **y** en Linux (`workbox` o Docker).
- [ ] `./ft_otp -g key.hex` y `./ft_otp -k ft_otp.key` comparados con `oathtool`
      en dos franjas seguidas, incluida una con cero inicial.
- [ ] Clonado limpio en otra carpeta y probado desde cero, sin variables de
      entorno.
- [ ] `git update-index --chmod=+x ft_otp` (en Windows el `git add` no guarda el
      bit de ejecución y en Linux da «permission denied»).
- [ ] `.gitattributes` con `ft_otp text eol=lf` (un CRLF rompe el shebang).
- [ ] Turn in aunque falte el bonus, y las peer-evals dentro de las 48 h.

La lista larga, con la matriz requisito→prueba, está en `03_DEFENSA.md`.
