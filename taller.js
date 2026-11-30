/* ESKALA Taller · Firestore comun con Gestion Taller (gestion-taller-v2). */
(()=>{
 const raw='https://raw.githubusercontent.com/romanfreebiker/fusion-vr-studio/main/';
 const phases=['Pendiente','En fabricación','Fabricado','En instalación','Finalizado'];
 const firebaseConfig={
   apiKey:'AIzaSyDXKRAam6e8dlHFajtzMNueIo2hUMW-Gkg',
   authDomain:'gestion-taller-v2.firebaseapp.com',
   projectId:'gestion-taller-v2',
   storageBucket:'gestion-taller-v2.firebasestorage.app',
   messagingSenderId:'888590823508',
   appId:'1:888590823508:web:6dfd420a3e7ac17d647dc1'
 };
 const hash=async s=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s))),b=>b.toString(16).padStart(2,'0')).join('');
 // Los enlaces de entrega internos no tienen temporizador y se invalidan al
 // cambiar la clave principal o dar de baja al operario.
 function workerHashMatches(w,h){
   return !!w?.active&&(w.hash===h||(Array.isArray(w.deliveryAccesses)&&w.deliveryAccesses.some(a=>a.primaryHash===w.hash&&a.hash===h)));
 }
 const secret=()=>Array.from(crypto.getRandomValues(new Uint8Array(24)),b=>b.toString(16).padStart(2,'0')).join('');
 const shortSecret=()=>btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(12)))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
 const isShortKey=k=>/^[A-Za-z0-9_-]{16}$/.test(k||'');
 const shortRecord=(w,h)=>w?.active&&Array.isArray(w.deliveryAccesses)?w.deliveryAccesses.find(a=>a.kind==='short-v1'&&a.primaryHash===w.hash&&a.hash===h):null;
 async function read(file){const r=await fetch(raw+file+'?t='+Date.now(),{cache:'no-store'});if(!r.ok)throw Error('No se pudo cargar '+file);return r.json()}
 let cloudPromise=null;
 function normalize(d){
   d=d&&typeof d==='object'?d:{};
   return {
     version:Number(d.version)||2,
     workers:Array.isArray(d.workers)?d.workers:[],
     jobs:Array.isArray(d.jobs)?d.jobs:[],
     tablet:d.tablet||d.central||null,
     tabletJobs:Array.isArray(d.tabletJobs)?d.tabletJobs:[],
     updatedAtMs:Number(d.updatedAtMs)||0,
     updatedAtISO:String(d.updatedAtISO||''),
     source:String(d.source||'')
   };
 }
 async function cloud(){
   if(cloudPromise)return cloudPromise;
   cloudPromise=(async()=>{
     const {initializeApp,getApps}=await import('https://www.gstatic.com/firebasejs/12.7.0/firebase-app.js');
     const {getFirestore,doc,getDoc,getDocFromServer,setDoc,onSnapshot,runTransaction}=await import('https://www.gstatic.com/firebasejs/12.7.0/firebase-firestore.js');
     let app=getApps().find(a=>a.options&&a.options.projectId===firebaseConfig.projectId);
     if(!app)app=initializeApp(firebaseConfig,'eskala-taller-v1');
     const db=getFirestore(app), ref=doc(db,'taller_data','eskala');
     return {db,ref,getDoc,getDocFromServer,setDoc,onSnapshot,runTransaction};
   })();
   return cloudPromise;
 }
 async function ensureCloud(){
   const C=await cloud();
   const snap=await C.getDoc(C.ref);
   if(snap.exists())return normalize(snap.data());
   const legacy=normalize(await read('taller.json'));
   const seed={...legacy,version:2,updatedAtMs:Date.now(),updatedAtISO:new Date().toISOString(),source:'eskala_migration_taller_json'};
   await C.setDoc(C.ref,seed,{merge:false});
   return normalize(seed);
 }
 async function data(){
   try{return await ensureCloud()}
   catch(error){
     console.warn('[ESKALA Taller] Firestore no disponible; lectura legacy',error);
     return normalize(await read('taller.json'));
   }
 }
 async function change(_token,fn){
   const C=await cloud();
   await ensureCloud();
   let result=null;
   await C.runTransaction(C.db,async tx=>{
     const snap=await tx.get(C.ref);
     if(!snap.exists())throw Error('No existe taller_data/eskala');
     const d=normalize(snap.data());
     await fn(d);
     d.version=2;
     d.updatedAtMs=Date.now();
     d.updatedAtISO=new Date().toISOString();
     d.source='eskala';
     tx.set(C.ref,d,{merge:false});
     result=d;
   });
   return result;
 }
 function subscribe(fn,onError){
   let stop=()=>{},cancelled=false;
   (async()=>{
     try{
       const C=await cloud();await ensureCloud();
       if(cancelled)return;
       stop=C.onSnapshot(C.ref,s=>{if(s.exists())fn(normalize(s.data()))},e=>onError?.(e));
     }catch(e){onError?.(e)}
   })();
   return ()=>{cancelled=true;try{stop()}catch{}};
 }
 async function withCatalog(d){
   const c=await read('catalogo.json'),workers=d.workers||[];
   const assigned=(d.jobs||[]).map(j=>({...j,tabletOnly:false,workerInfo:workers.find(w=>w.id===j.worker)||null,model:c.modelos.find(m=>m.id===j.design)})).filter(j=>j.model&&j.workerInfo);
   const assignedIds=new Set(assigned.map(j=>j.design));
   const tabletJobs=(d.tabletJobs||[]).filter(j=>!assignedIds.has(j.design)).map(j=>({...j,tabletOnly:true,worker:null,workerInfo:null,model:c.modelos.find(m=>m.id===j.design)})).filter(j=>j.model);
   return {tablet:d.tablet||null,workers,assignedJobs:assigned,tabletJobs,jobs:[...tabletJobs,...assigned]};
 }
 // Los nuevos enlaces cortos consultan permisos vigentes en servidor, sin fallback legacy.
 async function liveWorkerData(){
   const C=await cloud(),snap=await C.getDocFromServer(C.ref);
   if(!snap.exists())throw Error('No existe la gestión de Taller');
   return normalize(snap.data());
 }
 async function worker(key){
   const short=isShortKey(key);
   if(!short&&!/^[a-f0-9]{48}$/.test(key||''))throw Error('Enlace de operario no válido');
   const [d,h,c]=await Promise.all([short?liveWorkerData():data(),hash(key),read('catalogo.json')]);
   const w=d.workers.find(x=>short?!!shortRecord(x,h):workerHashMatches(x,h));
   if(!w)throw Error('Acceso de operario retirado');
   const jobs=d.jobs.filter(j=>j.worker===w.id).map(j=>({...j,model:c.modelos.find(m=>m.id===j.design)})).filter(j=>j.model);
   const deliveryDesign=short?String(shortRecord(w,h)?.designId||''):'';
   if(deliveryDesign&&!jobs.some(j=>j.design===deliveryDesign))throw Error('Trabajo no asignado o retirado');
   return {w,jobs,deliveryDesign};
 }
 async function tablet(key){
   if(!/^[a-f0-9]{48}$/.test(key||''))throw Error('Enlace de Terminal Taller no válido');
   const [d,h]=await Promise.all([data(),hash(key)]);
   const access=d.tablet;if(!access?.active||access.hash!==h)throw Error('Acceso de Terminal Taller retirado');
   return withCatalog(d);
 }
 const central=tablet;
 async function adminTablet(){return withCatalog(await data())}
 async function adminWorker(id){
   const d=await data(),w=d.workers.find(x=>x.id===id&&x.active);
   if(!w)throw Error('Operario no disponible');
   const c=await read('catalogo.json');
   return {w,jobs:d.jobs.filter(j=>j.worker===id).map(j=>({...j,model:c.modelos.find(m=>m.id===j.design)})).filter(j=>j.model)};
 }
 function link(key){const u=new URL('taller.html',location.href);if(isShortKey(key))u.searchParams.set('v','196');u.hash=key;return u.href}
 function tabletLink(key){const u=new URL('tablet-taller.html',location.href);u.hash=key;return u.href}
 const centralLink=tabletLink;
 function viewer(key,id){const u=new URL('visor-taller.html',location.href);u.searchParams.set('modo','presentacion');u.searchParams.set('acceso','taller');u.searchParams.set('v',isShortKey(key)?'196':'148');u.searchParams.set('diseno',id);u.hash=key;return u.href}
 function tabletViewer(key,id){const u=new URL('visor-taller.html',location.href);u.searchParams.set('modo','presentacion');u.searchParams.set('acceso','tablet');u.searchParams.set('v','148');u.searchParams.set('diseno',id);u.hash=key;return u.href}
 const centralViewer=tabletViewer;
 // No se comparte una URL larga ni la clave principal. Comprobar la ruta
 // pública y su JPEG antes de emitir un enlace. Prioridad al dominio corto.
 async function resolveWorkerShareOrigin(){
   const origins=['https://eskala.roman62.workers.dev','https://eskala-permisos.taller-mantenimiento.workers.dev'];
   async function probe(base){
     const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),6000);
     try{
       const r=await fetch(base+'/t/AAAAAAAAAAAAAAAA',{cache:'no-store',credentials:'omit',signal:controller.signal});
       if(!r.ok||!(await r.text()).includes('taller-short-r196'))return false;
       const img=await fetch(base+'/card-taller-v1.jpg',{method:'HEAD',cache:'no-store',credentials:'omit',signal:controller.signal});
       return img.ok&&/^image\/jpeg/i.test(img.headers.get('Content-Type')||'');
     }catch{return false}finally{clearTimeout(timer)}
   }
   for(const base of origins)if(await probe(base))return base;
   throw Error('El servicio de enlace corto de Taller todavía no está disponible. Actualiza ESKALA y vuelve a intentarlo; no se enviará un enlace incorrecto.');
 }
 async function prepareWorkerShare(workerId,designId='',terminalKey='',allowCentral=false){
   designId=String(designId||'');
   const d=await liveWorkerData(),w=d.workers.find(x=>x.id===workerId&&x.active);
   if(!w)throw Error('Operario no disponible');
   const assigned=x=>!designId||(x.jobs||[]).some(j=>j.worker===workerId&&j.design===designId);
   if(!assigned(d))throw Error('Primero adjudica este trabajo al operario.');
   const get=k=>{try{return localStorage.getItem(k)||''}catch{return ''}};
   const cacheKey='eskala-taller-short-r196:'+workerId+':'+designId;
   const base=await resolveWorkerShareOrigin();
   let key=get(cacheKey);
   if(isShortKey(key)){
     const record=shortRecord(w,await hash(key));
     if(record&&String(record.designId||'')===designId)return {url:base+'/t/'+key,recipient:w.label,designId};
   }
   // Los accesos anteriores sirven como autorización si siguen vigentes.
   let localAuthorizationHash='';
   for(const candidate of [get('eskala-taller-key:'+workerId),get('eskala-taller-delivery-key:'+workerId)]){
     if(!/^[a-f0-9]{48}$/.test(candidate||''))continue;
     const h=await hash(candidate);
     if(workerHashMatches(w,h)){localAuthorizationHash=h;break}
   }
   const candidates=[terminalKey,get('eskala-tablet-taller-key'),get('eskala-taller-tablet-key'),get('eskala-central-taller-key')];
   let terminalHash='',centralAuthorized=false;
   for(const candidate of new Set(candidates)){
     if(!/^[a-f0-9]{48}$/.test(candidate||''))continue;
     const h=await hash(candidate);
     if(d.tablet?.active&&d.tablet.hash===h){terminalHash=h;break}
   }
   if(!localAuthorizationHash&&!terminalHash&&allowCentral){
     if(!window.FusionDistribution?.centralLogin)throw Error('No se pudo verificar Central. Actualiza ESKALA.');
     await window.FusionDistribution.centralLogin();centralAuthorized=true;
   }
   if(!localAuthorizationHash&&!terminalHash&&!centralAuthorized)throw Error('Acceso del Terminal no disponible o retirado. Abre el Terminal desde su enlace autorizado.');
   const primaryHash=w.hash;key=shortSecret();const deliveryHash=await hash(key);
   await change('',x=>{
     const row=x.workers.find(y=>y.id===workerId&&y.active);
     if(!row||row.hash!==primaryHash||!assigned(x))throw Error('El operario o la adjudicación han cambiado.');
     const localValid=localAuthorizationHash&&workerHashMatches(row,localAuthorizationHash);
     const terminalValid=terminalHash&&x.tablet?.active&&x.tablet.hash===terminalHash;
     if(!centralAuthorized&&!localValid&&!terminalValid)throw Error('La autorización de envío ya no está vigente.');
     if(x.workers.some(y=>y.hash===deliveryHash||y.deliveryAccesses?.some(a=>a.hash===deliveryHash)))throw Error('No se pudo generar un enlace único. Repite el envío.');
     const old=(Array.isArray(row.deliveryAccesses)?row.deliveryAccesses:[]).filter(a=>a.primaryHash===primaryHash);
     old.push({kind:'short-v1',hash:deliveryHash,primaryHash,designId});
     row.deliveryAccesses=old;
   });
   try{localStorage.setItem(cacheKey,key)}catch{}
   return {url:base+'/t/'+key,recipient:w.label,designId};
 }
 function workerShareTargets(item,name=''){
   const subject='ESKALA Taller · '+(name||'Mis trabajos');
   const message=subject+'\n'+item.url;
   return {message,whatsapp:'https://wa.me/?text='+encodeURIComponent(message),email:'mailto:?subject='+encodeURIComponent(subject)+'&body='+encodeURIComponent('Acceso interno de taller · Sin caducidad\n\n'+message)};
 }
 async function shareWorker(workerId,designId='',name='',terminalKey='',allowCentral=false){
   const item=await prepareWorkerShare(workerId,designId,terminalKey,allowCentral),targets=workerShareTargets(item,name);
   const d=document.createElement('dialog');d.style.cssText='max-width:min(440px,90vw);border:1px solid #38bdf8;border-radius:12px;padding:20px;background:#0e1b31;color:#edf6ff;font:15px system-ui;box-sizing:border-box';
   const el=(tag,text)=>{const n=document.createElement(tag);n.textContent=text;return n};
   const title=el('h3','Enviar a operario · '+item.recipient),note=el('p',(name?name+' · ':'')+'Acceso interno sin caducidad. Solo trabajos adjudicados. No se crea un acceso de terceros.');
   const actions=el('div','');actions.style.cssText='display:flex;flex-wrap:wrap;gap:8px';
   for(const [label,url] of [['WhatsApp',targets.whatsapp],['Correo',targets.email]]){
     const a=el('a',label);a.href=url;if(label==='WhatsApp'){a.target='_blank';a.rel='noopener noreferrer';a.addEventListener('click',()=>{try{if(navigator.clipboard?.writeText)navigator.clipboard.writeText(targets.message).then(()=>{note.textContent='Mensaje preparado. Si WhatsApp no lo conserva, ya está en el portapapeles. Acceso interno sin caducidad.'}).catch(()=>{})}catch{}})}a.style.cssText='padding:10px 14px;background:#16445a;border:1px solid #38bdf8;border-radius:8px;color:white;text-decoration:none';actions.append(a)
   }
   const copy=el('button','Copiar enlace');copy.type='button';copy.onclick=async()=>{try{await navigator.clipboard.writeText(item.url);copy.textContent='Enlace copiado'}catch{prompt('Enlace interno',item.url)}};
   const close=el('button','Cerrar');close.type='button';close.onclick=()=>d.close();
   actions.append(copy,close);d.append(title,note,actions);d.addEventListener('close',()=>d.remove(),{once:true});document.body.append(d);d.showModal();
 }

 async function tabletAction(key,payload){
   const h=await hash(key||''),d=await data();
   if(!d.tablet?.active||d.tablet.hash!==h)throw Error('Acceso de Terminal Taller retirado');
   const design=String(payload?.design||'');
   return change('',x=>{
     if(!x.tablet?.active||x.tablet.hash!==h)throw Error('Acceso de Terminal Taller retirado');
     if(!x.jobs.some(j=>j.design===design)&&!x.tabletJobs.some(j=>j.design===design))throw Error('Diseño retirado del Terminal');
     if(payload.action==='saveWorker'){
       if(!x.workers.some(w=>w.id===payload.worker&&w.active))throw Error('Operario no disponible');
       const row={worker:payload.worker,design,type:payload.type||'Fabricación e instalación',priority:payload.priority||'Normal',phase:phases.includes(payload.phase)?payload.phase:'Pendiente',note:String(payload.note||'').slice(0,500)};
       x.jobs=x.jobs.filter(j=>!(j.design===design&&j.worker===payload.worker));x.jobs.push(row);x.tabletJobs=x.tabletJobs.filter(j=>j.design!==design);
     }else if(payload.action==='removeWorker'){
       x.jobs=x.jobs.filter(j=>!(j.design===design&&j.worker===payload.worker));
       if(!x.jobs.some(j=>j.design===design)&&!x.tabletJobs.some(j=>j.design===design))x.tabletJobs.push({design,addedAt:new Date().toISOString()});
     }else if(payload.action==='assign'){
       if(!x.workers.some(w=>w.id===payload.worker&&w.active))throw Error('Operario no disponible');
       const prev=x.jobs.find(j=>j.design===design&&j.worker===payload.worker)||{};
       x.jobs=x.jobs.filter(j=>!(j.design===design&&j.worker===payload.worker));x.tabletJobs=x.tabletJobs.filter(j=>j.design!==design);
       x.jobs.push({worker:payload.worker,design,type:payload.type||prev.type||'Fabricación e instalación',priority:payload.priority||prev.priority||'Normal',phase:payload.phase||prev.phase||'Pendiente',note:String(payload.note??prev.note??'').slice(0,500)});
     }else if(payload.action==='update'){
       const row=x.jobs.find(j=>j.design===design);if(!row)throw Error('Trabajo no asignado');
       if(payload.worker&&x.workers.some(w=>w.id===payload.worker&&w.active))row.worker=payload.worker;
       if(phases.includes(payload.phase))row.phase=payload.phase;
       if(['Normal','Alta','Urgente'].includes(payload.priority))row.priority=payload.priority;
       if(payload.type)row.type=payload.type;
       if(payload.note!==undefined)row.note=String(payload.note).slice(0,500);
     }else if(payload.action==='unassign'){
       x.jobs=x.jobs.filter(j=>j.design!==design);
       if(!x.tabletJobs.some(j=>j.design===design))x.tabletJobs.push({design,addedAt:new Date().toISOString()});
     }else if(payload.action==='remove'){
       x.jobs=x.jobs.filter(j=>j.design!==design);x.tabletJobs=x.tabletJobs.filter(j=>j.design!==design);
     }else throw Error('Acción no permitida');
   });
 }
 async function tabletApiBase(){return 'firestore://gestion-taller-v2/taller_data/eskala'}
 window.EskalaTaller={data,worker,tablet,central,prepareWorkerShare,shareWorker,adminTablet,adminWorker,link,tabletLink,centralLink,viewer,tabletViewer,centralViewer,change,subscribe,tabletAction,tabletApiBase,hash,secret,phases};
})();
