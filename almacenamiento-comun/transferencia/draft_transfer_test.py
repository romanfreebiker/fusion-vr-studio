from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import time
import urllib.request
import urllib.error
import draft_transfer as t
from fixture import fixture

class BundleTest(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)

    def test_dedup_and_identity(self):
        m, objects = fixture(self.folder)
        self.assertEqual(len(objects), 3)
        self.assertEqual(m['plans'][0]['asset'], m['plans'][1]['asset'])
        self.assertNotEqual(m['plans'][0]['id'], m['plans'][1]['id'])
        self.assertEqual([x['revision'] for x in m['plans']], [1, 2])

    def test_optional_glb(self):
        m, objects = fixture(self.folder, False)
        self.assertIsNone(m['model'])
        self.assertEqual(len(objects), 2)

    def test_recipe_limit_and_total(self):
        with self.assertRaises(ValueError):
            t.build_bundle({'format': 'ldh_concepts_v2', 'x':'x'*1_000_000})
        with patch.object(t, 'MAX_TOTAL', 10), self.assertRaises(ValueError):
            fixture(self.folder)

    def test_bad_plan_or_glb(self):
        p = self.folder / 'bad.pdf'; p.write_bytes(b'bad bytes')
        g = self.folder / 'bad.glb'; g.write_bytes(b'glTF'+bytes(50))
        r = {'format':'ldh_concepts_v2'}
        with self.assertRaises(ValueError):
            t.build_bundle(r,[({'id':'a'*32,'size':9,'name':'Bad','revision':1},p)],source={'id':'s','revision':1})
        with self.assertRaises(ValueError):
            t.build_bundle(r,model=g)
        with self.assertRaises(ValueError):
            t.build_bundle(r,[({},p)])

    def test_origin_host_nonce_and_timeout(self):
        bundle = fixture(self.folder)
        with self.assertRaises(ValueError):
            t.LocalTransfer(bundle,'https://tallermantenimiento.github.io')
        s=t.LocalTransfer(bundle,'http://127.0.0.1:8765',ttl=1)
        self.addCleanup(s.close)
        url=f'http://127.0.0.1:{s.port}/{s.nonce}/manifest'
        def request(url, origin='http://127.0.0.1:8765', **headers):
            return urllib.request.urlopen(urllib.request.Request(url,headers={'Origin':origin,**headers}),timeout=2)
        with request(url) as r:
            self.assertEqual(r.status,200)
        for bad,origin,headers in [(url,'http://127.0.0.1:9999',{}),(url.replace(s.nonce,'c'*32),'http://127.0.0.1:8765',{}),(url,'http://127.0.0.1:8765',{'Host':'untrusted'})]:
            with self.assertRaises(urllib.error.HTTPError) as err:
                request(bad,origin,**headers)
            self.assertEqual(err.exception.code,403)
        time.sleep(1.2)
        with self.assertRaises(OSError):
            request(url)

if __name__ == '__main__': main()
