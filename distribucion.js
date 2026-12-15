/* Distribución sincronizada por GitHub. No constituye control de acceso a archivos públicos. */
(()=>{
 const repo='romanfreebiker/fusion-vr-studio',api='https://api.github.com/repos/'+repo;
 const path='distribucion.json', thirdPath='terceros.json', branch='main';
 const readHeaders={'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'};
 const refreshInterval=20000;
 const raw='https://raw.githubusercontent.com/'+repo+'/'+branch+'/';

 const service='https://eskala-permisos.taller-mantenimiento.workers.dev';
 const publicShareOrigin='https://eskala.roman62.workers.dev';
 const centralKey='eskala-permissions-central-v162',directionKey='eskala-permissions-direction-v162',liveKey='eskala-permissions-live-v162';
 const get=k=>{try{return localStorage.getItem(k)||''}catch{return ''}};
 const put=(k,v)=>{try{localStorage.setItem(k,v)}catch{}};
 const fragment=new URLSearchParams(location.hash.slice(1)),incoming=fragment.get('direccion');
 if(incoming&&/^[a-f0-9]{64}$/.test(incoming)){put(directionKey,incoming);fragment.delete('direccion');history.replaceState(null,'',location.pathname+location.search+(fragment.size?'#'+fragment:''))}
 let linkedCentral=null,linkPending=null,linkFailure=null;
 function centralBearer(){const gh=adminToken?.();return linkedCentral&&gh===linkedCentral.github&&Date.now()<linkedCentral.expiresAt?linkedCentral.token:get(centralKey)}
 async function permission(path,body,role){
   const token=role==='central'?centralBearer():role==='direction'?get(directionKey):'';
   const headers={};if(body!==undefined)headers['Content-Type']='application/json';if(token)headers.Authorization='Bearer '+token;
   const res=await fetch(service+path,{method:body===undefined?'GET':'POST',headers,body:body===undefined?undefined:JSON.stringify(body),cache:'no-store',credentials:'omit'});
   const data=await res.json();if(!res.ok){const e=Error(data.error||'Servicio de permisos no disponible');e.status=res.status;e.code=data.code;throw e}return data;
 }
 let livePromise;
 async function permissionsLive(){
   if(get(liveKey)==='1')return true;
   if(!livePromise)livePromise=permission('/health').then(h=>{if(h.ready)put(liveKey,'1');return !!h.ready}).catch(()=>false).finally(()=>livePromise=null);
   return livePromise;
 }
 function askCentralPassword(){
   return new Promise(resolve=>{const d=document.createElement('dialog');d.style.cssText='background:#182436;color:white;border:1px solid #52749a;border-radius:12px;padding:24px;max-width:90vw';const f=document.createElement('form');f.method='dialog';const title=document.createElement('h3');title.textContent='Autorizar Central · ESKALA';const input=document.createElement('input');input.type='password';input.autocomplete='current-password';input.placeholder='Clave ADMIN_SECRET';input.required=true;const ok=document.createElement('button');ok.textContent='Autorizar';ok.value='ok';const cancel=document.createElement('button');cancel.textContent='Cancelar';cancel.value='cancel';cancel.formNoValidate=true;f.append(title,input,ok,cancel);d.append(f);document.body.append(d);d.addEventListener('close',()=>{const v=d.returnValue==='ok'?input.value:null;input.value='';d.remove();resolve(v)},{once:true});d.showModal();input.focus()});
 }
 async function ensureCentral(interactive=false){
   if(centralBearer()){try{if((await permission('/session',undefined,'central')).role==='central')return}catch(e){if(e.status!==403)throw e;linkedCentral=null;put(centralKey,'')}}
   const github=adminToken?.();
   if(github){
     if(!interactive&&linkFailure?.github===github&&Date.now()<linkFailure.until)throw linkFailure.error;
     if(!linkPending){linkPending=(async()=>{const health=await permission('/health');if(Number(health.version)<175)throw Error('El servidor de permisos necesita la actualización R175.');const result=await permission('/login/github',{token:github});if(!result.token||!Number.isFinite(result.expiresAt))throw Error('Sesión de Central no válida');linkedCentral={github,token:result.token,expiresAt:result.expiresAt};linkFailure=null;})().catch(error=>{linkFailure={github,error,until:Date.now()+120000};throw error}).finally(()=>{linkPending=null})}
     try{await linkPending;return}catch(e){if(!interactive)throw e;if(e.status!==403&&!e.message.includes('R175'))throw e}
   }
   if(!interactive)throw Error('Conecta GitHub para consultar los accesos de Central.');
   const password=await askCentralPassword();if(!password)throw Error('Autorización cancelada');const result=await permission('/login',{password});put(centralKey,result.token);
 }
 async function centralLogin(){return ensureCentral(true)}
 function directionUrl(token){const u=new URL('direccion.html',location.href);u.searchParams.set('v','179');u.hash='direccion='+token;return u.href}
 async function savedDirectionLink(){await ensureCentral(false);const token=get(directionKey);if(!/^[a-f0-9]{64}$/.test(token))throw Error('No hay enlace privado guardado en este navegador. Recupera el enlace original o configura uno nuevo expresamente.');try{const result=await permission('/session',undefined,'direction');if(result.role!=='direction')throw Object.assign(Error('Enlace privado no válido'),{status:403});}catch(e){if(e.status===403){put(directionKey,'');throw Error('El enlace privado guardado ya no está autorizado. Recupera el vigente o configura uno nuevo.')}throw e}return directionUrl(token)}
 async function newDirectionLink(){await centralLogin();const result=await permission('/direction/rotate',{},'central');if(!/^[a-f0-9]{64}$/.test(result.token))throw Error('El servidor no devolvió un enlace válido');put(directionKey,result.token);return directionUrl(result.token)}
 async function activatePermissions(){await centralLogin();await permission('/initialize',{},'central');put(liveKey,'1');return true}
 async function revokeDirectionLink(){await centralLogin();const result=await permission('/direction/revoke',{},'central');put(directionKey,'');return result}

 const deviceKey='eskala-direction-device-r180';
 async function directionDeviceRequest(label){let token=get(deviceKey);if(!/^[a-f0-9]{64}$/.test(token)){token=Array.from(crypto.getRandomValues(new Uint8Array(32)),b=>b.toString(16).padStart(2,'0')).join('');put(deviceKey,token);if(get(deviceKey)!==token)throw Error('Activa el almacenamiento del navegador para solicitar acceso.')}return permission('/direction/device/request',{token,label});}
 async function directionDeviceStatus(){const token=get(deviceKey);if(!token)return {status:'unknown'};const result=await permission('/direction/device/status',{token});if(result.status==='approved')put(directionKey,token);if(result.status==='revoked'&&get(directionKey)===token)put(directionKey,'');return result}
 async function directionDevices(){await ensureCentral(false);return (await permission('/direction/devices',undefined,'central')).devices}
 async function directionDeviceAction(id,action){await ensureCentral(false);if(!['approve','revoke'].includes(action))throw Error('Acción inválida');return permission('/direction/device/'+action,{id},'central')}
 async function deviceServiceReady(){return Number((await permission('/health')).version)>=180}
 const snapshots=new Map(), pending=new Map();
 let adminToken=()=>null;
 const safe=m=>({id:m.id,nombre:m.nombre||'Diseño',descripcion:m.descripcion||'',categoria:m.categoria||'',archivo:m.archivo,miniatura:m.miniatura||''});
 const decode=s=>JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\s/g,'')),c=>c.charCodeAt(0))));
 const encode=o=>{const bytes=new TextEncoder().encode(JSON.stringify(o,null,2)+'\n');let s='';for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192));return btoa(s)};
 async function request(url,options={}){const r=await fetch(url,{cache:'no-store',...options});if(!r.ok){const e=Error('GitHub '+r.status);e.status=r.status;throw e}return r.json()}
 async function publicRead(file,force=false){
   const now=Date.now(),snapshot=snapshots.get(file);
   if(!force&&snapshot&&now-snapshot.at<12000)return snapshot.data;
   const pendingKey=(force?'fresh:':'')+file;
   if(pending.has(pendingKey))return pending.get(pendingKey);
   const task=(async()=>{
     let data;
     const token=adminToken?.();
     if(force||token){
       try{
         const headers=token?{...readHeaders,Authorization:'Bearer '+token}:readHeaders;
         const result=await request(api+'/contents/'+file+'?ref='+branch+'&_='+now,{headers});
         data=decode(result.content);
       }catch(error){
         console.warn('ESKALA: lectura API no disponible; se usa lectura pública directa.',error);
       }
     }
     if(!data){
       try{data=await request(raw+file+'?revision='+now)}
       catch{
         const result=await request(api+'/contents/'+file+'?ref='+branch+'&_='+now,{headers:readHeaders});
         data=decode(result.content);
       }
     }
     if(!Array.isArray(data?.modelos))throw Error('Catálogo no válido: '+file);
     snapshots.set(file,{at:now,data});
     return data;
   })();
   pending.set(pendingKey,task);
   try{return await task}finally{pending.delete(pendingKey)}
 }
 async function readForWrite(token){
   const f=await request(api+'/contents/'+path+'?ref='+branch+'&_='+Date.now(),{headers:{...readHeaders,Authorization:'Bearer '+token}});
   const data=decode(f.content);
   if(!Array.isArray(data?.modelos))throw Error('Catálogo de distribución no válido');
   return {sha:f.sha,data};
 }
 async function readThird(force=false){
   const now=Date.now(),key='third:'+thirdPath,snapshot=snapshots.get(key);
   if(!force&&snapshot&&now-snapshot.at<5000)return snapshot.data;
   let data;
   const token=adminToken?.();
   if(token){
     try{
       const result=await request(api+'/contents/'+thirdPath+'?ref='+branch+'&_='+now,{headers:{...readHeaders,Authorization:'Bearer '+token}});
       data=decode(result.content);
     }catch(error){
       console.warn('ESKALA: lectura autenticada de terceros no disponible; se usa lectura pública.',error);
     }
   }
   if(!data){
     try{data=await request(raw+thirdPath+'?revision='+now)}
     catch{
       const result=await request(api+'/contents/'+thirdPath+'?ref='+branch+'&_='+now,{headers:readHeaders});
       data=decode(result.content);
     }
   }
   if(data?.version!==1||!Array.isArray(data?.accesses))throw Error('Registro de accesos a terceros no válido');
   snapshots.set(key,{at:now,data});
   return data;
 }
 async function readThirdForWrite(token){
   const f=await request(api+'/contents/'+thirdPath+'?ref='+branch+'&_='+Date.now(),{headers:{...readHeaders,Authorization:'Bearer '+token}});
   const data=decode(f.content);
   if(data?.version!==1||!Array.isArray(data?.accesses))throw Error('Registro de accesos a terceros no válido');
   return {sha:f.sha,data};
 }
 async function writeThird(change){
   const token=adminToken();
   if(!token)throw Error('Conecta GitHub en la central para gestionar accesos a terceros.');
   for(let i=0;i<3;i++){
     const {sha,data}=await readThirdForWrite(token);
     change(data);
     data.updated=new Date().toISOString();
     try{
       await request(api+'/contents/'+thirdPath,{method:'PUT',headers:{...readHeaders,Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({sha,branch,message:'Actualizar accesos ESKALA a terceros',content:encode(data)})});
       snapshots.set('third:'+thirdPath,{at:Date.now(),data:JSON.parse(JSON.stringify(data))});
       return data;
     }catch(e){if(e.status!==409||i===2)throw e}
   }
 }
 async function published(force){
   const [distribution,catalog]=await Promise.all([publicRead(path,force),publicRead('catalogo.json',force)]);
   const present=new Set(catalog.modelos.map(model=>model.id));
   return distribution.modelos.filter(model=>present.has(model.id));
 }
 async function catalogModel(id,force=false){
   const catalog=await publicRead('catalogo.json',force);
   return catalog.modelos.find(model=>model.id===id)||null;
 }
 function shareVersion(model){return String(model&&(model.fecha||model.updated)||'')}
 function configureAdmin(getToken){adminToken=getToken}
 function configureStoredAdmin(){
   const auth=window.EskalaGitHub;
   if(!auth)return;
   adminToken=auth.token;
   const refresh=()=>auth.restore().catch(()=>{});
   refresh();
   window.addEventListener('focus',refresh);
 }
 function maskContact(value){
   const raw=String(value||'').trim().slice(0,120);
   if(!raw)return '';
   if(raw.includes('@')){
     const [left,domain='']=raw.split('@');
     return (left?left[0]:'')+'***@'+domain;
   }
   const digits=raw.replace(/\D/g,'');
   if(digits.length>=6)return '••• '+digits.slice(-4);
   return raw;
 }
 async function tokenHash(token){
   const bytes=new TextEncoder().encode(String(token||''));
   const digest=await crypto.subtle.digest('SHA-256',bytes);
   return Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,'0')).join('');
 }
 function randomToken(){
   // 48 bits aleatorios: compacto para accesos temporales y suficientemente robusto.
   const bytes=crypto.getRandomValues(new Uint8Array(6));
   let s='';for(const b of bytes)s+=String.fromCharCode(b);
   return btoa(s).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
 }
 function shortenExternal(longUrl){
   return new Promise((resolve,reject)=>{
     const callback='eskalaShort_'+Date.now().toString(36)+'_'+Math.random().toString(36).slice(2,7);
     const script=document.createElement('script');
     const timer=setTimeout(()=>finish(null,Error('El acortador no respondió.')),9000);
     function finish(value,error){
       clearTimeout(timer);
       try{delete window[callback]}catch{}
       script.remove();
       if(error)reject(error);else resolve(value);
     }
     window[callback]=data=>{
       const short=data&&typeof data.shorturl==='string'?data.shorturl:'';
       if(/^https:\/\/is\.gd\/[A-Za-z0-9_]{5,30}$/.test(short))finish(short);
       else finish(null,Error(data?.errormessage||'No se pudo crear el enlace corto.'));
     };
     script.onerror=()=>finish(null,Error('No se pudo conectar con el acortador.'));
     script.src='https://is.gd/create.php?format=json&callback='+encodeURIComponent(callback)+'&url='+encodeURIComponent(longUrl);
     document.head.append(script);
   });
 }
 async function shareBase(id){
   const [model,manifest]=await Promise.all([
     catalogModel(id,true),
     fetch(new URL('social/shares.json',location.href),{cache:'no-store'}).then(response=>response.ok?response.json():null).catch(()=>null)
   ]);
   if(!model)throw Error('Este diseño ya no está disponible para compartir.');
   const entry=manifest?.version===1&&manifest.designs?.[id];
   if(!entry||entry.updated!==shareVersion(model))throw Error('La tarjeta ESKALA de este diseño aún no está publicada.');
   let base=null;
   if(typeof entry.shortPath==='string'&&/^s\/[a-z2-7]{8}\/$/.test(entry.shortPath))base=new URL(entry.shortPath,location.href);
   if(!base){
     const prefix='p/'+id.split('-').at(-1)+'/';
     if(typeof entry.path==='string'&&entry.path.startsWith(prefix)&&/^[a-f0-9]{12}\/$/.test(entry.path.slice(prefix.length)))base=new URL(entry.path,location.href);
   }
   if(!base)throw Error('No se encuentra el enlace ESKALA publicado.');
   const shortUrl=typeof entry.shortUrl==='string'&&/^https:\/\/is\.gd\/[A-Za-z0-9_]{5,30}$/.test(entry.shortUrl)?entry.shortUrl:'';
   return {base,shortUrl};
 }
 function thirdPartyState(row,now=Date.now()){
   if(!row)return 'expired';
   if(row.status==='revoked')return 'revoked';
   const expiry=Date.parse(row.expiresAt||'');
   if(Number.isFinite(expiry)&&expiry<=now)return 'expired';
   return 'active';
 }
 function thirdPartyRemaining(row,now=Date.now()){
   if(thirdPartyState(row,now)!=='active')return '';
   const expiry=Date.parse(row.expiresAt||'');
   if(!Number.isFinite(expiry))return '';
   const ms=Math.max(0,expiry-now),minutes=Math.ceil(ms/60000);
   if(minutes<60)return minutes+' min';
   const hours=Math.floor(minutes/60),mins=minutes%60;
   if(hours<24)return hours+' h'+(mins?' '+mins+' min':'');
   const days=Math.floor(hours/24),rest=hours%24;
   return days+' d'+(rest?' '+rest+' h':'');
 }
 async function listThirdParty(designId,force=false,scope='all'){
   if(await permissionsLive()){const role=scope==='direction'?'direction':'central';if(role==='central')await ensureCentral(false);let data;try{data=await permission('/shares/list',{designId},role)}catch(e){if(role==='central'&&e.status===403)throw Error('Sesión de Central no válida. Pulsa Autorizar Central.');throw e}return data.accesses.filter(a=>a.effectiveStatus==='active'&&(scope!=='direction'||a.origin==='direction')).map(a=>({...a,remaining:thirdPartyRemaining(a)}));}
   const data=await readThird(force),now=Date.now();
   return data.accesses
     .filter(a=>a&&a.designId===designId&&thirdPartyState(a,now)==='active')
     .filter(a=>scope==='direction'?a.origin==='direction':true)
     .map(a=>({...a,effectiveStatus:'active',remaining:thirdPartyRemaining(a,now)}))
     .sort((a,b)=>String(b.createdAt||'').localeCompare(String(a.createdAt||'')));
 }
 async function thirdPartySettings(force=false){
   const data=await readThird(force);
   const hours=Number(data.defaultTtlHours);
   return {defaultTtlHours:Number.isFinite(hours)&&hours>0?hours:24};
 }
 async function setThirdPartyTtlHours(hours){
   const value=Math.max(1,Math.min(24*30,Math.round(Number(hours)||24)));
   await writeThird(data=>{data.defaultTtlHours=value});
   return value;
 }
 function automaticRecipient(channel){
   const now=new Date();
   const date=now.toLocaleDateString('es-ES',{day:'2-digit',month:'2-digit',year:'numeric'});
   const time=now.toLocaleTimeString('es-ES',{hour:'2-digit',minute:'2-digit'});
   const label=channel==='whatsapp'?'WhatsApp':channel==='email'?'Correo':'Enlace';
   return label+' · '+date+' '+time;
 }
 async function createThirdPartyAccess(designId,recipient='',contact='',channel='link',ttlHours=24,origin='central',pendingSend=false,planSelection){
   if(await permissionsLive()){
     const role=origin==='direction'?'direction':'central';if(role==='central')await centralLogin();
     const health=await permission('/health');if(Number(health.version)<(planSelection?.ids.length?203:pendingSend?165:164))throw Error('El servicio de enlaces cortos todavía se está actualizando. Actualiza ESKALA e inténtalo de nuevo.');
     const data=await permission('/shares/create',{designId,recipient:recipient||automaticRecipient(channel),channel,hours:ttlHours,pending:pendingSend,planSelection},role);
     if(typeof data.shortUrl!=='string'||!data.shortUrl.startsWith(service+'/')||!/^https:\/\/eskala-permisos\.taller-mantenimiento\.workers\.dev\/(?:[A-Za-z0-9_-]{16}|[A-Za-z0-9_-]{22})$/.test(data.shortUrl))throw Error('El servidor no ha devuelto un enlace corto válido.');
     if(pendingSend&&!data.pending)throw Error('El servidor no ha confirmado la preparación del envío.');
     return {access:data.access,url:publicShareOrigin+new URL(data.shortUrl).pathname};
   }
   if(planSelection?.ids.length)throw Error('El servicio de planos para terceros no está disponible.');
   if(pendingSend)throw Error('El servicio de confirmación de envíos no está disponible.');
   if(origin==='direction'&&!adminToken())throw Error('El servicio de autorización de Dirección todavía no está configurado.');
   const clean=String(recipient||automaticRecipient(channel)).trim().slice(0,80);
   const published=await shareBase(designId);
   const base=published.base;
   const secret=randomToken(),hash=await tokenHash(secret),nowMs=Date.now(),now=new Date(nowMs).toISOString();
   base.searchParams.set('share',secret);
   const longUrl=base.href;
   // Cada acceso recibe su propio is.gd corto, como en las versiones que
   // mostraban correctamente la miniatura en WhatsApp. El token queda oculto
   // en el destino del acortador y la pagina ESKALA conserva sus metadatos OG.
   let shareUrl;
   try{shareUrl=await shortenExternal(longUrl)}
   catch(error){throw Error('No se pudo crear el enlace corto de ESKALA. Vuelve a intentarlo.')}
   const hours=Math.max(1,Math.min(24*30,Number(ttlHours)||24));
   const access={id:'acc_'+nowMs.toString(36)+'_'+Math.random().toString(36).slice(2,8),designId,recipient:clean,contact:maskContact(contact),channel,origin:origin==='direction'?'direction':'central',tokenHash:hash,status:'active',createdAt:now,updatedAt:now,expiresAt:new Date(nowMs+hours*3600000).toISOString()};
   if(channel==='preapproved'){access.preapproved=true;access.shareUrl=shareUrl;}
   await writeThird(data=>data.accesses.push(access));
   return {access:{...access,effectiveStatus:'active',remaining:thirdPartyRemaining(access)},url:shareUrl};
 }
 async function setThirdPartyStatus(accessId,status){
   if(!['active','revoked'].includes(status))throw Error('Estado de acceso no válido');
   let updated=null;
   await writeThird(data=>{
     const row=data.accesses.find(a=>a.id===accessId);
     if(!row)throw Error('Ese acceso ya no existe.');
     row.status=status;row.updatedAt=new Date().toISOString();
     if(status==='revoked')row.revokedAt=row.updatedAt;else delete row.revokedAt;
     updated={...row};
   });
   return updated;
 }
 async function deleteThirdPartyAccess(accessId){
   await writeThird(data=>{
     const i=data.accesses.findIndex(a=>a.id===accessId);
     if(i<0)throw Error('Ese acceso ya no existe.');
     data.accesses.splice(i,1);
   });
 }
 async function deactivateThirdPartyAccess(accessId,actor='central'){
   if(await permissionsLive()){if(actor==='central')await centralLogin();return permission('/shares/revoke',{id:accessId},actor==='direction'?'direction':'central');}
   if(actor!=='direction')return deleteThirdPartyAccess(accessId);
   await writeThird(data=>{
     const i=data.accesses.findIndex(a=>a.id===accessId);
     if(i<0)throw Error('Ese acceso ya no existe.');
     if(data.accesses[i].origin!=='direction')throw Error('Dirección solo puede desactivar accesos creados desde Dirección.');
     data.accesses.splice(i,1);
   });
 }
 async function verifyThirdParty(designId,secret,force=false){
   if(!secret)return null;
   // Modern links must always be checked by the live permission service.
   // A failed health probe on a new browser must not make a valid modern
   // link appear revoked by looking in the legacy GitHub registry.
   if(/^(?:[A-Za-z0-9_-]{16}|[A-Za-z0-9_-]{22})$/.test(secret)){
     const result=await permission('/verify',{designId,token:secret});
     if(typeof result.valid!=='boolean')throw Error('Respuesta de permisos no válida. Vuelve a intentarlo.');
     return result.valid?{designId}:null;
   }
   if(await permissionsLive())return (await permission('/verify',{designId,token:secret})).valid?{designId}:null;
   const hash=await tokenHash(secret),data=await readThird(force),now=Date.now();
   return data.accesses.find(a=>a.designId===designId&&a.tokenHash===hash&&thirdPartyState(a,now)==='active')||null;
 }
 async function write(change){const token=adminToken();if(!token)throw Error('Conecta tu cuenta de GitHub en Configuración para gestionar la distribución.');
   for(let i=0;i<3;i++){const {sha,data}=await readForWrite(token);change(data.modelos);try{await request(api+'/contents/'+path,{method:'PUT',headers:{...readHeaders,Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({sha,branch,message:'Actualizar distribución de diseños',content:encode(data)})});snapshots.delete(path);return}catch(e){if(e.status!==409||i===2)throw e}}
 }
 const hiddenKey='fusion-direction-hidden-v2';
 function hidden(){try{return JSON.parse(localStorage.getItem(hiddenKey)||'{}')}catch{return {}}}
 function clearHidden(){try{localStorage.removeItem(hiddenKey)}catch{}}
 function clearHiddenDesign(id){
   try{
     const h=hidden();
     if(Object.prototype.hasOwnProperty.call(h,id)){
       delete h[id];
       if(Object.keys(h).length)localStorage.setItem(hiddenKey,JSON.stringify(h));
       else localStorage.removeItem(hiddenKey);
     }
   }catch{}
 }
 async function list(role,force=false){if(role==='director-preview'){await ensureCentral(false);const r=await permission('/direction/list',undefined,'central');return r.modelos}if(role==='director'&&await permissionsLive()){const r=await permission('/direction/list',undefined,'direction');return r.modelos}const rows=await published(force);return role==='director'?rows.filter(m=>m.status==='active'):rows}
 async function send(m){
   await write(rows=>{const next={...safe(m),status:'active',updated:new Date().toISOString()};const i=rows.findIndex(x=>x.id===m.id);if(i<0)rows.push(next);else rows[i]=next});
   clearHiddenDesign(m.id);
   snapshots.delete(path);
 }
 async function setStatus(id,status,role){
   if(role==='director'&&await permissionsLive())return permission('/direction/hide',{designId:id},'direction');
   if(role==='director'&&status!=='inactive')throw Error('Dirección solo puede retirar diseños de su biblioteca.');
   if(!['admin','director'].includes(role))throw Error('Permiso de distribución no válido.');
   await write(rows=>{
     const i=rows.findIndex(x=>x.id===id);if(i<0)return;
     if(status==='revoked'&&role==='admin')rows.splice(i,1);
     else rows[i]={...rows[i],status,updated:new Date().toISOString()};
   });
 }
 async function migrateLegacyDirectionHidden(){
   if(await permissionsLive())return 0;
   const legacy=hidden(),ids=Object.keys(legacy||{});
   if(!ids.length)return 0;
   await write(rows=>{
     const now=new Date().toISOString();
     for(const id of ids){
       const i=rows.findIndex(x=>x.id===id);
       if(i>=0&&rows[i].status==='active')rows[i]={...rows[i],status:'inactive',updated:now};
     }
   });
   clearHidden();
   return ids.length;
 }
 function viewer(id,role){const u=new URL('visor.html',location.href);u.searchParams.set('modo','presentacion');u.searchParams.set('diseno',id);u.searchParams.set('acceso',role);u.searchParams.set('v','206');return u}
 async function authorizeDirectionShare(id,hours=24){
   return createThirdPartyAccess(id,'Enlace reutilizable autorizado por Central','','preapproved',hours,'direction');
 }
 async function share(id,origin='central',hours=24,recipient='',planSelection){
   return (await createThirdPartyAccess(id,recipient,'', 'link',hours,origin,false,planSelection)).url;
 }
 const pendingWhatsAppKey='eskala-whatsapp-pending-v181';
 function pendingWhatsApp(){try{return JSON.parse(localStorage.getItem(pendingWhatsAppKey)||'{}')||{}}catch{return {}}}
 function savePendingWhatsApp(role,item){const all=pendingWhatsApp();if(item)all[role]=item;else delete all[role];localStorage.setItem(pendingWhatsAppKey,JSON.stringify(all));}
 function currentWhatsAppRole(){const path=location.pathname;if(/visor\.html$/i.test(path))return new URLSearchParams(location.search).get('acceso')==='director'?'direction':null;return /direccion\.html$/i.test(path)?(new URLSearchParams(location.search).get('preview')==='central'?null:'direction'):(/index\.html$|\/$/i.test(path)?'central':null);}
 // El mensaje se reconstruye también al recuperar un envío anterior.
 // Utilizar el enlace universal oficial para elegir destinatario y texto.
 function whatsappUrl(message){return 'https://wa.me/?text='+encodeURIComponent(message)}
 function shareMessage(item){return 'ESKALA · '+(item.name||'Diseño 3D')+'\n'+item.url}
 function copyPreparedMessage(message){
   try{
     if(navigator.clipboard?.writeText)return navigator.clipboard.writeText(message).then(()=>true).catch(()=>false);
   }catch{}
   return Promise.resolve(false);
 }
 function confirmedShareTarget(item){
   const url=item.url,title=item.name||'Diseño 3D';
   if(item.channel==='email')return 'mailto:?subject='+encodeURIComponent('ESKALA Studio · '+title)+'&body='+encodeURIComponent('Te comparto «'+title+'» para verlo y medirlo en ESKALA Studio.\n\n'+url);
   return whatsappUrl(shareMessage(item));
 }
 let whatsappOverlay=null;
 function whatsappDialog(item,first=false){
   if(whatsappOverlay)return Promise.resolve(null);
   const {role,id,name,recipient,hours,url,accessId}=item;const target=confirmedShareTarget(item);const isEmail=item.channel==='email',channelName=isEmail?'Correo electrónico':'WhatsApp';
   return new Promise(resolve=>{
     const overlay=document.createElement('div');whatsappOverlay=overlay;overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');overlay.style.cssText='position:fixed;inset:0;z-index:2147483647;background:#101c2bea;display:grid;place-items:center;padding:18px';
     const panel=document.createElement('div');panel.style.cssText='background:#172638;color:white;border:1px solid #52647b;border-radius:14px;padding:22px;display:grid;gap:12px;width:min(440px,90vw);box-sizing:border-box;font:15px system-ui;max-height:90vh;overflow:auto';
     const title=document.createElement('strong');title.style.fontSize='20px';
     const details=document.createElement('div');details.style.cssText='white-space:pre-wrap;padding:12px;border-radius:8px;background:#101c2b';details.textContent='Diseño: '+name+'\nDestinatario: '+(recipient||'Sin nombre')+'\nDuración: '+hours+' h';
     const note=document.createElement('p');note.style.margin='0';
     const open=document.createElement('a');open.href=target;if(!isEmail)open.target='_blank';open.rel='noopener noreferrer';open.style.cssText='display:block;text-align:center;background:#16864b;color:white;padding:13px;border-radius:8px;font-weight:600;text-decoration:none';
     const confirm=document.createElement('button');confirm.textContent='✓ Confirmar envío y activar acceso';confirm.style.cssText='background:#16864b;color:white;padding:13px;border:0;border-radius:8px;font-weight:600';
     const cancel=document.createElement('button');cancel.textContent='Cancelar envío · Invalidar enlace';cancel.style.cssText='background:#253b55;color:white;padding:12px;border:1px solid #a86b73;border-radius:8px';
     const feedback=document.createElement('p');feedback.style.cssText='margin:0;color:#ffd18a;font-size:13px';feedback.hidden=true;
     function stage(initial){title.textContent=initial?'Antes de abrir '+channelName:'Envío pendiente de confirmar';note.textContent=initial?'Envía el mensaje por '+channelName+' y vuelve a ESKALA. Debes confirmar o cancelar el envío. El contador no comenzará hasta confirmar.':'¿Has enviado correctamente el mensaje por '+channelName+'? Confirma para activar el acceso e iniciar el contador, o cancela para invalidar el enlace.';open.textContent=initial?'Continuar a '+channelName:'Reabrir '+channelName;confirm.hidden=initial;confirm.style.display=initial?'none':'';}
     stage(first);open.addEventListener('click',()=>{
       stage(false);
       if(!isEmail)copyPreparedMessage(shareMessage(item)).then(copied=>{if(copied&&overlay.isConnected){feedback.hidden=false;feedback.textContent='Mensaje preparado. Si WhatsApp no lo conserva al elegir el contacto, ya está en el portapapeles.'}});
     });
     let busy=false;
     async function finish(sent){if(busy)return;busy=true;confirm.disabled=cancel.disabled=true;feedback.hidden=false;feedback.textContent='Guardando…';
       try{if(role==='central')await centralLogin();await permission(sent?'/shares/confirm':'/shares/revoke',{id:accessId},role);try{savePendingWhatsApp(role,null)}catch{}overlay.remove();whatsappOverlay=null;window.dispatchEvent(new CustomEvent('eskala-third-party-confirmed',{detail:{designId:id}}));resolve(sent?url:null)}
       catch(e){feedback.textContent=e.message;busy=false;confirm.disabled=cancel.disabled=false;}
     }
     confirm.onclick=()=>finish(true);cancel.onclick=()=>finish(false);
     panel.append(title,details,note,open,confirm,cancel,feedback);overlay.append(panel);document.body.append(overlay);open.focus();
   });
 }
 async function prepareConfirmedShare(id,name,ttlHours=24,origin='central',recipient='',channel='whatsapp',planSelection){
   const role=origin==='direction'?'direction':'central';
   const previous=pendingWhatsApp()[role];if(previous)return whatsappDialog(previous);
   try{localStorage.setItem(pendingWhatsAppKey,JSON.stringify(pendingWhatsApp()))}catch{throw Error('Activa el almacenamiento del navegador para poder recuperar el envío pendiente.')}
   const {url,access}=await createThirdPartyAccess(id,recipient,'',channel,ttlHours,origin,true,planSelection);
   const target=confirmedShareTarget({channel,name,url});
   const item={role,id,channel,name:name||'Diseño 3D',recipient:access.recipient||recipient,hours:ttlHours,url,target,accessId:access.id};
   try{savePendingWhatsApp(role,item)}catch(e){try{await permission('/shares/revoke',{id:access.id},role)}catch{}throw Error('No se pudo guardar el envío pendiente. Vuelve a intentarlo.')}
   return whatsappDialog(item,true);
 }
 function restoreWhatsApp(){if(document.hidden||whatsappOverlay)return;const role=currentWhatsAppRole();if(!role)return;const item=pendingWhatsApp()[role];if(item&&item.role===role&&item.accessId)whatsappDialog(item);}
 window.addEventListener('pageshow',restoreWhatsApp);window.addEventListener('focus',restoreWhatsApp);document.addEventListener('visibilitychange',restoreWhatsApp);document.addEventListener('DOMContentLoaded',restoreWhatsApp);
 async function shareWhatsApp(id,name,ttlHours=24,origin='central',recipient='',planSelection){return prepareConfirmedShare(id,name,ttlHours,origin,recipient,'whatsapp',planSelection);}
 async function shareEmail(id,name,origin='central',hours=24,recipient='',planSelection){return prepareConfirmedShare(id,name,hours,origin,recipient,'email',planSelection);}
 async function activeViewerDesign(access,id,shareSecret=''){
   if(!['director','director-preview','invitado','demo-invitado'].includes(access))throw Error('Acceso no válido');
   if(access==='director'||access==='director-preview'){try{return (await list(access,true)).find(m=>m.id===id&&m.status==='active')||null}catch(e){if(e.status===403)return null;throw e}}
   if(access==='demo-invitado'){if(await permissionsLive()){if((await permission('/session',undefined,'central')).role!=='central')return null;}return await catalogModel(id,true);}
   if(!await verifyThirdParty(id,shareSecret,true))return null;
   // Same-origin catalog first for guests: no GitHub account, stored token,
   // anonymous API quota or cross-origin catalog request required.
   try{
     const url=new URL('catalogo.json',location.href);url.searchParams.set('refresh',String(Date.now()));
     const catalog=await request(url.href);
     if(!Array.isArray(catalog?.modelos))throw Error('Catálogo no válido');
     const found=catalog.modelos.find(m=>m.id===id);
     if(found)return found;
   }catch(error){console.warn('Catálogo local no disponible:',error);}
   // A newly published design may not have reached Pages yet.
   const found=await catalogModel(id,true);
   if(!found)throw Error('El diseño todavía no está disponible en el catálogo. Vuelve a intentarlo.');
   return found;
 }
 async function loadViewer(access,id,shareSecret=''){
   const model=await activeViewerDesign(access,id,shareSecret);
   if(!model)throw Object.assign(Error('Este enlace ya no está disponible o ha sido revocado.'),{code:'DESIGN_WITHDRAWN'});
   return {meta:model,url:new URL(model.archivo,location.href).href};
 }
 function watchViewer(access,id,shareSecret,onWithdrawn){
   let checking=false, stopped=false;
   async function check(){
     if(checking||stopped||document.hidden)return;
     checking=true;
     try{
       if(await activeViewerDesign(access,id,shareSecret))return;
       stopped=true;
       clearInterval(timer);
       document.removeEventListener('visibilitychange',check);
       window.removeEventListener('focus',check);
       window.removeEventListener('pageshow',check);
       onWithdrawn();
     }catch(error){
       // Un fallo de conexión no equivale a retirar el diseño.
       console.warn('No se pudo comprobar la disponibilidad del diseño.',error);
     }finally{checking=false}
   }
   const timer=setInterval(check,refreshInterval);
   document.addEventListener('visibilitychange',check);
   window.addEventListener('focus',check);
   window.addEventListener('pageshow',check);
 }
 window.FusionDistribution={version:201,whatsappUrl,copyPreparedMessage,directionDeviceRequest,directionDeviceStatus,directionDevices,directionDeviceAction,deviceServiceReady,activatePermissions,savedDirectionLink,newDirectionLink,revokeDirectionLink,centralLogin,permissionsLive,demo:false,publicFiles:true,configureAdmin,configureStoredAdmin,authorizeDirectionShare,list,send,setStatus,viewer,share,shareWhatsApp,shareEmail,listThirdParty,thirdPartySettings,setThirdPartyTtlHours,createThirdPartyAccess,setThirdPartyStatus,deleteThirdPartyAccess,deactivateThirdPartyAccess,loadViewer,watchViewer,refreshInterval,migrateLegacyDirectionHidden};
})();