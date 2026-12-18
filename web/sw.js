// Solo recursos de consulta. Las teselas, ubicaciones y cuentas quedan fuera de la caché.
const version = 'movicaldas-demo-0.3.0-beta.1';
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
      ),
  ),
);
self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET' || !shell.includes(event.request.url)) return;
  event.respondWith(
    fetch(event.request)
      .then(async (response) => {
        if (response.ok) await (await caches.open(version)).put(event.request, response.clone());
        return response;
      })
      .catch(() => caches.match(event.request)),
  );
});
