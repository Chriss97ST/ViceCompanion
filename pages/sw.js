const CACHE = "vice-companion-v4";
const ASSETS = ["./", "./index.html", "./guide.html", "./community.html", "./community.js", "./style.css", "./app.js", "./config.json", "./manifest.webmanifest", "./flag-de.svg", "./flag-us.svg", "./icon-192.png", "./icon-512.png"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((cache) => cache.addAll(ASSETS)));
});
self.addEventListener("activate", (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((key) => key.startsWith("vice-companion-") && key !== CACHE).map((key) => caches.delete(key)))));
});
self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  const assets = ASSETS.map((asset) => new URL(asset, self.registration.scope).href);
  if (event.request.method !== "GET" || !assets.includes(url.href)) return;
  event.respondWith(fetch(event.request).then(async (response) => {
    if (response.ok) {
      const cache = await caches.open(CACHE);
      await cache.put(event.request, response.clone());
    }
    return response;
  }).catch(() => caches.match(event.request).then((cached) => cached || (event.request.mode === "navigate" ? caches.match("./community.html") : Response.error()))));
});
