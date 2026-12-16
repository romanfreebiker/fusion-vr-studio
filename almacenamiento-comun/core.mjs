// Internal storage primitive for R1 staging. No HTTP routes or public URLs.
// Caller MUST enforce authenticated scope/owner permissions before invoking any method.
// D1 schema must be installed separately, uploads disabled by default.
export const LIMITS=Object.freeze({warn:7000000000,critical:8500000000,hard:9000000000,pdf:12*1024*1024,glb:75*1024*1024});
export function usageLevel(bytes,limit=LIMITS.hard){
  if(!Number.isSafeInteger(bytes)||bytes<0||!Number.isSafeInteger(limit)||limit<0||limit>LIMITS.hard)throw Error('Invalid quota');
  if(bytes>=limit)return 'blocked';
  if(bytes>=LIMITS.critical)return 'critical';
  if(bytes>=LIMITS.warn)return 'warning';
  return 'normal';
}
export function identifyFile(input){
  if(!(input instanceof ArrayBuffer))throw Error('Expected ArrayBuffer');
  const bytes=new Uint8Array(input), length=bytes.length;
  if(length>=6&&bytes[0]===37&&bytes[1]===80&&bytes[2]===68&&bytes[3]===70&&bytes[4]===45){
    if(length>LIMITS.pdf)throw Error('PDF exceeds 12 MiB');
    return {kind:'pdf',mime:'application/pdf',bytes:length};
  }
  if(length>=20&&bytes[0]===103&&bytes[1]===108&&bytes[2]===84&&bytes[3]===70){
    const header=new DataView(input);
    if(header.getUint32(4,true)!==2||header.getUint32(8,true)!==length||length>LIMITS.glb)throw Error('Invalid or oversized GLB');
    return {kind:'glb',mime:'model/gltf-binary',bytes:length};
  }
  throw Error('Unsupported asset');
}
const hex=digest=>Array.from(new Uint8Array(digest),byte=>byte.toString(16).padStart(2,'0')).join('');
export async function hashAsset(input){
  return hex(await crypto.subtle.digest('SHA-256',input));
}
function verifyObject(object,hash,bytes){
  const checksum=object?.checksums?.sha256;
  if(!checksum||hex(checksum)!==hash||object.size!==bytes||object.customMetadata?.sha256!==hash){
    throw Error('Asset unavailable or integrity mismatch');
  }
}
export function assetKey(hash){
  if(typeof hash!=='string'||!/^[a-f0-9]{64}$/.test(hash))throw Error('Invalid hash');
  return 'ldh-assets/v1/sha256/'+hash;
}
const validateRef=({scope,owner,slot,revision,label})=>{
  if(!['ldh','eskala'].includes(scope)||typeof owner!=='string'||!owner.trim()||owner.length>160||
    typeof slot!=='string'||!slot.trim()||slot.length>160||!Number.isSafeInteger(revision)||revision<1||
    typeof label!=='string'||!label.trim()||label.length>160)throw Error('Invalid reference');
};
export function createAssetStore(db,bucket){
  if(!db?.prepare||!bucket?.put||!bucket?.head||!bucket?.get)throw Error('R2 or D1 binding unavailable');
  const read=hash=>db.prepare('SELECT hash,kind,bytes,state FROM ldh_asset_object WHERE hash=?').bind(hash).first();
  async function usage(){
    const row=await db.prepare('SELECT COALESCE(SUM(bytes),0) AS reserved_bytes FROM ldh_asset_object').first();
    const policy=await db.prepare('SELECT max_bytes,uploads_enabled FROM ldh_asset_policy WHERE id=1').first();
    const bytes=Number(row?.reserved_bytes||0);
    const limit=Number(policy?.max_bytes||0);
    return {bytes,limit,uploadsEnabled:policy?.uploads_enabled===1,level:usageLevel(bytes,limit)};
  }
  async function markReady(hash){
    const done=await db.prepare("UPDATE ldh_asset_object SET state='ready' WHERE hash=? AND state='pending'").bind(hash).run();
    if(done.meta.changes!==1&&(await read(hash))?.state!=='ready')throw Error('Reservation state changed');
  }
  async function reconcile(hash){
    // Internal operator action. Untracked objects are never adopted or deleted.
    const key=assetKey(hash);
    const reservation=await read(hash);
    if(!reservation)return {state:'untracked'};
    const object=await bucket.head(key);
    if(!object&&reservation.state==='pending')return {state:'pending',reason:'missing'};
    verifyObject(object,hash,reservation.bytes);
    if(reservation.state==='pending')await markReady(hash);
    return {state:'ready'};
  }
  async function put(input){
    const info=identifyFile(input);
    if(bucket.maxUploadBytes!==undefined&&info.bytes>bucket.maxUploadBytes)throw Error('Asset exceeds storage adapter limit');
    const hash=await hashAsset(input),key=assetKey(hash);
    async function reuse(current){
      if(current?.state!=='ready')throw Error('Asset pending reconciliation; retry after verification');
      if(current.bytes!==info.bytes||current.kind!==info.kind)throw Error('Metadata mismatch');
      verifyObject(await bucket.head(key),hash,info.bytes);
      return {hash,...info,reused:true};
    }
    const current=await read(hash);
    if(current)return reuse(current);
    // D1 trigger checks quota atomically including all in-flight reservations.
    const reserved=await db.prepare("INSERT INTO ldh_asset_object(hash,kind,bytes,state,created_ms) VALUES(?,?,?,'pending',?) ON CONFLICT(hash) DO NOTHING")
      .bind(hash,info.kind,info.bytes,Date.now()).run();
    if(reserved.meta.changes!==1)return reuse(await read(hash));
    // Never release a reservation automatically after ambiguous storage failures:
    // a verified reconciler must handle abandoned reservations and physical objects.
    const stored=await bucket.put(key,input,{
      sha256:hash,
      httpMetadata:{contentType:info.mime},
      customMetadata:{sha256:hash},
      onlyIf:{etagDoesNotMatch:'*'},
    });
    if(!stored)throw Error('Existing R2 object needs reconciliation');
    verifyObject(await bucket.head(key),hash,info.bytes);
    await markReady(hash);
    return {hash,...info,reused:false};
  }
  async function link(ref,hash){
    validateRef(ref);assetKey(hash);
    const {scope,owner,slot,revision,label}=ref;
    // A revision is immutable. A changed file requires a new revision.
    await db.prepare('INSERT INTO ldh_asset_reference(scope,owner,slot,revision,hash,label,created_ms) VALUES(?,?,?,?,?,?,?) ON CONFLICT(scope,owner,slot,revision) DO NOTHING')
      .bind(scope,owner,slot,revision,hash,label,Date.now()).run();
    const saved=await db.prepare('SELECT hash,label FROM ldh_asset_reference WHERE scope=? AND owner=? AND slot=? AND revision=?')
      .bind(scope,owner,slot,revision).first();
    if(saved?.hash!==hash)throw Error('Revision already linked to different content');
    return saved;
  }
  async function getForReference(ref){
    // Authorization is external and mandatory. Do not expose this method directly as a route.
    const {scope,owner,slot,revision}=ref;
    validateRef({...ref,label:'read'});
    const found=await db.prepare("SELECT o.hash,o.bytes,o.kind FROM ldh_asset_reference r JOIN ldh_asset_object o ON o.hash=r.hash WHERE r.scope=? AND r.owner=? AND r.slot=? AND r.revision=? AND o.state='ready'")
      .bind(scope,owner,slot,revision).first();
    if(!found)return null;
    const asset=await bucket.get(assetKey(found.hash));
    try{
      verifyObject(asset,found.hash,found.bytes);
    }catch(error){
      await asset?.body?.cancel().catch(()=>{});
      throw error;
    }
    return {asset,...found};
  }
  return {usage,put,link,getForReference,reconcile};
}
