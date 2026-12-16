// Extracted from the LDH development Configuracion ldhFusionDraft script at 7147c135119db34fbc3c38e2f12d30ff32fbfe40.
// Local pilot: no DOM or App mutations. The original validator remains unchanged.
const window = {};
    const nameKey = value => String(value || '').normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '').trim().toLowerCase();

    // J47: optional manufacturing geometry, never changes purchasing recipe.
    window.LDHValidateCutGeometryV1 = function(concept, geometry) {
        const result=Object.create(null), cuts=concept?.cutsV1;
        if(!geometry||typeof geometry!=='object'||Array.isArray(geometry)||!cuts)return result;
        const finite=v=>typeof v==='number'&&Number.isFinite(v);
        for(const [name,groups] of Object.entries(geometry)){
            if(!Object.hasOwn(cuts,name)||!Array.isArray(groups)||!groups.length||groups.length>2000)continue;
            const available=new Map(),used=new Map(),refs=new Set();
            for(const cut of cuts[name])available.set(cut.mm,(available.get(cut.mm)||0)+cut.qty);
            let valid=true;
            const endOK=e=>e&&finite(e.offsetMm)&&finite(e.slopeY)&&finite(e.slopeZ)&&finite(e.angleDeg)&&e.angleDeg>0&&e.angleDeg<=90&&Math.abs(e.angleDeg-(90-Math.atan(Math.hypot(e.slopeY,e.slopeZ))*180/Math.PI))<.002;
            for(const g of groups){
                if(!g||typeof g.ref!=='string'||!/^P\d{3,5}$/.test(g.ref)||refs.has(g.ref)||!finite(g.mm)||g.mm<=0||!Number.isSafeInteger(g.qty)||g.qty<1||!['rect','round'].includes(g.section)||!finite(g.widthMm)||g.widthMm<=0||!finite(g.heightMm)||g.heightMm<=0||!endOK(g.endA)||!endOK(g.endB)||g.endA.offsetMm>=0||g.endB.offsetMm<=0){valid=false;break;}
                const extent=e=>g.section==='round'?Math.hypot(e.slopeY,e.slopeZ)*g.widthMm/2:Math.abs(e.slopeY)*g.widthMm/2+Math.abs(e.slopeZ)*g.heightMm/2;
                const geometricLength=g.endB.offsetMm-g.endA.offsetMm+extent(g.endA)+extent(g.endB);
                if(Math.abs(geometricLength-g.mm)>.035){valid=false;break;}
                refs.add(g.ref);used.set(g.mm,(used.get(g.mm)||0)+g.qty);
                if(used.get(g.mm)>(available.get(g.mm)||0)){valid=false;break;}
            }
            if(valid)result[name]=groups.map(g=>({ref:g.ref,mm:g.mm,qty:g.qty,section:g.section,widthMm:g.widthMm,heightMm:g.heightMm,endA:{offsetMm:g.endA.offsetMm,slopeY:g.endA.slopeY,slopeZ:g.endA.slopeZ,angleDeg:g.endA.angleDeg},endB:{offsetMm:g.endB.offsetMm,slopeY:g.endB.slopeY,slopeZ:g.endB.slopeZ,angleDeg:g.endB.angleDeg}}));
        }
        return result;
    };
    function validateAssemblyPreview(preview,geometry,cuts){
        if(!preview||![1,2].includes(preview.v)||!Array.isArray(preview.materials)||preview.materials.length>150||!Array.isArray(preview.parts)||!preview.parts.length||preview.parts.length>250)return null;
        const names=preview.materials;
        if(names.some(n=>typeof n!=='string'||!n||n.length>160)||new Set(names).size!==names.length)return null;
        const counts=new Map(),valid=new Map();
        for(const [mi,name] of names.entries()){
            const groups=geometry&&Object.hasOwn(geometry,name)?geometry[name]:null;
            for(const g of Array.isArray(groups)?groups:[])if(g&&typeof g.ref==='string'&&Number.isSafeInteger(g.qty)&&g.qty>0)valid.set(mi+'|'+g.ref,g.qty);
            if(preview.v===2&&cuts&&Object.hasOwn(cuts,name))for(const cut of cuts[name])if(cut&&Number.isFinite(cut.mm)&&cut.mm>0&&Number.isSafeInteger(cut.qty)&&cut.qty>0&&!(groups||[]).some(g=>g.mm===cut.mm))valid.set(mi+'|L'+String(cut.mm),cut.qty);
        }
        const parts=[];
        for(const p of preview.parts){
            if(!Array.isArray(p)||p.length<8||p.length>18||p.length%2||!Number.isSafeInteger(p[0])||p[0]<-1||p[0]>=names.length||typeof p[1]!=='string'||p.slice(2).some(x=>!Number.isSafeInteger(x)||x<0||x>1000))return null;
            if(p[0]===-1?p[1]!=='':!( /^P\d{3,5}$/.test(p[1]) || (preview.v===2&&/^L\d+(?:\.\d+)?$/.test(p[1])) ))return null;
            const key=p[0]+'|'+p[1];counts.set(key,(counts.get(key)||0)+1);parts.push(p.slice());
        }
        let mapped=0;
        for(const p of parts){const key=p[0]+'|'+p[1];if(p[0]>=0&&valid.get(key)===counts.get(key))mapped++;else{p[0]=-1;p[1]='';}}
        return mapped?{v:preview.v,materials:names.slice(),parts}:null;
    }
    window.LDHValidateAssemblyPreviewV1=validateAssemblyPreview;
    function assemblyRecipeSignature(concept){
        const normalized=rows=>(Array.isArray(rows)?rows:[]).map(line=>{
            const text=String(line).trim(),m=/^([^=]+)=\s*(\d+(?:[.,]\d+)?)\s*\*\s*cantidad$/i.exec(text);
            return m?m[1].trim()+'='+Number(m[2].replace(',','.'))+'*cantidad':text;
        }).sort();
        return JSON.stringify([normalized(concept?.lines),normalized(concept?.units)]);
    }
    window.LDHAssemblyRecipeSignatureV1=assemblyRecipeSignature;

    function validateCompoundFusion(payload){
        const defs=payload?.variableConceptsV1;
        if(payload?.format!=='ldh_concepts_v2'||payload.fusionCompoundV1!==true||!Array.isArray(payload.concepts)||payload.concepts.length||!Array.isArray(defs)||defs.length!==1)throw Error('Formato compuesto Fusion no válido.');
        const d=defs[0],name=String(d?.name||'').trim(),catalog=payload.fusionCatalogV1===true;
        if(!name||name.length>200||d.type!=='compound'||!Array.isArray(d.parts)||d.parts.length<2||d.parts.length>50)throw Error('Se requieren de 2 a 50 modelos con nombre.');
        const ids=new Set(),names=new Set();
        const parts=d.parts.map(p=>{
            const pn=String(p?.name||'').trim(),r=p?.recipe,id=String(p?.id||'');
            if(!pn||pn.length>200||!/^vp_[a-f0-9]{32}$/i.test(id)||ids.has(id)||names.has(nameKey(pn))||r?.fusionOriginIdV1!==id.slice(3))throw Error('Modelos repetidos o procedencia inválida: '+pn);
            ids.add(id);names.add(nameKey(pn));
            const qty=r.fusionInitialQuantityV1;
            if((catalog?r.fusionCatalogV1!==true:(!Number.isSafeInteger(qty)||qty<1||qty>100000))||!Array.isArray(r.lines)||!Array.isArray(r.units)||!(r.lines.length||r.units.length)||r.lines.length+r.units.length>250)throw Error('Receta o cantidad inicial inválida: '+pn);
            const recipe={name:pn,vars:['cantidad'],lines:[],units:[],stockLinks:{lines:{},units:{}},...(catalog?{fusionCatalogV1:true}:{fusionInitialQuantityV1:qty}),fusionOriginIdV1:r.fusionOriginIdV1};
            const totals=new Map();
            for(const kind of ['lines','units']){
                const seen=new Set();
                for(const line of r[kind]){
                    const m=typeof line==='string'&&/^([^=\r\n]+)=(\d+(?:\.\d+)?)\*cantidad$/.exec(line);
                    const n=m&&Number(m[2]),label=m&&m[1].trim(),link=label&&Object.hasOwn(r.stockLinks?.[kind]||{},label)?r.stockLinks[kind][label]:'';
                    if(!m||!label||label.length>160||seen.has(nameKey(label))||!Number.isFinite(n)||n<=0||(kind==='units'&&!Number.isSafeInteger(n))||typeof link!=='string'||!link.trim()||['__proto__','constructor','prototype'].includes(label))throw Error('Material no válido o sin ficha de Stock: '+pn);
                    seen.add(nameKey(label));recipe[kind].push(label+'='+m[2]+'*cantidad');recipe.stockLinks[kind][label]=link;
                    if(kind==='lines')totals.set(label,n);
                }
            }
            if(totals.size){
                recipe.fusionCutsRequiredV1=true;recipe.commercialBarMmV1=6000;recipe.cutsV1={};
                for(const [label,total] of totals){
                    const cuts=Object.hasOwn(r.cutsV1||{},label)?r.cutsV1[label]:null;
                    if(!Array.isArray(cuts)||!cuts.length||cuts.length>2000||cuts.some(x=>!Number.isFinite(x?.mm)||x.mm<=0||!Number.isSafeInteger(x?.qty)||x.qty<1)||cuts.reduce((n,x)=>n+x.qty,0)>2000||Math.abs(cuts.reduce((n,x)=>n+x.mm*x.qty,0)-total)>.005)throw Error('Despiece incompleto o no coincide con los mm: '+pn+' / '+label);
                    recipe.cutsV1[label]=cuts.map(x=>({mm:x.mm,qty:x.qty}));
                }
                const geometry=window.LDHValidateCutGeometryV1(recipe,r.cutGeometryV1||{});
                if(Object.keys(geometry).length)recipe.cutGeometryV1=geometry;
                const preview=validateAssemblyPreview(r.assemblyPreviewV1,geometry,recipe.cutsV1);
                if(preview)recipe.assemblyPreviewV1=preview;
            }
            return {id,name:pn,recipe};
        });
        if(JSON.stringify(parts).length>300000)throw Error('El concepto supera el límite de seguridad de esta importación. Divide el conjunto en varios conceptos.');
        return {name,parts};
    }

