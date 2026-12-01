(() => {
  const service = 'https://eskala-auth.roman62.workers.dev';
  const channel = typeof BroadcastChannel === 'function' ? new BroadcastChannel('eskala-central-auth') : null;
  let session = null;
  let restoration = null;
  let revision = 0;
  const listeners = new Set();
  const legacyKey = 'fusion-vr-studio-auth-v1';
  for (const storageName of ['localStorage', 'sessionStorage']) {
    try { window[storageName].removeItem(legacyKey); } catch {}
  }

  function update(next) {
    session = next;
    for (const listener of listeners) listener(session);
  }

  async function call(path, body = {}) {
    const response = await fetch(service + path, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      cache: 'no-store',
      signal: AbortSignal.timeout(20000),
      body: JSON.stringify(body),
    });
    const data = await response.json();
    if (response.status === 401) return { status: 'disconnected' };
    if (!response.ok) throw Error(data.error || 'No se pudo consultar la autorización de GitHub.');
    return data;
  }

  function restore() {
    if (restoration) return restoration;
    const currentRevision = revision;
    restoration = call('/session').then(data => {
      if (currentRevision === revision && data.status !== 'pending') {
        update(data.status === 'connected' ? data : null);
      }
      return data;
    }).finally(() => { restoration = null; });
    return restoration;
  }

  channel?.addEventListener('message', event => {
    if (event.data === 'logout') {
      revision++;
      update(null);
    }
  });

  window.EskalaGitHub = {
    restore,
    token: () => session?.expiresAt > Date.now() ? session.token : '',
    onSession: listener => listeners.add(listener),
    start: remember => {
      revision++;
      return call('/start', { remember });
    },
    async poll() {
      const currentRevision = revision;
      const result = await call('/poll');
      if (currentRevision === revision && result.status === 'connected') update(result);
      return result;
    },
    async logout() {
      revision++;
      await call('/logout');
      update(null);
      channel?.postMessage('logout');
    },
  };
})();
