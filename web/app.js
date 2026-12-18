import {
  byId as $,
  escape as esc,
  icon,
  options,
  read,
  save,
  stats,
  table,
  theme,
  download,
} from './ui.js';
import { connectAccount, openWorkspace, toggleRemoteFavorite, signedIn } from './workspace.js';

const titles = {
  mapa: ['Explora tu ruta', 'Selecciona el recorrido y el paradero donde esperas el bus.'],
  rutas: ['Busca un recorrido', 'Consulta trayectos de ida y regreso entre paraderos de ejemplo.'],
  conductor: [
    'Panel del conductor',
    'Practica el seguimiento y observa qué ocurre al perder la señal.',
  ],
  empresa: [
    'Estado de la flota',
    'Los vehículos con un reporte vencido se excluyen del conteo activo.',
  ],
  analisis: ['Análisis de movilidad', 'Explora dos semanas de viajes generados en Python.'],
  validacion: [
    'Evalúa la experiencia',
    'Registra tu prueba de uso sin incluir datos que te identifiquen.',
  ],
  cuenta: ['Mi cuenta', 'Gestiona tus datos de acceso y preferencias.'],
  admin: ['Administración', 'Gestiona el catálogo y revisa los eventos de la instalación.'],
};
const types = { urban: 'Urbana', metropolitan: 'Metropolitana', rural: 'Veredal' };
const states = {
  moving: 'En ruta',
  waiting: 'En parada',
  delayed: 'Con retraso',
  stale: 'Reporte vencido',
};
const cityTime = (iso) =>
  new Date(iso).toLocaleTimeString('es-CO', { timeZone: 'America/Bogota', hour12: false });
const clean = (text) =>
  text
    .trim()
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '');
const format = (value) =>
  new Intl.NumberFormat('es-CO', { maximumFractionDigits: 2 }).format(value);
let routes, route, direction, stop, simulation, frame, runtime, analytics;
let paused = false,
  cursor = 0,
  tab = '',
  live = false,
  testId = '',
  lost = false;
let favorites = read('favorites', []);
let map, lineLayer, userDot;
const markers = new Map();

theme(read('theme', 'system'));
$('theme').onclick = () => {
  const mode = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  theme(mode);
  save('theme', mode);
};
for (const [key, name] of Object.entries({ favorite: 'star', fit: 'expand', locate: 'locate' }))
  $(key).innerHTML = icon(name);

async function resource(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error('No se pudo cargar ' + path);
  return response.json();
}

function routeById(id) {
  return routes.find((r) => r.id === id);
}
/** Sincroniza mapa, filtros y preferencia guardada al cambiar de sentido. */
function selectRoute(id, way = 'outbound', stopId) {
  route = routeById(id);
  direction = route.directions.find((d) => d.id === way);
  stop = direction.stops.find((s) => s.id === stopId) || direction.stops[2];
  $('route').value = route.id;
  $('out').setAttribute('aria-pressed', way === 'outbound');
  $('in').setAttribute('aria-pressed', way === 'inbound');
  $('way').textContent = direction.origin + ' → ' + direction.destination;
  $('stop').innerHTML = options(direction.stops);
  $('length').textContent = format(direction.stops.at(-1).distance_m / 1000) + ' km';
  $('schedule').textContent =
    'Sin programación, tarifa ni empresa verificadas para este trazado ilustrativo.';
  save('journey', { id, way, stopId: stop.id });
  updateFavorite();
  chooseStop(stop.id);
  if (tab === 'mapa') fit();
}

function updateFavorite() {
  const selected = favorites.includes(route.id);
  $('favorite').setAttribute('aria-pressed', String(selected));
  $('favorite').setAttribute(
    'aria-label',
    selected ? 'Quitar de favoritas' : 'Guardar ruta favorita',
  );
}

