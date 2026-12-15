const tabletDocument = 'https://firestore.googleapis.com/v1/projects/gestion-taller-v2/databases/(default)/documents/taller_data/eskala';
const maxPdf = 12 * 1024 * 1024;
const maxJob = 40 * 1024 * 1024;
const planId = /^[a-f0-9]{32}$/;
const rootId = /^[A-Za-z0-9_-]{1,120}$/;

const publicationId = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;

export const validPlanIds = ids => Array.isArray(ids) && ids.length <= 12 &&
  ids.every(id => typeof id === 'string' && planId.test(id)) && new Set(ids).size === ids.length;

export async function publishedDirectionPlans(storage, design, publication) {
  if (!publicationId.test(publication || '')) return null;
  return (await storage.get(design + '/direction-' + publication + '.json'))?.json();
}

export function selectPlanManifest(manifest, model, selection) {
  if (!manifest || manifest.model !== model?.archivo || manifest.version !== selection.version) return null;
  const plans = manifest.plans.filter(plan => selection.ids.includes(plan.id));
  return plans.length === selection.ids.length ? {...manifest, plans} : null;
}

function validPlanDetails(plan) {
  return typeof plan?.name === 'string' && plan.name.trim() && plan.name.length <= 160 &&
    Number.isInteger(plan.revision) && plan.revision >= 1;
}

async function validPdf(file) {
  return file instanceof File && file.type === 'application/pdf' &&
    file.size >= 6 && file.size <= maxPdf && await file.slice(0, 5).text() === '%PDF-';
}

function visiblePlans(plans) {
  return plans.map(({id, name, revision, size}) => ({id, name, revision, size}));
}

async function tabletHasDesign(design, digest) {
  const request = await fetch(tabletDocument, {cache: 'no-store', redirect: 'error'});
  if (!request.ok) throw Error('No se pudo verificar el acceso de Terminal Taller.');
  const fields = (await request.json()).fields || {};
  const terminal = (fields.tablet || fields.central)?.mapValue?.fields;
  if (!terminal?.active?.booleanValue || terminal.hash?.stringValue !== digest) return false;
  return [fields.jobs, fields.tabletJobs].some(group => (group?.arrayValue?.values || [])
    .some(row => row.mapValue?.fields?.design?.stringValue === design));
}

