import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Miniflare,convertV4MiniflareOptions} from 'miniflare';
import {assetKey,createAssetStore,hashAsset} from './core.mjs';
import {createDrivePilotBucket,DRIVE_PILOT_MAX_BYTES} from './drive-pilot.mjs';
import {pilotPdf,pilotGlb} from './pilot-fixtures.mjs';

const schema=await readFile(new URL('./schema.sql',import.meta.url),'utf8');
// D1 exec splits at line breaks. Keep each complete trigger as one statement.
const statements=schema.replace(/^--.*$/gm,'').trim()
  .split(/\n(?=(?:PRAGMA|CREATE|INSERT)\b)/);
const pdf=name=>new TextEncoder().encode('%PDF-1.7\n'+name+'\n%%EOF').buffer;
const reference=(scope,owner,revision=1)=>({scope,owner,slot:'plano',revision,label:'Montaje'});

async function fixture(t){
  const emulator=new Miniflare(convertV4MiniflareOptions({
    modules:true,
    script:'export default {fetch:()=>new Response(null,{status:404})}',
    d1Databases:['DB'],
    r2Buckets:['ASSETS'],
    cf:false,
    telemetry:{enabled:false},
  }));
  t.after(()=>emulator.dispose());
  const db=await emulator.getD1Database('DB');
  const bucket=await emulator.getR2Bucket('ASSETS');
  await db.batch(statements.map(sql=>db.prepare(sql.trim())));
  const enable=limit=>db.prepare('UPDATE ldh_asset_policy SET max_bytes=?, uploads_enabled=1 WHERE id=1').bind(limit).run();
  return {db,bucket,store:createAssetStore(db,bucket),enable};
}

test('D1 starts with writes disabled and an empty bucket',async t=>{
  const {store,bucket}=await fixture(t);
  await assert.rejects(store.put(pdf('montaje')),/LDH_UPLOAD_DISABLED/);
  assert.deepEqual(await store.usage(),{bytes:0,limit:0,uploadsEnabled:false,level:'blocked'});
  assert.equal((await bucket.list()).objects.length,0);
});

test('same bytes across LDH and ESKALA share one object and keep separate references',async t=>{
  const {store,bucket,enable}=await fixture(t);
  const bytes=pdf('montaje');
  await enable(10000);
  const uploaded=await store.put(bytes);
  const reused=await store.put(bytes.slice(0));
  assert.equal(uploaded.reused,false);
  assert.equal(reused.reused,true);
  assert.equal(reused.hash,uploaded.hash);
  assert.equal((await bucket.list()).objects.length,1);
  assert.equal((await store.usage()).bytes,bytes.byteLength);
  const ldh=reference('ldh','concepto');
  const eskala=reference('eskala','diseño');
  await store.link(ldh,uploaded.hash);
  await store.link({...eskala,label:'Título propio'},uploaded.hash);
  assert.equal((await store.link(eskala,uploaded.hash)).label,'Título propio');
  assert.equal(await store.getForReference(reference('ldh','diseño')),null);
  assert.equal(await store.getForReference({...ldh,revision:2}),null);
  assert.deepEqual(await (await store.getForReference(ldh)).asset.arrayBuffer(),bytes);
  assert.deepEqual(await (await store.getForReference(eskala)).asset.arrayBuffer(),bytes);
  const next=await store.put(pdf('actualizado'));
  await assert.rejects(store.link(eskala,next.hash),/Revision already linked/);
  await store.link({...eskala,revision:2},next.hash);
  assert.equal((await store.getForReference(eskala)).hash,uploaded.hash);
});

test('simultaneous reservations cannot jointly exceed the quota',async t=>{
  const {store,bucket,enable}=await fixture(t);
  const first=pdf('aaa');
  const second=pdf('bbb');
  await enable(first.byteLength);
  const results=await Promise.allSettled([store.put(first),store.put(second)]);
  assert.equal(results.filter(result=>result.status==='fulfilled').length,1);
  assert.match(String(results.find(result=>result.status==='rejected').reason),/LDH_QUOTA/);
  assert.equal((await store.usage()).bytes,first.byteLength);
  assert.equal((await bucket.list()).objects.length,1);
});

test('concurrent uploads of the same content only reserve space once',async t=>{
  const {store,bucket,enable}=await fixture(t);
  const bytes=pdf('montaje');
  await enable(bytes.byteLength);
  const results=await Promise.allSettled([store.put(bytes),store.put(bytes.slice(0))]);
  const fresh=results.filter(result=>result.status==='fulfilled'&&!result.value.reused);
  assert.equal(fresh.length,1);
  const pending=results.find(result=>result.status==='rejected');
  if(pending)assert.match(String(pending.reason),/pending reconciliation/);
  assert.equal((await store.put(bytes)).reused,true);
  assert.equal((await store.usage()).bytes,bytes.byteLength);
  assert.equal((await bucket.list()).objects.length,1);
});

