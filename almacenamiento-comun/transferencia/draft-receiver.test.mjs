import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {once} from 'node:events';
import {receiveDraft, validateManifest} from './draft-receiver.mjs';

async function serve(t, noModel = false) {
  const child = spawn('python3', ['fixture.py', ...(noModel ? ['--no-model'] : [])], {cwd:new URL('.', import.meta.url), stdio:['pipe','pipe','inherit']});
  const line = createInterface({input: child.stdout});
  t.after(async () => {child.stdin.end('\n'); if (child.exitCode === null) await once(child, 'exit'); line.close();});
  const [first] = await once(line,'line');
  const props = JSON.parse(first);
  return {...props, fetchImpl: (url, opts) => fetch(url, {...opts, headers:{Origin:'http://127.0.0.1:8765'}})};
}

test('Python → JS: receta, revisiones y GLB; PDF idéntico descargado una vez', async t => {
  const props = await serve(t); let gets = 0;
  const bundle = await receiveDraft({...props, fetchImpl:(url,opts) => {if (url.includes('/asset/')) gets++; return props.fetchImpl(url,opts);}});
  assert.equal(bundle.recipe.concepts[0].name, 'Prueba ficticia');
  assert.equal(gets,3); assert.equal(bundle.files.size,3);
  assert.equal(bundle.manifest.plans.length,2);
  assert.equal(bundle.manifest.plans[0].asset.sha256,bundle.manifest.plans[1].asset.sha256);
  assert.deepEqual(bundle.manifest.plans.map(p=>p.revision),[1,2]);
  assert.ok(bundle.manifest.model);
});
test('GLB opcional desactivado: receta y planos siguen disponibles',async t=>{
  const props=await serve(t,true), b=await receiveDraft(props);
  assert.equal(b.manifest.model,null); assert.equal(b.files.size,2);
});
test('rechaza nonce inválido y otro origen',async t=>{
  const props=await serve(t);
  await assert.rejects(receiveDraft({...props,nonce:'bad'}),/Enlace/);
  await assert.rejects(receiveDraft({...props,fetchImpl:fetch}),/No se pudo/);
});
test('rechaza alteración de mismo tamaño y respuesta truncada',async t=>{
  const props=await serve(t);
  for (const truncate of [false,true]) await assert.rejects(receiveDraft({...props,fetchImpl:async(url,opts)=>{
    const r=await props.fetchImpl(url,opts);
    if (!url.includes('/asset/')) return r;
    let bytes=new Uint8Array(await r.arrayBuffer());
    if (truncate) bytes=bytes.slice(0,-1); else bytes[0]^=1;
    return new Response(bytes,{headers:{'content-type':r.headers.get('content-type')}});
  }}),/SHA-256|incompleta/);
});
test('rechaza manifiesto adulterado: duplicados lógicos, cuota, mime',async t=>{
  const props=await serve(t), {manifest:m}=await receiveDraft(props);
  const duplicate=structuredClone(m); duplicate.plans[1].id=duplicate.plans[0].id;
  assert.throws(()=>validateManifest(duplicate),/Identidad/);
  const quota=structuredClone(m); quota.plans[0].asset.size=12*1024**2; quota.plans[1].asset.size=12*1024**2;
  quota.plans[1].asset.sha256='f'.repeat(64); quota.model.asset.size=75*1024**2;
  assert.throws(()=>validateManifest(quota),/100 MB/);
  const mime=structuredClone(m); mime.model.asset.mime='application/pdf';
  assert.throws(()=>validateManifest(mime),/Objeto/);
});
