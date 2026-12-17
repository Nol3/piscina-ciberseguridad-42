# Stockholm — guion de defensa

> Prepara la demo **dentro de Docker** (nunca en tu `$HOME` real).

## 1. Demo en 6 pasos

```bash
cd projects/Stockholm
make test                          # 24 OK en host
make docker-test                   # 24 OK en Debian
make demo                          # cifra, restaura, prueba clave mala
```

O a mano, dentro del contenedor:

```bash
make up                            # shell en el contenedor (usuario student)
mkdir -p ~/infection && cd /app
echo "importante" > ~/infection/informe.pdf
echo "no tocar"   > ~/infection/readme.md
./stockholm 'ClaveDeDemoDe16+'
#  encrypted informe.pdf
ls ~/infection                      # informe.pdf.ft  readme.md
./stockholm -s 'ClaveDeDemoDe16+'   # calla (y no re-cifra: ya existe .ft)
./stockholm -r 'MalaClaveDe16++'
#  integrity check failed ... (informe.pdf.ft sigue ahí)
./stockholm -r 'ClaveDeDemoDe16+'
cat ~/infection/informe.pdf         # importante
```

## 2. Matriz requisito → prueba

| El evaluador pide… | Tú haces… | Qué se ve |
|---|---|---|
| `-h`, `-v` | `./stockholm -h; ./stockholm -v` | ayuda y `stockholm 1.0` |
| cifrar en `~/infection` | `./stockholm <clave>` | `encrypted informe.pdf` |
| extensión no WannaCry intacta | `cat ~/infection/readme.md` | contenido igual |
| `.ft` no se renombra | `./stockholm <clave>` otra vez | `skipped`; no aparece `.ft.ft` |
| extranjero / symlink | `ln -s ~/fuera.txt ~/infection/x.pdf` | no se toca |
| `-r` restaura | `./stockholm -r <clave>` | `restored`, bytes/mtime/mode |
| clave mala | `./stockholm -r MalaClave…` | `failed`, `.ft` intacto |
| `-s` silencioso | `./stockholm -s <clave>` | stdout y stderr vacíos |
| README ≤ 50 | `wc -l README.md` | 48 |
| algoritmo seguro | `cat ctf/chacha20.py` | ChaCha20 RFC 8439 |

## 3. Las tres frases de memoria

1. **Qué hace**: «cifra los ficheros de `~/infection` con extensiones de
   WannaCry con ChaCha20 + HMAC-SHA256 y les pone `.ft`; `-r clave` verifica
   el HMAC y los restaura».
2. **Cómo se usa**: «`./stockholm <clave>`; `./stockholm -r <clave>`;
   `-s` calla; `-h`/`-v` ayuda y versión».
3. **Por qué así**: «ChaCha20 porque es un estándar seguro y cabe en 40
   líneas; PBKDF2 para la contraseña; HMAC se verifica antes de descifrar
   para que una clave mala no toque nada; solo `~/infection` y solo
   extensiones de WannaCry».

## 4. Preguntas trampa

**P: ¿Por qué ChaCha20 y no XOR?**
R: XOR con una clave fija es un cifrado de Vernam con clave repetida: dos
ficheros cifrados con la misma clave se rompen con un ataque de libro de
códigos. ChaCha20 usa nonce distinto por fichero, clave derivada con PBKDF2
y un núcleo pseudoaleatorio estándar (RFC 8439).

**P: ¿Por qué hay dos claves (enc y mac)?**
R: Separación de dominios: una clave de 32 B para ChaCha20 y otra de 32 B
para HMAC-SHA256. `PBKDF2(..., dklen=64)` las produce de una sola vez.

**P: ¿Cómo evitas que una clave mala corrompa los ficheros con `-r`?**
R: El HMAC cubre cabecera+ciphertext y se comprueba antes de descifrar
(`hmac.compare_digest`). Si no coincide, se lanza `VaultError` y no se
escribe nada. `tests/test_engine.py::test_wrong_key_leaves_everything_intact`
lo demuestra byte a byte.

**P: ¿Por qué PBKDF2 y no usar la contraseña directamente como clave?**
R: Porque la contraseña puede ser débil y tener poca entropía. PBKDF2 con
sal de 16 B y 200k vueltas encarece la fuerza bruta y evita tablas
precalculadas. Además la sal hace que dos ficheros idénticos den claves
distintas.

**P: ¿Qué pasa si dos ficheros tienen el mismo contenido y la misma clave?**
R: Salt y nonce son aleatorios por fichero, así que el ciphertext es
distinto y no se puede saber que el contenido era el mismo.

**P: ¿Por qué el HMAC va por separado y no Poly1305?**
R: Poly1305 exigiría derivar una one-time key del nonce y del contador 0, y
sería otro algoritmo más que implementar. HMAC-SHA256 existe en la librería
estándar, es seguro y simplifica la explicación. El RFC 8439 también admite
ChaCha20 «a secas» con autenticación externa (encrypt-then-MAC).

**P: ¿Cómo recorres `~/infection` sin salirte de ella?**
R: `os.walk(..., followlinks=False)`, poda de dirnames que son symlinks y
descarte de ficheros symlink. Solo `os.path.isfile` después de comprobar
`islink`.

**P: ¿Qué extensiones entrarías y cuáles no? ¿De dónde sale la lista?**
R: La lista está en `ctf/wannacry.py`, 178 extensiones: `.doc`, `.xls`,
`.pdf`, `.jpg`, `.zip`, `.sql`… (gist de @xpn, contrastada con el blog de
Microsoft de 2017). `.md` no está, así que un README no se cifra.

**P: ¿Por qué el original se borra después de escribir el `.ft`?**
R: Para no dejar el plaintext junto al cifrado. La escritura del `.ft` es
atómica (`mkstemp` en el mismo directorio + `os.replace`); un fallo antes
de `unlink` deja ambos, nunca un `.ft` a medio escribir.

**P: ¿Qué pasa si un fichero no se puede leer?**
R: `_encrypt_one` lanza excepción, `infect` la captura, lo añade a
`report.failed`, sigue con los demás y devuelve exit 1 al final. El subject
pide que no se.detenga inesperadamente.

**P: ¿Qué le pasa al `mtime` y los permisos al revertir?**
R: Van en la cabecera (8 y 4 bytes), y `_decrypt_one` hace `os.chmod` y
`os.utime` con ellos. El test lo comprueba en Linux.

**P: ¿Por qué a veces el test de permisos se salta en Windows?**
R: Porque `os.chmod` en Windows solo toca el bit de solo lectura; no
reproduce permisos POSIX. En Linux y en Docker no se salta.

**P: ¿Cifras subcarpetas?**
R: Sí, `os.walk` recorre toda la jerarquía de `~/infection`; el nombre queda
`sub/carpeta/doc.docx.ft` y al revertir se quita el `.ft`.

**P: ¿Se puede ejecutar desde cualquier sitio?**
R: Sí: `infection_dir()` es `$HOME/infection`, no el `cwd`. Por eso el
`Makefile` y la demo funcionan desde el repo sin necesidad de `cd`.

**P: ¿Qué pasaría si el usuario pasa la clave dos veces en el mismo
argumento?**
R: `parse` rechaza un segundo argumento posicional (`unexpected extra
argument`) y devuelve 2. Para la clave con `-r` exige que haya un argumento
detrás.
