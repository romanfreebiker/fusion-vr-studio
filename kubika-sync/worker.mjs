const origin = 'https://romanfreebiker.github.io';
const ttl = 30 * 60 * 1000;
const maxBytes = 1_500_000;
const tokenPattern = /^[a-f0-9]{64}$/;
const type = 'image/jpeg';

function token() {
  return Array.from(crypto.getRandomValues(new Uint8Array(32)), byte =>
    byte.toString(16).padStart(2, '0')).join('');
}

function authorized(request, key) {
  const value = request.headers.get('Authorization') || '';
  const expected = 'Bearer ' + key;
  if (!key || value.length !== expected.length) return false;
  let diff = 0;
  for (let i = 0; i < expected.length; i++) {
    diff |= value.charCodeAt(i) ^ expected.charCodeAt(i);
  }
  return diff === 0;
}

function response(body, status = 200, headers = {}) {
  return new Response(body, {status, headers: {
    'Cache-Control': 'no-store',
    'X-Content-Type-Options': 'nosniff',
    'Access-Control-Allow-Origin': origin,
    'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Authorization, Content-Type, X-Kubika-Pair, X-Kubika-Target',
    ...headers
  }});
}

function json(data, status = 200) {
  return response(JSON.stringify(data), status, {'Content-Type': 'application/json'});
}

export default {
  async fetch(request, env) {
    if (request.headers.has('Origin') && request.headers.get('Origin') !== origin) {
      return response(null, 403);
    }
    const path = new URL(request.url).pathname;
    if (request.method === 'OPTIONS') return response(null, 204);
    if (path === '/health' && request.method === 'GET') {
      return json({ready: Boolean(env.CENTRAL_KEY)}, env.CENTRAL_KEY ? 200 : 503);
    }
    if (path === '/pair' && request.method === 'POST') {
      if (!env.CENTRAL_KEY) return response(null, 503);
      if (!authorized(request, env.CENTRAL_KEY)) return response(null, 401);
      const id = token();
      const admin = token();
      const invitation = token();
      const phone = token();
      const expires = Date.now() + 10 * 60 * 1000;
      const result = await pairing(env, id).fetch('https://capture/pair/init', {
        method: 'POST', body: JSON.stringify({admin, invitation, phone, expires})
      });
      return result.ok ? json({id, admin, invitation, expires}, 201) : response(null, 503);
    }
    const pair = /^\/pair\/([a-f0-9]{64})\/(join|phone|central|target)$/.exec(path);
    if (pair) return pairing(env, pair[1]).fetch(new Request('https://capture/pair/' + pair[2], request));
    if (path === '/capture' && request.method === 'POST') {
      if (!env.CENTRAL_KEY) return response(null, 503);
      if (!authorized(request, env.CENTRAL_KEY)) {
        const id = request.headers.get('X-Kubika-Pair') || '';
        if (!tokenPattern.test(id)) return response(null, 401);
        const check = await pairing(env, id).fetch('https://capture/pair/central', {
          headers: {'Authorization': request.headers.get('Authorization') || ''}
        });
        if (!check.ok || !(await check.json()).joined) return response(null, 401);
      }
      const id = token();
      const receiver = token();
      const sender = token();
      const expires = Date.now() + ttl;
      const object = env.CAPTURES.get(env.CAPTURES.idFromName(id));
      const result = await object.fetch('https://capture/init', {
        method: 'POST', body: JSON.stringify({receiver, sender, expires})
      });
      if (!result.ok) return response(null, 503);
      return json({id, receiver, sender, expires}, 201);
    }
    const route = /^\/capture\/([a-f0-9]{64})(?:\/([012]))?$/.exec(path);
    if (!route || !['GET', 'PUT', 'DELETE'].includes(request.method)) return response(null, 404);
    const [, id, slot] = route;
    if ((request.method === 'DELETE' && slot) || (request.method === 'PUT' && !slot)) {
      return response(null, 405);
    }
    const auth = request.headers.get('Authorization') || '';
    if (!tokenPattern.test(auth.slice(7)) || !auth.startsWith('Bearer ')) return response(null, 401);
    return env.CAPTURES.get(env.CAPTURES.idFromName(id)).fetch(
      new Request('https://capture/' + (slot || ''), request)
    );
  }
};

function pairing(env, id) {
  return env.CAPTURES.get(env.CAPTURES.idFromName('pair:' + id));
}

export class Capture {
  constructor(ctx) {
    this.storage = ctx.storage;
  }

