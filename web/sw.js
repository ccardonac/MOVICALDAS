// Solo recursos de consulta. Las teselas, ubicaciones y cuentas quedan fuera de la caché.
const version = 'movicaldas-demo-0.3.0-beta.1-r2';
const shell = [
  '.',
  'index.html',
  'runtime.json',
  'app.css',
  'ui.js',
  'app.js',
  'workspace.js',
  'logo.svg',
  'manifest.webmanifest',
  'icon-192.png',
  'icon-512.png',
  'vendor/leaflet.js',
  'vendor/leaflet.css',
  'data/catalog.json',
  'data/simulation.json',
  'data/analytics.json',
  'data/synthetic-trips.csv',
].map((path) => new URL(path, self.registration.scope).href);
self.addEventListener('install', (event) =>
  event.waitUntil(caches.open(version).then((cache) => cache.addAll(shell))),
);
self.addEventListener('activate', (event) =>
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key.startsWith('movicaldas-demo-') && key !== version)
            .map((key) => caches.delete(key)),
        ),
      )
      .then(() => self.clients.claim()),
  ),
);
self.addEventListener('fetch', (event) => {
  // Una ruta como #mapa identifica una vista del mismo HTML. La clave de caché
  // debe coincidir con la que se guardó al instalar la aplicación.
  const url = new URL(event.request.url);
  url.hash = '';
  if (event.request.method !== 'GET' || !shell.includes(url.href)) return;
  event.respondWith(
    fetch(event.request)
      .then(async (response) => {
        if (response.ok) {
          const copy = response.clone();
          await caches.open(version).then((cache) => cache.put(url.href, copy)).catch(() => {});
        }
        return response;
      })
      .catch(() => caches.open(version).then((cache) => cache.match(url.href))),
  );
});