function chooseStop(id) {
  stop = direction.stops.find((s) => s.id === id);
  $('stop').value = id;
  save('journey', { id: route.id, way: direction.id, stopId: id });
  $('stops').innerHTML = direction.stops
    .map(
      (s) =>
        `<li><button data-stop="${esc(s.id)}" aria-pressed="${s.id === id}">${esc(s.name)}</button></li>`,
    )
    .join('');
  lineLayer.clearLayers();
  L.polyline(direction.shape, { weight: 10, color: '#fff', opacity: 0.9 }).addTo(lineLayer);
  L.polyline(direction.shape, { weight: 6, color: route.color, opacity: 0.97 }).addTo(lineLayer);
  for (const s of direction.stops) {
    const selected = s.id === id;
    const dot = L.circleMarker([s.lat, s.lon], {
      radius: selected ? 10 : 7,
      color: selected ? '#ad4605' : '#0b5cab',
      weight: 3,
      fillColor: selected ? '#ffae57' : 'white',
      fillOpacity: 1,
    }).addTo(lineLayer);
    const first = s === direction.stops[0];
    const side =
      window.innerWidth > 839 ? first : s.lat === Math.max(...direction.stops.map((p) => p.lat));
    dot.bindTooltip(esc(s.name), {
      permanent: selected || side || (window.innerWidth > 839 && s === direction.stops.at(-1)),
      direction: side ? 'left' : 'top',
      offset: side ? [-8, 0] : [0, -8],
    });
    dot.on('click', () => chooseStop(s.id));
  }
  refresh();
}

function fit() {
  map.invalidateSize();
  map.fitBounds(direction.shape, { padding: [44, 55], maxZoom: 17, animate: false });
}

/** Pide ubicación solo tras la autorización. La búsqueda se resuelve en el cliente. */
function setupMap(center) {
  map = L.map('map', { scrollWheelZoom: false, zoomControl: false, zoomSnap: 0.5 }).setView(
    center,
    15,
  );
  L.control
    .zoom({ position: 'topleft', zoomInTitle: 'Acercar', zoomOutTitle: 'Alejar' })
    .addTo(map);
  const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map);
  tiles.on('tileerror', () => {
    if (!$('nearby').textContent)
      $('nearby').textContent = 'Cartografía parcial. El trazado y las paradas siguen disponibles.';
  });
  lineLayer = L.layerGroup().addTo(map);
  $('fit').onclick = fit;
  $('locate').onclick = () => $('location-prompt').showModal();
  $('location-prompt').onclose = () => {
    if ($('location-prompt').returnValue !== 'allow') return;
    $('location-prompt').returnValue = '';
    if (userDot) {
      userDot.remove();
      userDot = null;
    }
    if (!navigator.geolocation) return locationError();
    $('nearby').textContent = 'Consultando tu ubicación…';
    navigator.geolocation.getCurrentPosition(
      (position) => {
        const point = L.latLng(position.coords.latitude, position.coords.longitude);
        const candidates = routes.flatMap((r) =>
          r.directions[0].stops.map((s) => ({ r, s, meters: point.distanceTo([s.lat, s.lon]) })),
        );
        const nearest = candidates.sort((a, b) => a.meters - b.meters)[0];
        if (nearest.meters > 25000) {
          $('nearby').textContent = 'Estás fuera de la zona de demostración de Caldas.';
          return;
        }
        if (userDot) userDot.remove();
        userDot = L.circleMarker(point, {
          radius: 7,
          color: 'white',
          fillColor: '#066ae0',
          fillOpacity: 1,
        })
          .addTo(map)
          .bindTooltip('Tu ubicación');
        selectRoute(nearest.r.id, 'outbound', nearest.s.id);
        map.fitBounds([...direction.shape, point], { padding: [40, 50] });
        $('nearby').innerHTML =
          `${esc(nearest.s.name)} a ${Math.round(nearest.meters)} m en línea recta. Caminata orientativa de ${Math.ceil(nearest.meters / 75)} min a 4,5 km/h sin considerar cruces ni pendientes. <button id="clear-location">Quitar ubicación</button>`;
        $('clear-location').onclick = () => {
          userDot.remove();
          userDot = null;
          $('nearby').textContent = '';
          fit();
        };
      },
      locationError,
      { timeout: 10000, maximumAge: 0 },
    );
  };
}
function locationError() {
  $('nearby').textContent =
    'Ubicación no disponible. Elige un paradero en la lista o revisa el permiso del navegador.';
}

