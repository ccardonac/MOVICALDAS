import { byId as $, escape as esc, options, stats, table, theme, save } from './ui.js';

let config, session, setFavorites;
export const signedIn = () => Boolean(session);
const endpoint = '/api/v1';

/** La cookie HttpOnly la gestiona el navegador. El token CSRF solo vive en memoria. */
async function request(path, method = 'GET', payload) {
  const headers = {};
  if (payload) headers['Content-Type'] = 'application/json';
  if (session && method !== 'GET') headers['X-CSRF-Token'] = session.csrf_token;
  const response = await fetch(endpoint + path, {
    method,
    headers,
    body: payload ? JSON.stringify(payload) : undefined,
    cache: 'no-store',
  });
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    const fields = result?.fields?.map((f) => f.field.replace('body.', '')).join(', ');
    throw new Error(
      (result?.detail || 'No se pudo completar la operación.') + (fields ? ' ' + fields : ''),
    );
  }
  return result;
}

export async function toggleRemoteFavorite(id, add) {
  return request('/users/me/favorites/' + encodeURIComponent(id), add ? 'PUT' : 'DELETE');
}

export async function connectAccount(runtime, callback) {
  config = runtime;
  setFavorites = callback;
  $('account').hidden = false;
  $('account').onclick = () => {
    location.hash = 'cuenta';
  };
  session = await request('/auth/session').catch(() => null);
  await syncUser();
}

async function syncUser() {
  $('admin-link').hidden = session?.user.role !== 'admin';
  if (session) {
    theme(session.user.theme);
    setFavorites(await request('/users/me/favorites'));
  } else setFavorites(null);
}

export async function openWorkspace(tab) {
  $('status').textContent = '';
  try {
    if (tab === 'cuenta') account();
    if (tab === 'admin' && session?.user.role === 'admin') await administration();
    if (tab === 'rutas') await publicCatalog();
    if (tab === 'conductor' && session?.user.role === 'driver') await driver();
    if (tab === 'empresa' && session?.user.role === 'operator') await operator();
  } catch (error) {
    $('status').textContent = error.message;
  }
}

const labels = {
  users: 'Usuarios y roles',
  operators: 'Empresas',
  vehicles: 'Vehículos',
  routes: 'Rutas',
  stops: 'Paraderos',
  schedules: 'Horarios',
  fares: 'Tarifas',
  assignments: 'Asignaciones',
  incidents: 'Incidentes',
  audit: 'Auditoría',
  active_trips: 'Recorridos activos',
  open_incidents: 'Incidentes abiertos',
  name: 'Nombre',
  email: 'Correo',
  role: 'Perfil',
  operator_id: 'Empresa',
  driver_id: 'Conductor',
  route_id: 'Ruta',
  vehicle_id: 'Vehículo',
  website: 'Sitio web',
  active: 'Activo',
  code: 'Código',
  direction: 'Sentido',
  kind: 'Tipo',
  origin: 'Origen',
  destination: 'Destino',
  synthetic: 'Datos simulados',
  sequence: 'Orden',
  latitude: 'Latitud',
  longitude: 'Longitud',
  day_group: 'Días',
  first_departure: 'Primera salida',
  last_departure: 'Última salida',
  headway_minutes: 'Intervalo (min)',
  label: 'Concepto',
  price_cop: 'Precio en pesos',
  status: 'Estado',
  public_notice: 'Aviso público',
  created_at: 'Registro',
  id: 'Identificador',
  actor_id: 'Autor',
  action: 'Acción',
  resource: 'Recurso',
  trip_id: 'Recorrido',
  description: 'Descripción',
  passenger: 'Pasajero',
  operator: 'Empresa',
  driver: 'Conductor',
  admin: 'Administrador',
  urban: 'Urbana',
  rural: 'Veredal',
  metropolitan: 'Metropolitana',
  outbound: 'Ida',
  inbound: 'Regreso',
  weekday: 'Entre semana',
  saturday: 'Sábado',
  sunday_holiday: 'Domingo y festivo',
  daily: 'Todos los días',
  reviewed: 'Revisado',
  open: 'Abierto',
  resolved: 'Resuelto',
  traffic: 'Tráfico',
  breakdown: 'Avería',
  detour: 'Desvío',
  other: 'Otro',
  in_service: 'En servicio',
  delayed: 'Con retraso',
  paused: 'En pausa',
  system: 'Predeterminado del sistema',
  light: 'Claro',
  dark: 'Oscuro',
  true: 'Sí',
  false: 'No',
};
const label = (key) => (Object.hasOwn(labels, key) ? labels[key] : key);
const choices = (keys, current) =>
  keys
    .map(
      (k) =>
        `<option value="${esc(k)}" ${k === current ? 'selected' : ''}>${esc(label(k))}</option>`,
    )
    .join('');
