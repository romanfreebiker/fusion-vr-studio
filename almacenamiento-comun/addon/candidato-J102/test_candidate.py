import ast,argparse,tempfile,unittest,sys
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from build import build,RESOURCES
from fixture_candidate import runtime
HERE=Path(__file__).resolve().parent

class CandidateTest(unittest.TestCase):
    def test_exact_generation_and_scope(self):
        actual=(HERE/'LDHconnectV2.py').read_bytes()
        self.assertEqual(build(ARGS.base,ARGS.resources),actual)
        a,b=ast.parse(ARGS.base.read_bytes()),ast.parse(actual)
        old={n.name:ast.dump(n) for n in a.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
        new={n.name:ast.dump(n) for n in b.body if isinstance(n,(ast.ClassDef,ast.FunctionDef))}
        self.assertEqual({name for name,src in old.items() if new.get(name)!=src},{'Review','_build_common_pilot_runtime'})
        old_review=next(n for n in a.body if isinstance(n,ast.ClassDef) and n.name=='Review')
        new_review=next(n for n in b.body if isinstance(n,ast.ClassDef) and n.name=='Review')
        self.assertEqual({n.name for n,m in zip(old_review.body,new_review.body) if ast.dump(n)!=ast.dump(m)},{'__init__'})
    def test_resources_byte_identical_and_strict_headers(self):
        from fixture import fixture
        with tempfile.TemporaryDirectory() as tmp:
            _,Session=runtime();s=Session(fixture(Path(tmp)),ttl=5)
            try:
                base=s.url.split('#')[0].rsplit('/',1)[0]
                for name in RESOURCES:
                    with urlopen(base+'/'+name,timeout=2) as r:
                        self.assertEqual(r.read(),(ARGS.resources/name).read_bytes())
                        csp=r.headers['Content-Security-Policy']
                        self.assertIn("script-src 'self';",csp)
                        self.assertIn("style-src 'self' 'unsafe-inline'",csp)
                        self.assertIn("connect-src http://127.0.0.1:*",csp)
                        self.assertNotIn('https:',csp)
                        self.assertEqual(r.headers['Cache-Control'],'no-store')
                with self.assertRaises(HTTPError):urlopen(Request(base+'/pilot.html',headers={'Host':'bad'}),timeout=2)
            finally:s.close()

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=Path);p.add_argument('--resources',required=True,type=Path);p.add_argument('--transfer',required=True,type=Path)
    ARGS=p.parse_args();sys.path.insert(0,str(ARGS.transfer.resolve()));unittest.main(argv=[__file__],verbosity=2)
