"""Test exact generated pilot from candidate without loading Autodesk Fusion."""
import ast
import json
import re
import struct
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from urllib.request import urlopen
from build import build

HERE=Path(__file__).resolve().parent
CANDIDATE=HERE/'LDHconnectV2.py'
PILOT_NAMES={'_build_common_pilot_runtime','common_close_pilot','common_pilot_identity','common_pilot_bundle','deliver_common_pilot'}
def load_pilot():
    module=ast.parse(CANDIDATE.read_text(encoding='utf-8'))
    nodes=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in PILOT_NAMES]
    assert len(nodes)==len(PILOT_NAMES)
    root=ast.Module(body=nodes,type_ignores=[])
    scope={'Path':Path,'tempfile':tempfile,'re':re,'VERSION':'V32-J100','_common_pilot_session':None,'_common_pilot_runtime':None}
    exec(compile(root,str(CANDIDATE),'exec'),scope)
    return scope

class TestCandidate(unittest.TestCase):
    def setUp(self):
        self.scope=load_pilot()
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.addCleanup(self.scope['common_close_pilot'])
        self.pdf=Path(self.tmp.name)/'test.pdf';self.pdf.write_bytes(b'%PDF-1.4\n%%EOF\n')
        p={'id':'a'*32,'name':'Plano','revision':2,'size':self.pdf.stat().st_size}
        self.design=NS(isValid=True)
        self.doc=NS(isValid=True,isSaved=True,dataFile=NS(id='synthetic',versionNumber=3))
        self.recipe={'format':'ldh_concepts_v2','concepts':[{'name':'Ficticio','lines':['Perfil=100*cantidad'],'units':[]}],'variableConceptsV1':[]}
        self.app=NS(activeDocument=self.doc,activeProduct=self.design,userInterface=Mock())
        self.review=NS(common_doc=self.doc,common_design=self.design,app=self.app,graphics_closed=False,graphics_busy=False,common_busy=False,common_include_3d=NS(value=True),name=NS(value='Concepto'),export_payload=Mock(return_value=self.recipe))
        self.scope['adsk']=NS(fusion=NS(Design=NS(cast=lambda x:x)),doEvents=lambda:None)
        self.scope['ldh_planos']=NS(linked_plan_files=Mock(return_value=[(p,self.pdf)]),check_plan_files=Mock())
        self.scope['webbrowser']=NS(open=Mock(return_value=True))
        self.export_paths=[]
        def export(design,path,progress):
            self.assertIs(design,self.design);self.export_paths.append(path)
            progress(0,1,'cuerpo')
            chunk=b'{"asset":{"version":"2.0"}}';chunk+=b' '*(-len(chunk)%4)
            path.write_bytes(struct.pack('<4sIIII',b'glTF',2,20+len(chunk),len(chunk),0x4e4f534a)+chunk)
        self.scope['eskala_export_glb']=Mock(side_effect=export)
        self.build_bundle,self.Session=self.scope['_build_common_pilot_runtime']()
    def test_candidate_bundle_with_model_and_plans(self):
        m,b=self.scope['common_pilot_bundle'](self.review,self.build_bundle)
        self.assertEqual(m['source'],{'id':'synthetic','revision':3})
        self.assertEqual(m['plans'][0]['revision'],2);self.assertIsNotNone(m['model'])
        self.assertEqual(len(b),3);self.assertFalse(self.export_paths[0].exists())
        self.scope['ldh_planos'].check_plan_files.assert_called_once()
    def test_optional_model_and_unsaved(self):
        self.review.common_include_3d.value=False
        m,b=self.scope['common_pilot_bundle'](self.review,self.build_bundle)
        self.assertIsNone(m['model']);self.assertEqual(len(b),2)
        self.scope['eskala_export_glb'].assert_not_called()
        self.doc.isSaved=False;self.scope['ldh_planos'].linked_plan_files.return_value=[]
        m,b=self.scope['common_pilot_bundle'](self.review,self.build_bundle)
        self.assertIsNone(m['source']);self.assertEqual(len(b),1)
    def test_changed_doc_before_or_during_export(self):
        self.app.activeDocument=object()
        with self.assertRaisesRegex(ValueError,'documento'):self.scope['common_pilot_bundle'](self.review,self.build_bundle)
        self.app.activeDocument=self.doc
        def switch(*_):self.app.activeDocument=object()
        with self.assertRaisesRegex(ValueError,'documento'):self.scope['common_pilot_bundle'](self.review,self.build_bundle,switch)
        self.assertFalse(self.export_paths[-1].parent.exists())
    def test_cancel_during_export(self):
        def cancel(*_):raise InterruptedError()
        with self.assertRaises(InterruptedError):self.scope['common_pilot_bundle'](self.review,self.build_bundle,cancel)
        self.assertFalse(self.export_paths[-1].parent.exists())
    def test_missing_pdf_rejected(self):
        self.pdf.unlink()
        with self.assertRaises(OSError):self.scope['common_pilot_bundle'](self.review,self.build_bundle)
        self.assertFalse(self.export_paths[-1].parent.exists())
    def test_embedded_resources_match_transport(self):
        bundle=self.scope['common_pilot_bundle'](self.review,self.build_bundle)
        s=self.Session(bundle,ttl=5);self.addCleanup(s.close)
        base=s.url.split('#')[0].rsplit('/',1)[0]
        for name in ['pilot.html','pilot.css','pilot.mjs','recipe-validation.mjs','draft-receiver.mjs']:
            with urlopen(base+'/'+name,timeout=2) as r:self.assertEqual(r.read(),(TRANSFER/name).read_bytes())
    def test_separate_delivery_replaces_previous_no_cloud(self):
        self.review.common_include_3d.value=False
        self.scope['deliver_common_pilot'](self.review)
        original=self.scope['_common_pilot_session'];self.assertIsNotNone(original)
        self.assertFalse(original.transfer.received.is_set())
        self.scope['deliver_common_pilot'](self.review)
        self.assertTrue(original.closed)
        self.assertEqual(self.scope['webbrowser'].open.call_count,2)
        self.assertFalse(self.review.common_busy)
        self.scope['webbrowser'].open.return_value=False
        self.scope['deliver_common_pilot'](self.review)
        self.assertIsNone(self.scope['_common_pilot_session'])
        self.app.userInterface.messageBox.assert_called_once()
    def test_embedded_candidate_reproducible_and_production_functions_unchanged(self):
        self.assertEqual(build(BASE,TRANSFER,HERE/'common_pilot_addon.py'),CANDIDATE.read_bytes())
        a=ast.parse(Path(BASE).read_bytes());b=ast.parse(CANDIDATE.read_bytes())
        old={n.name:ast.dump(n) for n in a.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        new={n.name:ast.dump(n) for n in b.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        changes={name for name,src in old.items() if new.get(name)!=src}
        self.assertEqual(changes,{'Review','ReviewChanged','ValidateReview','ExecuteReview','_cleanup'})

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('--base',required=True,type=Path);parser.add_argument('--transfer',required=True,type=Path)
    args=parser.parse_args();BASE=args.base;TRANSFER=args.transfer
    unittest.main(argv=[__file__],verbosity=2)
