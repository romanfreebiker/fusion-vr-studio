// R1 local pilot. Returns ephemeral verified bytes; performs no storage writes.
export const SCHEMA = 'ldh-config-assets-1';
const JSON_MIME = 'application/json', PDF = 'application/pdf', GLB = 'model/gltf-binary';
const MiB = 1024 ** 2, MAX_TOTAL = 100_000_000;
const hex = /^[a-f0-9]{64}$/, idPattern = /^[a-f0-9]{32}$/;
const fail = message => { throw new Error(message); };
const int = (n, min, max) => Number.isSafeInteger(n) && n >= min && n <= max;
const name = (s, max) => typeof s === 'string' && s.trim() && s.length <= max && !/[\x00-\x1f]/.test(s);
const revision = n => int(n, 1, Number.MAX_SAFE_INTEGER);
const utf8 = new TextDecoder('utf-8', {fatal: true});
const hashOf = async bytes => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), n => n.toString(16).padStart(2, '0')).join('');

export function validateManifest(m) {
  if (m?.schema !== SCHEMA || !Array.isArray(m.plans) || m.plans.length > 12 ||
      (m.source !== null && (!name(m.source?.id, 512) || !revision(m.source?.revision))) ||
      (m.plans.length && !m.source)) fail('Paquete de origen no válido');
  const unique = new Map(), ids = new Set();
  let total = 0, pdfTotal = 0;
  function asset(a, mime, min, max) {
    if (typeof a?.sha256 !== 'string' || !hex.test(a.sha256) || a.mime !== mime || !int(a.size, min, max)) fail('Objeto no válido');
    const prior = unique.get(a.sha256);
    if (prior && (prior.size !== a.size || prior.mime !== a.mime)) fail('Metadatos en conflicto');
    if (!prior) {
      total += a.size;
      if (total > MAX_TOTAL) fail('Paquete superior a 100 MB');
      unique.set(a.sha256, {sha256: a.sha256, size: a.size, mime: a.mime});
    }
  }
  asset(m.recipe, JSON_MIME, 1, 1_000_000);
  for (const [index, p] of m.plans.entries()) {
    if (typeof p?.id !== 'string' || !idPattern.test(p.id) || ids.has(p.id) || !name(p.name, 160) || !revision(p.revision) || p.order !== index) fail('Identidad o revisión de plano no válida');
    ids.add(p.id);
    asset(p.asset, PDF, 6, 12 * MiB);
    pdfTotal += p.asset.size;
    if (pdfTotal > 40 * MiB) fail('Planos superiores a 40 MiB');
  }
  if (m.model !== null) {
    if (!name(m.model?.name, 120)) fail('Nombre del modelo no válido');
    asset(m.model.asset, GLB, 20, 75 * MiB);
  }
  return unique;
}

async function readBounded(response, limit, exact) {
  const declared = response.headers.get('content-length');
  if (declared !== null && (!/^\d+$/.test(declared) || Number(declared) > limit || (exact && Number(declared) !== limit))) fail('Tamaño HTTP no válido');
  if (!response.body) fail('Respuesta vacía');
  const reader = response.body.getReader(), chunks = [];
  let size = 0;
  try {
    for (;;) {
      const {done, value} = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > limit) fail('Tamaño de recepción superior al límite');
      chunks.push(value);
    }
  } finally { await reader.cancel().catch(() => {}); }
  if (exact && size !== limit) fail('Recepción incompleta');
  const result = new Uint8Array(size);
  let off = 0;
  for (const c of chunks) {result.set(c, off); off += c.byteLength;}
  return result;
}

function checkPayload(bytes, mime) {
  if (mime === PDF) {
    if (String.fromCharCode(...bytes.slice(0, 5)) !== '%PDF-') fail('PDF no válido');
  } else if (mime === GLB) {
    const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    if (String.fromCharCode(...bytes.slice(0, 4)) !== 'glTF' || v.getUint32(4, true) !== 2 || v.getUint32(8, true) !== bytes.byteLength) fail('GLB no válido');
  }
}

export async function receiveDraft({nonce, port, signal, fetchImpl = globalThis.fetch}) {
  if (typeof nonce !== 'string' || !idPattern.test(nonce) || !int(port, 1024, 65535)) fail('Enlace de Fusion no válido');
  const base = `http://127.0.0.1:${port}/${nonce}/`;
  async function get(path, mime, limit, exact = true) {
    const r = await fetchImpl(base + path, {mode: 'cors', credentials: 'omit', cache: 'no-store', redirect: 'error', referrerPolicy: 'no-referrer', targetAddressSpace: 'loopback', signal});
    if (!r.ok || r.headers.get('content-type') !== mime) fail('No se pudo recibir el paquete de Fusion');
    return readBounded(r, limit, exact);
  }
  const manifest = JSON.parse(utf8.decode(await get('manifest', JSON_MIME, 32_000, false)));
  const unique = validateManifest(manifest), files = new Map();
  for (const a of unique.values()) {
    const bytes = await get('asset/' + a.sha256, a.mime, a.size);
    if (await hashOf(bytes) !== a.sha256) fail('SHA-256 incorrecto');
    checkPayload(bytes, a.mime);
    files.set(a.sha256, bytes);
  }
  const recipe = JSON.parse(utf8.decode(files.get(manifest.recipe.sha256)));
  if (recipe?.format !== 'ldh_concepts_v2') fail('Formato de receta no compatible');
  // Existing LDH concept/material/compound validators must run before applying recipe.
  return {manifest, recipe, files};
}

// Only call after successful receipt AND domain validation. No remote persistence.
export async function acknowledgeDraft({nonce, port, signal, fetchImpl = globalThis.fetch}) {
  if (typeof nonce !== 'string' || !idPattern.test(nonce) || !int(port, 1024, 65535)) fail('Enlace de Fusion no válido');
  const response = await fetchImpl(`http://127.0.0.1:${port}/${nonce}/received`, {
    method:'POST', mode:'cors', credentials:'omit', cache:'no-store', redirect:'error',
    referrerPolicy:'no-referrer', targetAddressSpace:'loopback', signal
  });
  if (response.status !== 204) fail('No se pudo confirmar la recepción local');
}
