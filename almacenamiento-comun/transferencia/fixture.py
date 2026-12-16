"""Synthetic-only fixture for the cross-language integration tests."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import struct
import sys
from draft_transfer import build_bundle, LocalTransfer


def fixture(folder, with_model=True):
    pdf = b'%PDF-1.4\n% synthetic test bytes\n%%EOF\n'
    p = folder / 'plan.pdf'
    p.write_bytes(pdf)
    model = folder / 'model.glb'
    chunk = b'{"asset":{"version":"2.0"}}'
    chunk += b' ' * (-len(chunk) % 4)
    model.write_bytes(struct.pack('<4sIIII', b'glTF', 2, 20+len(chunk), len(chunk), 0x4e4f534a) + chunk)
    plans = [({'id': 'a'*32, 'name': 'Montaje', 'revision': 1, 'size': len(pdf)}, p),
             ({'id': 'b'*32, 'name': 'Otra referencia', 'revision': 2, 'size': len(pdf)}, p)]
    recipe = {'format': 'ldh_concepts_v2', 'concepts': [{'name': 'Prueba ficticia', 'lines': ['Perfil=100*cantidad'], 'units':[]}], 'variableConceptsV1': []}
    return build_bundle(recipe, plans, model if with_model else None, source={'id':'synthetic', 'revision':3})


if __name__ == '__main__':
    with TemporaryDirectory() as tmp:
        bundle = fixture(Path(tmp), '--no-model' not in sys.argv)
        transfer = LocalTransfer(bundle, 'http://127.0.0.1:8765')
        print(json.dumps({'nonce': transfer.nonce, 'port': transfer.port}), flush=True)
        try:
            sys.stdin.readline()
        finally:
            transfer.close()
