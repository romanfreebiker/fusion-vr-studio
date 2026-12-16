"""Reproduce the exact J101 Review logic with Fusion UI objects simulated."""
import ast
import json
import os
import re
import tempfile
import unicodedata
import unittest
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock
from build import build

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'candidato-J100'/'LDHconnectV2.py'
CANDIDATE=HERE/'LDHconnectV2.py'
NAMES={'Review','concept_payload','material_name_key','resolve_manual_material','commercial_category','is_prefabricated_stock','linear_material_kind','catalog_key','catalog_text','catalog_name','norm','number_text','matching','material_section','saved_material_index','read_habitual','write_habitual','save_diagnostic','save_review_links','_build_common_pilot_runtime','common_close_pilot','common_pilot_identity','common_pilot_bundle','deliver_common_pilot'}

class Dropdown:
    def __init__(self,index=0):
        self.index=index
        self.listItems=NS(item=self.item)
    @property
    def selectedItem(self):return NS(index=self.index)
    def item(self,index):
        owner=self
        class Item:
            @property
            def isSelected(self):return owner.index==index
            @isSelected.setter
            def isSelected(self,value):
                if value:owner.index=index
        return Item()

def load_scope():
    root=ast.parse(CANDIDATE.read_bytes())
    scope={'Path':Path,'tempfile':tempfile,'re':re,'json':json,'os':os,'unicodedata':unicodedata,'Decimal':Decimal,'InvalidOperation':InvalidOperation,'Counter':Counter,'defaultdict':defaultdict,'VERSION':'V32-J101','_common_pilot_session':None,'_common_pilot_runtime':None}
    tree=ast.Module(body=[node for node in root.body if isinstance(node,(ast.ClassDef,ast.FunctionDef)) and node.name in NAMES],type_ignores=[])
    exec(compile(tree,str(CANDIDATE),'exec'),scope)
    return scope

