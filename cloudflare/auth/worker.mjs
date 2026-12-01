const site = 'https://romanfreebiker.github.io';
const cookieName = '__Host-eskala_central';
const cookieFlags = 'Path=/; Secure; HttpOnly; SameSite=None; Partitioned';
const day = 86400;
const accountId = 359769588;
const repositoryId = '1467316491';
const repository = 'romanfreebiker/fusion-vr-studio';
const textEncoder = new TextEncoder();

function reply(body, status = 200, cookie) {
  const headers = {
    'Access-Control-Allow-Origin': site,
    'Access-Control-Allow-Credentials': 'true',
    'Cache-Control': 'no-store',
    'Content-Type': 'application/json',
    'X-Content-Type-Options': 'nosniff',
    Vary: 'Origin',
  };
  if (cookie) headers['Set-Cookie'] = cookie;
  return new Response(JSON.stringify(body), { status, headers });
}

function cookie(value, maxAge) {
  return `${cookieName}=${value}; ${cookieFlags}${maxAge == null ? '' : '; Max-Age=' + maxAge}`;
}

const clearCookie = cookie('', 0);

function hex(bytes) {
  return Array.from(new Uint8Array(bytes), x => x.toString(16).padStart(2, '0')).join('');
}

async function hash(value) {
  return hex(await crypto.subtle.digest('SHA-256', textEncoder.encode(value)));
}

async function githubForm(path, params) {
  const response = await fetch('https://github.com/login/' + path, {
    method: 'POST',
    headers: { Accept: 'application/json', 'Content-Type': 'application/x-www-form-urlencoded' },
    body: new URLSearchParams(params).toString(),
    signal: AbortSignal.timeout(8000),
    redirect: 'manual',
  });
  if ((response.status >= 300 && response.status < 400) || response.status >= 500 || response.status === 429) {
    console.warn('GitHub authorization upstream status', response.status);
    throw Error('GitHub no está disponible.');
  }
  return response.json();
}

async function githubApi(path, token) {
  return fetch('https://api.github.com' + path, {
    headers: {
      Accept: 'application/vnd.github+json',
      Authorization: 'Bearer ' + token,
      'User-Agent': 'ESKALA-Studio-Central',
      'X-GitHub-Api-Version': '2022-11-28',
    },
    signal: AbortSignal.timeout(8000),
    redirect: 'manual',
  });
}

function publicSession(session) {
  return { status: 'connected', token: session.token, expiresAt: session.tokenUntil * 1000, remembered: session.remember };
}

async function save(db, id, lease, session, until, next = 0) {
  const result = await db.prepare(
    'UPDATE sessions SET data = ?, expires = ?, next_poll = ?, lease = NULL, lease_until = 0 WHERE id = ? AND lease = ?',
  ).bind(JSON.stringify(session), until, next, id, lease).run();
  return result.meta.changes === 1;
}

function unauthorized() {
  return reply({ status: 'disconnected' }, 401, clearCookie);
}

async function discard(db, id, lease) {
  await db.prepare('DELETE FROM sessions WHERE id = ? AND lease = ?').bind(id, lease).run();
  return unauthorized();
}

async function exchange(db, env, request, id, row, session, now, poll) {
  if (!session.deviceCode && session.tokenUntil > now + 60) return reply(publicSession(session));
  if (session.deviceCode && !poll) return reply({ status: 'disconnected' }, 401);
  if (!session.deviceCode && session.refreshUntil <= now) return unauthorized();
  if (row.next_poll > now) return reply({ status: 'pending', retryAfter: row.next_poll - now }, 202);

  const lease = crypto.randomUUID();
  const lock = await db.prepare(
    'UPDATE sessions SET lease = ?, lease_until = ? WHERE id = ? AND data = ? AND next_poll <= ? AND (lease IS NULL OR lease_until <= ?)',
  ).bind(lease, now + 40, id, row.data, now, now).run();
  if (!lock.meta.changes) return reply({ status: 'pending', retryAfter: 2 }, 202);

  try {
    const result = await githubForm('oauth/access_token', session.deviceCode ? {
      client_id: env.GITHUB_CLIENT_ID,
      device_code: session.deviceCode,
      grant_type: 'urn:ietf:params:oauth:grant-type:device_code',
      repository_id: repositoryId,
    } : {
      client_id: env.GITHUB_CLIENT_ID,
      refresh_token: session.refresh,
      grant_type: 'refresh_token',
    });

    if (session.deviceCode && ['authorization_pending', 'slow_down'].includes(result.error)) {
      if (result.error === 'slow_down') session.interval = Math.max(session.interval + 5, Number(result.interval) || 0);
      if (!await save(db, id, lease, session, row.expires, now + session.interval)) return unauthorized();
      return reply({ status: 'pending', retryAfter: session.interval }, 202);
    }
    if (result.error === 'incorrect_client_credentials') throw Error('Configuración de GitHub incorrecta.');
    if (!result.access_token || !result.refresh_token || !(result.expires_in > 0) || !(result.refresh_token_expires_in > 0)) {
      return discard(db, id, lease);
    }

    if (session.deviceCode) {
      const [user, installations] = await Promise.all([
        githubApi('/user', result.access_token),
        githubApi('/user/installations', result.access_token),
      ]);
      if (user.status >= 500 || installations.status >= 500) throw Error('GitHub no está disponible.');
      const installation = installations.ok && (await installations.json()).installations?.find(entry =>
        entry.account?.id === accountId && entry.permissions?.contents === 'write'
      );
      const repositories = installation && await githubApi('/user/installations/' + installation.id + '/repositories', result.access_token);
      if (repositories?.status >= 500) throw Error('GitHub no está disponible.');
      const target = repositories?.ok && (await repositories.json()).repositories?.some(entry =>
        String(entry.id) === repositoryId && entry.full_name === repository
      );
      if (!user.ok || (await user.json()).id !== accountId || !target) {
        await discard(db, id, lease);
        return reply({ error: 'Autoriza ESKALA con la cuenta romanfreebiker y comprueba la instalación en su repositorio.' }, 403, clearCookie);
      }
    }

    const expires = session.deviceCode ? now + (session.remember ? 90 * day : 12 * 3600) : row.expires;
    const updated = {
      token: result.access_token,
      tokenUntil: now + result.expires_in,
      refresh: result.refresh_token,
      refreshUntil: now + result.refresh_token_expires_in,
      remember: session.remember,
    };
    if (!await save(db, id, lease, updated, expires)) return unauthorized();
    const establishedCookie = session.deviceCode ? cookie(request, session.remember ? 90 * day : null) : undefined;
    return reply(publicSession(updated), 200, establishedCookie);
  } catch (error) {
    await db.prepare('UPDATE sessions SET lease = NULL, lease_until = 0, next_poll = ? WHERE id = ? AND lease = ?')
      .bind(now + Math.max(session.interval || 0, 5), id, lease).run();
    throw error;
  }
}

