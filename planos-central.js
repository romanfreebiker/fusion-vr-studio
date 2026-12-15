const service = 'https://eskala-permisos.taller-mantenimiento.workers.dev';
const maxPdf = 12 * 1024 * 1024;

export async function planRequest(scope, design, resource, token, body) {
  const headers = {Authorization: 'Bearer ' + token};
  if (body && !(body instanceof FormData)) headers['Content-Type'] = 'application/json';
  const response = await fetch(service + '/planos/' + scope + '/' + encodeURIComponent(design) + '/' + resource, {
    method: body === undefined ? 'GET' : 'POST',
    headers, body: body instanceof FormData ? body : body === undefined ? undefined : JSON.stringify(body),
    cache: 'no-store', credentials: 'omit', redirect: 'error',
  });
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw Error(data.error || 'Planos no está disponible en este servidor.');
  }
  return resource.startsWith('pdf/') ? response.blob() : response.json();
}

export async function openPlan(scope, design, plan, token, preview = false) {
  const windowForPdf = window.open('about:blank', '_blank');
  if (!windowForPdf) throw Error('Permite ventanas emergentes para abrir el plano.');
  windowForPdf.opener = null;
  try {
    const bearer = typeof token === 'function' ? await token() : token;
    const file = await planRequest(scope, design, 'pdf/' + plan.id + (preview ? '?vista=terminal' : ''), bearer);
    if (file.type !== 'application/pdf') throw Error('El archivo recibido no es PDF.');
    const url = URL.createObjectURL(file);
    windowForPdf.location.replace(url);
    const release = setInterval(() => {
      if (windowForPdf.closed) {
        clearInterval(release);
        URL.revokeObjectURL(url);
      }
    }, 1000);
  } catch (error) {
    windowForPdf.close();
    throw error;
  }
}

export async function receiveDraft({signal, origin = location}) {
  const query = new URLSearchParams(origin.search), fragment = new URLSearchParams(origin.hash.slice(1));
  if (query.get('ldh_import') !== '3') return null;
  const nonce = fragment.get('ldh-planos'), port = Number(fragment.get('port'));
  if (!/^[a-f0-9]{32}$/.test(nonce || '') || !Number.isInteger(port) || port < 1024 || port > 65535) {
    throw Error('El enlace de importación de Fusion no es válido.');
  }
  const base = 'http://127.0.0.1:' + port + '/' + nonce + '/';
  async function get(asset) {
    const result = await fetch(base + asset, {
      mode: 'cors', credentials: 'omit', cache: 'no-store', redirect: 'error',
      referrerPolicy: 'no-referrer', signal, targetAddressSpace: 'loopback',
    });
    if (!result.ok) throw Error('No se pudo recibir el paquete de Fusion.');
    return result;
  }

  const manifest = await (await get('manifest')).json();
  const {name, size, plans} = manifest;
  if (typeof name !== 'string' || name.length < 1 || name.length > 120 ||
      !Number.isInteger(size) || size < 20 || size > 75 * 1024 * 1024 ||
      !Array.isArray(plans) || !plans.length || plans.length > 12 ||
      new Set(plans.map(plan => plan.id)).size !== plans.length ||
      plans.some(plan => !/^[a-f0-9]{32}$/.test(plan.id || '') || typeof plan.name !== 'string' ||
        plan.name.length > 160 || !plan.name.trim() || !Number.isInteger(plan.revision) || plan.revision < 1 ||
        !Number.isInteger(plan.size) || plan.size < 6 || plan.size > maxPdf) ||
      plans.reduce((sum, plan) => sum + plan.size, 0) > 40 * 1024 * 1024) {
    throw Error('Los datos del paquete de Fusion son incompletos o exceden el límite.');
  }

  const model = await (await get('model')).blob();
  if (model.size !== size || model.type !== 'model/gltf-binary') throw Error('Recepción incompleta del modelo 3D.');
  const received = [];
  for (const plan of plans) {
    const pdf = await (await get(plan.id)).blob();
    if (pdf.size !== plan.size || pdf.type !== 'application/pdf' || await pdf.slice(0, 5).text() !== '%PDF-') {
      throw Error('Recepción incompleta del plano ' + plan.name + '.');
    }
    received.push({...plan, pdf});
  }
  return {model: new File([model], name + '.glb', {type: model.type}), name, plans: received, id: null};
}
