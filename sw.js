// FlipIQ Service Worker — v3
const CACHE_NAME = 'flipiq-v3';
const ASSETS = [
  '/',
  '/analyze',
  '/fix-and-flip-calculator',
  '/70-rule-calculator',
  '/house-flipping-profit-calculator',
  '/favicon.svg',
  '/manifest.json'
];

// Install: cache core assets
self.addEventListener('install', function(e) {
  e.waitUntil(
    caches.open(CACHE_NAME).then(function(cache) {
      return cache.addAll(ASSETS);
    }).then(function() {
      return self.skipWaiting();
    })
  );
});

// Activate: delete old caches
self.addEventListener('activate', function(e) {
  e.waitUntil(
    caches.keys().then(function(keys) {
      return Promise.all(
        keys.filter(function(k) { return k !== CACHE_NAME; })
            .map(function(k) { return caches.delete(k); })
      );
    }).then(function() {
      return self.clients.claim();
    })
  );
});

// Fetch: always try the network first so visitors get the current version of every page and
// file; fall back to the cached copy only when offline.
self.addEventListener('fetch', function(e) {
  var url = new URL(e.request.url);

  // Skip non-GET, cross-origin and API requests
  if (e.request.method !== 'GET' || url.origin !== location.origin) return;
  if (url.pathname.indexOf('/api/') === 0) return;

  e.respondWith(
    fetch(e.request)
      .then(function(res) {
        if (res && res.ok) {
          var clone = res.clone();
          caches.open(CACHE_NAME).then(function(c) { c.put(e.request, clone); });
        }
        return res;
      })
      .catch(function() {
        return caches.match(e.request).then(function(cached) {
          if (cached) return cached;
          if (e.request.destination === 'document') return caches.match('/analyze');
          return Response.error();
        });
      })
  );
});