test('a failed R2 write retains its reservation and prevents publishing a reference',async t=>{
  const {db,bucket,store,enable}=await fixture(t);
  const bytes=pdf('fallo');
  const hash=await hashAsset(bytes);
  await enable(bytes.byteLength);
  const failingStore=createAssetStore(db,{
    put:async()=>{throw Error('Fallo R2 simulado');},
    head:key=>bucket.head(key),
    get:key=>bucket.get(key),
  });
  await assert.rejects(failingStore.put(bytes),/Fallo R2 simulado/);
  assert.equal((await store.usage()).bytes,bytes.byteLength);
  await assert.rejects(store.put(bytes),/pending reconciliation/);
  await assert.rejects(store.link(reference('ldh','concepto'),hash),/LDH_ASSET_NOT_READY/);
  assert.equal(await bucket.head(assetKey(hash)),null);
});

test('reading and reusing reject other bytes of equal size despite matching custom metadata',async t=>{
  const {store,bucket,enable}=await fixture(t);
  const bytes=pdf('original');
  const mismatched=pdf('alterado');
  assert.equal(bytes.byteLength,mismatched.byteLength);
  await enable(10000);
  const {hash}=await store.put(bytes);
  const ref=reference('eskala','diseño');
  await store.link(ref,hash);
  await bucket.put(assetKey(hash),mismatched,{
    sha256:await hashAsset(mismatched),
    customMetadata:{sha256:hash},
  });
  await assert.rejects(store.put(bytes),/integrity mismatch/);
  await assert.rejects(store.getForReference(ref),/integrity mismatch/);
  await bucket.delete(assetKey(hash));
  await assert.rejects(store.put(bytes),/integrity mismatch/);
  await assert.rejects(store.getForReference(ref),/integrity mismatch/);
  assert.equal((await store.usage()).bytes,bytes.byteLength);
});

test('a same-size preexisting object without native checksum cannot be promoted',async t=>{
  const {store,bucket,enable}=await fixture(t);
  const bytes=pdf('montaje');
  const hash=await hashAsset(bytes);
  await enable(10000);
  await bucket.put(assetKey(hash),bytes,{customMetadata:{sha256:hash}});
  await assert.rejects(store.put(bytes),/Existing R2 object needs reconciliation/);
  await assert.rejects(store.link(reference('ldh','concepto'),hash),/LDH_ASSET_NOT_READY/);
  assert.equal((await store.usage()).bytes,bytes.byteLength);
});

test('reconciliation recovers an acknowledged R2 write after D1 was left pending',async t=>{
  const {db,bucket,store,enable}=await fixture(t);
  const bytes=pdf('confirmación ambigua');
  const hash=await hashAsset(bytes);
  const ref=reference('ldh','concepto');
  await enable(bytes.byteLength);
  const interrupted=createAssetStore(db,{
    put:async(...args)=>{
      await bucket.put(...args);
      throw Error('Se perdió la respuesta de R2');
    },
    head:key=>bucket.head(key),
    get:key=>bucket.get(key),
  });
  await assert.rejects(interrupted.put(bytes),/Se perdió la respuesta/);
  await assert.rejects(store.link(ref,hash),/LDH_ASSET_NOT_READY/);
  const outcomes=await Promise.all([store.reconcile(hash),store.reconcile(hash)]);
  assert.deepEqual(outcomes,[{state:'ready'},{state:'ready'}]);
  assert.equal((await store.put(bytes)).reused,true);
  await store.link(ref,hash);
  assert.deepEqual(await (await store.getForReference(ref)).asset.arrayBuffer(),bytes);
  assert.equal((await bucket.list()).objects.length,1);
  assert.equal((await store.usage()).bytes,bytes.byteLength);
});