class TestCandidate(unittest.TestCase):
    def setUp(self):
        self.s=load_scope()
        self.dir=tempfile.TemporaryDirectory();self.addCleanup(self.dir.cleanup)
        self.addCleanup(self.s['common_close_pilot'])
        self.s['habitual_path']=lambda key:Path(self.dir.name)/(str(key)+'.json')
        self.material={'id':'A','name':'40x40x1.5','family':'perfileria','type':'Hierro','unit':'mm'}
        self.alt={**self.material,'id':'B','name':'40x40x2'}
        self.pref={'id':'C','name':'U doblada','family':'prefabricados','unit':'ud'}
        self.cat=[self.material,self.alt,self.pref]
        self.storage={'hidden':{'main':{'id':'previous'}}}
        def attribute(*_):return NS(value=json.dumps(self.storage))
        def update(*args):
            self.storage=json.loads(args[-1])
        self.attributes=NS(itemByName=attribute,add=Mock(side_effect=update))
        self.design=NS(isValid=True,rootComponent=NS(attributes=self.attributes))
        self.doc=NS(isValid=True,isSaved=True,dataFile=NS(id='synthetic',versionNumber=1))
        self.app=NS(activeDocument=self.doc,activeProduct=self.design,userInterface=Mock())
        self.s['adsk']=NS(fusion=NS(Design=NS(cast=lambda x:x)),doEvents=lambda:None)
    def review(self,rows,prefs=None,details=None):
        cls=self.s['Review'];r=object.__new__(cls)
        r.app=self.app;r.common_doc=self.doc;r.common_design=self.design
        r.rows=[(Dropdown(i),NS(value=str(q)),opts,total) for i,q,opts,total in rows]
        r.manual_names={str(i):NS(value='',isVisible=False) for i in range(len(rows))}
        r.prefabricated_rows=prefs or {};r.detail_rows=details or {}
        r.highlight_rows={};r.split_rows={};r.habitual_rows={};r.row_labels={str(i):'Fila '+str(i) for i in range(len(rows))}
        r.confirm=NS(value=True);r.name=NS(value='Prueba');r.cat=self.cat
        r.overview=NS(formattedText='');r.omission_status=NS(text='',isVisible=False);r.graphics_closed=False;r.graphics_busy=False;r.common_busy=False
        r.common_include_3d=NS(value=False);r.compound_enabled=None
        return r
    def test_linear_and_prefabricated_omission_without_zero(self):
        r=self.review([(1,100,[self.material],100),(0,200,[self.alt],200),(0,1,[self.pref],1)],{'2':{'body':'U'}},{'detail_0':('0','40x40',100,[('BAR','rect',100,1)])})
        result=r.payload(False)['concepts'][0]
        self.assertEqual(result['lines'],['40x40x1.5=100*cantidad']);self.assertEqual(result['units'],[])
        self.assertEqual(result['cutsV1'],{'40x40x1.5':[{'mm':100.0,'qty':1}]})
        self.assertEqual([x[1].value for x in r.rows],['100','200','1'])
        r.refresh_overview();self.assertTrue(r.omission_status.isVisible)
        self.assertIn('200 mm',r.omission_status.text);self.assertIn('1 ud',r.omission_status.text)
        self.assertIn('2 omisiones',r.overview.formattedText)
    def test_all_omitted_and_unconfirmed_blocked(self):
        r=self.review([(0,100,[self.material],100)])
        with self.assertRaisesRegex(ValueError,'al menos un material'):r.payload(False)
        r.rows[0][0].index=1;r.confirm.value=False
        with self.assertRaisesRegex(ValueError,'Confirma'):r.payload(False)
    def test_partial_split_only_exports_linked_traces(self):
        r=self.review([(0,300,[self.material,self.alt],300)],details={'detail_0':('0','Perfil',300,[('a','rect',100,1),('b','rect',200,1)])})
        r.split_rows['0']={'checks':[(NS(value=True),Decimal(100)),(NS(value=False),Decimal(200))],'dd':Dropdown(2)}
        concept=r.payload(False)['concepts'][0]
        self.assertEqual(concept['lines'],['40x40x2=100*cantidad'])
        self.assertEqual(concept['cutsV1']['40x40x2'],[{'mm':100.0,'qty':1}])
        r.refresh_overview();self.assertIn('200 mm',r.omission_status.text);self.assertIn('1 con material',r.overview.formattedText)
        r.split_rows['0']['dd'].index=0
        with self.assertRaisesRegex(ValueError,'alternativo'):r.payload(False)
        r.refresh_overview();self.assertIn('por revisar',r.overview.formattedText)
    def test_manual_name_still_required(self):
        r=self.review([(2,100,[self.material],100)])
        with self.assertRaises(ValueError):r.payload(False)
        r.refresh_overview();self.assertIn('por revisar',r.overview.formattedText)
    def test_remember_across_reviews_and_preserve_hidden(self):
        key=('rect',40,40,'profile')
        r=self.review([(1,100,[self.material,self.alt],100),(0,1,[self.pref],1)],{'1':{'body':'U'}},{'detail_0':('0','Perfil',100,[('a','rect',100,1)])})
        r.habitual_rows={'0':(key,Dropdown(0),[self.material,self.alt])}
        self.assertEqual(self.s['save_review_links'](r),[])
        self.assertIn('hidden',self.storage);self.assertEqual(self.s['read_habitual'](key)['id'],'A')
        # Restore exact per-design records rather than dropping other geometry.
        r2=self.review([(0,100,[self.material,self.alt],100),(1,1,[self.pref],1)],r.prefabricated_rows,r.detail_rows)
        r2.habitual_rows=r.habitual_rows;r2.restore_assignments()
        self.assertEqual([x[0].index for x in r2.rows],[1,0])
        # Changed geometry: use remembered habitual material, never blanket guess.
        r3=self.review([(0,150,[self.material,self.alt],150)],details={'detail_0':('0','Perfil',150,[('x','rect',150,1)])})
        r3.habitual_rows=r.habitual_rows;r3.restore_assignments();self.assertEqual(r3.rows[0][0].index,1)
    def test_omit_is_per_design_and_does_not_replace_habit(self):
        key=('rect',40,40,'profile')
        self.s['write_habitual'](key,self.material)
        r=self.review([(0,100,[self.material,self.alt],100)],details={'detail_0':('0','Perfil',100,[('x','rect',100,1)])})
        r.habitual_rows={'0':(key,Dropdown(0),[self.material,self.alt])}
        r.save_assignments();r.remember_materials()
        self.assertEqual(self.s['read_habitual'](key)['id'],'A')
        r.rows[0][0].index=1;r.restore_assignments();self.assertEqual(r.rows[0][0].index,0)
    def test_habit_modes(self):
        key=('rect',40,40,'profile');self.s['write_habitual'](key,self.material)
        r=self.review([(2,100,[self.material,self.alt],100)])
        for action,wanted in [(0,'A'),(1,'A'),(2,'B')]:
            r.habitual_rows={'0':(key,Dropdown(action),[self.material,self.alt])};r.remember_materials()
            self.assertEqual(self.s['read_habitual'](key)['id'],wanted)
    def test_catalog_key_restores_changed_stock_id(self):
        r=self.review([(1,100,[self.material],100)])
        record=r.selection_record(r.rows[0][0],[self.material],r.manual_names['0'])
        dd=Dropdown(0)
        self.assertTrue(r.restore_selection(dd,[{**self.material,'id':'NEW'}],r.manual_names['0'],record));self.assertEqual(dd.index,1)
    def test_compound_omissions_keep_model_ownership_and_nonempty(self):
        ids=['a'*32,'b'*32]
        models={ids[0]:{'name':'A','bodies':[(None,{'body':'a'}),(None,{'body':'pa'})]},ids[1]:{'name':'B','bodies':[(None,{'body':'b'}),(None,{'body':'pb'})]}}
        self.s['compound_origin_models']=lambda _:models
        r=self.review([(1,300,[self.material],300),(0,1,[self.pref],1),(0,1,[self.pref],1)],{'1':{'body':'pa'},'2':{'body':'pb'}},{'detail_0':('0','Perfil',300,[('a','rect',100,1),('b','rect',200,1)])})
        r.compound_models=models;r.diagnostic_bodies=[]
        parts=r.compound_payload(False)['variableConceptsV1'][0]['parts']
        self.assertEqual([p['recipe']['lines'] for p in parts],[['40x40x1.5=100*cantidad'],['40x40x1.5=200*cantidad']])
        self.assertEqual([p['recipe']['units'] for p in parts],[[],[]])
        r.rows[0][0].index=0
        with self.assertRaisesRegex(ValueError,'al menos un material'):r.compound_payload(False)
        r.rows[0][0].index=1;r.prefabricated_rows['1']['body']='unknown'
        with self.assertRaisesRegex(ValueError,'procedencia'):r.compound_payload(False)
    def test_compound_omit_linear_row_and_reject_unowned_trace(self):
        ids=['a'*32,'b'*32]
        models={ids[0]:{'name':'A','bodies':[(None,{'body':'a'}),(None,{'body':'oa'})]},ids[1]:{'name':'B','bodies':[(None,{'body':'b'}),(None,{'body':'ob'})]}}
        self.s['compound_origin_models']=lambda _:models
        detail={'detail_0':('0','Perfil',300,[('a','rect',100,1),('b','rect',200,1)]),'detail_1':('1','Otro',100,[('oa','rect',40,1),('ob','rect',60,1)])}
        r=self.review([(1,300,[self.material],300),(0,100,[self.alt],100)],details=detail)
        r.compound_models=models;r.diagnostic_bodies=[]
        parts=r.compound_payload(False)['variableConceptsV1'][0]['parts']
        self.assertEqual([p['recipe']['lines'] for p in parts],[['40x40x1.5=100*cantidad'],['40x40x1.5=200*cantidad']])
        self.assertEqual(r.rows[1][1].value,'100')
        detail['detail_1'][3][0]=('bad','rect',40,1)
        with self.assertRaisesRegex(ValueError,'sin modelo de origen'):r.compound_payload(False)
    def test_pilot_remembers_only_after_successful_browser_launch(self):
        r=self.review([(1,100,[self.material],100)],details={'detail_0':('0','Perfil',100,[('a','rect',100,1)])})
        key=('rect',40,40,'profile');r.habitual_rows={'0':(key,Dropdown(0),[self.material])}
        self.s['ldh_planos']=NS(linked_plan_files=lambda _:[])
        # Real recipe builder, but geometry computation requires Fusion.
        r.manufacturing_descriptors=lambda:{}
        self.s['manufacturing_geometry']=lambda *args:{}
        self.s['webbrowser']=NS(open=Mock(return_value=False))
        self.s['deliver_common_pilot'](r);self.attributes.add.assert_not_called();self.assertEqual(self.s['read_habitual'](key),{})
        self.s['webbrowser'].open.return_value=True;self.s['deliver_common_pilot'](r)
        self.attributes.add.assert_called_once();self.assertEqual(self.s['read_habitual'](key)['id'],'A')
        self.assertFalse(self.s['_common_pilot_session'].transfer.received.is_set())
        self.assertFalse(r.common_busy)
    def test_exact_generation_and_other_tools_unchanged(self):
        self.assertEqual(build(BASE),CANDIDATE.read_bytes())
        a=ast.parse(BASE.read_bytes());b=ast.parse(CANDIDATE.read_bytes())
        old={n.name:ast.dump(n) for n in a.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        new={n.name:ast.dump(n) for n in b.body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
        self.assertEqual({name for name,src in old.items() if new.get(name)!=src},{'Review','deliver_common_pilot'})

if __name__=='__main__':unittest.main(verbosity=2)
