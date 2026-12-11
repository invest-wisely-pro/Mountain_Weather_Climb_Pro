/* Taccuino di Montagna — service worker: l'app si apre anche senza rete e mostra le ultime previsioni scaricate. */
const VERSION = 'montagna-2.1';
const FILES = ['./', 'index.html', 'punti.json', 'manifest.webmanifest', 'lib/leaflet.js', 'lib/leaflet.css', 'icons/icon-192.png', 'icons/icon-512.png'];
const METEO = 'montagna-meteo', CARTE = 'montagna-carte', MAX_CARTE = 2500;

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(FILES.map(f => new Request(f, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n.startsWith('montagna-') && ![VERSION, METEO, CARTE].includes(n)).map(n => caches.delete(n))))
    .then(() => self.clients.claim()));
});

// Prima la rete; senza rete la copia salvata, segnata con un'intestazione così l'app lo dice.
// Le intestazioni personalizzate non arrivano alla pagina per i siti esterni: lo stato "senza rete" lo manda un messaggio.
function avvisa(clientId, saved) {
  if (!clientId) return;
  self.clients.get(clientId).then(c => c && c.postMessage({ tipo: 'offline', saved: +saved || 0 }));
}
function retePoiCopia(req, cacheName, key, clientId) {
  return fetch(req, { cache: 'no-store' }).then(res => {
    if (res.ok) {
      const c = res.clone();
      c.blob().then(b => caches.open(cacheName).then(x => x.put(key || req, new Response(b, { headers: { 'Content-Type': res.headers.get('Content-Type') || 'application/json', 'X-Montagna-Saved': String(Date.now()) } }))));
    }
    return res;
  }).catch(() => caches.open(cacheName).then(x => x.match(key || req)).then(hit => {
    if (!hit) throw new Error('offline');
    avvisa(clientId, hit.headers.get('X-Montagna-Saved'));
    const h = new Headers(hit.headers); h.set('X-Montagna-Offline', '1');
    return hit.blob().then(b => new Response(b, { status: 200, headers: h }));
  }));
}

async function salvaCarta(req, res) {
  const c = await caches.open(CARTE);
  await c.put(req, res);
  if (Math.random() < 0.02) {               // ogni tanto fa pulizia: tiene le ultime MAX_CARTE tessere
    const k = await c.keys();
    for (let i = 0; i < k.length - MAX_CARTE; i++) await c.delete(k[i]);
  }
}

self.addEventListener('fetch', e => {
  const r = e.request;
  if (r.method !== 'GET') return;
  const u = new URL(r.url);
  // Previsioni Open-Meteo: sempre fresche, ma l'ultima risposta resta per quando manca la rete.
  if (u.host === 'api.open-meteo.com' || u.host === 'ensemble-api.open-meteo.com') { e.respondWith(retePoiCopia(r, METEO, null, e.clientId)); return; }
  // Ricerca luoghi e radar: solo rete.
  if (u.host.endsWith('open-meteo.com') || u.host.endsWith('rainviewer.com')) return;
  // Tessere delle carte: prima la copia salvata (i luoghi già visti restano anche senza rete).
  if (/(^|\.)tile\.(opentopomap|openstreetmap|waymarkedtrails)\.org$/.test(u.host) || (u.host === 's3.amazonaws.com' && u.pathname.startsWith('/elevation-tiles-prod/'))) {
    e.respondWith(caches.open(CARTE).then(c => c.match(r)).then(hit => hit || fetch(r).then(res => { if (res.ok || res.type === 'opaque') salvaCarta(r, res.clone()); return res; })));
    return;
  }
  if (u.origin === location.origin) {
    // Dati dell'app (luoghi, allerte, stato): prima la rete.
    if (/\/(punti\.json|dati\/[a-z]+\.json)$/.test(u.pathname)) { e.respondWith(retePoiCopia(r, VERSION, u.pathname)); return; }
    if (r.mode === 'navigate') {
      e.respondWith(fetch(r.url, { cache: 'no-store', credentials: 'same-origin' }).then(res => { const c = res.clone(); if (res.ok) caches.open(VERSION).then(x => x.put('index.html', c)); return res; })
        .catch(() => caches.match('index.html')));
      return;
    }
  }
  // Il resto (librerie, icone, caratteri): prima la copia salvata.
  if (u.origin === location.origin || u.host.endsWith('gstatic.com') || u.host.endsWith('googleapis.com')) {
    e.respondWith(caches.match(r).then(hit => hit || fetch(r).then(res => {
      if (res.ok || res.type === 'opaque') { const c = res.clone(); caches.open(VERSION).then(x => x.put(r, c)); }
      return res;
    })));
  }
});
