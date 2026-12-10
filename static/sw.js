const CACHE = 'quantix-v6';
const ASSETS = [
  '/',
  '/static/css/base.css',
  '/static/js/core/i18n.js',
];

self.addEventListener('install', (e) => {
  // Bypass the HTTP cache while precaching so a new cache version always
  // contains the assets that match the freshly shipped service worker.
  const freshAssets = ASSETS.map((url) => new Request(url, { cache: 'reload' }));
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(freshAssets)).catch(() => {}));
  self.skipWaiting();
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
  );
  self.clients.claim();
});

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;

  const url = new URL(e.request.url);
  if (url.origin !== self.location.origin) return;

  // Pages are network-first so personalization and fresh markup are never
  // hidden behind an old cached copy of the landing page.
  if (e.request.mode === 'navigate') {
    e.respondWith(
      fetch(e.request)
        .then((response) => {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(CACHE).then((c) => c.put(e.request, copy));
          }
          return response;
        })
        .catch(() => caches.match(e.request).then((cached) => cached || caches.match('/')))
    );
    return;
  }

  // Static assets: serve the cached copy instantly, then refresh it in the
  // background so theme/CSS updates arrive on the next visit.
  if (url.pathname.startsWith('/static/')) {
    e.respondWith(
      caches.match(e.request).then((cached) => {
        const network = fetch(e.request)
          .then((response) => {
            if (response && response.ok) {
              const copy = response.clone();
              caches.open(CACHE).then((c) => c.put(e.request, copy));
            }
            return response;
          })
          .catch(() => cached);
        return cached || network;
      })
    );
  }
});
