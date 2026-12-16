import {assetKey,hashAsset} from './core.mjs';

export const DRIVE_PILOT_MAX_BYTES = 4 * 1024 * 1024;
const API = 'https://www.googleapis.com';
const idPattern = /^[A-Za-z0-9_-]+$/;
const hashPattern = /^[a-f0-9]{64}$/;
const fields = 'id,name,size,mimeType,parents,appProperties,sha256Checksum,trashed,driveId';

function keyHash(key){
  const hash = typeof key === 'string' ? key.split('/').at(-1) : '';
  if(!hashPattern.test(hash) || key !== assetKey(hash))throw Error('Invalid asset key');
  return hash;
}

async function verifiedBytes(response,size,hash){
  if(!response.body)throw Error('Drive response has no content');
  const bytes = new Uint8Array(size);
  const reader = response.body.getReader();
  let offset = 0;
  try{
    while(true){
      const {done,value} = await reader.read();
      if(done)break;
      if(offset + value.length > size)throw Error('Drive content exceeds its declared size');
      bytes.set(value,offset);
      offset += value.length;
    }
  }finally{
    await reader.cancel().catch(()=>{});
  }
  if(offset !== size || await hashAsset(bytes.buffer) !== hash)throw Error('Drive content integrity mismatch');
  return bytes;
}

// Private-folder pilot. This internal adapter never shares files or exposes URLs.
// The caller supplies an access token from the trusted process and authorizes references.
export function createDrivePilotBucket({folderId,getAccessToken,fetcher = fetch}){
  if(typeof folderId !== 'string' || !idPattern.test(folderId) || typeof getAccessToken !== 'function'){
    throw Error('A dedicated private Drive folder and access token provider are required');
  }

  async function request(path,params = {},options = {}){
    const token = await getAccessToken();
    if(typeof token !== 'string' || !token.trim())throw Error('Drive access token unavailable');
    const url = new URL(path,API);
    url.search = new URLSearchParams(params);
    const headers = new Headers(options.headers);
    headers.set('Authorization','Bearer ' + token);
    const response = await fetcher(url,{...options,headers,redirect:'error',cache:'no-store'});
    if(!response.ok)throw Error('Drive API returned HTTP ' + response.status);
    return response;
  }

  async function requireOwnerOnly(id){
    const response = await request('/drive/v3/files/' + id + '/permissions',{
      supportsAllDrives:'true',fields:'nextPageToken,permissions(type,role,deleted)',
    });
    const data = await response.json();
    if(data.nextPageToken || data.permissions?.length !== 1 ||
       data.permissions[0].type !== 'user' || data.permissions[0].role !== 'owner' || data.permissions[0].deleted){
      throw Error('Drive pilot requires owner-only permissions');
    }
  }

  async function verifyFolder(){
    const folder = await (await request('/drive/v3/files/' + folderId,{
      supportsAllDrives:'true',fields:'id,mimeType,trashed,driveId,capabilities(canAddChildren)',
    })).json();
    if(folder.id !== folderId || folder.mimeType !== 'application/vnd.google-apps.folder' ||
       folder.trashed || folder.driveId || folder.capabilities?.canAddChildren !== true){
      throw Error('Drive pilot requires a writable private folder in My Drive');
    }
    await requireOwnerOnly(folderId);
  }

  async function find(hash){
    const data = await (await request('/drive/v3/files',{
      spaces:'drive',
      q:`'${folderId}' in parents and name = '${hash}' and trashed = false`,
      pageSize:'2',
      fields:`nextPageToken,files(${fields})`,
    })).json();
    if(!Array.isArray(data.files))throw Error('Invalid Drive inventory response');
    if(data.nextPageToken || data.files.length > 1)throw Error('Duplicate Drive objects require reconciliation');
    return data.files[0] ?? null;
  }

  async function inspect(file,hash){
    if(!file)return null;
    const size = Number(file.size);
    if(typeof file.id !== 'string' || !idPattern.test(file.id) || file.name !== hash ||
       file.trashed || file.driveId || file.parents?.length !== 1 || file.parents[0] !== folderId ||
       file.appProperties?.sha256 !== hash || file.sha256Checksum !== hash ||
       !Number.isSafeInteger(size) || size < 1 || size > DRIVE_PILOT_MAX_BYTES){
      throw Error('Drive metadata integrity mismatch');
    }
    await requireOwnerOnly(file.id);
    return {
      size, checksums:{sha256:Uint8Array.from(hash.match(/../g),part=>parseInt(part,16)).buffer},
      customMetadata:{sha256:hash}, httpMetadata:{contentType:file.mimeType},
    };
  }

  async function head(key){
    const hash = keyHash(key);
    await verifyFolder();
    return inspect(await find(hash),hash);
  }

  async function get(key){
    const hash = keyHash(key);
    await verifyFolder();
    const file = await find(hash);
    const metadata = await inspect(file,hash);
    if(!metadata)return null;
    const media = await request('/drive/v3/files/' + file.id,{alt:'media',supportsAllDrives:'true'});
    const response = new Response(await verifiedBytes(media,metadata.size,hash));
    return {...metadata,body:response.body,arrayBuffer:()=>response.arrayBuffer()};
  }

  async function put(key,input,options){
    const hash = keyHash(key);
    const contentType = options?.httpMetadata?.contentType;
    if(options?.onlyIf?.etagDoesNotMatch !== '*' || options?.sha256 !== hash ||
       !['application/pdf','model/gltf-binary'].includes(contentType)){
      throw Error('Drive pilot requires an immutable SHA-256 write');
    }
    if(!(input instanceof ArrayBuffer) || !input.byteLength || input.byteLength > DRIVE_PILOT_MAX_BYTES ||
       await hashAsset(input) !== hash)throw Error('Invalid or oversized Drive pilot object');
    await verifyFolder();
    // The D1 reservation in createAssetStore is the single-writer gate.
    // After an ambiguous POST error it keeps the row pending, so do not retry here.
    if(await find(hash))return null;
    const boundary = 'ldh-' + crypto.randomUUID();
    const metadata = {name:hash,parents:[folderId],mimeType:contentType,appProperties:{sha256:hash}};
    const body = new Blob([
      `--${boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n`,
      JSON.stringify(metadata),
      `\r\n--${boundary}\r\nContent-Type: ${contentType}\r\n\r\n`,
      input,
      `\r\n--${boundary}--\r\n`,
    ]);
    const result = await request('/upload/drive/v3/files',{
      uploadType:'multipart',supportsAllDrives:'true',fields:'id',
    },{
      method:'POST',headers:{'Content-Type':'multipart/related; boundary=' + boundary},body,
    });
    return result.json();
  }

  async function storageQuota(){
    const result = await (await request('/drive/v3/about',{fields:'storageQuota(limit,usage)'})).json();
    const quota = result.storageQuota;
    if(!/^\d+$/.test(quota?.limit||'') || !/^\d+$/.test(quota?.usage||''))return null;
    const free = BigInt(quota.limit)-BigInt(quota.usage);
    return free > 0n ? free : 0n;
  }

  return {head,get,put,storageQuota,maxUploadBytes:DRIVE_PILOT_MAX_BYTES};
}
