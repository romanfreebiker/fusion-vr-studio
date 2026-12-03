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
 // Enlace personal permanente: solo la clave principal activa del operario.
 function workerHashMatches(w,h){return !!w?.active&&w.hash===h}
 const secret=()=>Array.from(crypto.getRandomValues(new Uint8Array(24)),b=>b.toString(16).padStart(2,'0')).join('');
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
 // Los enlaces personales consultan el estado vigente; no se permite el fallback a datos antiguos.
 async function liveWorkerData(){
   const C=await cloud(),snap=await C.getDocFromServer(C.ref);
   if(!snap.exists())throw Error('No existe la gestión de Taller');
   return normalize(snap.data());
 }
 async function worker(key){
   if(!/^[a-f0-9]{48}$/.test(key||''))throw Error('Enlace personal de operario no válido');
   const [d,h,c]=await Promise.all([liveWorkerData(),hash(key),read('catalogo.json')]);
   const w=d.workers.find(x=>workerHashMatches(x,h));
   if(!w)throw Error('Acceso de operario retirado');
   const jobs=d.jobs.filter(j=>j.worker===w.id).map(j=>({...j,model:c.modelos.find(m=>m.id===j.design)})).filter(j=>j.model);
   return {w,jobs};
 }
 async function requireCentralPreview(){
   const key=window.EskalaCentralRepository?.token()||(()=>{try{return localStorage.getItem('eskala-permissions-central-v162')||''}catch{return ''}})();
   if(/^[a-f0-9]{64}$/.test(key)){
     try{
       const response=await fetch('https://eskala-permisos.taller-mantenimiento.workers.dev/session',{headers:{Authorization:'Bearer '+key},cache:'no-store',credentials:'omit'});
       if(response.ok&&(await response.json()).role==='central')return;
     }catch{}
   }
   const auth=window.EskalaGitHub;
   if(!auth)throw Error('Vista de prueba reservada a Central');
   await auth.restore();
   if(!auth.token())throw Error('Vista de prueba reservada a Central. Conecta GitHub.');
 }
 async function personalLink(workerId,key){
   await requireCentralPreview();
   const [d,h]=await Promise.all([liveWorkerData(),hash(key||'')]);
   if(!d.workers.some(w=>w.id===workerId&&workerHashMatches(w,h)))throw Error('El enlace local no coincide con el acceso vigente. Regenera el enlace desde Central.');
   return link(key);
 }
 async function tablet(key){
   if(!/^[a-f0-9]{48}$/.test(key||''))throw Error('Enlace de Terminal Taller no válido');
   const [d,h]=await Promise.all([data(),hash(key)]);
   const access=d.tablet;if(!access?.active||access.hash!==h)throw Error('Acceso de Terminal Taller retirado');
   return withCatalog(d);
 }
 const central=tablet;
 async function adminTablet(){await requireCentralPreview();return withCatalog(await data())}
 async function adminWorker(id){
   await requireCentralPreview();
   const d=await liveWorkerData(),w=d.workers.find(x=>x.id===id&&x.active);
   if(!w)throw Error('Operario no disponible');
   const c=await read('catalogo.json');
   return {w,jobs:d.jobs.filter(j=>j.worker===id).map(j=>({...j,model:c.modelos.find(m=>m.id===j.design)})).filter(j=>j.model)};
 }
 function link(key){const u=new URL('taller.html',location.href);u.searchParams.set('v','199');u.hash=key;return u.href}
 function tabletLink(key){const u=new URL('tablet-taller.html',location.href);u.hash=key;return u.href}
 const centralLink=tabletLink;
 function viewer(key,id){const u=new URL('visor-taller.html',location.href);u.searchParams.set('modo','presentacion');u.searchParams.set('acceso','taller');u.searchParams.set('v','199');u.searchParams.set('diseno',id);u.hash=key;return u.href}
 function tabletViewer(key,id){const u=new URL('visor-taller.html',location.href);u.searchParams.set('modo','presentacion');u.searchParams.set('acceso','tablet');u.searchParams.set('v','148');u.searchParams.set('diseno',id);u.hash=key;return u.href}
 const centralViewer=tabletViewer;
 async function tabletAction(key,payload){
   const h=await hash(key||''),d=await data();
   if(!d.tablet?.active||d.tablet.hash!==h)throw Error('Acceso de Terminal Taller retirado');
   const design=String(payload?.design||'');
   return change('',x=>{
     if(!x.tablet?.active||x.tablet.hash!==h)throw Error('Acceso de Terminal Taller retirado');
     if(!x.jobs.some(j=>j.design===design)&&!x.tabletJobs.some(j=>j.design===design))throw Error('Diseño retirado del Terminal');
     if(payload.action==='saveWorker'||payload.action==='saveWorkers'){
       const ids=payload.action==='saveWorkers'&&Array.isArray(payload.workers)?[...new Set(payload.workers)]:[payload.worker];
       if(!ids.length||ids.some(id=>!x.workers.some(w=>w.id===id&&w.active)))throw Error('Operario no disponible');
       for(const id of ids){const row={worker:id,design,type:payload.type||'Fabricación e instalación',priority:payload.priority||'Normal',phase:phases.includes(payload.phase)?payload.phase:'Pendiente',note:String(payload.note||'').slice(0,500)};
       x.jobs=x.jobs.filter(j=>!(j.design===design&&j.worker===id));x.jobs.push(row)}x.tabletJobs=x.tabletJobs.filter(j=>j.design!==design);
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
 window.EskalaTaller={data,worker,tablet,central,personalLink,requireCentralPreview,adminTablet,adminWorker,link,tabletLink,centralLink,viewer,tabletViewer,centralViewer,change,subscribe,tabletAction,tabletApiBase,hash,secret,phases};
})();
