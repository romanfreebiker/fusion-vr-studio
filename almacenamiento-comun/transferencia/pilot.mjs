import {receiveDraft, acknowledgeDraft} from './draft-receiver.mjs';
import {validateRecipe} from './recipe-validation.mjs';

export async function receiveValidatedDraft(props) {
  const bundle = await receiveDraft(props);
  const validated = validateRecipe(bundle.recipe);
  return {...bundle, validated};
}

function show(bundle, doc) {
  const {validated:v,manifest:m,files} = bundle;
  const make=(tag,label)=>{const e=doc.createElement(tag);e.textContent=label;return e;};
  const get=id=>doc.getElementById(id);
  get('name').textContent=v.name;
  const recipes=get('recipes'), plans=get('plans'), model=get('model');
  function list(parent, values) {
    const ul=make('ul','');for (const value of values) ul.append(make('li',value));parent.append(ul);
  }
  if(v.kind==='simple'){
    list(recipes,v.rows.map(r=>r.material+' — '+r.quantity+(r.table==='cfgTblLines'?' mm':' uds.')+(r.id?'':' · sin vínculo Stock')));
    const count=Object.values(v.cuts).flat().reduce((n,c)=>n+c.qty,0);
    recipes.append(make('p',count+' tramos · geometría verificada en '+Object.values(v.geometry).flat().reduce((n,c)=>n+c.qty,0)+' tramos'));
  }else{
    for(const p of v.parts){recipes.append(make('h3',p.name+(p.recipe.fusionInitialQuantityV1?' × '+p.recipe.fusionInitialQuantityV1:'')));list(recipes,[...p.recipe.lines,...p.recipe.units]);}
  }
  if(!m.plans.length)plans.append(make('p','Sin planos vinculados.'));
  const urls=new Map();
  for(const p of m.plans){
    if(!urls.has(p.asset.sha256))urls.set(p.asset.sha256,URL.createObjectURL(new Blob([files.get(p.asset.sha256)],{type:p.asset.mime})));
    const link=make('a','Abrir PDF');link.href=urls.get(p.asset.sha256);link.target='_blank';link.rel='noopener noreferrer';
    const row=make('p',p.name+' · revisión '+p.revision+' · ');row.append(link);plans.append(row);
  }
  globalThis.addEventListener('pagehide',()=>{for(const url of urls.values())URL.revokeObjectURL(url);},{once:true});
  model.textContent=m.model?m.model.name+' · '+(m.model.asset.size/1024/1024).toFixed(2)+' MiB · integridad verificada':'No incluido.';
  get('result').hidden=false;
}
async function run(){
  const status=document.getElementById('status');
  const hash=new URLSearchParams(location.hash.slice(1));
  history.replaceState(null,'',location.pathname);
  const props={nonce:hash.get('nonce'),port:Number(hash.get('port')),signal:AbortSignal.timeout(600_000)};
  try{
    const bundle=await receiveValidatedDraft(props);
    show(bundle,document);
    await acknowledgeDraft(props);
    status.textContent='Paquete recibido y validado. Transferencia local cerrada; no se ha guardado en la nube.';
    status.className='ok';
  }catch(error){status.textContent='Recepción no confirmada: '+error.message+'. Repite el envío desde Fusion.';status.className='error';}
}
if(typeof document!=='undefined')run();
