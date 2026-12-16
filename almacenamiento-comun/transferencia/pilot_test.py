from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit
from threading import Event
import time, json
from fixture import fixture
from pilot_server import PilotSession

class PilotTest(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.session=PilotSession(fixture(Path(tmp.name)),ttl=10)
        self.addCleanup(self.session.close)
    def test_ui_routes_and_headers(self):
        u=self.session.url.split('#')[0]
        with urlopen(u,timeout=2) as r:
            self.assertEqual(r.status,200)
            self.assertIn("frame-ancestors 'none'",r.headers['Content-Security-Policy'])
            self.assertIn(b'Recepci',r.read())
        with urlopen(u.replace('pilot.html','recipe-validation.mjs'),timeout=2) as r:
            self.assertIn(b'validateRecipe',r.read())
        for req in [Request(u,headers={'Host':'bad'}),Request(self.session.origin+'/pilot.html'),Request(u.replace('pilot.html','../draft_transfer.py'))]:
            with self.assertRaises(HTTPError):urlopen(req,timeout=2)
    def test_ack_origin_nonce_body_and_close(self):
        t=self.session.transfer
        u=f'http://127.0.0.1:{t.port}/{t.nonce}/received'
        for url,origin,data in [(u,'http://127.0.0.1:1',b''),(u.replace(t.nonce,'f'*32),self.session.origin,b''),(u,self.session.origin,b'x')]:
            with self.assertRaises(HTTPError) as err:urlopen(Request(url,data=data,headers={'Origin':origin}),timeout=2)
            self.assertEqual(err.exception.code,403)
        self.assertFalse(t.received.is_set())
        with urlopen(Request(u,data=b'',headers={'Origin':self.session.origin}),timeout=2) as r:self.assertEqual(r.status,204)
        self.assertTrue(t.received.wait(1))
        for _ in range(50):
            if not t.routes:break
            time.sleep(.03)
        self.assertEqual(t.routes,{})
        with self.assertRaises(OSError):urlopen(Request(u.replace('received','manifest'),headers={'Origin':self.session.origin}),timeout=2)

if __name__=='__main__':main()
