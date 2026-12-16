"""Local-only, provider-independent Configuracion draft transport (R1 pilot).
No Fusion imports, browser launch, cloud writes or publication.
"""
from hashlib import sha256
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Event, Lock, Thread, Timer
from time import monotonic
from urllib.parse import urlsplit
import json
import re
import struct
import uuid

SCHEMA = 'ldh-config-assets-1'
MAX_RECIPE = 1_000_000
MAX_PDF = 12 * 1024**2
MAX_PLANS = 12
MAX_PLAN_TOTAL = 40 * 1024**2
MAX_GLB = 75 * 1024**2
MAX_TOTAL = 100_000_000
JSON = 'application/json'
PDF = 'application/pdf'
GLB = 'model/gltf-binary'


def _name(value, limit):
    if not isinstance(value, str) or not value.strip() or len(value) > limit or any(ord(c) < 32 for c in value):
        raise ValueError('Nombre no válido')
    return value


def _revision(value):
    if type(value) is not int or not 1 <= value <= 2**53-1:
        raise ValueError('Revisión no válida')
    return value


def _read(path, limit):
    with Path(path).open('rb') as stream:
        raw = stream.read(limit+1)
    if not raw or len(raw) > limit:
        raise ValueError('Archivo vacío o superior al límite')
    return raw


def build_bundle(recipe, plans=(), model=None, *, source=None):
    """plans: iterable (metadata from planos.linked_plan_files, Path).
    model: optional GLB Path. Source is optional for unsaved models without plans.
    Bytes are an immutable local snapshot; no caller file is changed.
    """
    if not isinstance(recipe, dict) or recipe.get('format') != 'ldh_concepts_v2':
        raise ValueError('Formato de receta no válido')
    raw_recipe = json.dumps(recipe, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8')
    if len(raw_recipe) > MAX_RECIPE:
        raise ValueError('Receta superior a 1 MB')
    if source is not None:
        source = {'id': _name(source['id'], 512), 'revision': _revision(source['revision'])}
    plans = list(plans)
    if len(plans) > MAX_PLANS or (plans and source is None):
        raise ValueError('Demasiados planos o diseño sin identificar')
    assets = {}
    total = 0

    def add(raw, mime):
        nonlocal total
        key = sha256(raw).hexdigest()
        if key not in assets:
            if total + len(raw) > MAX_TOTAL:
                raise ValueError('Paquete superior a 100 MB')
            assets[key] = (raw, mime)
            total += len(raw)
        elif assets[key] != (raw, mime):
            raise ValueError('Conflicto de contenido')
        return {'sha256': key, 'size': len(raw), 'mime': mime}

    manifest = {'schema': SCHEMA, 'source': source, 'recipe': add(raw_recipe, JSON), 'plans': [], 'model': None}
    seen = set()
    plan_total = 0
    for order, (row, path) in enumerate(plans):
        key = row['id']
        if not isinstance(key, str) or not re.fullmatch('[a-f0-9]{32}', key) or key in seen:
            raise ValueError('Identidad del plano no válida o repetida')
        seen.add(key)
        raw = _read(path, MAX_PDF)
        if not raw.startswith(b'%PDF-') or len(raw) != row['size'] or len(raw) < 6:
            raise ValueError('PDF incompleto o no válido')
        plan_total += len(raw)
        if plan_total > MAX_PLAN_TOTAL:
            raise ValueError('Planos superiores a 40 MiB')
        manifest['plans'].append({'id': key, 'name': _name(row['name'], 160), 'revision': _revision(row['revision']), 'order': order, 'asset': add(raw, PDF)})
    if model is not None:
        path = Path(model)
        raw = _read(path, MAX_GLB)
        if len(raw) < 20 or struct.unpack_from('<4sII', raw) != (b'glTF', 2, len(raw)):
            raise ValueError('GLB incompleto o no válido')
        manifest['model'] = {'name': _name(path.stem, 120), 'asset': add(raw, GLB)}
    return manifest, assets


class LocalTransfer:
    """A short-lived, read-only loopback server. This pilot only accepts a local UI origin."""
    def __init__(self, bundle, origin, ttl=600):
        parsed = urlsplit(origin)
        if (parsed.scheme != 'http' or parsed.hostname != '127.0.0.1' or parsed.port is None or
                origin != f'http://127.0.0.1:{parsed.port}' or not 1 <= ttl <= 600):
            raise ValueError('El piloto exige un origen local y caducidad máxima de 10 minutos')
        manifest, assets = bundle
        self.nonce = uuid.uuid4().hex
        self.expires = monotonic() + ttl
        self.lock = Lock()
        self.closed = False
        self.received = Event()
        prefix = '/' + self.nonce + '/'
        routes = {'manifest': (json.dumps(manifest, ensure_ascii=False, separators=(',', ':')).encode(), JSON)}
        routes.update({'asset/' + key: value for key, value in assets.items()})
        self.routes = routes
        owner = self

        class Receiver(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def allowed(self):
                return not (owner.closed or owner.received.is_set() or monotonic() >= owner.expires or self.headers.get('Origin') != origin or
                        self.headers.get('Host') != f'127.0.0.1:{self.server.server_port}' or not self.path.startswith(prefix))

            def route(self):
                return routes.get(self.path[len(prefix):]) if self.allowed() else None

            def reply(self, status, raw, mime):
                self.send_response(status)
                self.send_header('Access-Control-Allow-Origin', origin)
                self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
                self.send_header('Access-Control-Allow-Private-Network', 'true')
                self.send_header('Cache-Control', 'no-store')
                self.send_header('Vary', 'Origin')
                self.send_header('Content-Type', mime)
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                if raw:
                    self.wfile.write(raw)

            def do_OPTIONS(self):
                if not self.route() and not (self.allowed() and self.path == prefix + 'received'):
                    self.send_error(403)
                else:
                    self.reply(204, b'', 'text/plain')

            def do_GET(self):
                route = self.route()
                if route is None:
                    self.send_error(403)
                    return
                try:
                    self.reply(200, *route)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def do_POST(self):
                with owner.lock:
                    accepted = (self.allowed() and self.path == prefix + 'received' and
                                self.headers.get('Content-Length', '0') == '0' and
                                self.headers.get('Transfer-Encoding') is None)
                    if accepted:
                        owner.received.set()
                if not accepted:
                    self.send_error(403)
                    return
                try:
                    self.reply(204, b'', 'text/plain')
                finally:
                    Thread(target=owner.close, daemon=True).start()

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Receiver)
        self.server.daemon_threads = True
        self.port = self.server.server_port
        self.thread = Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.timer = Timer(ttl, self.close)
        self.timer.daemon = True
        self.timer.start()

    def close(self):
        with self.lock:
            if self.closed:
                return
            self.closed = True
        self.timer.cancel()
        self.server.shutdown()
        self.server.server_close()
        self.routes.clear()
