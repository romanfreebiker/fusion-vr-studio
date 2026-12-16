"""Generate J103 by embedding the real LDH Configuration local runner."""
from pathlib import Path
from hashlib import sha256
import base64,zlib,argparse,sys

BASE_HASH='c66c1cefb51beb43ad1cd8af1f6083a4cb81508f19ad4cfd60ff5cab6ec7f9b5'
LDH_HTML_HASH='4de5ad1abecff2543ddd5f5b05d984e3bf9a4ea5c7431b4e97b07337e126734e'
RESOURCES={
    'modulos/configuracion.html':'5a516bbfb06a3b077c7631d712bae4cd03135de6ed34a2b2cfdf066f86d8d9a3',
    'modulos/ldh-concept-deletions.js':'e7829eb5fa5fcdc8612e5d962ab1ae74a847524eeef427d31fa6ef65087d29d7',
    'modulos/configuracion-fusion-piloto/configuration-integration.mjs':'ac5d631bbf6c040701b166331ea4631f67d0af27de8acf18136ce3d0521d0bca',
    'modulos/configuracion-fusion-piloto/assets.mjs':'ae806fd7fd1801570fd34a3413aa7a3a3d9bfab67e222651a9ed47cd451be45d',
    'modulos/configuracion-fusion-piloto/generated/draft-receiver.mjs':'f1ba624e326be1877235de1ba565eb94ba26e27f402d38a0e0e2e02195751e1d',
    'modulos/configuracion-fusion-piloto/generated/recipe-validation.mjs':'6027aaaf626ac3ef6005c342c5f0c467b898d38a81c4c551d175ecf8ee9b13e8'
}
def read_resources(ldh):
    ldh=Path(ldh).resolve()
    if sha256((ldh/'modulos/configuracion.html').read_bytes()).hexdigest()!=LDH_HTML_HASH:raise ValueError('HTML de LDH distinto')
    sys.path.insert(0,str(ldh/'modulos/configuracion-fusion-piloto'))
    try:
        from preview_server import resources,CSP
        files=resources(ldh)
    finally:sys.path.pop(0)
    if {k:sha256(v).hexdigest() for k,v in files.items()}!=RESOURCES:raise ValueError('Recursos de LDH distintos')
    return files,CSP

def build(base,ldh):
    raw=Path(base).read_bytes()
    if sha256(raw).hexdigest()!=BASE_HASH:raise ValueError('J102 no coincide')
    source=raw.decode('utf-8')
    files,csp=read_resources(ldh)
    packed={name:base64.b64encode(zlib.compress(data,9)).decode('ascii') for name,data in files.items()}
    def patch(old,new):
        nonlocal source
        if source.count(old)!=1:raise ValueError('Integración ambigua: '+old[:100])
        source=source.replace(old,new,1)
    patch("VERSION = 'V32-J102'  # Candidato local, no producción","VERSION = 'V32-J103'  # Candidato local, no producción")
    start=source.index('    RESOURCE_MIMES = ',source.index('def _build_common_pilot_runtime():'))
    end=source.index('    class PilotSession:',start)
    mimes={k:('text/html; charset=utf-8' if k.endswith('.html') else 'text/javascript; charset=utf-8') for k in files}
    source=source[:start]+'''    RESOURCE_MIMES = '''+repr(mimes)+'''
    def read_resources():
        import zlib, base64
        # LDH 33eb5c7: actual Configuración HTML, filtered only for offline scripts.
        packed = '''+repr(packed)+'''
        return {name:zlib.decompress(base64.b64decode(value)) for name,value in packed.items()}

'''+source[end:]
    patch("                    name=self.path[len(prefix):] if self.path.startswith(prefix) else ''\n                    if (owner.closed or self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}' or name not in resources):",
          "                    path=urlsplit(self.path)\n                    name=path.path[len(prefix):] if path.path.startswith(prefix) else ''\n                    query_ok=not path.query or (name=='modulos/ldh-concept-deletions.js' and path.query=='v=20261211-1')\n                    if (owner.closed or self.headers.get('Host')!=f'127.0.0.1:{self.server.server_port}' or not query_ok or name not in resources):")
    patch('self.send_header(\'Content-Security-Policy\',"default-src \'none\'; script-src \'self\'; style-src \'self\' \'unsafe-inline\'; img-src data:; connect-src http://127.0.0.1:*; base-uri \'none\'; frame-ancestors \'none\'; form-action \'none\'")',
          "self.send_header('Content-Security-Policy',"+repr(csp)+")")
    patch("{prefix}pilot.html#nonce=", "{prefix}modulos/configuracion.html#nonce=")
    patch('Se abre Configuración de desarrollo con los planos. No guarda conceptos en la nube.', 'Se abre el módulo Configuración LDH en modo local con los planos. No guarda conceptos en la nube.')
    return source.encode('utf-8')

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--ldh',required=True,type=Path);p.add_argument('--output',type=Path,default=here/'LDHconnectV2.py')
    a=p.parse_args();a.output.write_bytes(build(a.base,a.ldh))