test('reconciliation preserves missing or invalid reservations and ignores untracked objects',async t=>{
  const {db,bucket,store,enable}=await fixture(t);
  const bytes=pdf('original');
  const badBytes=pdf('alterado');
  const hash=await hashAsset(bytes);
  const otherHash=await hashAsset(badBytes);
  await enable(bytes.byteLength);
  const interrupted=createAssetStore(db,{
    put:async()=>{throw Error('Fallo R2 simulado');},
    head:key=>bucket.head(key),
    get:key=>bucket.get(key),
  });
  await assert.rejects(interrupted.put(bytes),/Fallo R2 simulado/);
  assert.deepEqual(await store.reconcile(hash),{state:'pending',reason:'missing'});
  await bucket.put(assetKey(hash),badBytes,{sha256:otherHash,customMetadata:{sha256:hash}});
  await assert.rejects(store.reconcile(hash),/integrity mismatch/);
  await bucket.put(assetKey(otherHash),badBytes,{sha256:otherHash,customMetadata:{sha256:otherHash}});
  assert.deepEqual(await store.reconcile(otherHash),{state:'untracked'});
  await assert.rejects(store.link(reference('ldh','concepto'),hash),/LDH_ASSET_NOT_READY/);
  assert.equal((await bucket.list()).objects.length,2);
  assert.equal((await store.usage()).bytes,bytes.byteLength);
});

function fakeDrive(){
  const folderId='pilot-folder';
  const state={files:[],private:true,lostResponse:false,posts:0,quota:{limit:'20000000',usage:'1000000'}};
  async function fetcher(url,options){
    assert.equal(url.origin,'https://www.googleapis.com');
    assert.equal(options.headers.get('Authorization'),'Bearer synthetic-test');
    assert.equal(options.redirect,'error');
    if(url.pathname==='/drive/v3/about')return Response.json({storageQuota:state.quota});
    const segments=url.pathname.split('/');
    const id=segments[4];
    if(segments[5]==='permissions'){
      return Response.json({permissions:state.private?[{type:'user',role:'owner'}]:
        [{type:'user',role:'owner'},{type:'anyone',role:'reader'}]});
    }
    if(id===folderId){
      return Response.json({id,mimeType:'application/vnd.google-apps.folder',capabilities:{canAddChildren:true}});
    }
    if(url.pathname==='/upload/drive/v3/files'){
      state.posts++;
      assert.equal(options.method,'POST');
      assert.equal(url.searchParams.get('uploadType'),'multipart');
      const body=Buffer.from(await options.body.arrayBuffer());
      const metadataStart=body.indexOf('\r\n\r\n')+4;
      const metadataEnd=body.indexOf('\r\n',metadataStart);
      const mediaStart=body.indexOf('\r\n\r\n',metadataEnd)+4;
      const mediaEnd=body.lastIndexOf('\r\n--');
      const metadata=JSON.parse(body.subarray(metadataStart,metadataEnd));
      assert.deepEqual(metadata.parents,[folderId]);
      const content=Uint8Array.from(body.subarray(mediaStart,mediaEnd));
      const file={...metadata,id:'file-'+state.posts,size:String(content.length),
        sha256Checksum:await hashAsset(content.buffer)};
      state.files.push({file,content});
      if(state.lostResponse)throw Error('Se perdió la respuesta de Drive');
      return Response.json({id:file.id});
    }
    if(id){
      assert.equal(url.searchParams.get('alt'),'media');
      return new Response(state.files.find(entry=>entry.file.id===id).content);
    }
    const hash=url.searchParams.get('q').match(/[a-f0-9]{64}/)[0];
    const files=state.files.filter(entry=>entry.file.name===hash).map(entry=>entry.file);
    return Response.json({files});
  }
  return {state,adapter:createDrivePilotBucket({folderId,fetcher,getAccessToken:async()=>'synthetic-test'})};
}

test('Drive pilot shares a PDF and GLB and preserves their references after moving bytes to R2',async t=>{
  const {db,bucket,enable}=await fixture(t);
  const {state,adapter}=fakeDrive();
  await enable(8*1024*1024);
  assert.equal(await adapter.storageQuota(),19000000n);
  state.quota={usage:'1000000'};
  assert.equal(await adapter.storageQuota(),null);
  const store=createAssetStore(db,adapter);
  const ldh=reference('ldh','concepto');
  const eskala=reference('eskala','diseño');
  function read(scope,ref,backend=store){
    if(scope!==ref.scope)throw Error('Acceso denegado');
    return backend.getForReference(ref);
  }
  for(const [slot,bytes] of [['plano',pilotPdf()],['3d',pilotGlb()]]){
    const first=await store.put(bytes);
    assert.deepEqual(await store.put(bytes),{...first,reused:true});
    await store.link({...ldh,slot},first.hash);
    await store.link({...eskala,slot},first.hash);
    assert.throws(()=>read('eskala',{...ldh,slot}),/Acceso denegado/);
    const object=await read('ldh',{...ldh,slot});
    const verified=await object.asset.arrayBuffer();
    assert.deepEqual(verified,bytes);
    await bucket.put(assetKey(first.hash),verified,{sha256:first.hash,customMetadata:{sha256:first.hash}});
  }
  assert.equal(state.files.length,2);
  assert.equal(state.posts,2);
  const migrated=createAssetStore(db,bucket);
  assert.deepEqual(await (await read('eskala',eskala,migrated)).asset.arrayBuffer(),pilotPdf());
  assert.deepEqual(await (await read('ldh',{...ldh,slot:'3d'},migrated)).asset.arrayBuffer(),pilotGlb());
  await db.prepare('DELETE FROM ldh_asset_reference WHERE scope=? AND owner=? AND slot=? AND revision=?')
    .bind(ldh.scope,ldh.owner,ldh.slot,ldh.revision).run();
  assert.equal(await read('ldh',ldh,migrated),null);
  assert.deepEqual(await (await read('eskala',eskala,migrated)).asset.arrayBuffer(),pilotPdf());
  assert.equal((await bucket.list()).objects.length,2);
});

