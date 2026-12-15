// ESKALA permission service. Credentials are never stored in public GitHub files.
import tallerCard from './taller-card.js';
import {handlePlanos, publishedDirectionPlans, selectPlanManifest, validPlanIds} from './planos.js';
import {planStorage, PlanStorageFull} from './planos-storage.js';
const origin='https://romanfreebiker.github.io';
const raw='https://raw.githubusercontent.com/romanfreebiker/fusion-vr-studio/main/';
const hash=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s))),b=>b.toString(16).padStart(2,'0')).join('');
const random=()=>Array.from(crypto.getRandomValues(new Uint8Array(32)),b=>b.toString(16).padStart(2,'0')).join('');
const equal=async(a,b)=>{if(!a||!b)return false;const x=await hash(a),y=await hash(b);let d=0;for(let i=0;i<x.length;i++)d|=x.charCodeAt(i)^y.charCodeAt(i);return d===0};
const schema=[
'CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL)',
'CREATE TABLE IF NOT EXISTS shares (id TEXT PRIMARY KEY, designId TEXT NOT NULL, origin TEXT NOT NULL, recipient TEXT, channel TEXT, tokenHash TEXT UNIQUE NOT NULL, createdAt INTEGER NOT NULL, expiresAt INTEGER NOT NULL, revokedAt INTEGER)',
'CREATE INDEX IF NOT EXISTS shares_design ON shares(designId,origin)',
'CREATE TABLE IF NOT EXISTS share_plan_manifests (id TEXT PRIMARY KEY, manifest TEXT NOT NULL)',
'CREATE TABLE IF NOT EXISTS sessions (hash TEXT PRIMARY KEY, expires INTEGER NOT NULL)',
'CREATE TABLE IF NOT EXISTS hidden (designId TEXT PRIMARY KEY, revision TEXT NOT NULL)',
'CREATE TABLE IF NOT EXISTS pending_send (id TEXT PRIMARY KEY, hours REAL NOT NULL, deadline INTEGER NOT NULL)',
'CREATE TABLE IF NOT EXISTS direction_devices (id TEXT PRIMARY KEY, hash TEXT UNIQUE NOT NULL, label TEXT NOT NULL, created INTEGER NOT NULL, approved INTEGER, revoked INTEGER)'
];
const shortToken=()=>btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(12)))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const esc=s=>String(s||'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pages=origin+'/fusion-vr-studio/';
// Versioned preview URL prevents reuse of the previous corporate card.
const cardPath='/card-wa-v3.jpg';
const cardSource=raw+'social/acceso-eskala-wa-v2.jpg?rev=c46bc01534c8';
const cardPublic='https://eskala-permisos.taller-mantenimiento.workers.dev'+cardPath;
const iso=n=>new Date(n).toISOString();
const view=r=>({id:r.id,designId:r.designId,origin:r.origin,recipient:r.recipient,channel:r.channel,createdAt:iso(r.createdAt),expiresAt:iso(r.expiresAt),status:r.revokedAt?'revoked':'active',effectiveStatus:r.revokedAt?'revoked':r.expiresAt<=Date.now()?'expired':'active'});
async function jsonFile(name){const r=await fetch(raw+name+'?t='+Date.now(),{cache:'no-store'});if(!r.ok)throw Error('catalog unavailable');return r.json()}
 // GitHub raw may briefly lag behind the just-saved Central catalog.
 // On a miss, consult the authoritative contents API before rejecting a design.
 // Never grant access based on client-provided catalog metadata.
 async function catalogDesign(id){
   const catalog=await jsonFile('catalogo.json');
   if(!Array.isArray(catalog?.modelos))throw Error('invalid catalog');
   const found=catalog.modelos.find(m=>m.id===id);
   if(found)return found;
   const response=await fetch('https://api.github.com/repos/romanfreebiker/fusion-vr-studio/contents/catalogo.json?ref=main&_='+Date.now(),{
     headers:{'Accept':'application/vnd.github.raw+json','User-Agent':'ESKALA-Permissions','Cache-Control':'no-cache','X-GitHub-Api-Version':'2022-11-28'},
     cache:'no-store'
   });
   if(!response.ok)throw Error('fresh catalog unavailable');
   const fresh=await response.json();
   if(!Array.isArray(fresh?.modelos))throw Error('invalid fresh catalog');
   return fresh.modelos.find(m=>m.id===id)||null;
 }
export default {async fetch(request,env){
 const url=new URL(request.url),path=url.pathname,method=request.method;
 const headers={'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Access-Control-Allow-Origin':origin,'Access-Control-Allow-Headers':'Authorization, Content-Type','Access-Control-Allow-Methods':'GET, POST, OPTIONS','Vary':'Origin'};
 const reply=(data,status=200)=>new Response(JSON.stringify(data),{status,headers});
 if(method==='OPTIONS')return new Response(null,{status:204,headers}); 
 // Public preview is independent of database and credentials. It contains only the
 // approved generic branding; actual viewer access is verified on /open and /verify.
 // Taller: vista previa corporativa genérica, sin revelar identidad, trabajo
 // ni datos de Firestore. El enlace se resuelve en Taller y nunca en shares.
 const workshopToken=/^\/t\/([A-Za-z0-9_-]{16})$/.exec(path);
 if((method==='GET'||method==='HEAD')&&workshopToken){
   const image=esc(url.origin+'/card-taller-v1.jpg');
   const dest=esc(pages+'taller.html?abrir=1#'+workshopToken[1]);
   const canonical=esc(url.origin+path);
   const html='<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="eskala-route" content="taller-short-r196"><meta property="og:title" content="ESKALA · Taller"><meta property="og:description" content="Acceso interno · Visor 3D interactivo · Sin caducidad"><meta property="og:url" content="'+canonical+'"><meta property="og:image" content="'+image+'"><meta property="og:image:secure_url" content="'+image+'"><meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="960"><meta property="og:image:height" content="540"><meta property="og:image:alt" content="ESKALA · Acceso Taller"><meta property="og:type" content="website"><meta property="og:site_name" content="ESKALA Studio"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="ESKALA · Taller"><meta name="twitter:description" content="Acceso interno · Sin caducidad"><meta name="twitter:image" content="'+image+'"><title>ESKALA · Taller</title></head><body style="background:#071225;color:white;font:16px system-ui;text-align:center;padding:30px"><a id="open" style="color:#38bdf8" href="'+dest+'">Abrir visor ESKALA Taller</a><script>location.replace(document.getElementById("open").href)</script></body></html>';
   return new Response(method==='HEAD'?null:html,{headers:{...headers,'Content-Type':'text/html; charset=utf-8','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'"}});
 }
 if((method==='GET'||method==='HEAD')&&path==='/card-taller-v1.jpg'){
   const bytes=Uint8Array.from(atob(tallerCard),c=>c.charCodeAt(0));
   return new Response(method==='HEAD'?null:bytes,{headers:{'Content-Type':'image/jpeg','Content-Length':String(bytes.length),'Cache-Control':'public, max-age=86400','X-Content-Type-Options':'nosniff','Access-Control-Allow-Origin':origin,'Referrer-Policy':'no-referrer'}});
 }
 const publicToken=/^\/(?:[A-Za-z0-9_-]{16}|[A-Za-z0-9_-]{22})$/.test(path);
 if((method==='GET'||method==='HEAD')&&publicToken){
   const image=esc(cardPublic);
   const dest=esc(url.origin+'/open'+path);
   const canonical=esc(url.origin+path);
   const html='<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta property="og:title" content="ESKALA · Visor 3D"><meta property="og:description" content="Acceso temporal al diseño interactivo"><meta property="og:url" content="'+canonical+'"><meta property="og:image" content="'+image+'"><meta property="og:image:secure_url" content="'+image+'"><meta property="og:image:alt" content="ESKALA · Acceso temporal a visor 3D"><meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="960"><meta property="og:image:height" content="540"><meta property="og:type" content="website"><meta property="og:site_name" content="ESKALA"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="ESKALA · Visor 3D"><meta name="twitter:description" content="Acceso temporal al diseño interactivo"><meta name="twitter:image" content="'+image+'"><title>ESKALA · Visor 3D</title></head><body style="background:#151e26;color:white;font:16px system-ui;text-align:center;padding:30px"><a id="open" style="color:#8ee9fd" href="'+dest+'">Abrir visor ESKALA</a><script>location.replace(document.getElementById("open").href)</script></body></html>';
   return new Response(method==='HEAD'?null:html,{headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'"}});
 }
 if((method==='GET'||method==='HEAD')&&(path===cardPath||path==='/card-wa-v2.jpg')){
   try{
     const img=await fetch(cardSource,{method,cf:{cacheTtl:300,cacheEverything:true}});
     if(!img.ok)return new Response(null,{status:503,headers:{'Cache-Control':'no-store'}});
     const imageHeaders={'Content-Type':'image/jpeg','Cache-Control':'public, max-age=300','X-Content-Type-Options':'nosniff'};
     const length=img.headers.get('Content-Length');if(length)imageHeaders['Content-Length']=length;
     return new Response(method==='HEAD'?null:img.body,{headers:imageHeaders});
   }catch{return new Response(null,{status:503,headers:{'Cache-Control':'no-store'}});}
 }

 if(request.headers.get('Origin')&&request.headers.get('Origin')!==origin)return reply({error:'Origen no autorizado'},403);
 try{
 if(!env.DB||!env.ADMIN_SECRET||!env.DIRECTOR_SECRET)return reply({error:'Configuración incompleta'},503);
 if(await equal(env.ADMIN_SECRET,env.DIRECTOR_SECRET))return reply({error:'Claves deben ser diferentes'},503);
 if(path==='/health'&&method==='GET'){await env.DB.prepare('SELECT 1').first();await env.DB.batch(schema.map(s=>env.DB.prepare(s)));const active=await env.DB.prepare("SELECT value FROM settings WHERE key='legacy_imported'").first();return reply({service:'eskala-permisos',version:203,ready:!!active,database:true})}
 await env.DB.batch(schema.map(s=>env.DB.prepare(s)));
 if(method==='GET'&&/^\/open\/(?:[A-Za-z0-9_-]{16}|[A-Za-z0-9_-]{22})$/.test(path)){
 const token=path.slice('/open/'.length),r=await env.DB.prepare('SELECT * FROM shares WHERE tokenHash=? AND revokedAt IS NULL AND expiresAt>?').bind(await hash(token),Date.now()).first();
 const retired=()=>Response.redirect(pages+'retirado.html',302);
 if(!r)return retired();
 const [m,manifest]=await Promise.all([catalogDesign(r.designId),jsonFile('social/shares.json').catch(()=>null)]);
 if(!m)return retired();
 const entry=manifest?.designs?.[r.designId];const short=entry?.shortPath;
 const includesPlans=await env.DB.prepare('SELECT 1 FROM share_plan_manifests WHERE id=?').bind(r.id).first();
 const validPath=!includesPlans&&typeof short==='string'&&/^s\/[a-z2-7]{8}\/$/.test(short);
 const target=new URL(validPath?short:'visor.html',pages);
 if(validPath)target.hash='share='+token;else{target.searchParams.set('modo','presentacion');target.searchParams.set('diseno',r.designId);target.searchParams.set('acceso','invitado');target.searchParams.set('share',token);if(includesPlans)target.searchParams.set('v','206');}
 const image=cardPublic;
 const title=esc('ESKALA · Visor 3D'),dest=esc(target.href);
 const html='<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><meta property="og:title" content="'+title+'"><meta property="og:description" content="Acceso temporal · '+esc(m.nombre||'Diseño interactivo')+'"><meta property="og:image" content="'+esc(image)+'"><meta property="og:image:secure_url" content="'+esc(image)+'"><meta property="og:url" content="'+esc(url.origin+path)+'"><meta property="og:image:type" content="image/jpeg"><meta property="og:image:width" content="960"><meta property="og:image:height" content="540"><meta property="og:type" content="website"><meta property="og:site_name" content="ESKALA Studio"><meta name="twitter:card" content="summary_large_image"><title>'+title+' · ESKALA Studio</title></head><body style="background:#151e26;color:white;font:16px system-ui;text-align:center;padding:30px"><p>Abriendo ESKALA Studio…</p><a id="open" style="color:#8ee9fd" href="'+dest+'">Abrir diseño 3D</a><script>location.replace(document.getElementById("open").href)</script></body></html>';
 return new Response(html,{headers:{...headers,'Content-Type':'text/html; charset=utf-8','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'"}});
 }
 const bearer=(request.headers.get('Authorization')||'').replace(/^Bearer /,'');
 const key=await env.DB.prepare("SELECT value FROM settings WHERE key='direction_hash'").first();
 const bh=bearer?await hash(bearer):'';const session=bh?await env.DB.prepare('SELECT hash FROM sessions WHERE hash=? AND expires>?').bind(bh,Date.now()).first():null;
 const device=bh?await env.DB.prepare('SELECT id FROM direction_devices WHERE hash=? AND approved IS NOT NULL AND revoked IS NULL').bind(bh).first():null;
 const role=session?'central':(device||bearer&&key&&bh===key.value)?'direction':null;
 const directionDesign=async id=>{
   const [distribution,hidden]=await Promise.all([jsonFile('distribucion.json'),
     env.DB.prepare('SELECT revision FROM hidden WHERE designId=?').bind(id).first()]);
   return distribution.modelos.find(m=>m.id===id&&m.status==='active'&&hidden?.revision!==String(m.updated||''));
 };
 const activeShare=async (design,digest)=>env.DB.prepare(
   'SELECT id FROM shares WHERE designId=? AND tokenHash=? AND revokedAt IS NULL AND expiresAt>? AND NOT EXISTS (SELECT 1 FROM pending_send p WHERE p.id=shares.id)'
 ).bind(design,digest,Date.now()).first();
 const guestPlans=async (design,digest)=>{
   const share=await activeShare(design,digest);
   if(!share)return null;
   const stored=await env.DB.prepare('SELECT manifest FROM share_plan_manifests WHERE id=?').bind(share.id).first();
   return {manifest:stored&&JSON.parse(stored.manifest)};
 };
 if(path.startsWith('/planos/')){
   try {
     return await handlePlanos({
       request,openStorage:()=>planStorage(env.DB),role,bearer,digest:bh,reply,headers,catalogDesign,directionDesign,guestPlans
     });
   } catch (error) {
     if(error instanceof PlanStorageFull)return reply({error:error.message},507);
     throw error;
   }
 }
 const body=method==='POST'?await request.json():{};
 if(path==='/direction/device/request'&&method==='POST'){
 const token=String(body.token||'');if(!/^[a-f0-9]{64}$/.test(token))return reply({error:'Solicitud no válida'},400);
 const digest=await hash(token),old=await env.DB.prepare('SELECT id,approved,revoked FROM direction_devices WHERE hash=?').bind(digest).first();
 if(old)return reply({id:old.id,status:old.revoked?'revoked':old.approved?'approved':'pending'});
 const now=Date.now();await env.DB.prepare('DELETE FROM direction_devices WHERE approved IS NULL AND created<?').bind(now-7*86400000).run();
 const count=await env.DB.prepare('SELECT COUNT(*) AS n FROM direction_devices WHERE approved IS NULL AND revoked IS NULL').first();
 if(count.n>=100)return reply({error:'Demasiadas solicitudes pendientes. Contacta con Central.'},429);
 const id=crypto.randomUUID();await env.DB.prepare('INSERT INTO direction_devices VALUES(?,?,?,?,NULL,NULL)').bind(id,digest,String(body.label||'Dispositivo Dirección').slice(0,80),now).run();return reply({id,status:'pending'});
 }
 if(path==='/direction/device/status'&&method==='POST'){
 const token=String(body.token||'');if(!/^[a-f0-9]{64}$/.test(token))return reply({error:'Solicitud no válida'},400);
 const d=await env.DB.prepare('SELECT id,approved,revoked FROM direction_devices WHERE hash=?').bind(await hash(token)).first();return reply({id:d?.id||null,status:!d?'unknown':d.revoked?'revoked':d.approved?'approved':'pending'});
 }
 if(path==='/direction/devices'&&method==='GET'){
 if(role!=='central')return reply({error:'Acceso denegado'},403);
 const d=await env.DB.prepare('SELECT id,label,created,approved,revoked FROM direction_devices ORDER BY created DESC').all();return reply({devices:d.results});
 }
 if(path==='/direction/device/approve'&&method==='POST'){
 if(role!=='central')return reply({error:'Acceso denegado'},403);
 const d=await env.DB.prepare('UPDATE direction_devices SET approved=COALESCE(approved,?) WHERE id=? AND revoked IS NULL').bind(Date.now(),String(body.id||'')).run();return d.meta.changes?reply({ok:true}):reply({error:'Solicitud no disponible'},404);
 }
 if(path==='/direction/device/revoke'&&method==='POST'){
 if(role!=='central')return reply({error:'Acceso denegado'},403);
 const d=await env.DB.prepare('UPDATE direction_devices SET revoked=COALESCE(revoked,?) WHERE id=?').bind(Date.now(),String(body.id||'')).run();return d.meta.changes?reply({ok:true}):reply({error:'Dispositivo no disponible'},404);
 }

 if(path==='/login/github'&&method==='POST'){
 const token=typeof body.token==='string'?body.token:'';
 if(token.length<20||token.length>512)return reply({error:'Conexión GitHub no válida'},403);
 const ghHeaders={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28','User-Agent':'ESKALA-permisos'};
 let userResponse;
 try{userResponse=await fetch('https://api.github.com/user',{headers:ghHeaders,redirect:'manual'});}catch{ return reply({error:'No se pudo conectar con GitHub (identidad)',code:'GH_USER_NETWORK'},503);}
 if(userResponse.status>=300&&userResponse.status<400)return reply({error:'Redirección de identidad GitHub rechazada',code:'GH_USER_REDIRECT'},503);
 if(userResponse.status===401||userResponse.status===403)return reply({error:'GitHub no ha autorizado la sesión'},403);
 if(!userResponse.ok)return reply({error:'GitHub rechazó la consulta de identidad ('+userResponse.status+')',code:'GH_USER_HTTP'},503);
 let user;try{user=await userResponse.json()}catch{return reply({error:'Respuesta de identidad GitHub no válida',code:'GH_USER_JSON'},503)}
 if(String(user.login||'').toLowerCase()!=='romanfreebiker')return reply({error:'Cuenta GitHub no autorizada para Central'},403);
 let repoResponse;
 try{repoResponse=await fetch('https://api.github.com/repos/romanfreebiker/fusion-vr-studio',{headers:ghHeaders,redirect:'manual'});}catch{return reply({error:'No se pudo conectar con GitHub (repositorio)',code:'GH_REPO_NETWORK'},503)}
 if(repoResponse.status>=300&&repoResponse.status<400)return reply({error:'Redirección de repositorio GitHub rechazada',code:'GH_REPO_REDIRECT'},503);
 if(!repoResponse.ok)return reply({error:'No se pudo comprobar el permiso del repositorio'},[401,403,404].includes(repoResponse.status)?403:503);
 let repo;try{repo=await repoResponse.json()}catch{return reply({error:'Respuesta de repositorio GitHub no válida',code:'GH_REPO_JSON'},503)}
 if(String(repo.full_name||'').toLowerCase()!=='romanfreebiker/fusion-vr-studio'||!(repo.permissions?.admin||repo.permissions?.push))return reply({error:'GitHub no concede permisos de escritura para Central'},403);
 const sessionToken=random(),expiresAt=Date.now()+15*60000;
 try{await env.DB.prepare('INSERT INTO sessions VALUES(?,?)').bind(await hash(sessionToken),expiresAt).run()}catch{return reply({error:'No se pudo registrar la sesión de Central',code:'CENTRAL_SESSION_WRITE'},503)}
 return reply({token:sessionToken,expiresAt});
 }
 if(path==='/login'&&method==='POST'){
 if(!await equal(String(body.password||''),env.ADMIN_SECRET))return reply({error:'Clave incorrecta'},403);
 const token=random();await env.DB.prepare('INSERT INTO sessions VALUES(?,?)').bind(await hash(token),Date.now()+30*86400000).run();return reply({token});
 }
 if(path==='/direction/rotate'&&method==='POST'){
 if(role!=='central')return reply({error:'Acceso denegado'},403);
 const token=random();await env.DB.prepare("INSERT INTO settings(key,value) VALUES('direction_hash',?) ON CONFLICT(key) DO UPDATE SET value=excluded.value").bind(await hash(token)).run();return reply({token});
 }
 if(path==='/direction/revoke'&&method==='POST'){if(role!=='central')return reply({error:'Acceso denegado'},403);await env.DB.prepare("DELETE FROM settings WHERE key='direction_hash'").run();return reply({ok:true})}
 if(path==='/direction/list'&&method==='GET'){
 if(role!=='direction'&&role!=='central')return reply({error:'Enlace de Dirección no autorizado'},403);
 const [d,c,h]=await Promise.all([jsonFile('distribucion.json'),jsonFile('catalogo.json'),env.DB.prepare('SELECT * FROM hidden').all()]);
 return reply({modelos:d.modelos.filter(m=>m.status==='active'&&c.modelos.some(x=>x.id===m.id)&&!h.results.some(x=>x.designId===m.id&&x.revision===String(m.updated||'')))});
 }
 if(path==='/direction/hide'&&method==='POST'){
 if(role!=='direction')return reply({error:'Acceso denegado'},403);
 const d=await jsonFile('distribucion.json'),m=d.modelos.find(x=>x.id===body.designId);if(!m)return reply({error:'Diseño inexistente'},404);
 await env.DB.prepare('INSERT INTO hidden VALUES(?,?) ON CONFLICT(designId) DO UPDATE SET revision=excluded.revision').bind(m.id,String(m.updated||'')).run();return reply({ok:true});
 }
 if(path==='/session'&&method==='GET')return role?reply({role}):reply({error:'Acceso denegado'},403);
 if(path==='/initialize'&&method==='POST'){
 if(role!=='central')return reply({error:'Acceso denegado'},403);
 const marker=await env.DB.prepare("SELECT value FROM settings WHERE key='legacy_imported'").first();if(marker)return reply({imported:true});
 const legacy=await jsonFile('terceros.json');
 if(!Array.isArray(legacy.accesses))throw Error('invalid legacy registry');
 const statements=legacy.accesses.filter(a=>a.id&&a.designId&&/^[a-f0-9]{64}$/.test(a.tokenHash)&&Number.isFinite(Date.parse(a.expiresAt))&&Number.isFinite(Date.parse(a.createdAt))).map(a=>env.DB.prepare('INSERT OR IGNORE INTO shares VALUES(?,?,?,?,?,?,?,?,?)').bind(a.id,a.designId,a.origin==='direction'?'direction':'central',String(a.recipient||''),String(a.channel||'link'),a.tokenHash,Date.parse(a.createdAt),Date.parse(a.expiresAt),a.status==='revoked'?Date.parse(a.revokedAt)||Date.now():null));
 statements.push(env.DB.prepare("INSERT OR IGNORE INTO settings VALUES('legacy_imported','1')"));await env.DB.batch(statements);return reply({imported:true});
 }
 const initialized=await env.DB.prepare("SELECT value FROM settings WHERE key='legacy_imported'").first();if(!initialized)return reply({error:'Migración pendiente'},503);
 if(path==='/verify'&&method==='POST'){
 if(typeof body.token!=='string'||body.token.length>128)return reply({valid:false});
 const design=String(body.designId||'');
 const r=await activeShare(design,await hash(body.token));
 return reply({valid:!!r&&!!(await catalogDesign(design))});
 }
 if(!role)return reply({error:'Acceso denegado'},403);
 if(path==='/shares/list'&&method==='POST'){
 const id=String(body.designId||'');
 if(role==='direction'){const d=await jsonFile('distribucion.json');const h=await env.DB.prepare('SELECT revision FROM hidden WHERE designId=?').bind(id).first();if(!id||!d.modelos.some(m=>m.id===id&&m.status==='active'&&(!h||h.revision!==String(m.updated||''))))return reply({error:'Diseño no autorizado'},403);}
 const result=await env.DB.prepare('SELECT * FROM shares WHERE (? = \'\' OR designId=?) AND NOT EXISTS (SELECT 1 FROM pending_send p WHERE p.id=shares.id) ORDER BY createdAt DESC').bind(id,id).all();return reply({accesses:result.results.map(r=>role==='direction'&&r.origin==='central'?{...view(r),recipient:'Acceso de Central'}:view(r))});
 }
 if(path==='/shares/create'&&method==='POST'){
 const designId=String(body.designId||''),hours=Number(body.hours);
 if(!designId||!Number.isFinite(hours)||hours<1||hours>720)return reply({error:'Datos no válidos'},400);
 const model=await catalogDesign(designId);
 if(!model)return reply({error:'Diseño no disponible'},404);
 const direction=role==='direction'?await directionDesign(designId):null;
 if(role==='direction'&&!direction)return reply({error:'Diseño no autorizado'},403);
 let planManifest;
 if(body.planSelection!==undefined){
   const selection=body.planSelection;
   if(!selection||!validPlanIds(selection.ids))return reply({error:'Selección de planos no válida'},400);
   if(selection.ids.length){
     const storage=await planStorage(env.DB);
     const source=direction?await publishedDirectionPlans(storage,designId,direction.planPublication)
       :(await storage.get(designId+'/draft.json'))?.json();
     planManifest=selectPlanManifest(source,model,selection);
     if(!planManifest)return reply({error:'Los planos disponibles cambiaron. Vuelve a abrir la selección.'},409);
   }
 }
 const token=shortToken(),now=Date.now(),id=crypto.randomUUID(),recipient=String(body.recipient||'').slice(0,80),channel=String(body.channel||'link').slice(0,20);
 const draft=body.pending===true;
 const row={id,designId,origin:role,recipient,channel,createdAt:now,expiresAt:now+(draft?24:hours)*3600000,revokedAt:null};
 const insert=env.DB.prepare('INSERT INTO shares VALUES(?,?,?,?,?,?,?,?,NULL)').bind(id,designId,role,recipient,channel,await hash(token),now,row.expiresAt);
 const statements=[insert];
 if(draft)statements.push(env.DB.prepare('INSERT INTO pending_send VALUES(?,?,?)').bind(id,hours,row.expiresAt));
 if(planManifest)statements.push(env.DB.prepare('INSERT INTO share_plan_manifests VALUES(?,?)').bind(id,JSON.stringify(planManifest)));
 await env.DB.batch(statements);
 return reply({access:view(row),pending:draft,token,shortUrl:url.origin+'/'+token});
 }
 if(path==='/shares/confirm'&&method==='POST'){
 const id=String(body.id||''),now=Date.now();
 const result=await env.DB.batch([
 env.DB.prepare("UPDATE shares SET createdAt=?,expiresAt=?+(SELECT hours*3600000 FROM pending_send WHERE id=shares.id) WHERE id=? AND revokedAt IS NULL AND (?='central' OR origin='direction') AND EXISTS(SELECT 1 FROM pending_send WHERE id=shares.id AND deadline>?)").bind(now,now,id,role,now),
 env.DB.prepare("DELETE FROM pending_send WHERE id=? AND deadline>? AND EXISTS(SELECT 1 FROM shares WHERE id=pending_send.id AND revokedAt IS NULL AND createdAt=? AND (?='central' OR origin='direction'))").bind(id,now,now,role)
 ]);
 if(!result[0].meta.changes){const existing=await env.DB.prepare("SELECT id FROM shares WHERE id=? AND revokedAt IS NULL AND expiresAt>? AND (?='central' OR origin='direction') AND NOT EXISTS(SELECT 1 FROM pending_send WHERE id=shares.id)").bind(id,now,role).first();if(!existing)return reply({error:'Envío pendiente caducado o no autorizado'},409)}
 return reply({ok:true});
 }
 if(path==='/shares/revoke'&&method==='POST'){
 const result=await env.DB.prepare("UPDATE shares SET revokedAt=COALESCE(revokedAt,?) WHERE id=? AND (?='central' OR origin='direction')").bind(Date.now(),String(body.id||''),role).run();return result.meta.changes?reply({ok:true}):reply({error:'Acceso inexistente o no autorizado'},404);
 }
 return reply({error:'Ruta no disponible'},404);
 }catch(e){console.error('ESKALA permission operation failed',e?.name);return reply({error:'Servicio de permisos no disponible'},503)}
}};