/** Aísla la pérdida de señal de esta pestaña sin mutar la secuencia de Python. */
function currentFleet() {
  return frame.vehicles.map((v) =>
    v.id === testId && lost ? { ...v, state: 'stale', age_s: Math.max(16, v.age_s) } : v,
  );
}

/** El simulador entrega un ETA por parada. Solo compiten los reportes aún vigentes. */
function renderPassenger(fleet) {
  const buses = fleet.filter(
    (v) => v.route_id === route.id && v.direction_id === direction.id && v.state !== 'stale',
  );
  const upcoming = buses
    .filter((v) => v.stop_etas[stop.id] != null)
    .sort((a, b) => a.stop_etas[stop.id] - b.stop_etas[stop.id]);
  const nearest = upcoming[0];
  const eta = nearest ? nearest.stop_etas[stop.id] : null;
  $('eta').innerHTML =
    `<span>${esc(stop.name)} · Llegada estimada</span><strong>${nearest ? (eta < 1 ? 'Menos de 1 min' : Math.ceil(eta) + ' min') : 'Sin llegada próxima'}</strong><small>${nearest ? 'Bus ' + esc(nearest.id) + ' · ' + esc(states[nearest.state]) : 'Ninguna unidad se aproxima en este sentido.'}</small>`;
  for (const [id, marker] of markers)
    if (!buses.some((v) => v.id === id)) {
      marker.remove();
      markers.delete(id);
    }
  for (const bus of buses) {
    const point = [bus.lat, bus.lon];
    let marker = markers.get(bus.id);
    if (!marker) {
      marker = L.marker(point, {
        title: bus.id,
        alt: 'Bus ' + bus.id,
        icon: L.divIcon({ className: 'bus-pin', html: icon('bus'), iconSize: [34, 34] }),
      }).addTo(map);
      marker.bindTooltip(esc(bus.id));
      markers.set(bus.id, marker);
    } else marker.setLatLng(point);
  }
  $('clock').textContent =
    `${paused ? 'En pausa' : live ? 'WebSocket · simulador' : 'Reproducción de prueba'} · ${cityTime(frame.generated_at)} · Hora simulada`;
  $('vehicles').innerHTML =
    buses
      .map((v) => {
        const next = direction.stops.find((s) => s.id === v.next_stop_id);
        return `<div class="vehicle"><div><strong>${esc(v.id)}</strong> · ${esc(states[v.state])}<small>${next ? 'Próxima parada · ' + esc(next.name) : 'Fin de ruta'} · Reporte de las ${cityTime(v.last_report_at)}</small></div><button class="quiet" data-bus="${esc(v.id)}">Ubicar ${esc(v.id)}</button></div>`;
      })
      .join('') || '<p>No hay vehículos con reporte vigente.</p>';
  $('news').textContent = frame.incidents
    .filter((i) => i.route_id === route.id && i.direction_id === direction.id)
    .map((i) => i.title + ' · ' + i.description)
    .join(' · ');
}

