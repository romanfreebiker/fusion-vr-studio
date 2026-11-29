const edgeCalibration = (() => {
  const labels = ['Izquierda', 'Frontal', 'Derecha'];
  const cache = new Map();
  let selection;
  let draft;
  let showCandidates = true;
  let magnet = true;

  function detect(pixels, width, height) {
    const gray = new Float32Array(width * height);
    for (let i = 0; i < gray.length; i++) {
      gray[i] = 0.299 * pixels[4*i] + 0.587 * pixels[4*i+1] + 0.114 * pixels[4*i+2];
    }
    const bins = 60;
    const radius = Math.ceil(Math.hypot(width, height) / 2);
    const stride = 2 * radius + 1;
    const votes = new Uint32Array(bins * stride);
    const angles = Array.from({length: bins}, (_, i) => {
      const a = Math.PI * i / bins;
      return [Math.cos(a), Math.sin(a)];
    });
    const points = [];
    for (let y = 1; y < height - 1; y++) {
      for (let x = 1; x < width - 1; x++) {
        const i = y * width + x;
        const dx = gray[i+1] - gray[i-1];
        const dy = gray[i+width] - gray[i-width];
        const strength = Math.hypot(dx, dy);
        if (strength < 34) continue;
        const bin = Math.round(Math.atan2(dy, dx) * bins / Math.PI);
        const u = x - width / 2, v = y - height / 2;
        points.push({u, v});
        for (let d = -2; d <= 2; d++) {
          const a = (bin + d + 2 * bins) % bins;
          const [c, s] = angles[a];
          const r = Math.round(c*u+s*v) + radius;
          votes[a * stride + r] += Math.min(100, strength);
        }
      }
    }
    const peaks = [];
    for (let a = 0; a < bins; a++) {
      for (let r = 2; r < stride - 2; r++) {
        const i = a * stride + r;
        if (votes[i] < 1100 || votes[i] < votes[i-1] || votes[i] < votes[i+1]) continue;
        peaks.push({a, r: r-radius, votes: votes[i]});
      }
    }
    const lines = [];
    const normalized = (u, v) => ({x: (u + width/2) / width, y: (v + height/2) / height});
    for (const peak of peaks.sort((a,b) => b.votes-a.votes).slice(0, 120)) {
      const [c, s] = angles[peak.a];
      const support = new Set();
      for (const {u, v} of points) {
        if (Math.abs(c*u+s*v-peak.r) < 1.5) support.add(Math.round(-s*u+c*v));
      }
      const positions = [...support].sort((a,b) => a-b);
      let start = positions[0], previous = start;
      const runs = [];
      for (const t of positions.slice(1)) {
        if (t-previous > 9) { runs.push([start, previous]); start = t; }
        previous = t;
      }
      if (positions.length) runs.push([start, previous]);
      for (const [from,to] of runs.sort((a,b) => (b[1]-b[0])-(a[1]-a[0])).slice(0, 2)) {
        if (to-from < 30) continue;
        const a = normalized(c*peak.r-s*from, s*peak.r+c*from);
        const b = normalized(c*peak.r-s*to, s*peak.r+c*to);
        if ([a,b].some(p => p.x < 0 || p.x > 1 || p.y < 0 || p.y > 1)) continue;
        const near = lines.some(line => {
          const mid = {x:(a.x+b.x)/2,y:(a.y+b.y)/2};
          const other = {x:(line.a.x+line.b.x)/2,y:(line.a.y+line.b.y)/2};
          const angle = Math.abs(peak.a-line.angle);
          return Math.min(angle,bins-angle) < 4 && distance(mid, other, width, height) < 16;
        });
        if (!near) lines.push({a,b,angle:peak.a,length:to-from});
      }
      if (lines.length >= 40) break;
    }
    return {lines, gray, width, height};
  }

  function distance(a, b, width, height) {
    return Math.hypot((a.x-b.x)*width, (a.y-b.y)*height);
  }

  function projection(point, a, b, w, h) {
    const dx=(b.x-a.x)*w, dy=(b.y-a.y)*h;
    const t=Math.max(0,Math.min(1,((point.x-a.x)*w*dx+(point.y-a.y)*h*dy)/(dx*dx+dy*dy)));
    return {x:a.x+t*(b.x-a.x),y:a.y+t*(b.y-a.y)};
  }

  function snap(point, lines, w, h, tolerance) {
    let best, limit=tolerance;
    function consider(p, bias) {
      const cost = distance(point,p,w,h)*bias;
      if (cost < limit) { best=p; limit=cost; }
    }
    for (const {a,b} of lines) {
      consider(projection(point,a,b,w,h),1);
      if (distance(point,a,w,h)<tolerance) consider(a,0.45);
      if (distance(point,b,w,h)<tolerance) consider(b,0.45);
    }
    return best;
  }

  function analyze(img) {
    if (cache.has(img.src)) return cache.get(img.src);
    const canvas = document.createElement('canvas');
    const scale = Math.min(1, 480 / Math.max(img.naturalWidth, img.naturalHeight));
    canvas.width = Math.max(1, Math.round(img.naturalWidth * scale));
    canvas.height = Math.max(1, Math.round(img.naturalHeight * scale));
    const context = canvas.getContext('2d', {willReadFrequently:true});
    context.drawImage(img,0,0,canvas.width,canvas.height);
    const data = detect(context.getImageData(0,0,canvas.width,canvas.height).data,canvas.width,canvas.height);
    if (cache.size >= 9) cache.delete(cache.keys().next().value);
    cache.set(img.src,data);
    return data;
  }

  function edges(p) {
    return Array.isArray(p.measuredEdges) ? p.measuredEdges.filter(e => e &&
      /^[a-f0-9-]{36}$/.test(String(e.id)) && ['X','Y','Z'].includes(e.axis) &&
      typeof e.name === 'string' && e.views && typeof e.views === 'object') : [];
  }

  function chosen(p, axes) {
    const visible = edges(p).filter(e => axes.includes(e.axis));
    if(selection?.project === p.id) return visible.find(e=>e.id===selection.edge) || visible[0];
    return visible[0];
  }

  function panel(p, axes, names) {
    const list = edges(p).filter(e=>axes.includes(e.axis));
    const active = chosen(p,axes);
    queueMicrotask(mount);
    return `<h3>Aristas de referencia</h3>
      <p>Elige un eje y crea una arista. En cada foto, toca los mismos extremos A y B. Pulsa «No visible» si faltan. El imán se puede desactivar.</p>
      <div class="row">
        <select id="edge-axis" aria-label="Eje de la arista">${axes.map(a=>`<option value="${a}" ${a===active?.axis?'selected':''}>${a} · ${names[a]}</option>`).join('')}</select>
        <button onclick="edgeCalibration.add()">Añadir arista</button>
        <label><input type="checkbox" ${magnet?'checked':''} onchange="edgeCalibration.toggle('magnet',this.checked)"> Imán</label>
        <label><input type="checkbox" ${showCandidates?'checked':''} onchange="edgeCalibration.toggle('lines',this.checked)"> Cantos detectados</label>
      </div>
      ${list.length?`<label>Arista activa<select onchange="edgeCalibration.select(this.value)">${list.map(e=>`<option value="${e.id}" ${active===e || active?.id===e.id?'selected':''}>${e.axis} · ${esc(e.name)}</option>`).join('')}</select></label>
      <div class="row"><label>Nombre<input value="${esc(active.name)}" onchange="edgeCalibration.update('name',this.value)"></label>
      <label>Medida real de esta arista (mm)<input type="number" min="0.01" step="any" value="${esc(active.length)}" onchange="edgeCalibration.update('length',this.value)"></label>
      <button onclick="edgeCalibration.remove()">Quitar arista</button></div>`:''}
      <div class="photos">${p.photos.map((src,i)=>src?`<div class="photo" data-edge-view="${i}">
        <h3>${labels[i]}</h3>
        <div class="edge-photo"><img src="${esc(src)}" draggable="false" alt="${labels[i]}"><canvas aria-hidden="true"></canvas></div>
        <p class="edge-status" aria-live="polite"></p>
        <button class="edge-accept" hidden>Confirmar coincidencia propuesta</button>
        ${active?`<div class="row"><button onclick="edgeCalibration.visibility(${i},true)">No visible</button>
        <button onclick="edgeCalibration.visibility(${i},false)">Borrar marcas</button></div>`:''}</div>`:'').join('')}</div>`;
  }

  function currentEdge() {
    const p=current();
    if (!p) return;
    const axes=p.calibrationMode==='volume'?['X','Y','Z']:p.calibrationMode==='plane'?['X','Z']:['X'];
    return chosen(p,axes);
  }

  function add() {
    const p=current(), axis=document.getElementById('edge-axis')?.value;
    if (!p || !['X','Y','Z'].includes(axis)) return;
    const list=edges(p);
    const length=axis==='X'?p.reference:p['reference'+axis];
    const edge={id:crypto.randomUUID(),axis,name:'Arista '+axis+' '+(list.filter(e=>e.axis===axis).length+1),length:length??'',views:{}};
    p.measuredEdges=[...list,edge];
    selection={project:p.id,edge:edge.id};
    draft=null;
    save(p);
    render();
  }

  function change(fn) {
    const p=current(), e=currentEdge();
    if (!p || !e) return;
    fn(e,p);
    draft=null;
    save(p);
    render();
  }

  function select(id) {
    selection={project:current()?.id,edge:id};
    draft=null;
    render();
  }

  function update(key,value) {
    change(e=>{ e[key]=key==='name'?(value.trim().slice(0,80) || 'Arista '+e.axis):value; });
  }

  function visibility(i, hidden) {
    change(e=>{ if(hidden) e.views[i]={hidden:true}; else delete e.views[i]; });
  }

  function remove() {
    change((e,p)=>{p.measuredEdges=edges(p).filter(x=>x.id!==e.id);});
  }

  function toggle(setting, value) {
    if (setting==='magnet') magnet=value;
    else showCandidates=value;
    render();
  }

  function patch(data, point, step) {
    const values=[];
    for(let y=-3;y<=3;y++) for(let x=-3;x<=3;x++){
      const px=Math.round(point.x*data.width+x*step), py=Math.round(point.y*data.height+y*step);
      if(px<0||py<0||px>=data.width||py>=data.height) return null;
      values.push(data.gray[py*data.width+px]);
    }
    const mean=values.reduce((a,b)=>a+b,0)/values.length;
    const centered=values.map(value=>value-mean);
    const length=Math.hypot(...centered);
    return length<48?null:centered.map(value=>value/length);
  }

  function suggest(edge, view, target, project) {
    const matches=[];
    for (const [index, saved] of Object.entries(edge.views)) {
      if (Number(index)===view || saved?.points?.length!==2) continue;
      const source=cache.get(project.photos[index]);
      if(!source) continue;
      const reference=saved.points.map(p=>patch(source,p,2));
      if(reference.some(p=>!p)) continue;
      const similarity=(a,b)=>a&&b?a.reduce((v,n,i)=>v+n*b[i],0):-1;
      for (const {a,b} of target.lines) {
        let best={score:-1};
        for (const step of [1,2,3]) {
          const first=patch(target,a,step), last=patch(target,b,step);
          for (const [pa,pb,points] of [[first,last,[a,b]],[last,first,[b,a]]]){
            const score=Math.min(similarity(reference[0],pa),similarity(reference[1],pb));
            if(score>best.score) best={score,points};
          }
        }
        matches.push(best);
      }
    }
    matches.sort((a,b)=>b.score-a.score);
    return matches[0]?.score>=0.84 && matches[0].score-(matches[1]?.score??-1)>0.08
      ? matches[0].points : null;
  }

  function mount() {
    const project=current();
    const edge=currentEdge();
    for (const view of document.querySelectorAll('[data-edge-view]')) {
      const i=Number(view.dataset.edgeView);
      const img=view.querySelector('img'), canvas=view.querySelector('canvas');
      const status=view.querySelector('.edge-status');
      const ctx=canvas.getContext('2d');
      const accept=view.querySelector('.edge-accept');
      let data, hover, proposal;
      const saved=edge?.views[i];
      const marked=Array.isArray(saved?.points)?saved.points.filter(p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y)).slice(0,2):[];
      let points=draft?.edge===edge?.id && draft?.view===i ? draft.points : marked;
      function repaint() {
        const w=img.clientWidth, h=img.clientHeight;
        if (!w||!h) return;
        if (canvas.width!==w) canvas.width=w;
        if (canvas.height!==h) canvas.height=h;
        ctx.clearRect(0,0,w,h);
        const line=(a,b,color,width)=>{
          ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(a.x*w,a.y*h);
          ctx.lineTo(b.x*w,b.y*h);ctx.stroke();
        };
        if (showCandidates && data) for(const l of data.lines) line(l.a,l.b,'rgba(64,229,255,.62)',1.4);
        if (proposal && !points.length) {
          line(proposal[0],proposal[1],'#eeb8ff',3);
          proposal.forEach((p,i)=>dot(p,'#eeb8ff',i?'B':'A'));
        }
        if (points.length===2) line(points[0],points[1],'#ffad28',3);
        if (points.length===1 && hover) line(points[0],hover,'#ffad28',2);
        for(const [j,p] of points.entries()) dot(p,'#ffad28',j===0?'A':'B');
        if (hover) dot(hover,'#ff394f');
        function dot(p,color,label) {
          ctx.beginPath();ctx.arc(p.x*w,p.y*h,5,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();
          ctx.strokeStyle='#111';ctx.lineWidth=1;ctx.stroke();
          if(label){ctx.font='bold 14px system-ui';ctx.lineWidth=3;ctx.strokeText(label,p.x*w+8,p.y*h-7);ctx.fillStyle='white';ctx.fillText(label,p.x*w+8,p.y*h-7);}
        }
      }
      function message() {
        status.textContent = saved?.hidden && !points.length ? 'No visible en esta toma.' :
          edge ? (points.length===2?'A y B confirmados. Pulsa para volver a marcarlos.':
            points.length===1?'Marca el extremo B.':'Marca el extremo A.') :
          (data ? data.lines.length+' cantos candidatos. Añade una arista para marcarla.':'Buscando cantos…');
      }
      function pick(event) {
        const rect=img.getBoundingClientRect();
        const p={x:(event.clientX-rect.left)/rect.width,y:(event.clientY-rect.top)/rect.height};
        return magnet && data ? snap(p,data.lines,rect.width,rect.height,event.pointerType==='touch'?18:12) || p : p;
      }
      function ready() {
        if (!view.isConnected || !img.naturalWidth) return;
        try { data=analyze(img); } catch { status.textContent='Detección no disponible. Puedes marcar a mano.'; return; }
        repaint(); message();
        if(edge && !saved && !points.length) {
          setTimeout(()=>{
            if(!view.isConnected || points.length) return;
            proposal=suggest(edge,i,data,project);
            accept.hidden=!proposal;
            repaint();
          },150);
        }
      }
      accept.addEventListener('click',()=>{
        if(!proposal || project!==current() || edge!==currentEdge()) return;
        edge.views[i]={points:proposal};draft=null;save(project);render();
      });
      img.addEventListener('pointermove',event=>{if(edge){hover=pick(event);repaint();}});
      img.addEventListener('pointerleave',()=>{hover=null;repaint();});
      img.addEventListener('pointerup',event=>{
        if (!edge || project!==current() || edge!==currentEdge() || event.button!==0) return;
        const p=pick(event);
        if (points.length===1 && distance(points[0],p,img.clientWidth,img.clientHeight)<4) return;
        if (points.length===1) {
          edge.views[i]={points:[points[0],p]};draft=null;save(project);render();
        } else {
          proposal=null;accept.hidden=true;
          points=[p];draft={edge:edge.id,view:i,points};hover=null;message();repaint();
        }
      });
      if(img.complete) ready(); else img.addEventListener('load',ready,{once:true});
      if(typeof ResizeObserver==='function') {
        const observer=new ResizeObserver(()=>{if(view.isConnected)repaint();else observer.disconnect();});
        observer.observe(img);
      }
      message();
    }
  }

  function clearView(project,i) {
    for (const edge of edges(project)) delete edge.views[i];
    draft=null;
  }

  return {panel,add,select,update,visibility,remove,toggle,clearView,detect,snap};
})();