export default {
  async fetch(request, env) {
    if (request.headers.get('Origin') !== site) return new Response(null, { status: 403 });
    if (request.method === 'OPTIONS') return new Response(null, { status: 204, headers: {
      'Access-Control-Allow-Origin': site,
      'Access-Control-Allow-Credentials': 'true',
      'Access-Control-Allow-Methods': 'POST',
      'Access-Control-Allow-Headers': 'Content-Type',
      Vary: 'Origin',
    } });
    if (request.method !== 'POST' || request.headers.get('Content-Type') !== 'application/json') {
      return reply({ error: 'Solicitud no válida.' }, 405);
    }
    const path = new URL(request.url).pathname;
    const db = env.SESSIONS;
    const now = Math.floor(Date.now() / 1000);
    const handle = (request.headers.get('Cookie') || '').match(/(?:^|; *)__Host-eskala_central=([0-9a-f]{64})(?:;|$)/)?.[1];
    let phase = 'session lookup';
    try {
      const id = handle && await hash(handle);
      if (path === '/logout') {
        if (id) await db.prepare('DELETE FROM sessions WHERE id = ?').bind(id).run();
        return reply({ status: 'disconnected' }, 200, clearCookie);
      }
      if (!env.GITHUB_CLIENT_ID) return reply({ error: 'Falta configurar la autorización de GitHub.' }, 503);
      if (path === '/start') {
        const { remember } = await request.json();
        if (typeof remember !== 'boolean') return reply({ error: 'Solicitud no válida.' }, 400);
        phase = 'GitHub device code';
        const flow = await githubForm('device/code', { client_id: env.GITHUB_CLIENT_ID, scope: 'offline_access' });
        if (!flow.device_code || !flow.user_code || flow.verification_uri !== 'https://github.com/login/device' || !(flow.expires_in > 0)) {
          return reply({ error: 'GitHub no pudo generar un código de autorización.' }, 502);
        }
        const newHandle = hex(crypto.getRandomValues(new Uint8Array(32)));
        const interval = Math.max(5, Number(flow.interval) || 0);
        const session = { deviceCode: flow.device_code, interval, remember };
        phase = 'D1 device session';
        await db.batch([
          db.prepare('DELETE FROM sessions WHERE expires <= ? OR id = ?').bind(now, id || ''),
          db.prepare('INSERT INTO sessions (id, data, expires, next_poll) VALUES (?, ?, ?, ?)')
            .bind(await hash(newHandle), JSON.stringify(session), now + flow.expires_in, now + interval),
        ]);
        return reply({ code: flow.user_code, retryAfter: interval, expiresAt: (now + flow.expires_in) * 1000 }, 200, cookie(newHandle));
      }
      if (path !== '/session' && path !== '/poll') return reply({ error: 'Ruta desconocida.' }, 404);
      if (!id) return unauthorized();
      const row = await db.prepare('SELECT data, expires, next_poll FROM sessions WHERE id = ? AND expires > ?').bind(id, now).first();
      if (!row) return unauthorized();
      return await exchange(db, env, handle, id, row, JSON.parse(row.data), now, path === '/poll');
    } catch (error) {
      console.warn('ESKALA Central authorization error', phase, error?.name || 'Error', phase === 'GitHub device code' && error instanceof TypeError ? String(error.message).slice(0, 160) : '');
      return reply({ error: 'No se pudo consultar la autorización. Inténtalo de nuevo.' }, 503);
    }
  },
};
