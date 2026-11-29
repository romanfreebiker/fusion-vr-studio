const captureSync = (() => {
  const views = ['Izquierda', 'Frontal', 'Derecha'];
  const endpointPattern = /^https:\/\/kubika-sync\.[a-z0-9-]+\.workers\.dev$/;
  const tokenPattern = /^[a-f0-9]{64}$/;
  let active;
  let starting = false;
  let timer;
  let pairingTimer;
  const centralKey = 'kubika:paired-central';
  const mobileKey = 'kubika:paired-mobile';

  function stored(key) {
    try { return JSON.parse(localStorage.getItem(key)); } catch { return null; }
  }

  function pairPath(pair, action) {
    return '/pair/' + pair.id + '/' + action;
  }

  function mobileLink(pair) {
    const url = new URL(location.pathname, location.origin);
    const params = new URLSearchParams({capture: pair ? 'pair' : 'mobile'});
    if (pair) {
      params.set('id', pair.id);
      params.set('invitation', pair.invitation);
      params.set('endpoint', pair.endpoint);
    }
    url.hash = params.toString();
    return url.href;
  }

  function request(endpoint, path, key, options = {}) {
    const headers = new Headers(options.headers);
    headers.set('Authorization', 'Bearer ' + key);
    return fetch(endpoint + path, {...options, headers, cache: 'no-store',
      referrerPolicy: 'no-referrer', signal: AbortSignal.timeout(20_000)});
  }

  function localStatus(text) {
    const el = document.getElementById('capture-sync-status');
    if (el) el.textContent = text;
  }

  function panel(project) {
    const session = active?.projectId === project.id ? active : null;
    const pair = stored(centralKey);
    if (!session && pair?.joined) return `<h2>Captura desde el móvil</h2>
      <p>Móvil vinculado. Abre la pantalla de captura de KUBIKA en el móvil.</p>
      <button class="primary" onclick="captureSync.start()">Recibir fotos en este levantamiento</button>
      <button onclick="captureSync.unpair()">Desvincular móvil</button>
      <p id="capture-sync-status" aria-live="polite"></p>`;
    if (!session && pair) {
      clearTimeout(pairingTimer);
      pairingTimer = setTimeout(() => checkPair(pair), 1500);
      const qr = qrcode(0, 'M');
      qr.addData(mobileLink(pair));
      qr.make();
      return `<h2>Vincula tu móvil</h2>${qr.createSvgTag(4, 16)}
        <p id="capture-sync-status" aria-live="polite">Escanea el QR una vez. Caduca en 10 minutos.</p>
        <button onclick="captureSync.unpair()">Cancelar vinculación</button>`;
    }
    if (!session) return `<h2>Vincular el móvil a Central</h2>
      <label>Dirección del servicio <input id="capture-sync-endpoint" type="url"
        placeholder="https://kubika-sync.…workers.dev"></label>
      <label>Clave de Central <input id="capture-sync-key" type="password" autocomplete="off"></label>
      <button class="primary" onclick="captureSync.beginPair()">Vincular móvil</button>
      <p id="capture-sync-status" aria-live="polite"></p>`;
    return `<h2>Recibiendo fotos del móvil</h2>
      <p id="capture-sync-status" aria-live="polite">${session.status}</p>
      <button onclick="captureSync.close()">Cerrar captura</button>`;
  }

  async function beginPair() {
    if (starting) return;
    const endpoint = document.getElementById('capture-sync-endpoint').value.trim().replace(/\/$/, '');
    const field = document.getElementById('capture-sync-key');
    if (!endpointPattern.test(endpoint) || !field.value) {
      localStatus('Introduce la dirección del Worker y la clave de Central.');
      return;
    }
    starting = true;
    try {
      const result = await request(endpoint, '/pair', field.value, {method: 'POST'});
      if (!result.ok) throw Error(result.status === 401 ? 'La clave de Central no es válida.' :
        'El servicio todavía no está disponible.');
      const pair = {...await result.json(), endpoint};
      localStorage.setItem(centralKey, JSON.stringify(pair));
      field.value = '';
      render();
    } catch (error) {
      localStatus(error.message);
    } finally {
      starting = false;
    }
  }

  async function checkPair(pair) {
    try {
      const result = await request(pair.endpoint, pairPath(pair, 'central'), pair.admin);
      if (stored(centralKey)?.id !== pair.id) return;
      const paired = result.ok && (await result.json()).joined;
      if (result.status === 410 || (!paired && pair.expires <= Date.now())) {
        localStorage.removeItem(centralKey);
        render();
        localStatus('La invitación ha caducado.');
        return;
      }
      if (paired) {
        delete pair.invitation;
        pair.joined = true;
        localStorage.setItem(centralKey, JSON.stringify(pair));
        render();
        return;
      }
    } catch {
      localStatus('Esperando al móvil. Reintentando conexión…');
    }
    if (stored(centralKey)?.id === pair.id) {
      clearTimeout(pairingTimer);
      pairingTimer = setTimeout(() => checkPair(pair), 2500);
    }
  }

  async function unpair() {
    const pair = stored(centralKey);
    if (!pair) return;
    try {
      if (active) {
        await close();
        if (active) return;
      }
      const result = await request(pair.endpoint, pairPath(pair, 'central'), pair.admin, {method: 'DELETE'});
      if (!result.ok && result.status !== 410) throw Error();
      localStorage.removeItem(centralKey);
      clearTimeout(pairingTimer);
      render();
    } catch {
      localStatus('No se pudo desvincular el móvil.');
    }
  }

  async function start() {
    if (starting || !current()) return;
    if (active) {
      localStatus('Cierra la captura abierta desde el levantamiento anterior.');
      return;
    }
    const project = current();
    const pair = stored(centralKey);
    if (!pair?.joined) return;
    starting = true;
    try {
      const result = await request(pair.endpoint, '/capture', pair.admin, {
        method: 'POST', headers: {'X-Kubika-Pair': pair.id}
      });
      if (!result.ok) throw Error('No se pudo preparar la recepción.');
      const data = await result.json();
      const target = await request(pair.endpoint, pairPath(pair, 'target'), pair.admin, {
        method: 'PUT', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({id: data.id, sender: data.sender, expires: data.expires,
          name: project.name.slice(0, 120)})
      });
      if (!target.ok) throw Error('El móvil no pudo recibir el levantamiento.');
      active = {...data, endpoint: pair.endpoint, projectId: project.id, versions: [],
        status: 'Listo para recibir fotos del móvil durante 30 minutos.'};
      render();
      poll(active);
    } catch (error) {
      localStatus(error.message);
    } finally {
      starting = false;
    }
  }

  async function poll(session) {
    try {
      const path = '/capture/' + session.id;
      const result = await request(session.endpoint, path, session.receiver);
      if (result.status === 410) {
        active = null;
        if (current()?.id === session.projectId && tab === 1) render();
        localStatus('La captura ha caducado.');
        return;
      }
      if (!result.ok) throw Error();
      const versions = await result.json();
      for (const [slot, version] of versions.entries()) {
        if (!version || version === session.versions[slot]) continue;
        const img = await request(session.endpoint, path + '/' + slot, session.receiver);
        if (!img.ok) continue;
        const read = new FileReader();
        const src = await new Promise((resolve, reject) => {
          read.onload = () => resolve(read.result);
          read.onerror = reject;
          img.blob().then(blob => read.readAsDataURL(blob)).catch(reject);
        });
        if (active !== session) return;
        const project = projects.find(p => p.id === session.projectId);
        if (!project) { await close(); return; }
        project.photos[slot] = src;
        edgeCalibration.clearView(project,slot);
        if (project.calibrationPoints) delete project.calibrationPoints[slot];
        if (project.extraCalibrationPoints) delete project.extraCalibrationPoints[slot];
        save(project);
        session.versions[slot] = img.headers.get('X-Photo-Version');
        if (current() === project) render();
      }
      session.status = session.versions.filter(Boolean).length + '/3 fotos recibidas del móvil.';
    } catch {
      session.status = 'Conexión interrumpida. Reintentando…';
    } finally {
      if (active === session) {
        if (current()?.id === session.projectId && tab === 1) localStatus(session.status);
        timer = setTimeout(() => poll(session), 3500);
      }
    }
  }

  async function close() {
    const session = active;
    if (!session) return;
    try {
      const result = await request(session.endpoint, '/capture/' + session.id,
        session.receiver, {method: 'DELETE'});
      if (!result.ok && result.status !== 410) throw Error();
      const pair = stored(centralKey);
      if (pair) {
        await request(pair.endpoint, pairPath(pair, 'target'), pair.admin, {
          method: 'DELETE', headers: {'X-Kubika-Target': session.id}
        }).catch(() => {});
      }
      active = null;
      clearTimeout(timer);
      render();
      localStatus('Captura cerrada. Las fotos recibidas siguen en tu levantamiento.');
    } catch {
      localStatus('No se pudo cerrar la captura. Vuelve a intentarlo.');
    }
  }

  async function jpeg(file) {
    if (file.size > 30_000_000) throw Error('Elige una foto de menos de 30 MB.');
    const image = await createImageBitmap(file);
    try {
      const canvas = document.createElement('canvas');
      const ctx = canvas.getContext('2d', {alpha: false});
      for (const edge of [2400, 1920, 1440]) {
        const scale = Math.min(1, edge / Math.max(image.width, image.height));
        canvas.width = Math.max(1, Math.round(image.width * scale));
        canvas.height = Math.max(1, Math.round(image.height * scale));
        ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
        const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.84));
        if (blob && blob.size <= 1_500_000) return blob;
      }
      throw Error('No se pudo reducir el tamaño de la foto.');
    } finally {
      image.close();
    }
  }

  function phone() {
    const params = new URLSearchParams(location.hash.slice(1));
    const mode = params.get('capture');
    if (mode !== 'pair' && mode !== 'mobile') return false;
    document.getElementById('nav').hidden = true;
    const content = document.getElementById('content');
    content.innerHTML = `<section class="panel"><h1>KUBIKA · Captura móvil</h1>
      <p id="phone-target" role="status"></p>
      <div id="phone-controls" hidden>
        <p>Mantén la referencia fija y visible en las tres fotos.</p>
        ${views.map((view, i) => `<label>${view}<input id="mobile-photo-${i}" type="file"
          accept="image/*" capture="environment" disabled></label>
          <p id="mobile-status-${i}" role="status"></p>`).join('')}
      </div></section>`;
    const message = document.getElementById('phone-target');
    const controls = document.getElementById('phone-controls');
    const inputs = views.map((_, i) => document.getElementById('mobile-photo-' + i));
    const statuses = views.map((_, i) => document.getElementById('mobile-status-' + i));
    const opened = [];
    const sending = new Set();
    let target;

    async function refresh(pair) {
      try {
        const result = await request(pair.endpoint, pairPath(pair, 'phone'), pair.phone);
        if (result.status === 401 || result.status === 410) {
          controls.hidden = true;
          localStorage.removeItem(mobileKey);
          message.textContent = 'Móvil desvinculado. Escanea un nuevo QR desde Central.';
          return;
        }
        if (!result.ok) throw Error();
        const next = await result.json();
        if (target?.id !== next?.id) {
          statuses.forEach(status => { status.textContent = ''; });
        }
        target = next;
        controls.hidden = !target;
        message.textContent = target ? 'Destino: ' + target.name :
          'Móvil vinculado. Activa la recepción en el levantamiento desde Central.';
        inputs.forEach((input, i) => { input.disabled = !target || sending.has(i); });
      } catch {
        message.textContent = 'Reconectando con Central…';
      }
      setTimeout(() => refresh(pair), 3500);
    }

    async function connect() {
      let pair = stored(mobileKey);
      if (mode === 'pair') {
        const id = params.get('id') || '';
        const invite = params.get('invitation') || '';
        const endpoint = params.get('endpoint') || '';
        if (!tokenPattern.test(id) || !tokenPattern.test(invite) || !endpointPattern.test(endpoint)) {
          message.textContent = 'Invitación inválida.';
          return;
        }
        try {
          const result = await request(endpoint, '/pair/' + id + '/join', invite, {method: 'POST'});
          if (!result.ok) throw Error();
          pair = {id, endpoint, ...await result.json()};
          localStorage.setItem(mobileKey, JSON.stringify(pair));
          history.replaceState(null, '', mobileLink());
        } catch {
          message.textContent = 'No se pudo vincular el móvil. Genera un QR nuevo desde Central.';
          return;
        }
      }
      if (!pair) {
        message.textContent = 'Escanea una vez el QR de vinculación de KUBIKA Central.';
        return;
      }
      refresh(pair);
      inputs.forEach((input, i) => {
        input.addEventListener('click', () => { opened[i] = target; });
        input.addEventListener('change', async () => {
          const file = input.files[0];
          const destination = opened[i] || target;
          opened[i] = null;
          if (!file || !destination) return;
          if (destination.id !== target?.id) {
            statuses[i].textContent = 'El destino cambió. Comprueba el levantamiento y vuelve a elegir la foto.';
            input.value = '';
            return;
          }
          sending.add(i);
          input.disabled = true;
          statuses[i].textContent = 'Enviando…';
          try {
            const blob = await jpeg(file);
            if (destination.id !== target?.id) throw Error('El levantamiento cambió durante el envío.');
            const result = await request(pair.endpoint, '/capture/' + destination.id + '/' + i,
              destination.sender, {method: 'PUT', body: blob, headers: {'Content-Type': 'image/jpeg'}});
            if (result.status === 410) throw Error('La recepción se ha cerrado en Central.');
            if (!result.ok) throw Error('No se pudo enviar. Vuelve a seleccionar la foto.');
            statuses[i].textContent = 'Enviada a «' + destination.name + '».';
          } catch (error) {
            statuses[i].textContent = error.message;
          } finally {
            sending.delete(i);
            input.value = '';
            input.disabled = !target;
          }
        });
      });
    }
    connect();
    return true;
  }

  return {panel, beginPair, unpair, start, close, phone};
})();