  async fetch(request) {
    const path = new URL(request.url).pathname;
    if (path.startsWith('/pair/')) return this.pair(request, path.slice(6));
    if (path === '/init' && request.method === 'POST') {
      const meta = await request.json();
      await this.storage.setAlarm(meta.expires);
      await this.storage.put('meta', meta);
      return response(null, 201);
    }
    const meta = await this.storage.get('meta');
    if (!meta || Date.now() >= meta.expires) return response(null, 410);

    if (request.method === 'PUT') {
      if (!authorized(request, meta.sender)) return response(null, 401);
      if (request.headers.get('Content-Type') !== type) return response(null, 415);
      if (!request.body) return response(null, 400);
      const reader = request.body.getReader();
      let size = 0;
      const chunks = [];
      for (;;) {
        const {done, value} = await reader.read();
        if (done) break;
        size += value.byteLength;
        if (size > maxBytes) {
          await reader.cancel();
          return response(null, 413);
        }
        chunks.push(value);
      }
      const bytes = new Uint8Array(size);
      let offset = 0;
      for (const chunk of chunks) {
        bytes.set(chunk, offset);
        offset += chunk.byteLength;
      }
      if (size < 4 || bytes[0] !== 255 || bytes[1] !== 216 || bytes[2] !== 255 ||
          bytes[size - 2] !== 255 || bytes[size - 1] !== 217) return response(null, 415);

      return this.storage.transaction(async tx => {
        if (!(await tx.get('meta')) || Date.now() >= meta.expires) return response(null, 410);
        const version = token();
        const keys = [];
        for (let start = 0; start < size; start += 64_000) {
          const key = path + ':' + keys.length;
          keys.push(key);
          await tx.put(key, bytes.slice(start, start + 64_000));
        }
        const previous = await tx.get(path);
        if (previous?.keys.length > keys.length) await tx.delete(previous.keys.slice(keys.length));
        await tx.put(path, {version, keys});
        return response(null, 204);
      });
    }

    if (!authorized(request, meta.receiver)) return response(null, 401);
    if (request.method === 'DELETE') {
      await this.storage.deleteAll();
      await this.storage.deleteAlarm();
      return response(null, 204);
    }
    if (path === '/') {
      const slots = await this.storage.get(['/0', '/1', '/2']);
      return json([0, 1, 2].map(i => slots.get('/' + i)?.version || null));
    }
    return this.storage.transaction(async tx => {
      const item = await tx.get(path);
      if (!item) return response(null, 404);
      const chunks = await tx.get(item.keys);
      return response(new Blob(item.keys.map(key => chunks.get(key)), {type}), 200, {
        'Content-Type': type, 'X-Photo-Version': item.version,
        'Access-Control-Expose-Headers': 'X-Photo-Version'
      });
    });
  }

  async pair(request, action) {
    const method = request.method;
    if (action === 'init' && method === 'POST') {
      const info = await request.json();
      await this.storage.setAlarm(info.expires);
      await this.storage.put('pair', info);
      return response(null, 201);
    }
    return this.storage.transaction(async tx => {
      const info = await tx.get('pair');
      if (!info || (!info.joined && Date.now() >= info.expires)) return response(null, 410);
      if (action === 'join' && method === 'POST') {
        if (!authorized(request, info.invitation)) return response(null, 401);
        if (info.joined) return response(null, 409);
        info.joined = true;
        delete info.invitation;
        await tx.put('pair', info);
        return json({phone: info.phone});
      }
      if (action === 'phone' && method === 'GET') {
        if (!authorized(request, info.phone) || !info.joined) return response(null, 401);
        const target = await tx.get('target');
        return json(target?.expires > Date.now() ? target : null);
      }
      if (!authorized(request, info.admin)) return response(null, 401);
      if (action === 'central' && method === 'GET') return json({joined: Boolean(info.joined)});
      if (action === 'central' && method === 'DELETE') {
        await tx.delete(['pair', 'target']);
        return response(null, 204);
      }
      if (action === 'target' && method === 'DELETE') {
        const target = await tx.get('target');
        if (target?.id === request.headers.get('X-Kubika-Target')) await tx.delete('target');
        return response(null, 204);
      }
      if (action === 'target' && method === 'PUT') {
        if (!info.joined) return response(null, 409);
        const {id, sender, expires, name} = await request.json();
        if (!tokenPattern.test(id) || !tokenPattern.test(sender) ||
            !Number.isFinite(expires) || expires <= Date.now() || expires > Date.now() + ttl ||
            typeof name !== 'string' || name.length > 120) return response(null, 400);
        await tx.put('target', {id, sender, expires, name});
        return response(null, 204);
      }
      return response(null, 405);
    });
  }

  async alarm() {
    if ((await this.storage.get('pair'))?.joined) return;
    await this.storage.deleteAll();
  }
}