export async function handlePlanos({request, openStorage, role, bearer, digest, reply, headers, catalogDesign, directionDesign, guestPlans}) {
  const url = new URL(request.url);
  const [, , scope, design, operation, id, extra] = url.pathname.split('/');
  const method = request.method;
  if (extra !== undefined || !['central', 'terminal', 'direction', 'guest'].includes(scope) || !rootId.test(design || '') ||
      (operation === 'pdf' ? !planId.test(id || '') : id !== undefined) ||
      !['manifest', 'pdf', 'publish', 'publish-direction', 'upload', 'edit'].includes(operation)) {
    return reply({error: 'Ruta de planos no válida.'}, 404);
  }
  if (scope === 'central' && role !== 'central') return reply({error: 'Acceso de Central requerido.'}, 403);
  if (scope === 'terminal') {
    if (method !== 'GET' || !['manifest', 'pdf'].includes(operation) ||
        !/^[a-f0-9]{48}$/.test(bearer) || !await tabletHasDesign(design, digest)) {
      return reply({error: 'Plano no disponible en este Terminal.'}, 403);
    }
  }
  if (scope === 'direction' || scope === 'guest') {
    if (method !== 'GET' || !['manifest', 'pdf'].includes(operation)) {
      return reply({error: 'Método no permitido.'}, 405);
    }
    let manifest;
    if (scope === 'direction') {
      if (!['direction', 'central'].includes(role)) return reply({error: 'Acceso de Dirección requerido.'}, 403);
      const entry = await directionDesign(design);
      if (!entry) return reply({error: 'Diseño no disponible en Dirección.'}, 403);
      manifest = await publishedDirectionPlans(await openStorage(), design, entry.planPublication);
    } else {
      const guest = /^[A-Za-z0-9_-]{16,128}$/.test(bearer) && await guestPlans(design, digest);
      if (!guest) return reply({error: 'Acceso a terceros no disponible.'}, 403);
      manifest = guest.manifest;
    }
    return readPlanResponse({design, operation, id, manifest, openStorage, catalogDesign, reply, headers});
  }
  const bucket = await openStorage();

  const draftKey = design + '/draft.json';
  const publishedKey = design + '/terminal.json';
  const readManifest = async key => (await bucket.get(key))?.json();
  const readDraft = async () => {
    const object = await bucket.get(draftKey);
    return {draft: object && await object.json(), etag: object?.etag};
  };
  const saveDraft = (value, etag) => bucket.put(draftKey, JSON.stringify(value), {
    onlyIf: etag ? {etagMatches: etag} : {etagDoesNotMatch: '*'},
  });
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
      if (!planId.test(plan.id || '') || ids.has(plan.id) || !validPlanDetails(plan) || !await validPdf(file)) {
        return reply({error: 'Algún plano del paquete no es válido.'}, 400);
      }
      ids.add(plan.id);
      total += file.size;
      plans.push({id: plan.id, name: plan.name, revision: plan.revision, size: file.size});
    }
    if (total > maxJob) return reply({error: 'Los planos juntos superan 40 MiB.'}, 413);
    const {etag} = await readDraft();
    const version = crypto.randomUUID();
    for (const plan of plans) plan.objectVersion = version;
    const keys = plans.map(plan => pdfKey(version, plan.id));
    const stored = [];
    try {
      for (const [index, plan] of plans.entries()) {
        await bucket.put(keys[index], await form.get(plan.id).arrayBuffer());
        stored.push(keys[index]);
      }
    } catch (error) {
      await bucket.delete(stored).catch(() => {});
      throw error;
    }
    if (!await saveDraft({version, model: meta.model, plans}, etag)) {
      await bucket.delete(keys).catch(() => {});
      return reply({error: 'Otro usuario cambió los planos. Vuelve a intentarlo.'}, 409);
    }
    return reply({ok: true});
  }
  if (scope === 'central' && method === 'POST' && operation === 'edit') {
    const bytes = Number(request.headers.get('Content-Length'));
    if (!bytes || bytes > maxPdf + 128 * 1024) return reply({error: 'El plano supera 12 MiB.'}, 413);
    const [form, current, model] = await Promise.all([request.formData(), readDraft(), catalogDesign(design)]);
    const {draft, etag} = current;
    const input = JSON.parse(String(form.get('meta') || 'null'));
    if (!draft || draft.model !== model?.archivo || draft.version !== input?.version) {
      return reply({error: 'Los planos o el diseño cambiaron. Abre otra vez la ficha.'}, 409);
    }
    const action = input.action;
    if (!['add', 'replace', 'rename', 'remove'].includes(action)) {
      return reply({error: 'Edición no válida.'}, 400);
    }
    const plans = draft.plans.map(plan => ({...plan, objectVersion: plan.objectVersion || draft.version}));
    const index = plans.findIndex(plan => plan.id === input.id);
    if (action !== 'add' && index < 0) return reply({error: 'El plano ya no está en la ficha.'}, 404);
    if (action === 'add' && plans.length === 12) return reply({error: 'El diseño admite hasta 12 planos.'}, 400);
    if (action !== 'remove' && !validPlanDetails(input)) return reply({error: 'Nombre o revisión no válidos.'}, 400);

    const version = crypto.randomUUID();
    let newPdf, newKey;
    if (action === 'add' || action === 'replace') {
      newPdf = form.get('pdf');
      if (!await validPdf(newPdf)) return reply({error: 'Selecciona un PDF válido de hasta 12 MiB.'}, 400);
      const old = plans[index];
      if (old && input.revision <= old.revision) {
        return reply({error: 'Usa una revisión superior para reemplazar el PDF.'}, 400);
      }
      const updated = {
        id: old?.id || crypto.randomUUID().replaceAll('-', ''),
        name: input.name.trim(), revision: input.revision, size: newPdf.size, objectVersion: version,
      };
      if (old) plans[index] = updated;
      else plans.push(updated);
      newKey = pdfKey(version, updated.id);
    } else if (action === 'rename') {
      plans[index].name = input.name.trim();
    } else {
      plans.splice(index, 1);
    }
    if (plans.reduce((size, plan) => size + plan.size, 0) > maxJob) {
      return reply({error: 'Los planos juntos superan 40 MiB.'}, 413);
    }
    if (newKey) await bucket.put(newKey, await newPdf.arrayBuffer());
    if (!await saveDraft({version, model: draft.model, plans}, etag)) {
      if (newKey) await bucket.delete(newKey).catch(() => {});
      return reply({error: 'Otro usuario cambió los planos. Abre otra vez la ficha.'}, 409);
    }
    return reply({version, plans: visiblePlans(plans)});
  }
  if (scope === 'central' && method === 'POST' && operation === 'publish-direction') {
    const input = await request.json();
    if (!publicationId.test(input?.publication || '') || !validPlanIds(input.ids) || !input.ids.length) {
      return reply({error: 'Selección de planos no válida.'}, 400);
    }
    const [draft, model] = await Promise.all([readManifest(draftKey), catalogDesign(design)]);
    const selection = selectPlanManifest(draft, model, input);
    if (!selection) return reply({error: 'Los planos cambiaron. Abre otra vez la ficha.'}, 409);
    const saved = await bucket.put(design + '/direction-' + input.publication + '.json', JSON.stringify(selection),
      {onlyIf: {etagDoesNotMatch: '*'}});
    if (!saved) return reply({error: 'El envío ya existe. Vuelve a abrir la ficha.'}, 409);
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
    let terminalHash = '';
    if (plans.length) {
      if (!/^[a-f0-9]{48}$/.test(terminalKey)) return reply({error: 'Falta el acceso local de Terminal Taller.'}, 400);
      const digestBytes = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(terminalKey));
      terminalHash = Array.from(new Uint8Array(digestBytes), byte => byte.toString(16).padStart(2, '0')).join('');
    }
    await bucket.put(publishedKey, JSON.stringify({...draft, terminalHash, plans}));
    return reply({ok: true, plans: visiblePlans(plans)});
  }
  if (method !== 'GET' || !['manifest', 'pdf'].includes(operation)) return reply({error: 'Método no permitido.'}, 405);

  const published = scope === 'terminal' || url.searchParams.get('vista') === 'terminal';
  const manifest = await readManifest(published ? publishedKey : draftKey);
  if (scope === 'terminal' && manifest?.plans.length && manifest.terminalHash !== digest) {
    return reply({error: 'Los planos no están autorizados para este Terminal.'}, 403);
  }
  return readPlanResponse({design, operation, id, manifest, openStorage: async () => bucket, catalogDesign, reply, headers});
}

async function readPlanResponse({design, operation, id, manifest, openStorage, catalogDesign, reply, headers}) {
  const model = manifest && await catalogDesign(design);
  const matching = manifest && manifest.model === model?.archivo;
  const plans = matching ? manifest.plans : [];
  if (operation === 'manifest') return reply({plans: visiblePlans(plans), version: matching ? manifest.version : null});
  const plan = plans.find(item => item.id === id);
  if (!plan) return reply({error: 'Plano no disponible.'}, 404);
  const pdf = await (await openStorage()).get(design + '/' + (plan.objectVersion || manifest.version) + '/' + id + '.pdf');
  if (!pdf) return reply({error: 'Plano no disponible.'}, 404);
  return new Response(pdf.body, {headers: {
    ...headers, 'Content-Type': 'application/pdf', 'Content-Length': String(pdf.size),
    'Content-Disposition': 'inline', 'Content-Security-Policy': "default-src 'none'; sandbox",
  }});
}
