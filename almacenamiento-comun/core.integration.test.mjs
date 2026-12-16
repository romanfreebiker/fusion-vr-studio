import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {Miniflare,convertV4MiniflareOptions} from 'miniflare';
import {assetKey,createAssetStore,hashAsset} from './core.mjs';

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
