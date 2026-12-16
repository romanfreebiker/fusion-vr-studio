import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {once} from 'node:events';
import {validateRecipe} from './recipe-validation.mjs';
import {receiveValidatedDraft} from './pilot.mjs';
import {acknowledgeDraft} from './draft-receiver.mjs';

const simple=()=>({format:'ldh_concepts_v2',concepts:[{name:'Mesa',lines:['Perfil=200*cantidad'],units:['Tornillo=4*cantidad'],stockLinks:{lines:{Perfil:'stock-1'}},cutsV1:{Perfil:[{mm:100,qty:2}]},cutGeometryV1:{Perfil:[{ref:'P001',mm:100,qty:2,section:'rect',widthMm:40,heightMm:40,endA:{offsetMm:-50,slopeY:0,slopeZ:0,angleDeg:90},endB:{offsetMm:50,slopeY:0,slopeZ:0,angleDeg:90}}]}}],variableConceptsV1:[]});
function compound(){
  return {format:'ldh_concepts_v2',fusionCompoundV1:true,fusionCatalogV1:true,concepts:[],variableConceptsV1:[{name:'Conjunto',type:'compound',parts:['a','b'].map((key,i)=>({id:'vp_'+key.repeat(32),name:'Modelo '+i,recipe:{...simple().concepts[0],stockLinks:{lines:{Perfil:'stock-1'},units:{Tornillo:'stock-2'}},fusionCatalogV1:true,fusionOriginIdV1:key.repeat(32)}}))}]};
}
test('real LDH validator: simple recipe, stock link, cuts and geometry',()=>{
  const v=validateRecipe(simple());assert.equal(v.kind,'simple');assert.equal(v.rows[0].id,'stock-1');assert.equal(v.geometry.Perfil[0].qty,2);
  const bad=simple();bad.concepts[0].units=['Tornillo=1.5*cantidad'];assert.throws(()=>validateRecipe(bad),/cantidad/);
  const malformed=simple();malformed.concepts[0].cutsV1.Perfil={};assert.throws(()=>validateRecipe(malformed),/Despiece/);
});
test('real LDH compound validator preserves models and rejects missing stock or inconsistent cuts',()=>{
  const v=validateRecipe(compound());assert.equal(v.parts.length,2);assert.equal(v.parts[1].recipe.cutGeometryV1.Perfil[0].qty,2);
  for(const kind of ['cuts','stock','identity']){
    const bad=compound(),p=bad.variableConceptsV1[0].parts[0];
    if(kind==='cuts')p.recipe.cutsV1.Perfil[0].qty=1;
    if(kind==='stock')delete p.recipe.stockLinks.lines.Perfil;
    if(kind==='identity')p.id='invalid';
    assert.throws(()=>validateRecipe(bad));
  }
});
async function serve(t,opts=[]){
  const child=spawn('python3',['pilot-fixture.py',...opts],{cwd:new URL('.',import.meta.url),stdio:['pipe','pipe','inherit']});
  const line=createInterface({input:child.stdout});
  const [first]=await once(line,'line');const data=JSON.parse(first);
  let result;
  const finish=async()=>{if(result)return result;const answer=once(line,'line');child.stdin.end('\n');result=JSON.parse((await answer)[0]);if(child.exitCode===null)await once(child,'exit');line.close();return result;};
  t.after(finish);
  return {...data,finish,fetchImpl:(u,o)=>fetch(u,{...o,headers:{Origin:data.origin}})};
}
test('full HTTP pilot: recipe, PDFs, GLB and acknowledgement only after validation',async t=>{
  const props=await serve(t),bundle=await receiveValidatedDraft(props);
  assert.equal(bundle.validated.name,'Prueba ficticia');assert.equal(bundle.manifest.plans.length,2);assert.equal(bundle.files.size,3);
  assert.ok(bundle.manifest.model);await acknowledgeDraft(props);
  assert.deepEqual(await props.finish(),{received:true});
});
test('invalid recipe is not acknowledged',async t=>{
  const props=await serve(t,['--invalid']);await assert.rejects(receiveValidatedDraft(props),/despiece/);
  assert.deepEqual(await props.finish(),{received:false});
});
test('no GLB: recipe and plans validate and acknowledge',async t=>{
  const props=await serve(t,['--no-model']),bundle=await receiveValidatedDraft(props);
  assert.equal(bundle.manifest.model,null);await acknowledgeDraft(props);assert.deepEqual(await props.finish(),{received:true});
});