const password = (fresh) =>
  `<label>Contraseña${fresh ? ' (12 a 128 caracteres)' : ''}<input type="password" name="password" minlength="${fresh ? 12 : 1}" maxlength="128" autocomplete="${fresh ? 'new' : 'current'}-password" required></label>`;
const email =
  '<label>Correo<input name="email" type="email" autocomplete="username" required></label>';
const nameInput = (name = '') =>
  `<label>Nombre<input name="name" minlength="2" maxlength="100" autocomplete="name" value="${esc(name)}" required></label>`;

/** Evita envíos repetidos y devuelve el mensaje al panel que inició la operación. */
function action(id, handler) {
  const element = $(id);
  const submit = element.tagName === 'FORM';
  element[submit ? 'onsubmit' : 'onclick'] = async (event) => {
    event.preventDefault();
    const button = submit ? event.submitter : element;
    if (button) button.disabled = true;
    const out = element.closest('.panel')?.querySelector('[role="status"]') || $('status');
    out.textContent = '';
    try {
      const data = submit ? Object.fromEntries(new FormData(element)) : {};
      const result = await handler(data, element);
      if (typeof result === 'string') (out.isConnected ? out : $('status')).textContent = result;
    } catch (error) {
      (out.isConnected ? out : $('status')).textContent = error.message;
    } finally {
      if (button) button.disabled = false;
    }
  };
}

async function clearSession() {
  session = null;
  for (const id of ['admin', 'driver-work', 'operator-view', 'cuenta']) $(id).replaceChildren();
  await syncUser();
  account();
}

function account() {
  const root = $('cuenta');
  if (location.hash.startsWith('#reset-token=')) {
    const token = location.hash.substring(13);
    history.replaceState(null, '', '#cuenta');
    root.innerHTML = `<div class="panel narrow"><h2>Restablece tu contraseña</h2><form id="reset">${password(true)}<button class="primary">Guardar contraseña</button></form><p role="status"></p></div>`;
    action('reset', async (data) => {
      await request('/auth/password/reset', 'POST', { ...data, token });
      await clearSession();
      return 'Contraseña actualizada. Inicia sesión de nuevo.';
    });
    return;
  }
  if (!session) {
    root.innerHTML = `<div class="cards two"><div class="panel"><h2>Iniciar sesión</h2>
      <form id="login">${email}${password(false)}<button class="primary">Entrar</button></form>
      ${config.password_recovery_enabled ? `<details><summary>Recuperar contraseña</summary><form id="forgot">${email}<button>Solicitar enlace</button></form></details>` : '<p>Para recuperar contraseñas, el administrador debe configurar el correo SMTP.</p>'}
      <p role="status"></p></div>
      <div class="panel"><h2>Crear cuenta de pasajero</h2><form id="register">${nameInput()}${email}${password(true)}
      <p>Consulta la <a href="./docs/legal/autorizacion/" target="_blank" rel="noopener">autorización de tratamiento de datos</a>. En esta instalación de prueba usa datos ficticios.</p>
      <label class="check"><input name="consent" type="checkbox" required>Autorizo el tratamiento para gestionar mi cuenta y mis favoritas.</label>
      <button class="primary">Crear cuenta</button></form><p role="status"></p></div></div>`;
    async function login({ email, password }) {
      session = await request('/auth/login', 'POST', { email, password });
      await syncUser();
      account();
    }
    action('login', login);
    action('register', async (data) => {
      await request('/auth/register', 'POST', { ...data, consent: true });
      await login(data);
    });
    if ($('forgot'))
      action(
        'forgot',
        async (data) => (await request('/auth/password/forgot', 'POST', data)).message,
      );
    return;
  }
  const user = session.user;
  root.innerHTML = `<div class="panel narrow"><div class="head"><h2>${esc(label(user.role))}</h2><button id="logout">Cerrar sesión</button></div><p>${esc(user.email)}</p>
    <form id="profile">${nameInput(user.name)}<label>Tema<select name="theme">${choices(['system', 'light', 'dark'], user.theme)}</select></label><button class="primary">Guardar cambios</button></form>
    <p><a href="#rutas">Consultar mis rutas favoritas</a></p>
    ${user.role !== 'admin' ? `<details><summary>Eliminar mi cuenta</summary><form id="delete-user">${password(false)}<label class="check"><input required type="checkbox">Entiendo que perderé el acceso y mis favoritas.</label><button>Eliminar definitivamente</button></form></details>` : ''}
    <p role="status"></p></div>`;
  action('profile', async (data) => {
    session.user = await request('/users/me', 'PATCH', data);
    save('theme', data.theme);
    theme(data.theme);
    return 'Cambios guardados.';
  });
  action('logout', async () => {
    await request('/auth/logout', 'POST');
    await clearSession();
  });
  if ($('delete-user'))
    action('delete-user', async (data) => {
      if (!confirm('¿Eliminar la cuenta de forma permanente?')) return;
      await request('/users/me', 'DELETE', data);
      await clearSession();
      return 'Cuenta eliminada.';
    });
}

