from fixture import fixture
from pilot_server import PilotSession
from tempfile import TemporaryDirectory
from pathlib import Path
from draft_transfer import build_bundle
import json,sys
with TemporaryDirectory() as tmp:
    bundle=fixture(Path(tmp), '--no-model' not in sys.argv)
    if '--invalid' in sys.argv:
        bundle=build_bundle({'format':'ldh_concepts_v2','concepts':[]})
    s=PilotSession(bundle)
    try:
        print(json.dumps({'nonce':s.transfer.nonce,'port':s.transfer.port,'origin':s.origin,'url':s.url}),flush=True)
        sys.stdin.readline()
        print(json.dumps({'received':s.transfer.received.is_set()}),flush=True)
    finally:s.close()
