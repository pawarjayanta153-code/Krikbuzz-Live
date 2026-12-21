const cacheName = "krikbuzz-shell-5";
self.addEventListener("install", (e) =>
  e.waitUntil(
    caches
      .open(cacheName)
      .then((c) => c.addAll(["/", "/icon.svg", "/manifest.webmanifest"]))
      .then(() => self.skipWaiting()),
  ),
);
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (
    url.origin !== location.origin ||
    !["/", "/icon.svg", "/manifest.webmanifest"].includes(url.pathname) ||
    e.request.method !== "GET"
  )
    return;
  e.respondWith(
    (async () => {
      const cache = await caches.open(cacheName);
      try {
        const res = await fetch(e.request);
        if (res.ok) await cache.put(url.pathname, res.clone());
        return res;
      } catch {
        return cache.match(url.pathname);
      }
    })(),
  );
});
