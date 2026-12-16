"""Load exact J103 embedded transport for synthetic end-to-end testing."""
import ast,json,sys,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def runtime():
    tree=ast.parse((HERE/'LDHconnectV2.py').read_bytes())
    node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='_build_common_pilot_runtime')
    scope={}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<candidate>','exec'),scope)
    return scope['_build_common_pilot_runtime']()

if __name__=='__main__':
    sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
    from fixture import fixture
    with tempfile.TemporaryDirectory() as tmp:
        bundle=fixture(Path(tmp),'--no-model' not in sys.argv)
        _,Session=runtime()
        session=Session(bundle)
        try:
            print(json.dumps({'nonce':session.transfer.nonce,'port':session.transfer.port,'origin':session.origin,'url':session.url}),flush=True)
            sys.stdin.readline()
            print(json.dumps({'received':session.transfer.received.is_set()}),flush=True)
        finally:session.close()