async function publicCatalog() {
  const [catalog, news] = await Promise.all([
    request('/operations/catalog'),
    request('/operations/notices'),
  ]);
  $('catalog-extra').innerHTML = `<div class="panel"><h2>Catálogo de esta instalación</h2>
    ${news.map((n) => `<p class="notice">${esc(n.public_notice)}</p>`).join('')}
    ${
      catalog.routes
        .map((r) => {
          const related = (key) => catalog[key].filter((row) => row.route_id === r.id);
          const fares = related('fares'),
            schedules = related('schedules');
          return `<details><summary>${esc(r.name)} · ${esc(label(r.direction))}${r.synthetic ? ' · Simulada' : ''}</summary>
      <p>${esc(catalog.operators.find((o) => o.id === r.operator_id)?.name)} · ${esc(r.origin)} → ${esc(r.destination)}</p>
      <p>${related('stops')
        .map((s) => esc(s.name))
        .join(' → ')}</p>
      ${
        fares.length
          ? table(
              ['Concepto', 'Precio (COP)'],
              fares.map((f) => [f.label, f.price_cop]),
            )
          : '<p>Sin tarifa registrada.</p>'
      }
      ${
        schedules.length
          ? table(
              ['Días', 'Desde', 'Hasta', 'Intervalo (min)'],
              schedules.map((s) => [
                label(s.day_group),
                s.first_departure,
                s.last_departure,
                s.headway_minutes,
              ]),
            )
          : '<p>Sin horarios registrados.</p>'
      }</details>`;
        })
        .join('') || '<p>Sin rutas registradas.</p>'
    }</div>`;
}

async function operator() {
  const { vehicles } = await request('/operations/operator');
  if (session?.user.role !== 'operator') return;
  $('operator-view').innerHTML =
    `<div class="panel"><div class="head"><h2>Posiciones autorizadas de tu empresa</h2><button id="reload-operator">Actualizar</button></div>
    ${
      vehicles.length
        ? table(
            ['Bus', 'Estado', 'Latitud', 'Longitud', 'Reporte'],
            vehicles.map((v) => [v.code, label(v.status), v.latitude, v.longitude, v.recorded_at]),
          )
        : '<p>Sin posiciones vigentes en los últimos dos minutos.</p>'
    }</div>`;
  action('reload-operator', operator);
}

