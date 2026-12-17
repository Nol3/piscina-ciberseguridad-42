"""Servidor FTP de laboratorio para Inquisitor (pyftpdlib, anónimo con escritura)."""

import os

from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer

ROOT = "/srv/ftp"
os.makedirs(ROOT, exist_ok=True)
with open(os.path.join(ROOT, "informe.pdf"), "wb") as fh:
    fh.write(b"informe de prueba 42\n" * 100)

authorizer = DummyAuthorizer()
# e=chdir l=list r=retrieve a=append d=delete f=rename m=mkdir w=store M=...
authorizer.add_anonymous(ROOT, perm="elradfmwMT")

handler = FTPHandler
handler.authorizer = authorizer
handler.passive_ports = range(21100, 21110)
handler.banner = "inquisitor-ftp ready"

server = FTPServer(("0.0.0.0", 21), handler)
server.serve_forever()