function refresh() {
  if (!frame) return;
  const fleet = currentFleet();
  if (tab === 'mapa') renderPassenger(fleet);
  if (tab === 'empresa') {
    const active = fleet.filter((v) => v.state !== 'stale').length;
    $('business').innerHTML =
      stats({
        Activos: active,
        Vencidos: fleet.length - active,
        'Con retraso': fleet.filter((v) => v.state === 'delayed').length,
        Incidentes: frame.incidents.length,
      }) +
      `<div class="panel"><h2>Reportes de vehículos</h2>${table(
        ['Bus', 'Ruta', 'Sentido', 'Estado', 'Avance', 'Último reporte'],
        fleet.map((v) => [
          v.id,
          routeById(v.route_id).name,
          v.direction_id === 'outbound' ? 'Ida' : 'Regreso',
          states[v.state],
          Math.round(v.progress * 100) + ' %',
          v.id === testId && lost ? 'Señal interrumpida' : cityTime(v.last_report_at),
        ]),
      )}</div>`;
  }
  if (tab === 'conductor' && testId) {
    const v = fleet.find((bus) => bus.id === testId);
    $('driver-state').textContent = lost
      ? 'Reporte vencido. La unidad queda fuera del mapa hasta reconectar.'
      : `${v.id} · ${states[v.state]} · ${v.speed_kmh} km/h · Último reporte ${cityTime(v.last_report_at)}`;
  }
}

/** La parada de destino debe quedar después del origen en el sentido elegido. */
function search() {
  const a = clean($('origin').value),
    b = clean($('destination').value);
  const found = [];
  for (const r of routes) {
    if ($('favorites-only').checked && !favorites.includes(r.id)) continue;
    const path = r.directions.find((d) => {
      const names = d.stops.map((s) => clean(s.name));
      return names.some(
        (name, i) =>
          (!a || name.includes(a)) &&
          (!b || names.some((other, j) => (!a || j > i) && other.includes(b))),
      );
    });
    if (path)
      found.push(
        `<article class="panel route-result"><span class="tag">${types[r.type]}</span><h3>${esc(r.name)}</h3><p>${esc(path.origin)} → ${esc(path.destination)}</p><p>${path.stops.length} paraderos · ${path.name}</p><div class="actions"><button class="primary" data-route="${r.id}" data-way="${path.id}">Ver en el mapa</button></div></article>`,
      );
  }
  $('matches').innerHTML =
    found.join('') ||
    '<p>No hay recorridos que coincidan. Prueba otro nombre o limpia los filtros.</p>';
}

function renderInsights() {
  const { summary: s, model: m } = analytics;
  $('insights').innerHTML =
    stats({
      'Viajes sintéticos': format(s.total_trips),
      'Duración media': format(s.average_duration_min) + ' min',
      'Retraso medio': format(s.average_delay_min) + ' min',
      'Hora de más demanda': s.peak_hour + ':00',
    }) +
    `<div class="panel"><div class="head"><h2>Actividad por hora</h2><select id="metric" aria-label="Métrica del gráfico"><option value="synthetic_demand">Demanda simulada</option><option value="trips">Viajes</option><option value="average_delay_min">Retraso medio (min)</option></select></div><div class="chart" id="chart"></div><p id="bar-info" role="status"></p></div>
   <div class="panel"><h2>Frecuencia y duración</h2>${table(
     ['Ruta', 'Viajes', 'Duración (min)', 'Retraso (min)', 'Intervalo (min)'],
     s.routes.map((r) => [
       routeById(r.route_id).name,
       r.trips,
       r.average_duration_min,
       r.average_delay_min,
       r.estimated_interval_min,
     ]),
   )}<p><a download href="./data/synthetic-trips.csv">Descargar viajes sintéticos en CSV</a></p></div>
   <div class="panel"><h2>Predicción experimental de duración</h2><p>${esc(m.algorithm)} estima la duración total de viajes simulados. La llegada de cada bus al paradero se calcula por separado. El modelo requiere validación en campo.</p>
   ${stats({ MAE: m.mae_minutes + ' min', RMSE: m.rmse_minutes + ' min', 'R²': m.r2, 'MAE de referencia': m.baseline_mae_minutes + ' min' })}
   <p>${m.train_samples} viajes para entrenar y ${m.test_samples} para evaluar, ordenados en el tiempo.</p>
   <details><summary>Comparar ejemplos de prueba</summary>${table(
     ['Ruta', 'Hora', 'Simulado (min)', 'Predicho (min)'],
     m.examples.map((e) => [
       routeById(e.route_id).name,
       e.hour + ':00',
       e.actual_minutes,
       e.predicted_minutes,
     ]),
   )}</details></div>`;
  function plot() {
    const key = $('metric').value;
    const max = Math.max(...s.hourly.map((h) => h[key]), 1);
    $('chart').innerHTML = s.hourly
      .map(
        (h) =>
          `<button style="height:${Math.max(20, (h[key] * 100) / max)}%" data-hour="${h.hour}" aria-label="${h.hour} horas, ${h[key]}">${h.hour}</button>`,
      )
      .join('');
    const select = (h) => {
      for (const button of $('chart').children)
        button.setAttribute('aria-pressed', Number(button.dataset.hour) === h.hour);
      $('bar-info').textContent =
        `${h.hour}:00 · ${$('metric').selectedOptions[0].text} · ${format(h[key])}`;
    };
    $('chart').onclick = (event) => {
      if (event.target.dataset.hour)
        select(s.hourly.find((h) => h.hour === Number(event.target.dataset.hour)));
    };
    select(s.hourly.find((h) => h[key] === max) || s.hourly[0]);
  }
  $('metric').onchange = plot;
  plot();
}

