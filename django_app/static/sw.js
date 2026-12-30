// TrafficGuard AI Service Worker — caches essential offline safety info & core assets
const CACHE_NAME = "trafficguard-offline-v4";
const PRECACHE_URLS = [
  "/offline-safety/",
  "/static/css/style.css",
  "/static/js/voice_assistant.js",
  "/static/js/offline_register.js",
  "/static/icons/icon.svg",
  "/manifest.json",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => {
      return Promise.allSettled(
        PRECACHE_URLS.map((url) => cache.add(url).catch(() => null))
      );
    }).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Never cache admin, POST actions, or API health checks
  if (url.pathname.startsWith("/admin") || url.pathname.startsWith("/api/")) return;

  // Network-first with cache fallback for static assets so updates show immediately
  if (url.pathname.startsWith("/static/")) {
    event.respondWith(
      fetch(req)
        .then((resp) => {
          if (resp.ok) {
            const clone = resp.clone();
            caches.open(CACHE_NAME).then((c) => c.put(req, clone));
          }
          return resp;
        })
        .catch(() => caches.match(req))
    );
    return;
  }

  event.respondWith(
    fetch(req)
      .then((resp) => {
        if (resp.ok && url.pathname === "/offline-safety/") {
          const clone = resp.clone();
          caches.open(CACHE_NAME).then((c) => c.put(req, clone));
        }
        return resp;
      })
      .catch(async () => {
        const cached = await caches.match(req);
        if (cached) return cached;
        const safety = await caches.match("/offline-safety/");
        if (safety) return safety;
        return new Response(
          "<h1>TrafficGuard AI Offline</h1><p>No connection. Dial 112 or 108 for emergencies.</p>",
          { headers: { "Content-Type": "text/html; charset=utf-8" } }
        );
      })
  );
});
