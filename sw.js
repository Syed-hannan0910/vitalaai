/* ═══════════════════════════════════════════════════════════════
   VitalAI — Service Worker v1.0
   Handles: offline caching, background sync, push notifications
   Strategy: Cache-first for assets, Network-first for API calls
═══════════════════════════════════════════════════════════════ */

const CACHE_NAME    = 'vitalaai-v1.0.0';
const OFFLINE_URL   = '/offline.html';

const STATIC_ASSETS = [
  '/',
  '/index.html',
  '/offline.html',
  '/manifest.json',
  '/icons/icon-192.png',
  '/icons/icon-512.png',
  '/icons/icon-maskable.png',
  'https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@300;400;500;700&display=swap',
];

// ── INSTALL: pre-cache all static assets ──────────────────────
self.addEventListener('install', event => {
  console.log('[SW] Installing VitalAI Service Worker...');
  event.waitUntil(
    caches.open(CACHE_NAME).then(cache => {
      console.log('[SW] Pre-caching static assets');
      return cache.addAll(STATIC_ASSETS.map(url => new Request(url, { cache: 'reload' })))
        .catch(err => console.warn('[SW] Pre-cache partial failure:', err));
    }).then(() => self.skipWaiting())
  );
});

// ── ACTIVATE: clean old caches ────────────────────────────────
self.addEventListener('activate', event => {
  console.log('[SW] Activating VitalAI Service Worker...');
  event.waitUntil(
    caches.keys().then(cacheNames =>
      Promise.all(
        cacheNames
          .filter(name => name !== CACHE_NAME)
          .map(name => {
            console.log('[SW] Deleting old cache:', name);
            return caches.delete(name);
          })
      )
    ).then(() => self.clients.claim())
  );
});

// ── FETCH: smart caching strategy ─────────────────────────────
self.addEventListener('fetch', event => {
  const { request } = event;
  const url = new URL(request.url);

  // Skip non-GET and chrome-extension requests
  if (request.method !== 'GET') return;
  if (url.protocol === 'chrome-extension:') return;

  // 1. Cross-origin API calls (VitalAI backend, or any other API) →
  //    Network only, never cached. The backend URL is user-configurable
  //    (see Settings → AI Configuration), so we match by "not same-origin
  //    and not a known font host" rather than a hardcoded hostname.
  //    Note: POST requests (like /api/analyze) never reach this handler at
  //    all — they're skipped by the `request.method !== 'GET'` check above —
  //    this branch mainly covers the Settings "Test Connection" GET /health
  //    check and any future GET-based API calls.
  const isFontHost = url.hostname.includes('fonts.googleapis.com') || url.hostname.includes('fonts.gstatic.com');
  if (url.hostname !== self.location.hostname && !isFontHost) {
    event.respondWith(
      fetch(request).catch(() =>
        new Response(JSON.stringify({
          error: 'offline',
          message: 'This feature is unavailable offline. Please connect to the internet.'
        }), { headers: { 'Content-Type': 'application/json' }, status: 503 })
      )
    );
    return;
  }

  // 2. Google Fonts → Cache first, then network
  if (url.hostname.includes('fonts.googleapis.com') || url.hostname.includes('fonts.gstatic.com')) {
    event.respondWith(
      caches.match(request).then(cached => {
        if (cached) return cached;
        return fetch(request).then(response => {
          const clone = response.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(request, clone));
          return response;
        });
      })
    );
    return;
  }

  // 3. App shell (HTML, CSS, JS, images) → Cache first with network fallback
  event.respondWith(
    caches.match(request).then(cached => {
      if (cached) {
        // Background update for stale assets
        fetch(request).then(response => {
          if (response && response.status === 200) {
            caches.open(CACHE_NAME).then(cache => cache.put(request, response));
          }
        }).catch(() => {});
        return cached;
      }

      return fetch(request).then(response => {
        if (!response || response.status !== 200) return response;
        const clone = response.clone();
        caches.open(CACHE_NAME).then(cache => cache.put(request, clone));
        return response;
      }).catch(() => {
        // Offline fallback for navigation requests
        if (request.mode === 'navigate') {
          return caches.match(OFFLINE_URL);
        }
      });
    })
  );
});

// ── BACKGROUND SYNC: queue health readings ────────────────────
self.addEventListener('sync', event => {
  if (event.tag === 'sync-vitals') {
    event.waitUntil(syncVitalsData());
  }
});

async function syncVitalsData() {
  try {
    const db = await openDB();
    const pending = await getAllPendingReadings(db);
    console.log(`[SW] Syncing ${pending.length} pending health readings`);
    // In production: POST to your backend API
    // await fetch('/api/vitals', { method:'POST', body: JSON.stringify(pending) });
    console.log('[SW] Vitals synced successfully');
  } catch (err) {
    console.error('[SW] Sync failed:', err);
  }
}

// ── PUSH NOTIFICATIONS ────────────────────────────────────────
self.addEventListener('push', event => {
  if (!event.data) return;
  const data = event.data.json();
  event.waitUntil(
    self.registration.showNotification(data.title || 'VitalAI Alert', {
      body:    data.body    || 'Check your health stats',
      icon:    data.icon    || '/icons/icon-192.png',
      badge:   data.badge   || '/icons/icon-192.png',
      tag:     data.tag     || 'vitalaai-alert',
      vibrate: data.critical ? [200, 100, 200, 100, 200] : [100, 50, 100],
      data:    { url: data.url || '/', ...data },
      actions: data.critical ? [
        { action: 'emergency', title: '🆘 Emergency SOS' },
        { action: 'view',      title: '📊 View Vitals' }
      ] : [
        { action: 'view',    title: '📊 View' },
        { action: 'dismiss', title: 'Dismiss' }
      ]
    })
  );
});

self.addEventListener('notificationclick', event => {
  event.notification.close();
  if (event.action === 'emergency') {
    event.waitUntil(clients.openWindow('/?view=emergency'));
  } else {
    event.waitUntil(clients.openWindow(event.notification.data?.url || '/'));
  }
});

// ── SIMPLE IndexedDB HELPERS ──────────────────────────────────
function openDB() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open('vitalaai_db', 1);
    req.onupgradeneeded = e => {
      e.target.result.createObjectStore('pending_vitals', { keyPath: 'id', autoIncrement: true });
    };
    req.onsuccess = e => resolve(e.target.result);
    req.onerror   = e => reject(e.target.error);
  });
}

function getAllPendingReadings(db) {
  return new Promise((resolve, reject) => {
    const tx  = db.transaction('pending_vitals', 'readonly');
    const req = tx.objectStore('pending_vitals').getAll();
    req.onsuccess = e => resolve(e.target.result);
    req.onerror   = e => reject(e.target.error);
  });
}
