"""Ephemeral static UI and separate transfer server; no cloud writes."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Thread, Timer
import uuid
from draft_transfer import LocalTransfer

RESOURCE_MIMES = {'pilot.html':'text/html; charset=utf-8','pilot.css':'text/css; charset=utf-8',
                  'pilot.mjs':'text/javascript; charset=utf-8','recipe-validation.mjs':'text/javascript; charset=utf-8',
                  'draft-receiver.mjs':'text/javascript; charset=utf-8'}

def read_resources():
    folder = Path(__file__).resolve().parent
    return {name:(folder/name).read_bytes() for name in RESOURCE_MIMES}

class PilotSession:
    def __init__(self, bundle, resources=None, ttl=600):
        self.lock=Lock()
        self.closed=False
        self.transfer=None
        self.timer=None
        resources=read_resources() if resources is None else resources
        if set(resources)!=set(RESOURCE_MIMES) or not 1<=ttl<=600:
            raise ValueError('Recursos o caducidad no válidos')
        prefix='/'+uuid.uuid4().hex+'/'
        owner=self
        class UI(BaseHTTPRequestHandler):
            def log_message(self,*_): pass
            def do_GET(self):
                name=self.path[len(prefix):] if self.path.startswith(prefix) else ''
                if (owner.closed or self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}' or name not in resources):
                    self.send_error(404);return
                raw=resources[name]
                self.send_response(200)
                self.send_header('Content-Type',RESOURCE_MIMES[name])
                self.send_header('Content-Length',str(len(raw)))
                self.send_header('Cache-Control','no-store')
                self.send_header('Referrer-Policy','no-referrer')
                self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src http://127.0.0.1:*; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
                self.end_headers();self.wfile.write(raw)
        self.server=ThreadingHTTPServer(('127.0.0.1',0),UI)
        self.server.daemon_threads=True
        self.thread=Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.origin=f'http://127.0.0.1:{self.server.server_port}'
        try:
            self.transfer=LocalTransfer(bundle,self.origin,ttl=ttl)
            self.url=f'{self.origin}{prefix}pilot.html#nonce={self.transfer.nonce}&port={self.transfer.port}'
            self.timer=Timer(ttl,self.close)
            self.timer.daemon=True;self.timer.start()
        except BaseException:
            self.close()
            raise
    def close(self):
        with self.lock:
            if self.closed:return
            self.closed=True
        if self.timer:self.timer.cancel()
        if self.transfer:self.transfer.close()
        self.server.shutdown();self.server.server_close()
