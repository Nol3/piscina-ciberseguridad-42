"""HTTP mínimo con urllib (sin requests) y parser de formularios HTML."""

import difflib
import html.parser
import re
import time
import urllib.error
import urllib.parse
import urllib.request


class HttpError(Exception):
    """Error de red: DNS, conexión rechazada, timeout..."""


class Response(object):
    __slots__ = ("status", "body", "headers", "elapsed", "url")

    def __init__(self, status, body, headers, elapsed, url):
        self.status = status
        self.body = body
        self.headers = headers
        self.elapsed = elapsed
        self.url = url

    @property
    def text(self):
        return self.body.decode("utf-8", "replace")

    def __repr__(self):
        return "<Response %s len=%d %.3fs>" % (self.status, len(self.body), self.elapsed)


def split_url(url):
    """Devuelve (base_sin_query, [(nombre, valor), ...]) conservando el orden."""
    parts = urllib.parse.urlsplit(url)
    params = urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
    base = urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    return base, params


def build_url(base, params):
    query = urllib.parse.urlencode([tuple(p) for p in params])
    return base + ("?" + query if query else "")


class Client(object):
    """Cliente HTTP con cabeceras configurables (bonus: User-Agent, -H)."""

    def __init__(self, timeout=15.0, user_agent="vaccine/1.0 (42 piscine; lab)",
                 extra_headers=None):
        self.timeout = timeout
        self.user_agent = user_agent
        self.headers = {
            "User-Agent": user_agent,
            "Accept": "*/*",
            "Connection": "close",
        }
        if extra_headers:
            self.headers.update(extra_headers)

    def request(self, url, method="GET", params=None):
        method = method.upper()
        body = None
        if method == "GET":
            if params:
                url = build_url(url, params)
        else:
            data = urllib.parse.urlencode([tuple(p) for p in (params or [])]).encode("utf-8")
            body = data
        req = urllib.request.Request(url, data=body, headers=self.headers, method=method)
        start = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read()
                status = resp.status
                headers = dict(resp.headers.items())
        except urllib.error.HTTPError as exc:
            try:
                raw = exc.read()
            except Exception:
                raw = b""
            status = exc.code
            headers = dict(exc.headers.items()) if exc.headers else {}
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise HttpError(str(exc))
        return Response(status, raw, headers, time.monotonic() - start, url)

    def get(self, url):
        return self.request(url, "GET")

    def send(self, url, method, params):
        return self.request(url, method, params)


def similar(a, b):
    """¿Dos respuestas son 'la misma página'? (por cuerpo normalizado)."""
    if a.status != b.status:
        return False
    na = re.sub(r"\s+", " ", a.text).strip()
    nb = re.sub(r"\s+", " ", b.text).strip()
    if na == nb:
        return True
    if not na or not nb:
        return False
    if abs(len(na) - len(nb)) > max(80, 0.25 * max(len(na), len(nb))):
        return False
    ratio = difflib.SequenceMatcher(None, na[:12000], nb[:12000]).ratio()
    return ratio >= 0.90


class _FormParser(html.parser.HTMLParser):
    def __init__(self):
        html.parser.HTMLParser.__init__(self)
        self.forms = []
        self._form = None

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "form":
            self._form = {
                "action": d.get("action") or "",
                "method": (d.get("method") or "get").lower(),
                "inputs": [],
            }
            self.forms.append(self._form)
        elif tag in ("input", "textarea") and self._form is not None:
            name = d.get("name")
            typ = (d.get("type") or "text").lower()
            if name and typ not in ("submit", "button", "image", "file", "reset"):
                self._form["inputs"].append([name, d.get("value") or ""])

    def handle_endtag(self, tag):
        if tag == "form":
            self._form = None


def parse_forms(html_text, page_url):
    """Lista de formularios: {action (absoluta), method, inputs [[name, value]]}."""
    parser = _FormParser()
    try:
        parser.feed(html_text)
    except Exception:
        pass
    forms = []
    for f in parser.forms:
        action = urllib.parse.urljoin(page_url, f["action"] or page_url)
        if f["inputs"]:
            forms.append({"action": action, "method": f["method"], "inputs": f["inputs"]})
    return forms
