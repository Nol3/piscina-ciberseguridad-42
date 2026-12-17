"""Cliente FTP de laboratorio: sube un fichero y descarga otro por FTP."""

import ftplib
import io
import socket
import sys
import time

HOST = "10.77.0.30"
PORT = 21


def connect():
    for _ in range(60):
        try:
            ftp = ftplib.FTP()
            ftp.connect(HOST, PORT, timeout=15)
            ftp.login("anonymous", "anonymous@lab")
            return ftp
        except (OSError, ftplib.Error, socket.error):
            time.sleep(1)
    raise SystemExit("cannot connect to FTP server")


def main():
    ftp = connect()
    payload = b"contenido secreto de la piscine 42\n" * 100
    ftp.storbinary("STOR secreto_42.txt", io.BytesIO(payload))
    print("uploaded secreto_42.txt", len(payload), "bytes")

    buffer = io.BytesIO()
    ftp.retrbinary("RETR informe.pdf", buffer.write)
    print("downloaded informe.pdf", len(buffer.getvalue()), "bytes")

    names = ftp.nlst()
    print("listing:", sorted(names))
    ftp.quit()
    return 0


if __name__ == "__main__":
    sys.exit(main())
