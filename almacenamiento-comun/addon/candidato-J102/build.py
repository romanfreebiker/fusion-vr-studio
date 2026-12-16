"""Generate J102 from J101 and the verified LDH local editor resources."""
from pathlib import Path
from hashlib import sha256
import base64,zlib,argparse

BASE_HASH='7753e575d3709dd7b14dbbd31dc20a6137deda4b5929a113098c09dbff10a73e'
RESOURCES={
    'pilot.html':'192a9126f08b3cd907a1f52b26ca37f9fc6f0f5c8b068460a9672a31b20397c7',
    'pilot.css':'f3d84e687d481648db88c2e2cbd665b61afaefbf133173c6c58789a3ba0915e2',
    'pilot.mjs':'ea4ea81af417699966871c6f546ee4b26f6ae1f5fea338f5f2483b17f9e61078',
    'draft-receiver.mjs':'f1ba624e326be1877235de1ba565eb94ba26e27f402d38a0e0e2e02195751e1d',
    'recipe-validation.mjs':'6027aaaf626ac3ef6005c342c5f0c467b898d38a81c4c551d175ecf8ee9b13e8',
}
def build(base,resources):
    raw=Path(base).read_bytes()
    if sha256(raw).hexdigest()!=BASE_HASH:raise ValueError('J101 no coincide')
    source=raw.decode('utf-8')
    packed={}
    for name,expected in RESOURCES.items():
        data=(Path(resources)/name).read_bytes()
        if sha256(data).hexdigest()!=expected:raise ValueError('Recurso LDH distinto: '+name)
        packed[name]=base64.b64encode(zlib.compress(data,9)).decode('ascii')
    def patch(old,new):
        nonlocal source
        if source.count(old)!=1:raise ValueError('Integración ambigua: '+old[:100])
        source=source.replace(old,new,1)
    patch("VERSION = 'V32-J101'  # Candidato local, no producción","VERSION = 'V32-J102'  # Candidato local, no producción")
    start=source.index('    def read_resources():',source.index('def _build_common_pilot_runtime():'))
    end=source.index('    class PilotSession:',start)
    source=source[:start]+'''    def read_resources():
        import zlib, base64
        # LDH development commit 7f3aa5b: immutable, compressed local resources.
        packed = '''+repr(packed)+'''
        return {name:zlib.decompress(base64.b64decode(value)) for name,value in packed.items()}

'''+source[end:]
    patch("script-src 'self'; style-src 'self'; connect-src","script-src 'self'; style-src 'self' 'unsafe-inline'; img-src data:; connect-src")
    patch("La prueba no guarda conceptos en la nube.')","Se abre Configuración de desarrollo con los planos. No guarda conceptos en la nube.')")
    return source.encode('utf-8')

if __name__=='__main__':
    here=Path(__file__).resolve().parent
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--resources',required=True,type=Path);p.add_argument('--output',type=Path,default=here/'LDHconnectV2.py')
    a=p.parse_args();a.output.write_bytes(build(a.base,a.resources))