export function validateRecipe(payload) {
    if (payload?.fusionCompoundV1 === true) {
        return {kind:'compound', ...validateCompoundFusion(payload)};
    }
        const concept = payload?.concepts?.[0];
        const name = typeof concept?.name === 'string' ? concept.name.trim() : '';
        if (payload?.format !== 'ldh_concepts_v2' || !Array.isArray(payload.concepts) || payload.concepts.length !== 1 ||
            !Array.isArray(payload.variableConceptsV1) || payload.variableConceptsV1.length || !name ||
            !Array.isArray(concept.units) || !Array.isArray(concept.lines) ||
            !(concept.lines.length || concept.units.length)) {
            throw new Error('Selecciona el JSON de un despiece exportado desde Fusion.');
        }

        const rows = [];
        for (const [kind, table, pattern] of [
            ['lines', 'cfgTblLines', /^([^=\r\n]+)=(\d+(?:\.\d+)?)\*cantidad$/],
            ['units', 'cfgTblUnits', /^([^=\r\n]+)=(\d+)\*cantidad$/]
        ]) {
            const links = concept.stockLinks?.[kind] || {};
            for (const line of concept[kind]) {
                const match = typeof line === 'string' && pattern.exec(line);
                const quantity = match && Number(match[2]);
                const valid = kind === 'units' ? Number.isSafeInteger(quantity) : Number.isFinite(quantity);
                if (!match || !match[1].trim() || !valid || quantity <= 0) {
                    throw new Error('El despiece contiene un material o una cantidad que no se puede importar.');
                }
                const material = match[1].trim();
                const id = Object.hasOwn(links, material) ? links[material] : '';
                rows.push({table, material, quantity: match[2], id: typeof id === 'string' ? id : ''});
            }
        }


    // Reject malformed optional cutting data before passing it to the real geometry validator.
    const cuts=concept.cutsV1;
    if(cuts !== undefined && (!cuts || typeof cuts !== 'object' || Array.isArray(cuts) || Object.entries(cuts).some(([k,v])=>!Array.isArray(v)||v.length>2000||v.some(x=>!Number.isFinite(x?.mm)||x.mm<=0||!Number.isSafeInteger(x?.qty)||x.qty<1)))) throw Error('Despiece no válido');
    const geometry=window.LDHValidateCutGeometryV1(concept,concept.cutGeometryV1||{});
    const assembly=validateAssemblyPreview(concept.assemblyPreviewV1,geometry,cuts);
    return {kind:'simple',name,rows,cuts:cuts||{},geometry,assembly};
}