/** Se autoriza y registra un único punto por envío explícito del conductor. */
async function driver() {
  const [assignments, trip] = await Promise.all([
    request('/driver/assignments'),
    request('/driver/trips/active'),
  ]);
  if (session?.user.role !== 'driver') return;
  const title = (a) => a.vehicle_code + ' · ' + a.route_name + ' · ' + label(a.direction);
  const root = $('driver-work');
  if (!trip) {
    root.innerHTML = `<div class="panel"><h2>Mis asignaciones</h2>${
      assignments.length
        ? `<form id="dispatch"><label>Vehículo y trayecto<select name="choice">${options(assignments.map((a) => ({ id: a.id, name: title(a) })))}</select></label><button class="primary">Iniciar servicio asignado</button></form>`
        : '<p>No tienes asignaciones activas. Solicita la vinculación al administrador.</p>'
    }<p role="status"></p></div>`;
    if (assignments.length)
      action('dispatch', async ({ choice }) => {
        const { route_id, vehicle_id } = assignments.find((a) => a.id === choice);
        await request('/driver/trips', 'POST', { route_id, vehicle_id });
        await driver();
      });
    return;
  }
  const path = '/driver/trips/' + encodeURIComponent(trip.id);
  const assignment = assignments.find(
    (a) => a.route_id === trip.route_id && a.vehicle_id === trip.vehicle_id,
  );
  root.innerHTML = `<div class="cards two"><div class="panel"><h2>${assignment ? esc(title(assignment)) : 'Servicio activo'}</h2>
    <form id="change-state"><label>Estado<select name="status">${choices(['in_service', 'delayed', 'paused'], trip.status)}</select></label><button>Actualizar estado</button></form>
    <form id="share"><p>Se enviará una ubicación puntual a tu empresa${config.public_positions_enabled ? ' y al público' : ''}. <a href="./docs/legal/geolocalizacion/">Uso y conservación</a></p>
    <label class="check"><input type="checkbox" required>Autorizo enviar esta posición para el seguimiento del servicio.</label><button class="primary">Enviar posición actual</button></form>
    <div class="actions wrap"><button id="withdraw">Retirar autorización</button><button id="finish">Finalizar servicio</button></div><p role="status"></p></div>
    <div class="panel"><h2>Reportar incidente</h2><form id="incident"><label>Categoría<select name="kind">${choices(['traffic', 'breakdown', 'detour', 'other'])}</select></label>
    <label>Descripción sin datos personales<textarea name="description" required minlength="4" maxlength="800"></textarea></label><button>Enviar reporte</button></form><p role="status"></p></div></div>`;
  action('change-state', async (data) => {
    await request(path + '/status', 'PATCH', data);
    return 'Estado actualizado.';
  });
  action('incident', async (data, form) => {
    await request('/driver/incidents', 'POST', { ...data, trip_id: trip.id });
    form.reset();
    return 'Enviado a revisión.';
  });
  action('share', async (data, form) => {
    const position = await new Promise((resolve, reject) =>
      navigator.geolocation.getCurrentPosition(
        resolve,
        () => reject(new Error('Ubicación no disponible. Revisa los permisos.')),
        { timeout: 10000 },
      ),
    );
    if (!form.isConnected || location.hash !== '#conductor' || !form.checkValidity()) return;
    const { latitude, longitude } = position.coords;
    await request(path + '/position', 'POST', { latitude, longitude, consent: true });
    form.reset();
    return 'Posición puntual enviada.';
  });
  action('withdraw', async () => {
    $('share').reset();
    await request(path + '/position', 'DELETE');
    return 'Autorización retirada.';
  });
  action('finish', async () => {
    await request(path + '/finish', 'POST');
    await driver();
  });
}

// Los campos proceden del mismo contrato Pydantic que valida cada escritura.
const related = {
  driver_id: 'users',
  operator_id: 'operators',
  vehicle_id: 'vehicles',
  route_id: 'routes',
};
function formField(key, schema, row, refs) {
  const property = schema.properties[key];
  const spec = property.anyOf?.find((p) => p.type !== 'null') || property;
  const details = spec.$ref ? schema.$defs[spec.$ref.split('/').at(-1)] : spec;
  const value = row[key] ?? property.default ?? '';
  const attrs = `name="${esc(key)}" ${schema.required?.includes(key) ? 'required' : ''}`;
  const caption = esc(label(key));
  if (details.type === 'boolean')
    return `<label class="check"><input type="checkbox" name="${esc(key)}" ${value ? 'checked' : ''}>${caption}</label>`;
  if (related[key]) {
    const rows = refs[key];
    return `<label>${caption}<select ${attrs}><option value="">Sin selección</option>${rows.map((r) => `<option value="${esc(r.id)}" ${value === r.id ? 'selected' : ''}>${esc(r.name || r.code)} ${r.direction ? esc(label(r.direction)) : ''} ${r.email ? esc(r.email) : ''}</option>`).join('')}</select></label>`;
  }
  if (details.enum)
    return `<label>${caption}<select ${attrs}>${choices(details.enum, value)}</select></label>`;
  const type = ['integer', 'number'].includes(details.type)
    ? 'number'
    : details.format === 'time'
      ? 'time'
      : details.format === 'uri'
        ? 'url'
        : 'text';
  const limits = Object.entries({
    min: details.minimum,
    max: details.maximum,
    minlength: details.minLength,
    maxlength: details.maxLength,
  })
    .filter(([, v]) => v != null)
    .map(([k, v]) => `${k}="${esc(v)}"`)
    .join(' ');
  return `<label>${caption}<input type="${type}" ${attrs} ${limits} value="${esc(value)}" ${details.type === 'number' ? 'step="any"' : ''}></label>`;
}

