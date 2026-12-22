// Keeps Build Buddy on the phone, so it opens without internet. A new version gets its own cache.
const APP = "build-buddy-f8107576bf7c";
const PYTHON = "build-buddy-python-314.0.8";
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const SHELL = ["./", "style.css?v=f8107576bf7c", "app.js?v=f8107576bf7c", "worker.js?v=f8107576bf7c", "rules.zip?v=f8107576bf7c",
  "manifest.webmanifest", "icon-192.png", "icon-512.png"];
const PYTHON_FILES = ["pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];

self.addEventListener("install", e => e.waitUntil((async () => {
  await (await caches.open(APP)).addAll(SHELL.map(u => new Request(u, { cache: "reload" })));
  const python = await caches.open(PYTHON);        // the page fetched these just now, so the browser has them at hand
  await Promise.all(PYTHON_FILES.map(async f => {
    if (!(await python.match(PYODIDE + f))) await python.add(PYODIDE + f).catch(() => {});   // later, when next used
  }));
  await self.skipWaiting();
})()));

self.addEventListener("activate", e => e.waitUntil((async () => {
  for (const k of await caches.keys())
    if (k.startsWith("build-buddy-") && k !== APP && k !== PYTHON) await caches.delete(k);
  await self.clients.claim();
})()));

self.addEventListener("fetch", e => {
  const url = e.request.url;
  const python = url.startsWith(PYODIDE);
  if (e.request.method !== "GET" || !(python || url.startsWith(self.registration.scope))) return;
  e.respondWith((async () => {
    const cache = await caches.open(python ? PYTHON : APP);
    if (e.request.mode === "navigate") {                 // the page: the newest when online, the saved one when not
      try {
        const fresh = await fetch(e.request);
        if (fresh.ok) await cache.put("./", fresh.clone());
        return fresh;
      } catch (err) {
        return (await cache.match("./")) || Response.error();
      }
    }
    const kept = await cache.match(e.request);
    if (kept) return kept;
    const got = await fetch(e.request);
    if (got.ok) await cache.put(e.request, got.clone());
    return got;
  })());
});
