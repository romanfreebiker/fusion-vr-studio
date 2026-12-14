const tabletDocument = 'https://firestore.googleapis.com/v1/projects/gestion-taller-v2/databases/(default)/documents/taller_data/eskala';
const maxPdf = 12 * 1024 * 1024;
const maxJob = 40 * 1024 * 1024;
const planId = /^[a-f0-9]{32}$/;
const rootId = /^[A-Za-z0-9_-]{1,120}$/;

async function tabletHasDesign(design, digest) {
  const request = await fetch(tabletDocument, {cache: 'no-store', redirect: 'error'});
  if (!request.ok) throw Error('No se pudo verificar el acceso de Terminal Taller.');
  const fields = (await request.json()).fields || {};
  const terminal = (fields.tablet || fields.central)?.mapValue?.fields;
  if (!terminal?.active?.booleanValue || terminal.hash?.stringValue !== digest) return false;
  return [fields.jobs, fields.tabletJobs].some(group => (group?.arrayValue?.values || [])
    .some(row => row.mapValue?.fields?.design?.stringValue === design));
}

export async function handlePlanos({request, env, role, bearer, digest, reply, headers, catalogDesign}) {
  const url = new URL(request.url);
  const [, , scope, design, operation, id, extra] = url.pathname.split('/');
  const method = request.method;
  if (extra !== undefined || !['central', 'terminal'].includes(scope) || !rootId.test(design || '') ||
      (operation === 'pdf' ? !planId.test(id || '') : id !== undefined) ||
      !['manifest', 'pdf', 'publish', 'upload'].includes(operation)) {
    return reply({error: 'Ruta de planos no válida.'}, 404);
  }
  if (scope === 'central' && role !== 'central') return reply({error: 'Acceso de Central requerido.'}, 403);
  if (scope === 'terminal') {
    if (method !== 'GET' || !['manifest', 'pdf'].includes(operation) ||
        !/^[a-f0-9]{48}$/.test(bearer) || !await tabletHasDesign(design, digest)) {
      return reply({error: 'Plano no disponible en este Terminal.'}, 403);
    }
  }
  const bucket = env.PLANOS;
  if (!bucket) return reply({error: 'Almacenamiento privado de planos sin configurar.'}, 503);

  const draftKey = design + '/draft.json';
  const publishedKey = design + '/terminal.json';
  const readManifest = async key => (await bucket.get(key))?.json();
  const pdfKey = (version, plan) => design + '/' + version + '/' + plan + '.pdf';

  if (scope === 'central' && method === 'POST' && operation === 'upload') {
    const bytes = Number(request.headers.get('Content-Length'));
    if (!bytes || bytes > maxJob + 128 * 1024) return reply({error: 'Envío de planos demasiado grande.'}, 413);
    const form = await request.formData();
    const meta = JSON.parse(String(form.get('meta') || 'null'));
    if (!Array.isArray(meta?.plans) || meta.plans.length < 1 || meta.plans.length > 12 ||
        !/^modelos\/[A-Za-z0-9_.-]+\.glb$/.test(meta.model || '')) {
      return reply({error: 'Paquete de planos no válido.'}, 400);
    }
    const ids = new Set();
    let total = 0;
    const plans = [];
    for (const plan of meta.plans) {
      const file = form.get(plan.id);
      if (!planId.test(plan.id || '') || ids.has(plan.id) ||
          typeof plan.name !== 'string' || !plan.name.trim() || plan.name.length > 160 ||
          !Number.isInteger(plan.revision) || plan.revision < 1 ||
          !(file instanceof File) || file.type !== 'application/pdf' || file.size < 6 || file.size > maxPdf ||
          new TextDecoder().decode(await file.slice(0, 5).arrayBuffer()) !== '%PDF-') {
        return reply({error: 'Algún plano del paquete no es válido.'}, 400);
      }
      ids.add(plan.id);
      total += file.size;
      plans.push({id: plan.id, name: plan.name, revision: plan.revision, size: file.size});
    }
    if (total > maxJob) return reply({error: 'Los planos juntos superan 40 MiB.'}, 413);
    const version = crypto.randomUUID();
    try {
      for (const plan of plans) await bucket.put(pdfKey(version, plan.id), await form.get(plan.id).arrayBuffer());
      await bucket.put(draftKey, JSON.stringify({version, model: meta.model, plans}));
    } catch (error) {
      await bucket.delete(plans.map(plan => pdfKey(version, plan.id))).catch(() => {});
      throw error;
    }
    return reply({ok: true});
  }
  if (scope === 'central' && method === 'POST' && operation === 'publish') {
    const [draft, model, input] = await Promise.all([readManifest(draftKey), catalogDesign(design), request.json()]);
    if (!draft || draft.model !== model?.archivo || !Array.isArray(input?.ids) || input.ids.length > 12) {
      return reply({error: 'El 3D actual no coincide con los planos o no hay planos guardados.'}, 409);
    }
    if (draft.version !== input.version) return reply({error: 'Los planos cambiaron. Abre otra vez la ficha.'}, 409);
    const plans = draft.plans.filter(plan => input.ids.includes(plan.id));
    if (plans.length !== input.ids.length) return reply({error: 'Selección de planos no válida.'}, 400);
    const terminalKey = typeof input.terminalKey === 'string' ? input.terminalKey : '';
    if (!/^[a-f0-9]{48}$/.test(terminalKey)) return reply({error: 'Falta el acceso local de Terminal Taller.'}, 400);
    const digestBytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(terminalKey));
    const terminalHash = Array.from(new Uint8Array(digestBytes), byte => byte.toString(16).padStart(2, '0')).join('');
    await bucket.put(publishedKey, JSON.stringify({...draft, terminalHash, plans}));
    return reply({ok: true, plans});
  }
  if (method !== 'GET' || !['manifest', 'pdf'].includes(operation)) return reply({error: 'Método no permitido.'}, 405);

  const published = scope === 'terminal' || url.searchParams.get('vista') === 'terminal';
  const manifest = await readManifest(published ? publishedKey : draftKey);
  if (scope === 'terminal' && manifest && manifest.terminalHash !== digest) {
    return reply({error: 'Los planos no están autorizados para este Terminal.'}, 403);
  }
  const model = await catalogDesign(design);
  const plans = manifest && manifest.model === model?.archivo ? manifest.plans : [];
  if (operation === 'manifest') return reply({plans, version: plans.length ? manifest.version : null});
  if (!plans.some(plan => plan.id === id)) return reply({error: 'Plano no disponible.'}, 404);
  const pdf = await bucket.get(pdfKey(manifest.version, id));
  if (!pdf) return reply({error: 'Plano no disponible.'}, 404);
  return new Response(pdf.body, {headers: {
    ...headers, 'Content-Type': 'application/pdf', 'Content-Length': String(pdf.size),
    'Content-Disposition': 'inline', 'Content-Security-Policy': "default-src 'none'; sandbox",
  }});
}