async function administration(resource = 'operators', offset = 0) {
  const root = $('admin');
  const [schemas, counts, rows] = await Promise.all([
    request('/admin/schemas'),
    request('/admin/dashboard'),
    request('/admin/' + resource + '?offset=' + offset),
  ]);
  if (session?.user.role !== 'admin') return;
  const schema = schemas[resource];
  const crud = !['users', 'incidents', 'audit'].includes(resource);
  const columns = Object.keys(rows[0] || {});
  root.innerHTML =
    stats(Object.fromEntries(Object.entries(counts).map(([k, v]) => [label(k), v]))) +
    `<div class="panel"><div class="head"><h2>Indicadores de la instalación</h2><div class="actions wrap">${['xlsx', 'csv', 'pdf'].map((f) => `<a class="action" href="${endpoint}/admin/reports/${f}" download>${f.toUpperCase()}</a>`).join('')}</div></div>
    <label>Administrar<select id="collection">${choices([...Object.keys(schemas), 'audit'], resource)}</select></label>
    <p>${offset + 1} en adelante · ${rows.length} registros en esta página</p>
    ${
      rows.length
        ? table(
            columns.map(label),
            rows.map((r) =>
              columns.map((k) =>
                [
                  'kind',
                  'direction',
                  'role',
                  'status',
                  'active',
                  'synthetic',
                  'day_group',
                ].includes(k)
                  ? label(r[k])
                  : r[k],
              ),
            ),
          )
        : '<p>Sin registros.</p>'
    }
    <div class="actions wrap"><button id="previous-page" ${!offset ? 'disabled' : ''}>Anterior</button><button id="next-page" ${rows.length < 100 ? 'disabled' : ''}>Siguiente</button></div>
    <p role="status"></p></div><div id="record-editor"></div>`;
  $('collection').onchange = () =>
    administration($('collection').value).catch((e) => ($('status').textContent = e.message));
  action('previous-page', () => administration(resource, offset - 100));
  action('next-page', () => administration(resource, offset + 100));
  if (!schema || (!rows.length && !crud)) return;
  const editor = $('record-editor');
  const refs = {};
  await Promise.all(
    Object.keys(schema.properties)
      .filter((k) => related[k])
      .map(async (key) => {
        const items = [];
        let batch;
        do {
          batch = await request('/admin/' + related[key] + '?offset=' + items.length);
          items.push(...batch);
        } while (batch.length === 100);
        refs[key] = items.filter((r) => key !== 'driver_id' || r.role === 'driver');
      }),
  );
  if (!editor.isConnected) return;
  editor.innerHTML = `<div class="panel section-gap"><h2>${esc(label(resource))}</h2>
    <label>Registro<select id="record">${crud ? '<option value="">Crear registro</option>' : ''}${rows.map((r) => `<option value="${esc(r.id)}">${esc(r.name || r.code || r.label || r.description || r.route_id)} · ${esc(r.email || r.id)}</option>`).join('')}</select></label>
    <form id="edit-record"></form><p role="status"></p></div>`;
  function edit() {
    const row = rows.find((row) => row.id === $('record').value) || {};
    const path = '/admin/' + resource + (row.id ? '/' + encodeURIComponent(row.id) : '');
    $('edit-record').innerHTML = `<div class="pair">${Object.keys(schema.properties)
      .map((k) => formField(k, schema, row, refs))
      .join('')}</div>
      <div class="actions wrap"><button class="primary">${row.id ? 'Guardar cambios' : 'Crear'}</button>${row.id && crud ? '<button type="button" id="delete-record">Eliminar</button>' : ''}</div>`;
    action('edit-record', async (data, form) => {
      const values = {};
      for (const k of Object.keys(schema.properties)) {
        const el = form.elements.namedItem(k);
        values[k] =
          el.type === 'checkbox'
            ? el.checked
            : el.type === 'number'
              ? el.valueAsNumber
              : data[k] || null;
      }
      await request(path, row.id ? 'PATCH' : 'POST', values);
      await administration(resource, offset);
      return 'Registro guardado.';
    });
    if ($('delete-record'))
      action('delete-record', async () => {
        if (!confirm('¿Eliminar el registro seleccionado? Esta operación es permanente.')) return;
        await request(path, 'DELETE');
        await administration(resource, rows.length === 1 ? Math.max(0, offset - 100) : offset);
        return 'Registro eliminado.';
      });
  }
  $('record').onchange = edit;
  edit();
}