test('Drive pilot rejects public permissions, oversized files before reserving, and altered bytes',async t=>{
  const {db,enable}=await fixture(t);
  await enable(8*1024*1024);
  const privateDrive=fakeDrive();
  const store=createAssetStore(db,privateDrive.adapter);
  const tooLarge=new Uint8Array(DRIVE_PILOT_MAX_BYTES+1);
  tooLarge.set(new Uint8Array(pilotPdf()));
  await assert.rejects(store.put(tooLarge.buffer),/adapter limit/);
  assert.equal((await store.usage()).bytes,0);
  const bytes=pilotPdf(), payload=await store.put(bytes), ref=reference('ldh','concepto');
  await store.link(ref,payload.hash);
  privateDrive.state.private=false;
  await assert.rejects(store.getForReference(ref),/owner-only/);
  await assert.rejects(store.put(bytes),/owner-only/);
  privateDrive.state.private=true;
  privateDrive.state.files[0].content[20]^=1;
  await assert.rejects(store.getForReference(ref),/integrity mismatch/);
});

test('an ambiguous Drive upload keeps one object and reconciles without writing a duplicate',async t=>{
  const {db,enable}=await fixture(t);
  await enable(10000);
  const {state,adapter}=fakeDrive();
  const store=createAssetStore(db,adapter), bytes=pilotPdf();
  state.lostResponse=true;
  await assert.rejects(store.put(bytes),/Se perdió la respuesta/);
  await assert.rejects(store.put(bytes),/pending reconciliation/);
  assert.deepEqual(await store.reconcile(await hashAsset(bytes)),{state:'ready'});
  assert.equal((await store.put(bytes)).reused,true);
  assert.equal(state.posts,1);
});

const liveDrive = process.env.LDH_DRIVE_PILOT_RUN === '1';
test('live Drive pilot with private synthetic files', {skip:!liveDrive}, async t=>{
  assert.ok(process.env.LDH_DRIVE_PILOT_FOLDER && process.env.LDH_DRIVE_PILOT_ACCESS_TOKEN,
    'Configura la carpeta de pruebas y la autorización de Drive en el proceso local.');
  const {db,enable}=await fixture(t);
  const adapter=createDrivePilotBucket({
    folderId:process.env.LDH_DRIVE_PILOT_FOLDER,
    getAccessToken:async()=>process.env.LDH_DRIVE_PILOT_ACCESS_TOKEN,
  });
  const bytesNeeded=pilotPdf().byteLength+pilotGlb().byteLength;
  const quota=await adapter.storageQuota();
  assert.ok(quota===null||quota>=BigInt(bytesNeeded),'La cuota disponible de Drive no cubre los dos archivos ficticios.');
  t.diagnostic(quota===null?'Drive no informa la cuota total.':`Cuota disponible informada por Drive: ${quota} bytes.`);
  await enable(DRIVE_PILOT_MAX_BYTES);
  const store=createAssetStore(db,adapter);
  for(const [slot,bytes] of [['plano',pilotPdf()],['3d',pilotGlb()]]){
    const hash=await hashAsset(bytes);
    try{
      await store.put(bytes);
    }catch(error){
      // A repeated run uses an empty local D1 and may find the previous
      // verified fixture already in Drive. Reconcile only the known hash.
      const recovered=await store.reconcile(hash);
      if(recovered.state!=='ready')throw error;
    }
    assert.equal((await store.put(bytes)).reused,true);
    for(const ref of [reference('ldh','piloto'),reference('eskala','piloto')]){
      await store.link({...ref,slot},hash);
      const found=await store.getForReference({...ref,slot});
      assert.deepEqual(await found.asset.arrayBuffer(),bytes);
    }
  }
  assert.equal((await store.usage()).bytes,pilotPdf().byteLength+pilotGlb().byteLength);
});
