import test from 'node:test';
import assert from 'node:assert/strict';
import {assetKey,identifyFile,hashAsset,usageLevel,LIMITS,createAssetStore} from './core.mjs';
test('quota thresholds',()=>{
  assert.equal(usageLevel(0),'normal');
  assert.equal(usageLevel(LIMITS.warn),'warning');
  assert.equal(usageLevel(LIMITS.critical),'critical');
  assert.equal(usageLevel(LIMITS.hard),'blocked');
  assert.equal(usageLevel(0,0),'blocked');
  assert.throws(()=>usageLevel(-1));
});
test('PDF identification and identical bytes yield same hash',async()=>{
  const pdf=new TextEncoder().encode('%PDF-1.7\n%%EOF').buffer;
  assert.equal(identifyFile(pdf).kind,'pdf');
  assert.equal(await hashAsset(pdf),await hashAsset(pdf.slice(0)));
  assert.match(assetKey(await hashAsset(pdf)),/^ldh-assets\/v1\/sha256\/[a-f0-9]{64}$/);
});
test('GLB header and declared length',()=>{
  const buf=new ArrayBuffer(20),view=new DataView(buf);
  new Uint8Array(buf).set([103,108,84,70]);
  view.setUint32(4,2,true);view.setUint32(8,20,true);
  assert.equal(identifyFile(buf).kind,'glb');
  view.setUint32(8,21,true);
  assert.throws(()=>identifyFile(buf));
});
test('reject invalid content, hash and missing bindings',()=>{
  assert.throws(()=>identifyFile(new ArrayBuffer(5)));
  assert.throws(()=>assetKey('../test.pdf'));
  assert.throws(()=>createAssetStore(null,null));
});
