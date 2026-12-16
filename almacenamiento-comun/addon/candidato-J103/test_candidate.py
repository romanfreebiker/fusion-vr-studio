import ast,argparse,tempfile,unittest,sys
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from build import build,read_resources
from fixture_candidate import runtime
HERE=Path(__file__).resolve().parent
class CandidateTest(unittest.TestCase):
    def test_exact_generation_and_scope(self):
        actual=(HERE/'LDHconnectV2.py').read_bytes()
        self.assertEqual(build(ARGS.base,ARGS.ldh),actual)
        a,b=ast.parse(ARGS.base.read_bytes()),ast.parse(actual)
        old={n.name:ast.dump(n) for n in a.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
        new={n.name:ast.dump(n) for n in b.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
        self.assertEqual(set(old),set(new))
        self.assertEqual({name for name,src in old.items() if new.get(name)!=src},{'Review','_build_common_pilot_runtime'})
        old_review=next(n for n in a.body if isinstance(n,ast.ClassDef) and n.name=='Review')
        new_review=next(n for n in b.body if isinstance(n,ast.ClassDef) and n.name=='Review')
        self.assertEqual({n.name for n,m in zip(old_review.body,new_review.body) if ast.dump(n)!=ast.dump(m)},{'__init__'})
    def test_real_resources_exact_and_loopback(self):
        from fixture import fixture
        files,csp=read_resources(ARGS.ldh)
        with tempfile.TemporaryDirectory() as tmp:
            _,Session=runtime();s=Session(fixture(Path(tmp)),ttl=15)
            try:
                self.assertIn('/modulos/configuracion.html#nonce=',s.url)
                base=s.url.split('/modulos/configuracion.html')[0]
                for name,raw in files.items():
                    with urlopen(base+'/'+name,timeout=3) as r:
                        self.assertEqual(r.read(),raw)
                        self.assertEqual(r.headers['Content-Security-Policy'],csp)
                        self.assertEqual(r.headers['Cache-Control'],'no-store')
                with urlopen(base+'/modulos/ldh-concept-deletions.js?v=20261211-1',timeout=3) as r:self.assertEqual(r.status,200)
                with self.assertRaises(HTTPError):urlopen(Request(base+'/modulos/configuracion.html',headers={'Host':'bad'}),timeout=3)
                with self.assertRaises(HTTPError):urlopen(base+'/modulos/configuracion.html?other=1',timeout=3)
                with self.assertRaises(HTTPError):urlopen(base+'/pilot.html',timeout=3)
            finally:s.close()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--ldh',required=True,type=Path);p.add_argument('--transfer',required=True,type=Path)
    ARGS=p.parse_args();sys.path.insert(0,str(ARGS.transfer.resolve()));unittest.main(argv=[__file__],verbosity=2)
