(() => {
  const configured = document.querySelector('meta[name="eskala-central-repository"]')?.content;
  if(location.origin!=='https://romanfreebiker.github.io')return;
  if (!configured) return;
  const service = new URL(configured);
  if (service.protocol !== 'https:' || service.username || service.password || service.pathname !== '/' ||
    service.search || service.hash) throw Error('Dirección de Central no válida');

  const key = 'eskala-central-session-legacy-server-v1';
  const permissionsKey='eskala-permissions-central-v162';
  const sessionId = /^[a-f0-9]{64}$/;
  let token = '';
  let branch = '';
  let pending;
  let revision = 0;
  function read() {
    try { return localStorage.getItem(key) || ''; } catch { return ''; }
  }
  function save(value) {
    try {
      if (value) { localStorage.setItem(key, value); localStorage.setItem(permissionsKey,value); }
      else { if(localStorage.getItem(permissionsKey)===localStorage.getItem(key))localStorage.removeItem(permissionsKey); localStorage.removeItem(key); }
    } catch {}
  }
  async function send(path, options = {}, bearer = token) {
    if (!path.startsWith('/') || path.startsWith('//')) throw Error('Ruta de Central no válida');
    const url = new URL('/legacy'+path, service.origin);
    if (url.origin !== service.origin) throw Error('Ruta de Central no válida');
    // GitHub API version is set by the Worker, not by the browser.
    // Only send headers permitted by the Central CORS policy.
    const headers = new Headers();
    const requested = new Headers(options.headers);
    for (const name of ['Accept', 'Content-Type']) {
      if (requested.has(name)) headers.set(name, requested.get(name));
    }
    if (bearer) headers.set('Authorization', 'Bearer ' + bearer);
    return fetch(url.href, {...options, headers, credentials: 'omit', cache: 'no-store', redirect: 'error'});
  }
  async function checked(response) {
    const result = await response.json();
    if (!response.ok) throw Object.assign(Error(result.error || 'Central no está disponible.'), {status: response.status});
    return result;
  }
  function logout() {
    ++revision;
    token = '';
    branch = '';
    save('');
  }
  async function restore() {
    if (pending) return pending;
    const stored = token || read();
    if (!sessionId.test(stored)) return false;
    const currentRevision = revision;
    pending = (async () => {
      const response = await send('/status', {}, stored);
      if (currentRevision !== revision) return false;
      if (response.status === 401 || response.status === 403) {
        logout();
        return false;
      }
      const result = await checked(response);
      if (currentRevision !== revision) return false;
      if (result.repository!=='romanfreebiker/fusion-vr-studio'||result.role !== 'central' || !/^[a-zA-Z0-9][a-zA-Z0-9_-]{0,80}$/.test(result.branch || '')) {
        throw Error('Sesión de Central no válida.');
      }
      token = stored;
      save(token);
      branch = result.branch;
      return true;
    })().finally(() => { pending = null; });
    return pending;
  }
  async function login(password) {
    const response = await send('/login', {
      method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({password}),
    }, '');
    const result = await checked(response);
    if (!sessionId.test(result.token || '')) throw Error('Sesión de Central no válida.');
    token = result.token;
    save(token);
    const oldPending = pending;
    ++revision;
    if (oldPending) await oldPending.catch(() => {});
    if (!await restore()) throw Error('No se pudo autorizar Central.');
  }
  addEventListener('storage', event => {
    if (event.key === key && !event.newValue) {
      ++revision;
      token = '';
      branch = '';
      dispatchEvent(new Event('eskala-central-session-ended'));
    }
  });
  window.EskalaCentralRepository = {send, checked, login, logout, restore,
    token: () => token, branch: () => branch};
})();
