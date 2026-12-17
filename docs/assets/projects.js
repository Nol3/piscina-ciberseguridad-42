/* Generado por scripts/build_site_data.py desde data/projects.json — no editar a mano. */
window.PISCINA_DATA = {
  "meta": {
    "title": "Piscina de Ciberseguridad 42",
    "repo": "https://github.com/Nol3/piscina-ciberseguridad-42",
    "repoLabel": "Nol3/piscina-ciberseguridad-42",
    "branch": "main",
    "author": "Alejandro Cárdenas · Nol3",
    "license": "MIT",
    "site": "https://nol3.vercel.app/piscina-ciberseguridad-42/",
    "caseStudy": "https://nol3.vercel.app/piscina-ciberseguridad-42/caso-estudio/",
    "pagesMirror": "https://nol3.github.io/piscina-ciberseguridad-42/"
  },
  "filters": [
    {
      "id": "all",
      "label": "Todos"
    },
    {
      "id": "web",
      "label": "Web"
    },
    {
      "id": "osint",
      "label": "OSINT"
    },
    {
      "id": "cripto",
      "label": "Criptografía"
    },
    {
      "id": "redes",
      "label": "Redes"
    },
    {
      "id": "reversing",
      "label": "Reversing"
    },
    {
      "id": "malware",
      "label": "Malware"
    },
    {
      "id": "deteccion",
      "label": "Detección"
    },
    {
      "id": "sqli",
      "label": "SQLi"
    },
    {
      "id": "investigacion",
      "label": "Investigación"
    }
  ],
  "projects": [
    {
      "id": "arachnida",
      "order": 1,
      "module": "Módulo 1 de 8",
      "kind": "module",
      "name": "Arachnida",
      "path": "projects/Arachnida",
      "accent": "#38bdf8",
      "icon": "spider",
      "domain": "Web y OSINT",
      "tags": [
        "web",
        "osint"
      ],
      "tagline": "Crawler de imágenes y lector de metadatos, sin dependencias.",
      "summary": "Dos programas: spider recorre una web y descarga sus imágenes; scorpion abre cada imagen, detecta el formato por sus magic bytes y muestra fecha, cámara, exposición y GPS. El bonus borra los metadatos sin recomprimir.",
      "stack": [
        "Python 3 (stdlib)",
        "urllib",
        "html.parser",
        "EXIF / TIFF"
      ],
      "highlights": [
        "Crawler BFS con cola: -l N limita la profundidad (5 por defecto) y nunca sale del host inicial.",
        "Deduplica URLs, sanea nombres y valida magic bytes: un .png que devuelve HTML se rechaza.",
        "Parser EXIF propio (IFD0 → ExifIFD → GPSIFD); además PNG, GIF y BMP.",
        "Bonus -d: quita los metadatos del contenedor y deja los píxeles idénticos (verificado con Pillow)."
      ],
      "verified": "26 tests OK",
      "verifiedDetail": "12 tests del spider con un servidor HTTP local y 14 del scorpion con fixtures de EXIF conocido; crawl real a python.org (64 páginas, 34 imágenes); Windows 11 y WSL Ubuntu.",
      "metrics": [
        [
          "26",
          "tests"
        ],
        [
          "0",
          "dependencias"
        ]
      ],
      "docs": [
        {
          "label": "README",
          "path": "projects/Arachnida/README.md"
        },
        {
          "label": "Empieza aquí",
          "path": "projects/Arachnida/docs/00_EMPEZAR_AQUI.md"
        },
        {
          "label": "El subject",
          "path": "projects/Arachnida/docs/01_EL_SUBJECT.md"
        },
        {
          "label": "Guía de estudio",
          "path": "projects/Arachnida/docs/02_GUIA_DE_ESTUDIO.md"
        },
        {
          "label": "Defensa",
          "path": "projects/Arachnida/docs/03_DEFENSA.md"
        },
        {
          "label": "Notas",
          "path": "projects/Arachnida/docs/NOTAS.md"
        },
        {
          "label": "Aprendizaje",
          "path": "projects/Arachnida/docs/04_APRENDIZAJE.md"
        }
      ],
      "checks": 26
    },
    {
      "id": "ft-otp",
      "order": 2,
      "module": "Módulo 2 de 8",
      "kind": "module",
      "name": "ft_otp",
      "path": "projects/Ft_otp",
      "accent": "#f472b6",
      "icon": "key",
      "domain": "Criptografía y 2FA",
      "tags": [
        "cripto"
      ],
      "tagline": "TOTP/HOTP desde cero con la semilla cifrada en disco.",
      "summary": "Guarda una semilla hexadecimal en un ft_otp.key cifrado y autenticado (PBKDF2 + HMAC-CTR + HMAC-SHA256) y genera el código de 6 dígitos de la franja actual. Sin librerías de TOTP: HMAC-SHA1 y el truncado dinámico, escritos a mano.",
      "stack": [
        "Python 3 (stdlib)",
        "HMAC-SHA1",
        "PBKDF2",
        "Tkinter",
        "QR propio"
      ],
      "highlights": [
        "HOTP (RFC 4226) y TOTP (RFC 6238) implementados sin pyotp ni dependencias.",
        "La semilla se usa entera (bytes.fromhex, 64 o más hex), igual que oathtool.",
        "ft_otp.key cifrado y autenticado: verifica el HMAC antes de descifrar.",
        "Bonus: QR otpauth:// con codificador propio en Python puro y GUI tkinter."
      ],
      "verified": "80 tests OK",
      "verifiedDetail": "Vectores RFC 4226/6238; oathtool 2.6.7 coincide 6/6 con claves de 64 y 128 hex; batería de aceptación 13/13; QR sin diferencias frente a python-qrcode y leído con zbarimg; Windows y Debian 12 (Xvfb).",
      "metrics": [
        [
          "80",
          "tests"
        ],
        [
          "13/13",
          "aceptación"
        ]
      ],
      "docs": [
        {
          "label": "README",
          "path": "projects/Ft_otp/README.md"
        },
        {
          "label": "Empieza aquí",
          "path": "projects/Ft_otp/docs/00_EMPEZAR_AQUI.md"
        },
        {
          "label": "El subject",
          "path": "projects/Ft_otp/docs/01_EL_SUBJECT.md"
        },
        {
          "label": "Guía de estudio",
          "path": "projects/Ft_otp/docs/02_GUIA_DE_ESTUDIO.md"
        },
        {
          "label": "Defensa",
          "path": "projects/Ft_otp/docs/03_DEFENSA.md"
        },
        {
          "label": "Notas",
          "path": "projects/Ft_otp/docs/NOTAS.md"
        },
        {
          "label": "Aprendizaje",
          "path": "projects/Ft_otp/docs/04_APRENDIZAJE.md"
        }
      ],
      "checks": 80
    },
    {
      "id": "ft-onion",
      "order": 3,
      "module": "Módulo 3 de 8",
      "kind": "module",
      "name": "ft_onion",
      "path": "projects/Ft_onion",
      "accent": "#a78bfa",
      "icon": "onion",
      "domain": "Redes y anonimato",
      "tags": [
        "redes"
      ],
      "tagline": "Un servicio oculto Tor v3 con nginx y SSH, sin abrir puertos.",
      "summary": "Un contenedor Debian con nginx y sshd escuchando solo en 127.0.0.1, publicados por Tor como servicio oculto v3 en los puertos 80 y 4242. Sin ports, sin EXPOSE y sin firewall: el único camino es la red Tor.",
      "stack": [
        "Docker",
        "Tor v3",
        "nginx",
        "OpenSSH",
        "Debian"
      ],
      "highlights": [
        "HiddenServicePort 80 → 127.0.0.1:80 y 4242 → 4242; el .onion se genera al arrancar (ed25519, 56 caracteres).",
        "Todo escucha en loopback; SocksPort 0 y cero puertos publicados al host.",
        "User debian-tor y HiddenServiceDir con modo 700: el detalle que hace arrancar Tor.",
        "sshd en 4242 con AllowUsers student, sin root ni forwarding."
      ],
      "verified": "9/9 checks OK",
      "verifiedDetail": "make check: contenedor vivo, sin puertos publicados, .onion v3 válido, listeners 80/4242, nginx 200, sshd responde y Tor con Bootstrapped 100%. Además HTTP 200 (1235 B) por el .onion con un cliente Tor SOCKS.",
      "metrics": [
        [
          "9/9",
          "checks"
        ],
        [
          "0",
          "puertos"
        ]
      ],
      "docs": [
        {
          "label": "README",
          "path": "projects/Ft_onion/README.md"
        },
        {
          "label": "Empieza aquí",
          "path": "projects/Ft_onion/docs/00_EMPEZAR_AQUI.md"
        },
        {
          "label": "El subject",
          "path": "projects/Ft_onion/docs/01_EL_SUBJECT.md"
        },
        {
          "label": "Guía de estudio",
          "path": "projects/Ft_onion/docs/02_GUIA_DE_ESTUDIO.md"
        },
        {
          "label": "Defensa",
          "path": "projects/Ft_onion/docs/03_DEFENSA.md"
        },
        {
          "label": "Notas",
          "path": "projects/Ft_onion/docs/NOTAS.md"
        },
        {
          "label": "Aprendizaje",
          "path": "projects/Ft_onion/docs/04_APRENDIZAJE.md"
        }
      ],
      "checks": 9
    },
    {
      "id": "reverseme",
      "order": 4,
      "module": "Módulo 4 de 8",
      "kind": "module",
      "name": "Reverse me",
      "path": "projects/Reverseme",
      "accent": "#34d399",
      "icon": "binary",
      "domain": "Reversing de binarios",
      "tags": [
        "reversing"
      ],
      "tagline": "Tres binarios ELF, tres contraseñas y un parche para cada uno.",
      "summary": "Los tres niveles de Reverse me resueltos con objdump y gdb: contraseña, source.c que reproduce el binario y, en el bonus, un parche de bytes sobre el propio ELF que acepta cualquier contraseña sin LD_PRELOAD.",
      "stack": [
        "C",
        "x86 / x86-64",
        "objdump",
        "readelf",
        "Python"
      ],
      "highlights": [
        "Nivel 1: strcmp contra __stack_check en .rodata.",
        "Niveles 2 y 3: atoi de bloques de 3 caracteres; el nivel 3 añade funciones señuelo y dos gemelas.",
        "Bonus patch.py: NOP al jne y salto de no() a ok() y de Nope a Good job, con rel32 calculado.",
        "Antes de parchear verifica BuildID y bytes originales: nunca toca el binario equivocado."
      ],
      "verified": "16/16 checks OK",
      "verifiedDetail": "En WSL Ubuntu (gcc 13): cada original acepta su contraseña, cada source.c compilado también, los tres rechazan una mala y los tres parcheados aceptan cualquier entrada.",
      "metrics": [
        [
          "16/16",
          "checks"
        ],
        [
          "3",
          "niveles"
        ]
      ],
      "docs": [
        {
          "label": "README",
          "path": "projects/Reverseme/README.md"
        },
        {
          "label": "Empieza aquí",
          "path": "projects/Reverseme/docs/00_EMPEZAR_AQUI.md"
        },
        {
          "label": "El subject",
          "path": "projects/Reverseme/docs/01_EL_SUBJECT.md"
        },
        {
          "label": "Guía de estudio",
          "path": "projects/Reverseme/docs/02_GUIA_DE_ESTUDIO.md"
        },
        {
          "label": "Defensa",
          "path": "projects/Reverseme/docs/03_DEFENSA.md"
        },
        {
          "label": "Notas",
          "path": "projects/Reverseme/docs/NOTAS.md"
        },
        {
          "label": "Aprendizaje",
          "path": "projects/Reverseme/docs/04_APRENDIZAJE.md"
        }
      ],
      "checks": 16
    },
    {
      "id": "stockholm",
      "order": 5,
      "module": "Módulo 5 de 8",
      "kind": "module",
      "name": "Stockholm",
      "path": "projects/Stockholm",
      "accent": "#fb7185",
      "icon": "lock",
      "domain": "Malware y criptografía",
      "tags": [
        "malware",
        "cripto"
      ],
      "tagline": "Un ransomware didáctico con ChaCha20, PBKDF2 y HMAC.",
      "summary": "Cifra los ficheros de ~/infection que tienen extensión de WannaCry y les añade .ft. Cada fichero guarda sal, nonce, mtime, permisos, HMAC-SHA256 y ciphertext ChaCha20. Con -r <clave> lo restaura; con una clave mala no toca nada.",
      "stack": [
        "Python 3 (stdlib)",
        "ChaCha20",
        "PBKDF2",
        "HMAC-SHA256",
        "Docker"
      ],
      "highlights": [
        "ChaCha20 (RFC 8439) en Python puro; nonce aleatorio por fichero.",
        "PBKDF2-HMAC-SHA256 (200 000 vueltas) → enc_key + mac_key; encrypt-then-MAC.",
        "Solo ~/infection, 178 extensiones de WannaCry, sin seguir symlinks y sin re-cifrar .ft.",
        "README.md en 48 líneas (límite 50 del subject); make demo cifra y restaura en Docker."
      ],
      "verified": "24 tests OK",
      "verifiedDetail": "Vectores RFC 8439 y roundtrips; clave mala, byte cambiado y magic roto detectados por el HMAC; restauración de bytes, mtime y permisos; Windows, WSL y Docker Debian 12.",
      "metrics": [
        [
          "24",
          "tests"
        ],
        [
          "178",
          "extensiones"
        ]
      ],
      "docs": [
        {
          "label": "README",
          "path": "projects/Stockholm/README.md"
        },
        {
          "label": "Empieza aquí",
          "path": "projects/Stockholm/docs/00_EMPEZAR_AQUI.md"
        },
        {
          "label": "El subject",
          "path": "projects/Stockholm/docs/01_EL_SUBJECT.md"
        },
        {
          "label": "Guía de estudio",
          "path": "projects/Stockholm/docs/02_GUIA_DE_ESTUDIO.md"
        },
        {
          "label": "Defensa",
          "path": "projects/Stockholm/docs/03_DEFENSA.md"
        },
        {
          "label": "Notas",
          "path": "projects/Stockholm/docs/NOTAS.md"
        },
        {
          "label": "Aprendizaje",
          "path": "projects/Stockholm/docs/04_APRENDIZAJE.md"
        }
      ],
      "checks": 24
    },
    {
      "id": "iron-dome",
      "order": 6,
      "module": "Módulo 6 de 8 · opcional",
      "kind": "module",
      "name": "Iron Dome",
      "path": "projects/Iron_dome",
      "accent": "#f59e0b",
      "icon": "radar",
      "domain": "Detección en Linux",
      "tags": [
        "deteccion",
        "malware"
      ],
      "tagline": "Detección de actividad anómala desde /proc, sin dependencias.",
      "summary": "Daemon root que vigila una o varias rutas y escribe alertas en /var/log/irondome/irondome.log cuando ve lectura masiva de disco, un proceso cripto consumiendo CPU o un cambio brusco de entropía en un fichero.",
      "stack": [
        "Python 3 (stdlib)",
        "/proc",
        "Entropía de Shannon",
        "Docker"
      ],
      "highlights": [
        "/proc/diskstats (sin particiones) y /proc/<pid>/io con rchar: dos umbrales de lectura.",
        "Procesos cripto (openssl, gpg, cryptsetup…) con CPU por ticks (utime+stime).",
        "Entropía de Shannon (muestra de 128 KiB) contra línea base; fichero nuevo con H ≥ 7,5 bits/byte.",
        "Daemon de verdad: doble fork, pidfile, SIGTERM limpio, 9 MB de RSS y try/except por check."
      ],
      "verified": "27 checks OK",
      "verifiedDetail": "12 tests unitarios con /proc simulado + 15 comprobaciones de integración en Docker como root: 9 MB, openssl speed, dd de 32 MB, cambio de entropía, SIGTERM, ruta inexistente y --foreground.",
      "metrics": [
        [
          "27",
          "checks"
        ],
        [
          "9 MB",
          "RSS"
        ]
      ],
      "docs": [
        {
          "label": "README",
          "path": "projects/Iron_dome/README.md"
        },
        {
          "label": "Empieza aquí",
          "path": "projects/Iron_dome/docs/00_EMPEZAR_AQUI.md"
        },
        {
          "label": "El subject",
          "path": "projects/Iron_dome/docs/01_EL_SUBJECT.md"
        },
        {
          "label": "Guía de estudio",
          "path": "projects/Iron_dome/docs/02_GUIA_DE_ESTUDIO.md"
        },
        {
          "label": "Defensa",
          "path": "projects/Iron_dome/docs/03_DEFENSA.md"
        },
        {
          "label": "Notas",
          "path": "projects/Iron_dome/docs/NOTAS.md"
        },
        {
          "label": "Aprendizaje",
          "path": "projects/Iron_dome/docs/04_APRENDIZAJE.md"
        }
      ],
      "checks": 27
    },
    {
      "id": "inquisitor",
      "order": 7,
      "module": "Módulo 7 de 8",
      "kind": "module",
      "name": "Inquisitor",
      "path": "projects/Inquisitor",
      "accent": "#2dd4bf",
      "icon": "network",
      "domain": "Redes y MITM",
      "tags": [
        "redes"
      ],
      "tagline": "ARP poisoning full-duplex y sniffer de FTP con libpcap.",
      "summary": "Se coloca en medio de dos máquinas IPv4: envenena sus tablas ARP en ambos sentidos, reenvía el tráfico y reensambla las sesiones FTP para mostrar en tiempo real los nombres de fichero. Al recibir Ctrl+C restaura las tablas ARP y ip_forward.",
      "stack": [
        "C11",
        "libpcap",
        "pthreads",
        "Docker lab",
        "ARP / TCP / FTP"
      ],
      "highlights": [
        "ARP reply de 42 bytes construido a mano; full-duplex para que el TCP sobreviva.",
        "BPF tcp and port 21 + reensamblado por flujo: RETR, STOR, APPE y STOU; -v muestra USER/PASS.",
        "Captura no bloqueante (pcap_setnonblock + poll) para atender SIGINT siempre.",
        "Laboratorio Docker de 3 contenedores en 10.77.0.0/24 con IPs y MACs fijas."
      ],
      "verified": "22 checks OK",
      "verifiedDetail": "8 checks de argumentos + 14 de laboratorio: ARP envenenado, FTP real a través del atacante, nombres capturados, -v con login, parada con SIGINT, «ARP tables restored» y FTP operativo después.",
      "metrics": [
        [
          "22",
          "checks"
        ],
        [
          "14/14",
          "lab"
        ]
      ],
      "docs": [
        {
          "label": "README",
          "path": "projects/Inquisitor/README.md"
        },
        {
          "label": "Empieza aquí",
          "path": "projects/Inquisitor/docs/00_EMPEZAR_AQUI.md"
        },
        {
          "label": "El subject",
          "path": "projects/Inquisitor/docs/01_EL_SUBJECT.md"
        },
        {
          "label": "Guía de estudio",
          "path": "projects/Inquisitor/docs/02_GUIA_DE_ESTUDIO.md"
        },
        {
          "label": "Defensa",
          "path": "projects/Inquisitor/docs/03_DEFENSA.md"
        },
        {
          "label": "Notas",
          "path": "projects/Inquisitor/docs/NOTAS.md"
        },
        {
          "label": "Aprendizaje",
          "path": "projects/Inquisitor/docs/04_APRENDIZAJE.md"
        }
      ],
      "checks": 22
    },
    {
      "id": "vaccine",
      "order": 8,
      "module": "Módulo 8 de 8",
      "kind": "module",
      "name": "Vaccine",
      "path": "projects/Vaccine",
      "accent": "#60a5fa",
      "icon": "database",
      "domain": "Web y SQL injection",
      "tags": [
        "web",
        "sqli"
      ],
      "tagline": "Escáner didáctico de inyección SQL con volcado completo.",
      "summary": "Dada una URL, prueba cada parámetro con técnicas error, boolean, union y time, identifica el motor entre cinco y, si hay inyección, vuelca bases de datos, tablas, columnas y filas en un JSON. Todo con urllib y html.parser.",
      "stack": [
        "Python 3 (stdlib)",
        "urllib",
        "SQL",
        "SQLite",
        "MariaDB / Docker"
      ],
      "highlights": [
        "4 técnicas: error (firmas por motor), boolean (comparación normalizada), union y time (SLEEP, pg_sleep, WAITFOR).",
        "Sondeo de columnas con UNION SELECT NULL y token UPPER('vax…') para no caer en el eco del payload.",
        "Volcado por dialectos SQL: MySQL, SQLite, PostgreSQL, MSSQL y Oracle; LIMIT dentro de la subconsulta.",
        "Modo blind binario (LENGTH / ASCII(SUBSTR(...))) si no hay UNION reflejado."
      ],
      "verified": "26 checks OK",
      "verifiedDetail": "13 tests unitarios + 13 de laboratorio: SQLite por GET, MariaDB 11 por POST (formulario parseado), URL no vulnerable sin falso positivo, almacén vaccine_data.json y bonus -A/-H.",
      "metrics": [
        [
          "26",
          "checks"
        ],
        [
          "5",
          "motores"
        ]
      ],
      "docs": [
        {
          "label": "README",
          "path": "projects/Vaccine/README.md"
        },
        {
          "label": "Empieza aquí",
          "path": "projects/Vaccine/docs/00_EMPEZAR_AQUI.md"
        },
        {
          "label": "El subject",
          "path": "projects/Vaccine/docs/01_EL_SUBJECT.md"
        },
        {
          "label": "Guía de estudio",
          "path": "projects/Vaccine/docs/02_GUIA_DE_ESTUDIO.md"
        },
        {
          "label": "Defensa",
          "path": "projects/Vaccine/docs/03_DEFENSA.md"
        },
        {
          "label": "Notas",
          "path": "projects/Vaccine/docs/NOTAS.md"
        },
        {
          "label": "Aprendizaje",
          "path": "projects/Vaccine/docs/04_APRENDIZAJE.md"
        }
      ],
      "checks": 26
    },
    {
      "id": "ft-otp-research",
      "order": 9,
      "module": "Anexo de investigación",
      "kind": "anexo",
      "name": "ft_otp_research",
      "path": "projects/ft_otp_research",
      "accent": "#c084fc",
      "icon": "book",
      "domain": "Investigación y verificación",
      "tags": [
        "cripto",
        "investigacion"
      ],
      "tagline": "El cuaderno de campo que convirtió el subject de ft_otp en 13 comprobaciones.",
      "summary": "Investigación de repositorios de alumnos (93 rastreados, 16 clonados, 10 ejecutados) y kit de cinco herramientas: oráculo HOTP/TOTP, reloj congelado, batería de aceptación y dos scripts Docker con oathtool.",
      "stack": [
        "Python 3 (stdlib)",
        "Docker",
        "oathtool",
        "libfaketime",
        "GitHub API"
      ],
      "highlights": [
        "oracle.py: las seis líneas del algoritmo, validadas contra oathtool 2.6.7 en 8 medidas y los RFC.",
        "run_fixed.py: congela time.time() para pruebas deterministas sin esperar 30 s.",
        "check_ft_otp.py: 13 comprobaciones de contrato; bin_check.sh prueba binarios compilados en Debian.",
        "Hallazgo repetido: los fallos son de contrato o «cifrado» teatral, no de algoritmo."
      ],
      "verified": "oráculo = oathtool",
      "verifiedDetail": "8/8 medidas coinciden con oathtool 2.6.7 (claves de 64 y 128 hex); Ft_otp supera la batería 13/13 y sus 80 tests; los repos en Go/C++/Rust se leyeron contra vectores pero no se compilaron en este host.",
      "metrics": [
        [
          "13/13",
          "aceptación"
        ],
        [
          "93",
          "repos rastreados"
        ]
      ],
      "docs": [
        {
          "label": "README",
          "path": "projects/ft_otp_research/README.md"
        },
        {
          "label": "Investigación",
          "path": "projects/ft_otp_research/INVESTIGACION_FT_OTP.md"
        },
        {
          "label": "Aprendizaje",
          "path": "projects/ft_otp_research/docs/04_APRENDIZAJE.md"
        }
      ],
      "checks": 0
    }
  ]
};