function renderPage() {
  let key = location.hash.slice(1);
  if (key.startsWith('reset-token=')) key = 'cuenta';
  if (
    !Object.hasOwn(titles, key) ||
    (['admin', 'cuenta'].includes(key) && runtime.mode !== 'connected')
  )
    key = 'mapa';
  tab = key;
  for (const v of document.querySelectorAll('.view')) v.hidden = v.id !== tab;
  for (const link of document.querySelectorAll('nav a')) {
    if (link.hash === '#' + tab) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  }
  [$('title').textContent, $('subtitle').textContent] = titles[tab];
  if (tab === 'mapa') fit();
  if (tab === 'rutas') search();
  if (tab === 'analisis') renderInsights();
  if (runtime.mode === 'connected') openWorkspace(tab);
  refresh();
  window.scrollTo(0, 0);
}

function controls() {
  document.querySelector('.skip').onclick = (event) => {
    event.preventDefault();
    $('main').focus();
    $('main').scrollIntoView();
  };
  $('route').innerHTML = options(routes);
  $('route').onchange = () => selectRoute($('route').value);
  $('stop').onchange = () => chooseStop($('stop').value);
  $('stops').onclick = (e) => {
    if (e.target.dataset.stop) chooseStop(e.target.dataset.stop);
  };
  $('out').onclick = () => selectRoute(route.id, 'outbound', stop.id);
  $('in').onclick = () => selectRoute(route.id, 'inbound', stop.id);
  $('favorite').onclick = async () => {
    const id = route.id,
      add = !favorites.includes(id);
    try {
      if (signedIn()) await toggleRemoteFavorite(id, add);
      favorites = add ? [...favorites, id] : favorites.filter((f) => f !== id);
      if (!signedIn()) save('favorites', favorites);
      updateFavorite();
    } catch (error) {
      $('status').textContent = error.message;
    }
  };
  $('vehicles').onclick = (e) => {
    const marker = markers.get(e.target.dataset.bus);
    if (marker) {
      map.panTo(marker.getLatLng());
      marker.openTooltip();
    }
  };
  $('pause').onclick = () => {
    paused = !paused;
    $('pause').textContent = paused ? 'Reanudar' : 'Pausar';
    refresh();
  };
  $('stop-names').innerHTML = [
    ...new Set(routes.flatMap((r) => r.directions[0].stops.map((s) => s.name))),
  ]
    .map((n) => `<option value="${esc(n)}"></option>`)
    .join('');
  $('search').onsubmit = (e) => {
    e.preventDefault();
    search();
  };
  $('search').onreset = () => {
    $('favorites-only').checked = false;
    setTimeout(search, 0);
  };
  $('favorites-only').onchange = search;
  $('matches').onclick = (e) => {
    const { route: id, way } = e.target.dataset;
    if (id) {
      const start = clean($('origin').value);
      const selected = routeById(id)
        .directions.find((d) => d.id === way)
        .stops.find((s) => start && clean(s.name).includes(start));
      selectRoute(id, way, selected?.id);
      location.hash = 'mapa';
    }
  };
  $('test-bus').innerHTML = options(frame.vehicles, 'id', 'id');
  $('test-bus').onchange = () => {
    const bus = frame.vehicles.find((v) => v.id === $('test-bus').value);
    $('test-route').textContent =
      routeById(bus.route_id).name + ' · ' + (bus.direction_id === 'outbound' ? 'Ida' : 'Regreso');
  };
  $('test-bus').onchange();
  $('begin').onclick = () => {
    testId = $('test-bus').value;
    $('begin').disabled = $('test-bus').disabled = true;
    $('lose').disabled = $('end').disabled = false;
    refresh();
  };
  $('lose').onclick = () => {
    lost = !lost;
    $('lose').textContent = lost ? 'Restablecer señal' : 'Interrumpir señal';
    refresh();
  };
  $('end').onclick = () => {
    testId = '';
    lost = false;
    $('begin').disabled = $('test-bus').disabled = false;
    $('lose').disabled = $('end').disabled = true;
    $('lose').textContent = 'Interrumpir señal';
    $('driver-state').textContent = 'Práctica finalizada. La unidad vuelve al simulador general.';
    refresh();
  };
  for (const n of ['ease', 'utility'])
    $('survey').elements[n].innerHTML =
      '<option value="">Selecciona</option>' +
      [1, 2, 3, 4, 5].map((v) => `<option>${v}</option>`).join('');
  $('survey').onsubmit = (e) => {
    e.preventDefault();
    const fields = new FormData(e.target);
    const answers = Object.fromEntries(fields);
    for (const field of ['route', 'stop', 'eta', 'review', 'consent'])
      answers[field] = fields.has(field);
    download(
      'movicaldas-validacion.json',
      JSON.stringify({ version: '0.3.0-beta.1', answers }, null, 2),
      'application/json',
    );
    $('survey-status').textContent = 'Archivo preparado en tu dispositivo.';
  };
}

