const captureSync = (() => {
  const views = ['Izquierda', 'Frontal', 'Derecha'];
  const endpointPattern = /^https:\/\/kubika-sync\.[a-z0-9-]+\.workers\.dev$/;
  const tokenPattern = /^[a-f0-9]{64}$/;
  let active;
  let starting = false;
  let timer;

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
    if (!session) return `<h2>Enviar fotos desde el móvil</h2>
      <label>Dirección del servicio <input id="capture-sync-endpoint" type="url"
        placeholder="https://kubika-sync.…workers.dev"></label>
      <label>Clave de Central <input id="capture-sync-key" type="password" autocomplete="off"></label>
      <button class="primary" onclick="captureSync.start()">Generar QR</button>
      <p id="capture-sync-status" aria-live="polite"></p>`;
    const qr = qrcode(0, 'M');
    qr.addData(session.link);
    qr.make();
    return `<h2>Captura desde el móvil</h2>${qr.createSvgTag(4, 16)}
      <p id="capture-sync-status" aria-live="polite">${session.status}</p>
      <div class="row">
        <button onclick="captureSync.copy()">Copiar enlace de captura</button>
        <button onclick="captureSync.close()">Cerrar captura</button>
      </div>`;
  }

  async function start() {
    if (starting || !current()) return;
    if (active) {
      localStatus('Cierra la captura abierta desde el levantamiento anterior.');
      return;
    }
    const projectId = current().id;
    const endpoint = document.getElementById('capture-sync-endpoint').value.trim().replace(/\/$/, '');
    const keyField = document.getElementById('capture-sync-key');
    if (!endpointPattern.test(endpoint) || !keyField.value) {
      localStatus('Introduce la dirección del Worker y la clave de Central.');
      return;
    }
    starting = true;
    try {
      const result = await request(endpoint, '/capture', keyField.value, {method: 'POST'});
      if (!result.ok) throw Error(result.status === 401 ? 'La clave de Central no es válida.' :
        'El servicio todavía no está disponible.');
      const data = await result.json();
      const url = new URL(location.pathname, location.origin);
      url.hash = new URLSearchParams({capture: data.id, sender: data.sender, endpoint}).toString();
      active = {...data, endpoint, projectId, link: url.href, versions: [],
        status: 'Escanea el QR. El enlace caduca en 30 minutos.'};
      keyField.value = '';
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
      active = null;
      clearTimeout(timer);
      render();
      localStatus('Captura cerrada. Las fotos recibidas siguen en tu levantamiento.');
    } catch {
      localStatus('No se pudo cerrar la captura. Vuelve a intentarlo.');
    }
  }

  async function copy() {
    if (!active) return;
    try {
      await navigator.clipboard.writeText(active.link);
      localStatus('Enlace de captura copiado.');
    } catch {
      localStatus('No se pudo copiar. Usa el QR.');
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
    if (!params.has('capture')) return false;
    const id = params.get('capture') || '';
    const key = params.get('sender') || '';
    const endpoint = params.get('endpoint') || '';
    document.getElementById('nav').hidden = true;
    const content = document.getElementById('content');
    if (!tokenPattern.test(id) || !tokenPattern.test(key) || !endpointPattern.test(endpoint)) {
      content.textContent = 'Enlace de captura inválido.';
      return true;
    }
    content.innerHTML = `<section class="panel"><h1>Captura KUBIKA</h1>
      <p>Mantén la referencia fija y visible en las tres fotos.</p>
      ${views.map((view, i) => `<label>${view}<input id="mobile-photo-${i}" type="file"
        accept="image/*" capture="environment"></label>
        <p id="mobile-status-${i}" role="status"></p>`).join('')}</section>`;
    views.forEach((_, i) => {
      const input = document.getElementById('mobile-photo-' + i);
      const status = document.getElementById('mobile-status-' + i);
      input.addEventListener('change', async () => {
        const file = input.files[0];
        if (!file) return;
        input.disabled = true;
        status.textContent = 'Enviando…';
        try {
          const blob = await jpeg(file);
          const result = await request(endpoint, '/capture/' + id + '/' + i, key, {
            method: 'PUT', body: blob, headers: {'Content-Type': 'image/jpeg'}
          });
          if (result.status === 410) throw Error('La captura ha caducado. Escanea un QR nuevo.');
          if (!result.ok) throw Error('No se pudo enviar. Vuelve a seleccionar la foto.');
          status.textContent = 'Enviada a Central.';
        } catch (error) {
          status.textContent = error.message;
        } finally {
          input.value = '';
          input.disabled = false;
        }
      });
    });
    return true;
  }

  return {panel, start, close, copy, phone};
})();
