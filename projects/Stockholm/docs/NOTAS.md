# Stockholm — notas de fondo: ransomware y criptografía

## 1. Qué es un ransomware

Un programa malicioso que **cifra** los ficheros de la víctima y pide un pago
para devolverlos. El de 2017, **WannaCry**, además se propagaba como gusano
por SMB (EternalBlue). Lo relevante para este módulo:

- **Cifra**: AES-128 en CBC para los ficheros; después RSA-2048 para proteger
  la clave; extorsión en bitcoins.
- **Extensiones**: ataca ficheros de usuario y documentos con 178 extensiones
  (`.doc`, `.xls`, `.pdf`, `.jpg`, `.zip`, `.sql`, `.txt`…).
- **Renombra** añadiendo una extensión propia (`.WNCRY`, `.wcry`… en el
  original; aquí `.ft`).
- Deja una nota de rescate (`@Please_Read_Me@.txt`).

Este proyecto reproduce **solo** el comportamiento de cifrado local en una
carpeta aislada: sin propagación, sin nota, sin cifrado de claves, sin red.

## 2. Cifradores de flujo

- Un cifrador de flujo genera un **keystream** pseudoaleatorio a partir de
  `(clave, nonce)` y lo **XOR-ea** con el plaintext.
- **Ventaja**: no necesita relleno (el texto cifrado mide lo mismo que el
  texto original) y descifrar es la misma operación.
- **Noce**: el nonce no puede repetirse con la misma clave. Si se repite,
  `C1 ⊕ C2 = P1 ⊕ P2`, y eso rompe el cifrado.
- **ChaCha20** (Daniel J. Bernstein, 2008; RFC 8439) es el más usado:
  TLS 1.3, SSH, WireGuard, Android. Alternativa a AES en software.

### Comparación rápida

| | AES-CTR | ChaCha20 |
|---|---|---|
| Estructura | red de sustitución-permutación | ARX (add-rotate-xor) |
| Implementación | tablas S-box, key schedule | 40 líneas |
| Rendimiento en HW | AES-NI | sin acelerador específico |
| Rendimiento en SW | lento | rápido |
| Estado | 128 bits | 512 bits (16 palabras) |

## 3. Derivación de claves (KDF)

Una **KDF** convierte una contraseña (poca entropía) en una clave
criptográfica (256 bits). Familias:

- **PBKDF2** (RFC 8018): iteración de HMAC con una sal. Estándar, amplio
  soporte; «fácil» de implementar.
- **scrypt**: añade memoria y CPU.
- **Argon2**: ganador de la Password Hashing Competition; recomienda memoria.

Aquí: PBKDF2-HMAC-SHA256, sal de 16 B, **200.000** iteraciones. El coste es
deliberado: un ataque de diccionario tiene que pagar 200k HMAC por candidato.

## 4. Autenticación: MAC y las tres construcciones

- **MAC** (message authentication code): etiqueta que demuestra que el mensaje
  no se ha modificado y viene de quien tiene la clave.
- **HMAC-SHA256**: `HMAC(K, mensaje)`; estándar en `hashlib`/`hmac`.
- Construcciones con cifrado + MAC:
  1. **Encrypt-then-MAC** (lo que hacemos): se cifra y luego se etiqueta el
     ciphertext. El receptor verifica la etiqueta **antes** de descifrar.
     Es la construida y la más segura.
  2. MAC-then-Encrypt: etiqueta del plaintext y luego cifra.
  3. Encrypt-and-MAC: etiqueta del plaintext por separado.
- **AEAD**: cifrados que hacen las dos cosas de una vez (AES-GCM,
  ChaCha20-Poly1305). Más cómodos, pero hay que implementarlos enteros.

## 5. Ataques al «cifrado» de juguete

| Ataque | Qué rompe | Cómo lo evita Stockholm |
|---|---|---|
| Clave fija / hardcodeada | cualquiera descifra | clave del usuario, PBKDF2 |
| Nonce fijo o reutilizado | XOR de dos plaintexts | nonce aleatorio por fichero |
| XOR con clave repetida | análisis de frecuencias | ChaCha20 |
| ECB (bloques iguales → bloques iguales) | patrones visibles | cifrador de flujo |
| Sin autenticación | cambias bytes y el receptor no lo nota | HMAC-SHA256 + compare_digest |
| Descifrar y luego comprobar | escribes basura con clave mala | verificación antes de escribir |
| Fuerza bruta de la contraseña | clave débil | PBKDF2 200k iteraciones + sal |

## 6. Ransomware real vs. Stockholm

| Aspecto | WannaCry | Stockholm (didáctico) |
|---|---|---|
| Alcance | todo el equipo + red SMB | solo `~/infection` |
| Cifrado de la clave | RSA-2048 al servidor C2 | PBKDF2 desde contraseña local |
| Eliminación de originales | sí | sí (renombra a `.ft`) |
| Nota de rescate | sí | no |
| Propagación | EternalBlue | ninguna |
| Reversión | solo con la clave privada del atacante | `-r <clave>` |
| Legalidad | delito | laboratorio de aprendizaje |

## 7. Qué defensa real existe

- **Copias de seguridad offline** (3-2-1) y probadas: es la única garantía.
- **No abrir adjuntos ni macros**; no exponer SMB a Internet.
- **Parches**: WannaCry usaba un fallo ya parcheado en marzo de 2017 (MS17-010).
- **EDR / detección**: procesos que escriben y renombran muchos ficheros con
  extensiones raras en segundos; cambios de entropía; accesos masivos a disco
  (es lo que mira **Iron Dome**).
- **Segmentación de red** y mínimo privilegio.

## 8. Glosario

- **Plaintext / ciphertext**: texto claro / cifrado.
- **Keystream**: flujo pseudoaleatorio que se XOR-ea con el plaintext.
- **Nonce**: número usado una sola vez con una clave; 12 B en ChaCha20.
- **Sal**: dato aleatorio que se mezcla con la contraseña en la KDF.
- **KDF**: key derivation function.
- **MAC**: message authentication code; aquí HMAC-SHA256.
- **AEAD**: authenticated encryption with associated data.
- **ECB / CBC / CTR**: modos de cifrado por bloques (usados con AES).
- **Entropía**: medida de desorden de unos datos; un texto cifrado tiene
  entropía cercana a 8 bits por byte.
- **Renombre**: aquí `x.pdf` → `x.pdf.ft`.