/** Al perder el WebSocket, el reloj local retoma la reproducción hasta reconectar. */
function stream() {
  const socket = new WebSocket(new URL('/ws/vehicles', location.origin.replace(/^http/, 'ws')));
  socket.onmessage = (message) => {
    live = true;
    if (!paused) {
      frame = JSON.parse(message.data);
      refresh();
    }
  };
  socket.onclose = () => {
    live = false;
    setTimeout(stream, 10000);
  };
}

async function start() {
  runtime = await resource('./runtime.json');
  const connected = runtime.mode === 'connected';
  const [catalog, playback, data] = await Promise.all([
    resource(connected ? '/api/v1/transport/catalog' : './data/catalog.json'),
    resource('./data/simulation.json'),
    resource('./data/analytics.json'),
  ]);
  routes = catalog.routes;
  simulation = playback;
  frame = simulation.frames[0];
  analytics = data;
  setupMap(catalog.center);
  controls();
  const saved = read('journey', {});
  selectRoute(
    routeById(saved.id)?.id ?? routes[0].id,
    saved.way === 'inbound' ? 'inbound' : 'outbound',
    saved.stopId,
  );
  $('status').textContent = '';
  if (connected) {
    await connectAccount(runtime, (items) => {
      favorites = items ?? read('favorites', []);
      updateFavorite();
    });
    stream();
  }
  window.addEventListener('hashchange', renderPage);
  renderPage();
  setInterval(() => {
    if (paused || live) return;
    cursor = (cursor + 1) % simulation.frames.length;
    frame = simulation.frames[cursor];
    refresh();
  }, simulation.interval_ms);
  if (!connected && 'serviceWorker' in navigator)
    navigator.serviceWorker.register('./sw.js').catch(() => {});
}

start().catch((error) => {
  console.error(error);
  $('status').innerHTML =
    'No fue posible cargar el mapa y los datos. <button id="retry">Reintentar</button>';
  $('retry').onclick = () => location.reload();
});
